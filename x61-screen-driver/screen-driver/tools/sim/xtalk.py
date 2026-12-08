"""Crosstalk from the routed geometry (xtalk_geom.py output), N-conductor 2D field solver.

Usage: python3 xtalk.py <geom.json>

Per coupled run, builds the cross-section (aggressor pair or single, gap, victim pair or single)
on the JLC04161H-3313 outer microstrip, solves the Maxwell C matrix (with dielectric and in air),
L = mu0 eps0 Ca^-1, and the weak-coupling coefficients per conductor:
  Kb = (Cm/C + Lm/L) / 4     backward (NEXT), saturates when 2 * len * tpd >= tr
  Kf = (Cm/C - Lm/L) / 2     forward (FEXT) = Kf * len * tpd / tr
Differential victims and aggressors superpose the legs. Slow single-ended victims (straps, reset,
enables: high-Z, pulled by a resistor) are bounded by the capacitive divider Cm/C x aggressor leg swing.
"""
import json
import sys

import numpy as np
import scipy.sparse as sp
import scipy.sparse.linalg as spla

EPS0, C0, MU0 = 8.854e-12, 299792458.0, 4e-7 * np.pi
H_PP, ER_PP, T_CU, T_MASK, ER_MASK = 0.0994, 4.1, 0.035, 0.015, 3.8
DX = 0.005
PAIR = {'LVDS': (0.127, 0.15), 'DP': (0.15, 0.35), 'AUX': (0.15, 0.35)}
# edge rate and per-leg swing of each link (aggressor), victim noise budget (differential)
LINK = {'LVDS': dict(tr=250e-12, leg=0.175, budget=0.035),     # 350 mV diff; RX threshold 100 mV
        'DP': dict(tr=80e-12, leg=0.2, budget=0.04),          # 400 mV diff typ eDP level 0
        'AUX': dict(tr=1e-9, leg=0.2, budget=0.04)}


def maxwell(traces, margin=1.0, height_air=1.0):
    """traces: list of (x0, x1) in mm. Returns (C, Ca) Maxwell matrices in F/m."""
    xmin = min(a for a, _ in traces) - margin
    tr = [(a - xmin, b - xmin) for a, b in traces]
    width = max(b for _, b in tr) + margin
    nx, ny = int(round(width / DX)), int(round((H_PP + T_CU + height_air) / DX))
    y0, y1 = H_PP, H_PP + T_CU
    xs, ys = (np.arange(nx) + 0.5) * DX, (np.arange(ny) + 0.5) * DX
    X, Y = np.meshgrid(xs, ys, indexing='ij')
    xn, yn = np.arange(nx + 1) * DX, np.arange(ny + 1) * DX
    XN, YN = np.meshgrid(xn, yn, indexing='ij')
    gnd = (YN <= 1e-9) | (YN >= yn[-1] - 1e-9)
    cond = [(XN >= a) & (XN <= b) & (YN >= y0) & (YN <= y1) for a, b in tr]
    fixed = gnd.copy()
    for c in cond:
        fixed |= c

    def eps_map(air):
        eps = np.ones((nx, ny))
        if air:
            return eps
        eps[Y < H_PP] = ER_PP
        cu = np.zeros_like(eps, bool)
        near = (Y >= H_PP) & (Y < H_PP + T_MASK)
        for a, b in tr:
            cu |= (X >= a) & (X <= b) & (Y >= y0) & (Y <= y1)
            near |= (X >= a - T_MASK) & (X <= b + T_MASK) & (Y >= H_PP) & (Y < y1 + T_MASK)
        eps[near & ~cu] = ER_MASK
        return eps

    def matrix(eps):
        N = (nx + 1) * (ny + 1)
        idx = np.arange(N).reshape(nx + 1, ny + 1)
        ep = np.pad(eps, ((0, 0), (1, 1)), mode='edge')
        ex = 0.5 * (ep[:, :-1] + ep[:, 1:])
        epy = np.pad(eps, ((1, 1), (0, 0)), mode='edge')
        ey = 0.5 * (epy[:-1, :] + epy[1:, :])
        rows, cols, vals = [], [], []
        diag = np.zeros((nx + 1, ny + 1))

        def add(i0, j0, i1, j1, e):
            a, b, e = idx[i0, j0].ravel(), idx[i1, j1].ravel(), e.ravel()
            rows.extend([a, b]); cols.extend([b, a]); vals.extend([-e, -e])
            np.add.at(diag, (i0.ravel(), j0.ravel()), e)
            np.add.at(diag, (i1.ravel(), j1.ravel()), e)
        I, J = np.meshgrid(np.arange(nx), np.arange(ny + 1), indexing='ij')
        add(I, J, I + 1, J, ex)
        I, J = np.meshgrid(np.arange(nx + 1), np.arange(ny), indexing='ij')
        add(I, J, I, J + 1, ey)
        rows = np.concatenate(rows + [idx.ravel()]); cols = np.concatenate(cols + [idx.ravel()])
        vals = np.concatenate(vals + [diag.ravel()])
        return sp.csr_matrix((vals, (rows, cols)), shape=(N, N))

    def cmat(eps):
        A = matrix(eps)
        free = ~fixed.ravel()
        lu = spla.splu(A[free][:, free].tocsc())
        Afx = A[free][:, ~free]
        n = len(cond)
        Cm = np.zeros((n, n))
        for k in range(n):
            V = np.zeros((nx + 1, ny + 1)); V[cond[k]] = 1.0
            Vall = V.ravel().copy()
            Vall[free] = lu.solve(-Afx @ V.ravel()[~free])
            Q = (A @ Vall).reshape(nx + 1, ny + 1)
            for i in range(n):
                Cm[i, k] = EPS0 * Q[cond[i]].sum()
        return 0.5 * (Cm + Cm.T)
    return cmat(eps_map(False)), cmat(eps_map(True))


def coeffs(C, Ca):
    L = MU0 * EPS0 * np.linalg.inv(Ca)
    n = len(C)
    kb, kf, kc = np.zeros((n, n)), np.zeros((n, n)), np.zeros((n, n))
    for i in range(n):
        for j in range(n):
            if i == j:
                continue
            cm, lm = -C[i, j] / C[j, j], L[i, j] / L[j, j]
            kb[i, j], kf[i, j], kc[i, j] = (cm + lm) / 4, (cm - lm) / 2, cm
    tpd = np.sqrt(L[0, 0] * C[0, 0])            # s/m
    return kb, kf, kc, tpd


def kind(net):
    for k in ('LVDS', 'DP', 'AUX'):
        if net.startswith(k):
            return k
    return None


def base(n):
    """Pair name without polarity: LVDS_CLK_P -> LVDS_CLK, DP0_N_C -> DP0_C."""
    return n.replace('_P', '').replace('_N', '')


def section(na, nb, gap, wa, wb):
    """Cross-section: a's conductors on the left, b's on the right; nearest legs face each other."""
    ka, kb_ = kind(na), kind(nb)
    tr, legs = [], []
    x = 0.0
    if ka:
        w, s = PAIR[ka]
        tr += [(x, x + w), (x + w + s, x + 2 * w + s)]
        legs += [('a', -1), ('a', +1)]                    # far leg (opposite polarity), near leg = this net
        x += 2 * w + s
    else:
        tr += [(x, x + wa)]; legs += [('a', +1)]; x += wa
    x += gap
    if kb_:
        w, s = PAIR[kb_]
        tr += [(x, x + w), (x + w + s, x + 2 * w + s)]
        legs += [('b', +1), ('b', -1)]
    else:
        tr += [(x, x + wb)]; legs += [('b', +1)]
    return tr, legs


def victim_noise(kb, kf, kc, tpd, legs, agg, vic, length, link):
    """Peak victim noise (V) for aggressor side 'agg' driven differentially (or single), victim side 'vic'."""
    ai = [i for i, (s, _) in enumerate(legs) if s == agg]
    vi = [i for i, (s, _) in enumerate(legs) if s == vic]
    tr, leg = link['tr'], link['leg']
    td = length * 1e-3 * tpd
    sat = min(1.0, 2 * td / tr)
    out = {}
    for name, K, scale in (('next', kb, sat), ('fext', kf, td / tr), ('cap', kc, 1.0)):
        v = np.zeros(len(legs))
        for i in ai:
            for j in vi:
                v[j] += legs[i][1] * leg * K[i, j] * scale
        out[name] = (v[vi[0]] - v[vi[1]]) if len(vi) == 2 else v[vi[0]]
    return out


def main(path):
    geom = json.load(open(path))
    cache, rows = {}, []
    for key, d in geom.items():
        na, nb = key.split(' | ')
        if 'GND' in (na, nb):
            continue                                       # coupling to ground pour is not crosstalk
        # put the high-speed aggressor on side a; if both are high-speed, evaluate both ways
        pairs = [(na, nb), (nb, na)] if kind(na) and kind(nb) else ([(na, nb)] if kind(na) else [(nb, na)])
        for agg, vic in pairs:
            if kind(agg) and kind(vic) and base(agg) == base(vic):
                continue
            tot = {'next': 0.0, 'fext': 0.0, 'cap': 0.0}
            L = 0.0
            for r in d['runs']:
                g = round(r['gap'] / 0.025) * 0.025
                wa = wb = 0.15                             # single-ended nets here are 0.15 mm; pairs use PAIR
                ck = (kind(agg), kind(vic), g, round(wa, 3), round(wb, 3))
                if ck not in cache:
                    tr, legs = section(agg, vic, max(g, 0.05), wa, wb)
                    C, Ca = maxwell(tr)
                    cache[ck] = (coeffs(C, Ca), legs)
                (kb, kf, kc, tpd), legs = cache[ck]
                n = victim_noise(kb, kf, kc, tpd, legs, 'a', 'b', r['len'], LINK[kind(agg)])
                for k in tot:
                    tot[k] += abs(n[k]) if k != 'cap' else 0.0
                tot['cap'] = max(tot['cap'], abs(n['cap']))
                L += r['len']
            mg = min(r['gap'] for r in d['runs'])
            rows.append((agg, vic, d['layer'], L, mg, tot))
    print(f'{"aggressor":12s} {"victim":14s} {"layer":5s} {"len":>5s} {"gap":>5s} {"NEXT":>7s} {"FEXT":>7s} {"Cm/C bound":>10s}  verdict')
    rows.sort(key=lambda r: -(max(r[5]['next'], r[5]['fext']) if kind(r[1]) else r[5]['cap']))
    for agg, vic, lay, L, g, t in rows:
        if kind(vic):
            peak = max(t['next'], t['fext'])
            bud = LINK[kind(vic)]['budget']
            verdict = f'diff noise {peak * 1e3:5.1f} mV = {peak / (2 * LINK[kind(vic)]["leg"]) * 100:4.1f} % of swing ' + ('ok' if peak < bud else 'CHECK')
        else:
            peak = t['cap']
            verdict = f'static/slow victim, <= {peak * 1e3:5.1f} mV spike ' + ('ok' if peak < 0.3 else 'CHECK')
        print(f'{agg:12s} {vic:14s} {lay:5s} {L:5.2f} {g:5.3f} {t["next"] * 1e3:6.2f}m {t["fext"] * 1e3:6.2f}m {t["cap"] * 1e3:9.1f}m  {verdict}')


if __name__ == '__main__':
    main(sys.argv[1])
