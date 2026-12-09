"""IPC-2221 temperature rise + DC drop for the power nets.  Run with tools/pcbgen/run.sh (pcbnew).

Usage: run.sh current.py <board.kicad_pcb>
Assumed worst-case currents are guesses, see LOADS. Outer copper 35 um, via plating 20 um.
"""
import collections
import math
import sys

import pcbnew

LOADS = {  # net: (amps, why)
    'BL_PWR': (1.0, 'backlight, = F301 rating (worst case)'),
    'BL_VIN': (1.0, 'LED buck input after fuse (~0.5 A at 12 V, fuse rating as worst case)'),
    'LCD_VCC': (1.0, 'panel initial-stage current IIS (N121X5: 1.0 A, first 100 ms)'),
    'PANEL_VDD': (1.0, 'switched panel 3.3 V, IIS 1.0 A'),
    '3V_TS': (0.5, 'touch 3.3 V to lid-aux (J5 pin 2)'),
    '+3V3_BR': (0.25, 'PTN3460 + pull-ups'),
    'VDD_1V8': (0.15, 'PTN3460 core'),
    'BL_SW': (0.6, 'TPS92510 switch node: 500 mA LED + ripple peak (rms below this)'),
    'LED_P': (0.55, 'LED strip, 500 mA set by R205 + ripple'),
    'LED_N': (0.5, 'LED strip return through R205 sense'),
    'USB_DP': (0.01, 'USB 2.0 FS to lid-aux (signal)'),
}
T_CU, T_VIA, RHO, K_EXT, K_INT = 0.035, 0.020, 1.72e-8, 0.048, 0.024
MIL2 = 1 / (0.0254 ** 2)


def dT(i, area_mm2, k=K_EXT):
    return (i / (k * (area_mm2 * MIL2) ** 0.725)) ** (1 / 0.44)


b = pcbnew.LoadBoard(sys.argv[1])
M = pcbnew.ToMM
segs = collections.defaultdict(list)
vias = collections.defaultdict(list)
for t in b.GetTracks():
    n = t.GetNetname()
    if n not in LOADS:
        continue
    if t.GetClass() == 'PCB_VIA':
        vias[n].append(M(t.GetDrillValue()))
    else:
        segs[n].append((M(t.GetWidth()), M(t.GetLength())))

print(f'{"net":10s} {"I":>5s} {"min w":>6s} {"len@min":>8s} {"dT@min":>7s} {"dT@main":>8s} {"R total":>8s} {"drop<=":>7s} {"vias":>10s} {"dT via":>7s}')
for n, (i, why) in LOADS.items():
    s = segs.get(n, [])
    if not s:
        print(f'{n:10s} no tracks'); continue
    wmin = min(w for w, _ in s)
    lmin = sum(l for w, l in s if abs(w - wmin) < 1e-3)
    wmain = max(s, key=lambda x: x[1])[0]  # width of the longest segment
    R = sum(RHO * l * 1e-3 / (w * 1e-3 * T_CU * 1e-3) for w, l in s)
    v = vias.get(n, [])
    dv = ''
    if v:
        d = min(v)
        dv = f'{dT(i, math.pi * d * T_VIA):6.1f}C'
    vs = f'{len(v)}x{min(v):.2f}' if v else '-'
    print(f'{n:10s} {i:5.2f} {wmin:6.3f} {lmin:7.2f}mm {dT(i, wmin * T_CU):6.1f}C {dT(i, wmain * T_CU):7.1f}C '
          f'{R * 1e3:6.1f}mO {i * R * 1e3:5.1f}mV {vs:>10s} {dv:>7s}   # {why}')
print('\ndT@min applies only over len@min (short necks into pads heat-sink into the pads: real rise is lower).')
print('R total sums every segment of the net in series: an upper bound on the drop.')
