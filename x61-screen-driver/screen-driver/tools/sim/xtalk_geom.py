"""Extract parallel-run coupling geometry from the routed board.

Usage (KiCad python): xtalk_geom.py <board.kicad_pcb> <out.json>
For every pair of track segments on the same copper layer, different nets, at least one
of them a high-speed net (eDP / AUX / LVDS), roughly parallel (< 10 deg) and overlapping
in projection: record the overlap length and edge-to-edge gap. Aggregated per net pair.
"""
import json
import math
import sys

import pcbnew

HS = ('DP0', 'DP1', 'AUX', 'LVDS')
b = pcbnew.LoadBoard(sys.argv[1])
segs = []
for t in b.GetTracks():
    if t.GetClass() != 'PCB_TRACK':
        continue
    s, e = t.GetStart(), t.GetEnd()
    segs.append((t.GetLayer(), t.GetNetname(), s.x / 1e6, s.y / 1e6, e.x / 1e6, e.y / 1e6, t.GetWidth() / 1e6))


def pair_of(n):
    """Base name of a differential pair (DP0_P_C -> DP0_C), or n."""
    for suf in ('_P', '_N'):
        if suf in n:
            return n.replace(suf, '')
    return n


out = {}
for i, a in enumerate(segs):
    for c in segs[i + 1:]:
        if a[0] != c[0] or a[1] == c[1]:
            continue
        if not (a[1].startswith(HS) or c[1].startswith(HS)):
            continue
        if pair_of(a[1]) == pair_of(c[1]) and a[1].startswith(HS):
            continue                                   # own pair partner: that's the pair, not crosstalk
        ax, ay, bx, by = a[2:6]
        la = math.hypot(bx - ax, by - ay)
        lc = math.hypot(c[4] - c[2], c[5] - c[3])
        if la < 0.05 or lc < 0.05:
            continue
        ux, uy = (bx - ax) / la, (by - ay) / la
        vx, vy = (c[4] - c[2]) / lc, (c[5] - c[3]) / lc
        if abs(ux * vy - uy * vx) > math.sin(math.radians(10)):
            continue
        # project c onto a's axis
        p0 = (c[2] - ax) * ux + (c[3] - ay) * uy
        p1 = (c[4] - ax) * ux + (c[5] - ay) * uy
        lo, hi = max(0, min(p0, p1)), min(la, max(p0, p1))
        ov = hi - lo
        if ov < 0.1:
            continue
        # perpendicular distance (centre-centre) at overlap midpoint
        m = (lo + hi) / 2
        mx, my = ax + ux * m, ay + uy * m
        d = abs((mx - c[2]) * vy - (my - c[3]) * vx)
        gap = d - a[6] / 2 - c[6] / 2
        if gap > 1.0:
            continue
        key = ' | '.join(sorted((a[1], c[1])))
        r = out.setdefault(key, {'layer': b.GetLayerName(a[0]), 'runs': []})
        r['runs'].append({'len': round(ov, 3), 'gap': round(gap, 3), 'wa': a[6], 'wc': c[6]})
json.dump(out, open(sys.argv[2], 'w'), indent=1)
print(len(out), 'net pairs with parallel runs <= 1 mm gap')
