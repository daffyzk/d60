"""2D quasi-static field solver for (coupled) microstrip on the JLC04161H-3313 stackup.

Finite-difference Laplace on a uniform grid, cell-centred permittivity, node potentials.
Z0 = 1 / (c * sqrt(C * C_air)), per mode. Reference plane = In1 (or In2) at y = 0.

Usage: python3 zsolve.py        (prints the table for the screen-driver geometries)
"""
import numpy as np
import scipy.sparse as sp
import scipy.sparse.linalg as spla

EPS0, C0 = 8.854e-12, 299792458.0

# JLC04161H-3313 outer build-up (mm)
H_PP = 0.0994     # 3313 prepreg, L1-L2 (and L3-L4)
ER_PP = 4.1
T_CU = 0.035      # 1 oz outer copper (after plating ~0.035)
T_MASK = 0.015    # LPI solder mask
ER_MASK = 3.8
DX = 0.005        # grid (mm)


def solve(w, s=None, pour_gap=None, mask=True, er=None, width_dom=3.0, height_air=1.0):
    """Return dict with Z (single), or Zodd/Zeven/Zdiff/Zcm for a pair (s given)."""
    er_pp = ER_PP if er is None else er
    nx = int(round(width_dom / DX))
    ny = int(round((H_PP + T_CU + height_air) / DX))
    xc = width_dom / 2
    # traces (x ranges), y range
    if s is None:
        tr = [(xc - w / 2, xc + w / 2)]
    else:
        tr = [(xc - s / 2 - w, xc - s / 2), (xc + s / 2, xc + s / 2 + w)]
    y0, y1 = H_PP, H_PP + T_CU
    pours = []
    if pour_gap is not None:
        left, right = tr[0][0] - pour_gap, tr[-1][1] + pour_gap
        pours = [(0.0, left), (right, width_dom)]

    def build(air):
        # cell permittivity
        xs = (np.arange(nx) + 0.5) * DX
        ys = (np.arange(ny) + 0.5) * DX
        X, Y = np.meshgrid(xs, ys, indexing='ij')
        eps = np.ones((nx, ny))
        if not air:
            eps[Y < H_PP] = er_pp
            if mask:
                cu = np.zeros_like(eps, bool)
                for a, b_ in tr + pours:
                    cu |= (X >= a) & (X <= b_) & (Y >= y0) & (Y <= y1)
                # mask: T_MASK over the laminate and conformally over copper
                near = (Y >= H_PP) & (Y < H_PP + T_MASK)
                for a, b_ in tr + pours:
                    near |= (X >= a - T_MASK) & (X <= b_ + T_MASK) & (Y >= H_PP) & (Y < y1 + T_MASK)
                eps[near & ~cu] = ER_MASK
        return eps

    # node grid (nx+1, ny+1); conductor masks on nodes
    xn = np.arange(nx + 1) * DX
    yn = np.arange(ny + 1) * DX
    XN, YN = np.meshgrid(xn, yn, indexing='ij')
    gnd = (YN <= 1e-9) | (YN >= yn[-1] - 1e-9)                    # plane + far lid
    for a, b_ in pours:
        gnd |= (XN >= a) & (XN <= b_) & (YN >= y0) & (YN <= y1)
    cond = [(XN >= a) & (XN <= b_) & (YN >= y0) & (YN <= y1) for a, b_ in tr]

    def capacitance(eps, volts):
        N = (nx + 1) * (ny + 1)
        idx = np.arange(N).reshape(nx + 1, ny + 1)
        fixed = gnd.copy()
        V = np.zeros((nx + 1, ny + 1))
        for c, v in zip(cond, volts):
            fixed |= c
            V[c] = v
        # edge permittivities: x-edges between (i,j)-(i+1,j): cells (i,j-1),(i,j)
        ep = np.pad(eps, ((0, 0), (1, 1)), mode='edge')            # (nx, ny+2)
        ex = 0.5 * (ep[:, :-1] + ep[:, 1:])                         # (nx, ny+1)
        epy = np.pad(eps, ((1, 1), (0, 0)), mode='edge')            # (nx+2, ny)
        ey = 0.5 * (epy[:-1, :] + epy[1:, :])                       # (nx+1, ny)
        rows, cols, vals = [], [], []
        diag = np.zeros((nx + 1, ny + 1))

        def add(i0, j0, i1, j1, e):
            a = idx[i0, j0].ravel(); b_ = idx[i1, j1].ravel(); e = e.ravel()
            rows.extend([a, b_]); cols.extend([b_, a]); vals.extend([-e, -e])
            np.add.at(diag, (i0.ravel(), j0.ravel()), e)
            np.add.at(diag, (i1.ravel(), j1.ravel()), e)

        I, J = np.meshgrid(np.arange(nx), np.arange(ny + 1), indexing='ij')
        add(I, J, I + 1, J, ex)
        I, J = np.meshgrid(np.arange(nx + 1), np.arange(ny), indexing='ij')
        add(I, J, I, J + 1, ey)
        rows = np.concatenate(rows + [idx.ravel()]); cols = np.concatenate(cols + [idx.ravel()])
        vals = np.concatenate(vals + [diag.ravel()])
        A = sp.csr_matrix((vals, (rows, cols)), shape=(N, N))
        free = ~fixed.ravel()
        Af = A[free][:, free]
        rhs = -A[free][:, ~free] @ V.ravel()[~free]
        Vf = spla.spsolve(Af.tocsc(), rhs)
        Vall = V.ravel().copy(); Vall[free] = Vf
        Q = (A @ Vall).reshape(nx + 1, ny + 1)                      # net "charge" (eps units) per node
        return [EPS0 * Q[c].sum() for c in cond]

    eps_d, eps_a = build(False), build(True)
    if s is None:
        C = capacitance(eps_d, [1.0])[0]; Ca = capacitance(eps_a, [1.0])[0]
        return {'Z': 1 / (C0 * np.sqrt(C * Ca)), 'eeff': C / Ca}
    Co = capacitance(eps_d, [1.0, -1.0])[0]; Coa = capacitance(eps_a, [1.0, -1.0])[0]
    Ce = capacitance(eps_d, [1.0, 1.0])[0]; Cea = capacitance(eps_a, [1.0, 1.0])[0]
    zo = 1 / (C0 * np.sqrt(Co * Coa)); ze = 1 / (C0 * np.sqrt(Ce * Cea))
    return {'Zodd': zo, 'Zeven': ze, 'Zdiff': 2 * zo, 'Zcm': ze / 2, 'eeff_odd': Co / Coa}


if __name__ == '__main__':
    print('JLC04161H-3313 outer microstrip, grid %.4f mm, mask %.3f mm er %.1f' % (DX, T_MASK, ER_MASK))
    print('sanity, single 0.127 no mask: Z0 = %.1f ohm' % solve(0.127, mask=False)['Z'])
    for name, w in (('single 0.127', 0.127), ('single 0.15', 0.15), ('single 0.5 (power)', 0.5)):
        r = solve(w)
        print(f'{name:30s} Z0 {r["Z"]:6.1f} ohm   eeff {r["eeff"]:.2f}   {3.3356 * np.sqrt(r["eeff"]):.2f} ps/mm')
    cases = [
        ('LVDS 0.127/0.15 coupled', 0.127, 0.15, None),
        ('LVDS 0.127/0.15 + pour 0.3', 0.127, 0.15, 0.3),
        ('eDP 0.15 @ gap 0.35', 0.15, 0.35, None),
        ('eDP 0.15 @ gap 0.6', 0.15, 0.60, None),
        ('eDP 0.15 @ gap 0.85', 0.15, 0.85, None),
        ('eDP 0.15 @ gap 0.85 + pour 0.3', 0.15, 0.85, 0.3),
    ]
    for name, w, s, pg in cases:
        r = solve(w, s, pg)
        print(f'{name:30s} Zdiff {r["Zdiff"]:6.1f}  Zodd {r["Zodd"]:5.1f}  Zcm {r["Zcm"]:5.1f} ohm')
