"""TDR + eye from via_fdtd.py results.  Usage: python3 tdr_eye.py <dir with edp.npz/lvds.npz>

TDR: step response of Sdd11 with a Gaussian edge (35 ps 10-90), Zdiff(t) = 100 (1+rho)/(1-rho).
Eye: PRBS7 through Sdd21 (structure only: the via transition plus 2 x 4 mm leads).
"""
import os
import sys

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np

d = sys.argv[1]
RATES = {'edp': (2.7e9, 'eDP HBR 2.7 Gbps', 80e-12), 'lvds': (756e6, 'LVDS 756 Mbps (SXGA+ 108 MHz x7)', 250e-12)}


def uniform(f, S, df=10e6):
    """Resample to 0..fmax with DC extrapolated (real part of the lowest point)."""
    fu = np.arange(0, f[-1] + df / 2, df)
    Su = np.interp(fu, f, S.real) + 1j * np.interp(fu, f, S.imag)
    Su[0] = S[0].real
    return fu, Su


def edge_filter(fu, tr):
    sigma_t = tr / 2.563          # 10-90 of a Gaussian edge
    return np.exp(-2 * (np.pi * fu * sigma_t) ** 2)


fig, ax = plt.subplots(2, 2, figsize=(12, 8))
report = []
DT = 1e-12                                   # time step after zero-padding


def prbs7(n):
    reg, out = 0x7F, []
    for _ in range(n):
        nb = ((reg >> 6) ^ (reg >> 5)) & 1
        reg = ((reg << 1) | nb) & 0x7F
        out.append(nb)
    return np.array(out)


for col, case in enumerate(('edp', 'lvds')):
    p = os.path.join(d, f'{case}.npz')
    if not os.path.exists(p):
        continue
    r = np.load(p)
    f, S11, S21 = r['f'], r['Sdd11'], r['Sdd21']
    # ---- TDR: long padded FFT
    N = 2 ** 16
    fu = np.fft.rfftfreq(N, DT)
    def interp(S):
        Su = np.interp(fu, f, S.real, right=0) + 1j * np.interp(fu, f, S.imag, right=0)
        Su[0] = S[0].real
        return Su
    h = np.fft.irfft(interp(S11) * edge_filter(fu, 35e-12), n=N)
    rho = np.cumsum(h)
    t = np.arange(N) * DT
    Z = 100 * (1 + rho) / (1 - rho)
    tm = t < 250e-12
    ax[0, col].plot(t[tm] * 1e12, Z[tm])
    ax[0, col].axhline(100, color='gray', lw=0.5)
    ax[0, col].set(title=f'{case}: TDR (35 ps edge), port at 0 ps', xlabel='round-trip time [ps]', ylabel='Zdiff [ohm]', ylim=(70, 130))
    win = (t > 20e-12) & (t < 230e-12)
    zmin, zmax = Z[win].min(), Z[win].max()
    # ---- eye: periodic PRBS7 filtered by edge x Sdd21
    br, label, trise = RATES[case]
    sps = int(round(1 / br / DT))
    bits = prbs7(127)
    x = np.repeat(2 * bits - 1, sps).astype(float)
    M = len(x)
    fm = np.fft.rfftfreq(M, DT)
    H = (np.interp(fm, f, S21.real, right=0) + 1j * np.interp(fm, f, S21.imag, right=0))
    H[0] = abs(S21[0])
    yb = np.fft.irfft(np.fft.rfft(x) * H * edge_filter(fm, trise), n=M)
    # align: maximise eye opening over phase
    eye = np.tile(yb, 2)
    best = None
    for ph in range(0, sps, max(1, sps // 64)):
        c = eye[ph + sps // 2: ph + sps // 2 + M: sps][:127]
        h_ = c[bits == 1].min() - c[bits == 0].max()
        if best is None or h_ > best[0]:
            best = (h_, ph)
    height, ph = best
    seg = eye[ph: ph + M].reshape(127, sps)
    tt = (np.arange(sps) - sps / 2) * DT * 1e12
    for row in seg:
        ax[1, col].plot(tt, row, color='C0', alpha=0.15)
    ax[1, col].set(title=f'{case}: {label}', xlabel='ps', ylabel='normalised (+-1 = full swing)')
    report.append(f'{case}: TDR Zdiff {zmin:.0f}..{zmax:.0f} ohm (35 ps edge), eye height {height / 2 * 100:.0f} % of swing'
                  f' at {br / 1e9:.2f} Gbps, |Sdd21| @Nyquist {20 * np.log10(np.interp(br / 2, f, abs(S21))):.2f} dB')
plt.tight_layout()
out = os.path.join(d, 'tdr_eye.png')
plt.savefig(out, dpi=110)
print('\n'.join(report))
print(out)
