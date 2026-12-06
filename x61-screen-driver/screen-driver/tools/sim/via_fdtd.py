"""openEMS 3D FDTD of a differential layer-change via pair on the JLC04161H-3313 stackup.

Models the worst discontinuity of each video link on screen-driver:
  edp  : 0.15 mm traces, via pitch 0.6, one GND return via 1.35 mm from the pair (DP1 case)
  lvds : bottom pair coupled 0.127/0.15 splitting 45 deg to vias at pitch 1.0, top traces at 1.0,
         GND vias 0.7 mm back and 1.5 mm to each side (J2 GND pins)
Differential lumped ports (2 x 50 ohm = 100 ohm) at both ends, 4 mm leads.
Output: <case>.npz with f, Sdd11, Sdd21.

Usage: python3 via_fdtd.py edp|lvds [outdir]
"""
import os
import sys

import numpy as np
from CSXCAD import ContinuousStructure
from CSXCAD.SmoothMeshLines import SmoothMeshLines
from openEMS import openEMS
from openEMS.physical_constants import EPS0

case = sys.argv[1]
out = sys.argv[2] if len(sys.argv) > 2 else '.'
sim_path = os.path.join(out, f'fdtd_{case}')

# stack (mm): L4 trace z[-T,0], pp 0..H, In2 sheet at H, core, In1 sheet, pp, L1 trace
T, H = 0.035, 0.0994
Z_IN2 = H
Z_IN1 = H + 1.28
Z_L1B = Z_IN1 + H
Z_L1T = Z_L1B + T
ER_PP, ER_CORE, TAND = 4.1, 4.6, 0.02
F_MAX = 12e9
LEAD = 4.0
VIA_R, PAD_R, ANTI_R = 0.1, 0.225, 0.225 + 0.3

if case == 'edp':
    W_TOP = W_BOT = 0.15
    PV = 0.6                  # via pitch
    PB = 0.6                  # bottom trace pitch far from the via
    gnd_vias = [(0.0, PV / 2 + 1.35)]
elif case == 'lvds':
    W_TOP, W_BOT = 0.15, 0.127
    PV = 1.0
    PB = 0.277
    gnd_vias = [(0.7, 1.5), (0.7, -1.5)]
else:
    raise SystemExit('case = edp | lvds')

FDTD = openEMS(EndCriteria=1e-4, NrTS=80000)
f0 = F_MAX / 2
FDTD.SetGaussExcite(f0, f0)
FDTD.SetBoundaryCond(['MUR'] * 6)
CSX = ContinuousStructure()
FDTD.SetCSX(CSX)
mesh = CSX.GetGrid()
mesh.SetDeltaUnit(1e-3)

pp = CSX.AddMaterial('pp', epsilon=ER_PP)
core = CSX.AddMaterial('core', epsilon=ER_CORE)
anti = CSX.AddMaterial('anti', epsilon=ER_CORE)
cu = CSX.AddMetal('cu')
gnd = CSX.AddMetal('gnd')

X0, X1 = -LEAD - 0.5, LEAD + 0.5
Y0, Y1 = -3.0, 3.0
pp.AddBox([X0, Y0, 0], [X1, Y1, Z_IN2], priority=1)
core.AddBox([X0, Y0, Z_IN2], [X1, Y1, Z_IN1], priority=1)
pp.AddBox([X0, Y0, Z_IN1], [X1, Y1, Z_L1B], priority=1)
for z in (Z_IN2, Z_IN1):
    gnd.AddBox([X0, Y0, z], [X1, Y1, z], priority=5)
    for s in (+1, -1):
        anti.AddCylinder([0, s * PV / 2, z - 0.001], [0, s * PV / 2, z + 0.001], ANTI_R, priority=6)

# signal vias + pads
for s in (+1, -1):
    y = s * PV / 2
    cu.AddCylinder([0, y, -T], [0, y, Z_L1T], VIA_R, priority=10)
    cu.AddCylinder([0, y, Z_L1B], [0, y, Z_L1T], PAD_R, priority=10)
    cu.AddCylinder([0, y, -T], [0, y, 0], PAD_R, priority=10)
# GND vias (through, connect both planes)
for gx, gy in gnd_vias:
    gnd.AddCylinder([gx, gy, -T], [gx, gy, Z_L1T], VIA_R, priority=10)
    gnd.AddCylinder([gx, gy, Z_L1B], [gx, gy, Z_L1T], PAD_R, priority=10)
    gnd.AddCylinder([gx, gy, -T], [gx, gy, 0], PAD_R, priority=10)

# top traces: from the vias to x = -LEAD (port 1/2 side), straight at pitch PV
for s in (+1, -1):
    y = s * PV / 2
    cu.AddBox([-LEAD, y - W_TOP / 2, Z_L1B], [0, y + W_TOP / 2, Z_L1T], priority=10)
# bottom traces: from the vias to x = +LEAD, converge 45 deg to pitch PB
split = abs(PV - PB) / 2
for s in (+1, -1):
    y_v, y_b = s * PV / 2, s * PB / 2
    w = W_BOT / 2
    if split < 1e-6:
        cu.AddBox([0, y_v - w, -T], [LEAD, y_v + w, 0], priority=10)
    else:
        pts = np.array([[0, split, LEAD, LEAD, split, 0],
                        [y_v - w, y_b - w, y_b - w, y_b + w, y_b + w, y_v + w]])
        if s < 0:  # keep polygon orientation sane
            pts = pts[:, ::-1]
        cu.AddLinPoly(pts, 'z', -T, T, priority=10)

# lumped ports, 50 ohm each; 1/2 top (left end), 3/4 bottom (right end)
PL = 0.05
ports = []
for k, (x, zs, ze, yy, w) in enumerate([
        (-LEAD, Z_IN1, Z_L1B, +PV / 2, W_TOP), (-LEAD, Z_IN1, Z_L1B, -PV / 2, W_TOP),
        (LEAD, Z_IN2, 0, +PB / 2 if split else +PV / 2, W_BOT), (LEAD, Z_IN2, 0, -PB / 2 if split else -PV / 2, W_BOT)]):
    exc = {0: 1.0, 1: -1.0}.get(k, 0.0)
    x0, x1 = (x, x + PL) if x < 0 else (x - PL, x)
    ports.append(FDTD.AddLumpedPort(k + 1, 50, [x0, yy - w / 2, zs], [x1, yy + w / 2, ze], 'z', exc, priority=20))

# mesh
fine = 0.025
xl = [X0, X1, -LEAD, LEAD, -LEAD + PL, LEAD - PL, 0, split]
for c in (0.0,):
    xl += list(c + np.array([-ANTI_R, -PAD_R, -VIA_R, VIA_R, PAD_R, ANTI_R]))
for gx, _ in gnd_vias:
    xl += [gx - PAD_R, gx - VIA_R, gx, gx + VIA_R, gx + PAD_R]
yl = [Y0, Y1]
for s in (+1, -1):
    for yc in (s * PV / 2, s * PB / 2):
        yl += [yc - W_BOT / 2, yc, yc + W_BOT / 2, yc - W_TOP / 2, yc + W_TOP / 2]
    yl += list(s * PV / 2 + np.array([-ANTI_R, -PAD_R, PAD_R, ANTI_R]))
for _, gy in gnd_vias:
    yl += [gy - PAD_R, gy, gy + PAD_R]
xl = SmoothMeshLines(np.unique(np.round(xl, 4)), 0.12, 1.3)
yl = SmoothMeshLines(np.unique(np.round(yl, 4)), 0.08, 1.3)
# refine around the via column
xl = np.unique(np.concatenate([xl, np.arange(-0.6, 0.6 + 1e-9, fine)]))
zl = [-1.2, -T, -T / 2, 0, H / 2, Z_IN2, Z_IN2 + 0.05, Z_IN1 - 0.05, Z_IN1, Z_IN1 + H / 2, Z_L1B, Z_L1B + T / 2, Z_L1T, Z_L1T + 1.2]
zl = SmoothMeshLines(np.unique(np.round(zl, 4)), 0.15, 1.3)
def clean(lines, mind=0.01):
    out = []
    for v in np.sort(np.asarray(lines, float)):
        if not out or v - out[-1] >= mind:
            out.append(v)
    return np.array(out)


xl, yl, zl = clean(xl), clean(yl), clean(zl)
print('min cell x %.4f y %.4f z %.4f mm' % (np.diff(xl).min(), np.diff(yl).min(), np.diff(zl).min()), flush=True)
if '--dry' in sys.argv:
    raise SystemExit
mesh.AddLine('x', xl)
mesh.AddLine('y', yl)
mesh.AddLine('z', zl)
print(f'mesh {len(xl)} x {len(yl)} x {len(zl)} = {len(xl) * len(yl) * len(zl) / 1e6:.2f} M cells', flush=True)

os.makedirs(sim_path, exist_ok=True)
FDTD.Run(sim_path, cleanup=True, verbose=1)

f = np.linspace(10e6, F_MAX, 1200)
for p in ports:
    p.CalcPort(sim_path, f, ref_impedance=50)
a = [p.uf_inc / np.sqrt(50) for p in ports]
b = [p.uf_ref / np.sqrt(50) for p in ports]
ad = a[0] - a[1]
Sdd11 = (b[0] - b[1]) / ad
Sdd21 = (b[2] - b[3]) / ad
np.savez(os.path.join(out, f'{case}.npz'), f=f, Sdd11=Sdd11, Sdd21=Sdd21)
i = np.argmin(abs(f - 1.35e9))
print(f'{case}: @1.35 GHz |Sdd11| {20 * np.log10(abs(Sdd11[i])):.1f} dB  |Sdd21| {20 * np.log10(abs(Sdd21[i])):.2f} dB')
