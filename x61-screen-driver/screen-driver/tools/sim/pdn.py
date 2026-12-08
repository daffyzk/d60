"""PDN impedance at each PTN3460 power pin, from pdn_geom.py output.

Usage: python3 pdn.py <pdn_geom.json> [out.png]

Lumped model per pin: every cap (and the rail source) is a branch in parallel:
  Z = ESR + 1/(jw C_eff) + jw (ESL + L_trace + L_vias + L_gnd)
  L_trace = 0.110 nH x sum(len / (w + 0.22))  (fit to zsolve.py), L_via 0.4 nH (signal via through the
  board, GND planes either side), L_gnd = 0.1 nH + 0.3 nH/mm to the cap's nearest GND via.
Branches that share copper are treated as independent (optimistic for far caps, they share the path).
No on-die / package capacitance (unknown): results above ~100 MHz are pessimistic.

Sources:
  VDD_1V8: PTN3460 internal LDO at pin 19 (output impedance assumed 50 mOhm + 160 nH: 1 Ohm @ 1 MHz).
  +3V3_BR: LCD_VCC from the Framework through FB101 (BLM18KG601: Rdc 80 mOhm, 1.5 uH || 650 Ohm || 1.2 pF),
           C117 10 uF on LCD_VCC, Framework supply 20 mOhm + 30 nH behind it.
Targets: 1V8 core ~93 mA (datasheet Pcons, single vs dual supply), 50 % step, 3 % ripple -> 1.0 Ohm.
         3V3 ~130 mA, 50 % step, 5 % ripple -> 2.5 Ohm.
"""
import json
import sys

import numpy as np

F = np.logspace(3, 9, 1200)
W = 2 * np.pi * F
# value (F) x DC-bias factor at the rail voltage, ESR (Ohm), ESL body + pads (H)
CAPS = {
    'C112': (4.7e-6 * 0.75, 0.006, 0.45e-9),    # C1608X5R1E475K080AC @1.8 V
    'C113': (100e-9 * 0.95, 0.04, 0.35e-9),     # GRM155R71C104KA88J
    'C114': (100e-9 * 0.95, 0.04, 0.35e-9),
    'C115': (100e-9 * 0.95, 0.04, 0.35e-9),
    'C120': (100e-9 * 0.95, 0.04, 0.35e-9),
    'C107': (10e-6 * 0.6, 0.004, 0.55e-9),      # GRM21BR61E106KA73L @3.3 V
    'C108': (100e-9 * 0.85, 0.04, 0.35e-9),
    'C109': (100e-9 * 0.85, 0.04, 0.35e-9),
    'C110': (100e-9 * 0.85, 0.04, 0.35e-9),
    'C111': (100e-9 * 0.85, 0.04, 0.35e-9),
    'C121': (100e-9 * 0.85, 0.04, 0.35e-9),
}
TARGET = {'VDD_1V8': 1.0, '+3V3_BR': 2.5}


def zc(c, esr, esl):
    return esr + 1 / (1j * W * c) + 1j * W * esl


def path_l(p):
    return 0.110e-9 * p['l_w'] + 0.4e-9 * p['vias'] + (0.1e-9 + 0.3e-9 * (p['gnd_via'] or 0))


def ldo():
    return 0.05 + 1j * W * 160e-9


def ferrite_and_upstream():
    zfb = 0.08 + 1 / (1 / (1j * W * 1.5e-6) + 1 / 650 + 1j * W * 1.2e-12)
    c117 = zc(10e-6 * 0.6, 0.004, 1.0e-9)
    fw = 0.02 + 1j * W * 30e-9
    return zfb + 1 / (1 / c117 + 1 / fw)


def pin_z(net, pin, paths, extra=()):
    y = np.zeros_like(W, dtype=complex)
    for ref, p in paths.items():
        if ref == 'FB101':
            y += 1 / (ferrite_and_upstream() + 1j * W * path_l(p))
        else:
            y += 1 / (zc(*CAPS[ref]) + 1j * W * path_l(p))
    if net == 'VDD_1V8':
        if pin == '19':
            lp = 0.110e-9 * 0.5
        else:   # LDO output is pin 19: route pin -> C115 -> pin 19
            lp = path_l(paths['C115']) + 0.110e-9 * 7.4
        y += 1 / (ldo() + 1j * W * lp)
    for c, esr, esl, l in extra:
        y += 1 / (zc(c, esr, esl) + 1j * W * l)
    return 1 / y


def bands(z):
    out = []
    for lo, hi in ((1e3, 1e6), (1e6, 10e6), (10e6, 100e6), (100e6, 300e6)):
        m = (F >= lo) & (F < hi)
        i = np.argmax(np.abs(z[m]))
        out.append((abs(z[m][i]), F[m][i]))
    return out


def main(path, png=None):
    geom = json.load(open(path))
    curves = []
    print(f'{"rail":8s} {"pin":>3s}  {"1k-1M":>15s} {"1-10M":>15s} {"10-100M":>15s} {"100-300M":>16s}  target')
    for net, r in geom.items():
        for pin, paths in r['pins'].items():
            z = pin_z(net, pin, paths)
            curves.append((f'{net} p{pin}', z, TARGET[net]))
            b = bands(z)
            print(f'{net:8s} {pin:>3s}  ' + ' '.join(f'{v:6.2f}@{f / 1e6:6.2f}M' for v, f in b) + f'  {TARGET[net]:.1f}')
    # what-if: pin 6 with a 2.2 uF + 100 nF pair 2 mm away (NXP reference decoupling)
    p6 = geom['VDD_1V8']['pins']['6']
    lw = 0.110e-9 * 2 / 0.37 + 0.2e-9
    z6 = pin_z('VDD_1V8', '6', p6, extra=[(2.2e-6 * 0.8, 0.008, 0.4e-9, lw), (95e-9, 0.04, 0.35e-9, lw)])
    curves.append(('VDD_1V8 p6 + 2.2u/100n @2 mm (what-if)', z6, 1.0))
    print('what-if pin 6 + 2.2u/100n @2mm: ' + ' '.join(f'{v:6.2f}@{f / 1e6:6.2f}M' for v, f in bands(z6)))
    if png:
        import matplotlib
        matplotlib.use('Agg')
        import matplotlib.pyplot as plt
        fig, ax = plt.subplots(1, 2, figsize=(13, 5), sharey=True)
        for name, z, t in curves:
            a = ax[0] if name.startswith('VDD_1V8') else ax[1]
            a.loglog(F, np.abs(z), label=name, ls='--' if 'what-if' in name else '-')
        for a, net in zip(ax, ('VDD_1V8', '+3V3_BR')):
            a.axhline(TARGET[net], color='r', lw=0.8, label=f'target {TARGET[net]} ohm')
            a.axvspan(1e8, 1e9, color='0.9', label='die/package caps take over (not modelled)')
            a.set(title=f'{net} impedance at PTN3460 pins', xlabel='Hz', ylim=(1e-2, 1e2))
            a.grid(True, which='both', lw=0.3)
            a.legend(fontsize=7)
        ax[0].set_ylabel('|Z| [ohm]')
        plt.tight_layout()
        plt.savefig(png, dpi=110)
        print(png)


if __name__ == '__main__':
    main(*sys.argv[1:])
