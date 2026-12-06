"""Hand-planned routing of screen-driver video pairs.

Usage: pairs.py <in.kicad_pcb> <out.kicad_pcb>
Rips every track/via except U2 exposed-pad thermal vias, moves the eDP AC caps to the top,
then draws eDP + LVDS pairs, under-chip supply links and GND return vias, all locked.
Everything else is left unrouted for freerouting.
"""
import math
import sys

import pcbnew
from pcbnew import VECTOR2I, FromMM as MM, ToMM

b = pcbnew.LoadBoard(sys.argv[1])
F, B = pcbnew.F_Cu, pcbnew.B_Cu
net = lambda n: b.FindNet(n)
made = []


def seg(n, layer, w, pts):
    for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
        if abs(x0 - x1) < 1e-6 and abs(y0 - y1) < 1e-6:
            continue
        t = pcbnew.PCB_TRACK(b)
        t.SetStart(VECTOR2I(MM(x0), MM(y0)))
        t.SetEnd(VECTOR2I(MM(x1), MM(y1)))
        t.SetWidth(MM(w))
        t.SetLayer(layer)
        t.SetNet(net(n))
        t.SetLocked(True)
        b.Add(t)
        made.append(t)


def via(n, x, y, d=0.45, drill=0.2):
    v = pcbnew.PCB_VIA(b)
    v.SetPosition(VECTOR2I(MM(x), MM(y)))
    v.SetWidth(MM(d))
    v.SetDrill(MM(drill))
    v.SetNet(net(n))
    v.SetLocked(True)
    b.Add(v)
    made.append(v)
    return v


def plen(pts):
    return sum(math.hypot(x1 - x0, y1 - y0) for (x0, y0), (x1, y1) in zip(pts, pts[1:]))


# ---------------------------------------------------------------- rip
u2 = b.FindFootprintByReference('U2')
ep = [p for p in u2.Pads() if p.GetNumber() == '57'][0]
epbb = ep.GetBoundingBox()
keep_ep = []
for t in list(b.GetTracks()):
    if t.GetClass() == 'PCB_VIA' and t.GetNetname() == 'GND' and epbb.Contains(t.GetPosition()):
        keep_ep.append(t)
doomed = [t for t in b.GetTracks() if t not in keep_ep]
for t in doomed:
    b.Remove(t)
for t in keep_ep:
    t.SetLocked(True)
_hold = doomed  # keep python refs alive: removed items must not be freed while board refs linger

# ---------------------------------------------------------------- eDP
# order left->right: AUX_N AUX_P DP0_P DP0_N DP1_P DP1_N (same order at J1, caps, U2)
EDP_W = 0.15
Y_J1, Y_DIAG0 = 105.92, 107.25          # J1 pad centre, start of first diagonal (below GND vias)
Y_CAP1, Y_CAP2 = 108.72, 109.68         # cap pad centres (J1 side, U2 side), caps on top
Y_VIA, Y_PIN = 111.25, 112.565
edp = [  # net(J1 side), net(U2 side), cap, j1x, capx, viax, pinx
    ('AUX_N', 'AUX_N_C', 'C106', 120.25, 118.95, 119.65, 119.90),
    ('AUX_P', 'AUX_P_C', 'C105', 120.75, 119.97, 120.25, 120.30),
    ('DP0_P', 'DP0_P_C', 'C101', 121.75, 120.99, 120.85, 121.10),
    ('DP0_N', 'DP0_N_C', 'C102', 122.25, 122.01, 121.45, 121.50),
    ('DP1_P', 'DP1_P_C', 'C103', 123.25, 123.03, 122.05, 122.30),
    ('DP1_N', 'DP1_N_C', 'C104', 123.75, 124.05, 122.65, 122.70),
]
lengths = {}
for n1, n2, cref, j1x, cx, vx, px in edp:
    fp = [f for f in b.GetFootprints() if f.GetReference() == cref][0]
    if fp.IsFlipped():
        fp.Flip(fp.GetPosition(), pcbnew.FLIP_DIRECTION_TOP_BOTTOM)
    fp.SetPosition(VECTOR2I(MM(cx), MM((Y_CAP1 + Y_CAP2) / 2)))
    fp.SetOrientation(pcbnew.EDA_ANGLE(90.0, pcbnew.DEGREES_T))
    p1 = [p for p in fp.Pads() if p.GetNumber() == '1'][0]
    if ToMM(p1.GetPosition().y) > (Y_CAP1 + Y_CAP2) / 2:  # pad 1 must face J1
        fp.SetOrientation(pcbnew.EDA_ANGLE(-90.0, pcbnew.DEGREES_T))
    # J1 pad -> straight down -> 45 deg -> cap pad 1   (top)
    dx = cx - j1x
    a = [(j1x, Y_J1), (j1x, Y_DIAG0), (cx, Y_DIAG0 + abs(dx)), (cx, Y_CAP1)]
    seg(n1, F, EDP_W, a)
    # cap pad 2 -> 45 deg -> straight down -> via   (top)
    dx = vx - cx
    c = [(cx, Y_CAP2), (vx, Y_CAP2 + abs(dx)), (vx, Y_VIA)]
    seg(n2, F, EDP_W, c)
    via(n2, vx, Y_VIA)
    # via -> 45 deg -> straight down -> U2 pin   (bottom)
    dx = px - vx
    d = [(vx, Y_VIA), (px, Y_VIA + abs(dx)), (px, Y_PIN)]
    seg(n2, B, EDP_W, d)
    lengths[n1] = plen(a) + plen(c) + plen(d) + 0.96  # + cap body

# J1 GND pins between pairs -> via right below the pad
for x in (119.75, 121.25, 122.75, 124.25):
    seg('GND', F, 0.2, [(x, Y_J1), (x, 106.85)])
    via('GND', x, 106.85)

# GND return vias beside the eDP layer-change row
for x, y in ((119.05, 111.25), (124.0, 110.9)):
    via('GND', x, y)

# ---------------------------------------------------------------- LVDS
LV_W, LV_GAP = 0.127, 0.15
H = (LV_W + LV_GAP) / 2                   # half pitch of the coupled pair
X_PIN, X_ESC = 119.065, 118.45            # U2 pin centre, end of straight escape
X_SPLIT, X_VIA, X_J2 = 110.2, 108.6, 106.55
lv = [  # name, pin y N, pin y P, column x, J2 y N, J2 y P
    ('A', 114.2, 114.6, 113.5, 119.5, 120.5),
    ('B', 115.0, 115.4, 114.5, 122.5, 123.5),
    ('C', 116.2, 116.6, 115.5, 125.5, 126.5),
    ('CLK', 117.0, 117.4, 116.5, 128.5, 129.5),
]
Q = 0.6  # chamfer size of the 90 deg corners, on the pair centreline


def offset(pts, d):
    """Offset an open polyline of 0/45/90 deg segments by d (left of travel = +d), miter joins."""
    out = []
    for i, (x, y) in enumerate(pts):
        nrm = []
        for j in (i - 1, i):
            if 0 <= j < len(pts) - 1:
                (x0, y0), (x1, y1) = pts[j], pts[j + 1]
                L = math.hypot(x1 - x0, y1 - y0)
                nrm.append(((y0 - y1) / L, (x1 - x0) / L))  # left normal
        nx = sum(n[0] for n in nrm)
        ny = sum(n[1] for n in nrm)
        L = math.hypot(nx, ny)
        nx, ny = nx / L, ny / L
        cos_half = nx * nrm[0][0] + ny * nrm[0][1]
        out.append((x + nx * d / cos_half, y + ny * d / cos_half))
    return out


for name, yn, yp, col, jn, jp in lv:
    yc, je = (yn + yp) / 2, (jn + jp) / 2
    # centreline: left from the escape, chamfered turn down, chamfered turn left, to the split point
    cl = [(X_ESC - 0.0615, yc), (col + Q, yc), (col, yc + Q), (col, je - Q), (col - Q, je), (X_SPLIT, je)]
    # travelling left (-x), the left normal is -y (up on screen) -> N (smaller y) is +H
    nc, pc = offset(cl, +H), offset(cl, -H)
    for n, pin_y, coupled, j2y, sign in ((f'LVDS_{name}_N', yn, nc, jn, -1), (f'LVDS_{name}_P', yp, pc, jp, +1)):
        sx, sy = coupled[-1]
        pts = [(X_PIN, pin_y), (X_ESC, pin_y)] + coupled + [(sx - (0.5 - H), j2y), (X_VIA, j2y)]
        seg(n, B, LV_W, pts)
        via(n, X_VIA, j2y)
        seg(n, F, 0.15, [(X_VIA, j2y), (X_J2, j2y)])   # uncoupled at 1.0 pitch: 0.15 -> ~103 ohm
        lengths[n[5:]] = plen(pts) + (X_VIA - X_J2)

# J2 GND pins between/after pairs -> via just past the pair vias
for y in (121.5, 124.5, 127.5, 130.5):
    seg('GND', F, 0.2, [(X_J2, y), (109.3, y)])
    via('GND', 109.3, y)

# ---------------------------------------------------------------- under-chip links
seg('GND', B, 0.25, [(120.7, Y_PIN), (120.7, 113.9)])                       # pin 3 -> EP
seg('VDD_1V8', B, 0.15, [(121.9, Y_PIN), (121.9, 113.32), (124.98, 113.32),  # pin 6 -> pin 19
                         (124.98, 115.0), (125.935, 115.0)])
seg('+3V3_BR', B, 0.15, [(X_PIN, 115.8), (120.02, 115.8), (120.02, 118.68),  # pin 50 -> pin 38
                         (121.5, 118.68), (121.5, 119.435)])

pcbnew.ZONE_FILLER(b).Fill(b.Zones())
pcbnew.SaveBoard(sys.argv[2], b)
for k in sorted(lengths):
    print(f'{k:10s} {lengths[k]:6.3f} mm')
for p in ('AUX', 'DP0', 'DP1', 'A', 'B', 'C', 'CLK'):
    print(f'skew {p:4s} {abs(lengths[p + "_P"] - lengths[p + "_N"]):.3f} mm')
