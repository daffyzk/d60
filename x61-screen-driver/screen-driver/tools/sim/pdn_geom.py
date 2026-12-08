"""Routed path from every decoupling cap (and the rail source) to every PTN3460 power pin.

Usage (KiCad python): pdn_geom.py <board.kicad_pcb> <out.json>
Graph = track segments + vias + pads of the rail net (zones of the net, if any, are reported).
Dijkstra from each U2 power pin over copper; per cap returns trace length (mm), weighted by
width (sum of len/(width + 0.22 mm): microstrip L per mm = 0.110 nH / (w + 0.22), fitted to zsolve.py: 0.30 @0.15, 0.24 @0.25, 0.15 @0.5), via count, and the cap's GND via distance.
"""
import heapq
import json
import math
import sys
from collections import defaultdict

import pcbnew

RAILS = {'VDD_1V8': ['C112', 'C113', 'C114', 'C115', 'C120'],
         '+3V3_BR': ['C107', 'C108', 'C109', 'C110', 'C111', 'C121', 'FB101']}
b = pcbnew.LoadBoard(sys.argv[1])
mm = lambda v: v / 1e6
Q = lambda x, y: (round(x, 3), round(y, 3))


def build(net):
    g = defaultdict(list)          # node -> [(node, len, len/width, vias)]
    nodes_by_layer = []
    for t in b.GetTracks():
        if t.GetNetname() != net:
            continue
        if t.GetClass() == 'PCB_VIA':
            p = t.GetPosition()
            a, c = ('F', Q(mm(p.x), mm(p.y))), ('B', Q(mm(p.x), mm(p.y)))
            g[a].append((c, 0, 0, 1)); g[c].append((a, 0, 0, 1))
            nodes_by_layer += [a, c]
            continue
        L = 'F' if t.GetLayer() == pcbnew.F_Cu else 'B'
        s, e = t.GetStart(), t.GetEnd()
        a, c = (L, Q(mm(s.x), mm(s.y))), (L, Q(mm(e.x), mm(e.y)))
        ln, w = math.hypot(mm(e.x - s.x), mm(e.y - s.y)), mm(t.GetWidth())
        g[a].append((c, ln, ln / (w + 0.22), 0)); g[c].append((a, ln, ln / (w + 0.22), 0))
        nodes_by_layer += [a, c]
    # T-junctions: a node lying inside another segment (same layer) splits it
    segs = []
    for t in b.GetTracks():
        if t.GetNetname() == net and t.GetClass() == 'PCB_TRACK':
            L = 'F' if t.GetLayer() == pcbnew.F_Cu else 'B'
            s, e = t.GetStart(), t.GetEnd()
            segs.append((L, mm(s.x), mm(s.y), mm(e.x), mm(e.y), mm(t.GetWidth())))
    for n in set(nodes_by_layer):
        for L, x0, y0, x1, y1, w in segs:
            if L != n[0]:
                continue
            dx, dy = x1 - x0, y1 - y0
            l2 = dx * dx + dy * dy
            if l2 == 0:
                continue
            u = ((n[1][0] - x0) * dx + (n[1][1] - y0) * dy) / l2
            if not 0.001 < u < 0.999:
                continue
            px, py = x0 + u * dx, y0 + u * dy
            if math.hypot(n[1][0] - px, n[1][1] - py) > w / 2:
                continue
            ln = math.sqrt(l2)
            for end, part in (((x0, y0), u * ln), ((x1, y1), (1 - u) * ln)):
                m = (L, Q(*end))
                g[n].append((m, part, part / (w + 0.22), 0)); g[m].append((n, part, part / (w + 0.22), 0))
    # pads: connect pad centre to any node inside the pad shape (same layer)
    pads = {}
    for f in b.GetFootprints():
        for p in f.Pads():
            if p.GetNetname() != net:
                continue
            L = 'B' if f.IsFlipped() else 'F'
            pc = p.GetPosition()
            pn = (L, Q(mm(pc.x), mm(pc.y)))
            pads[(f.GetReference(), p.GetNumber())] = pn
            for n in set(nodes_by_layer):
                if (n[0] == L or n[0] in 'FB' and p.GetAttribute() == pcbnew.PAD_ATTRIB_PTH) and \
                        p.HitTest(pcbnew.VECTOR2I(int(n[1][0] * 1e6), int(n[1][1] * 1e6))):
                    d = math.hypot(n[1][0] - pn[1][0], n[1][1] - pn[1][1])
                    g[pn].append((n, d, d / 0.52, 0)); g[n].append((pn, d, d / 0.52, 0))
    zones = [z.GetLayerName() for z in b.Zones() if z.GetNetname() == net]
    return g, pads, zones


def dijkstra(g, src):
    dist = {src: (0.0, 0.0, 0)}
    pq = [(0.0, src)]
    while pq:
        d, u = heapq.heappop(pq)
        if d > dist[u][0]:
            continue
        for v, ln, lw, nv in g[u]:
            nd = d + ln + nv * 1.6            # weight a via like 1.6 mm of trace
            if v not in dist or nd < dist[v][0]:
                dist[v] = (nd, dist[u][1] + lw, dist[u][2] + nv)
                heapq.heappush(pq, (nd, v))
    return dist


def gnd_via_dist(ref):
    """Distance from the cap's GND pad to the nearest GND via (mm)."""
    f = [x for x in b.GetFootprints() if x.GetReference() == ref][0]
    gp = [p for p in f.Pads() if p.GetNetname() == 'GND']
    if not gp:
        return None
    pc = gp[0].GetPosition()
    best = 99
    for t in b.GetTracks():
        if t.GetClass() == 'PCB_VIA' and t.GetNetname() == 'GND':
            best = min(best, math.hypot(mm(t.GetPosition().x - pc.x), mm(t.GetPosition().y - pc.y)))
    return round(best, 2)


out = {}
u2 = [f for f in b.GetFootprints() if f.GetReference() == 'U2'][0]
for net, caps in RAILS.items():
    g, pads, zones = build(net)
    pins = [p.GetNumber() for p in u2.Pads() if p.GetNetname() == net]
    r = out[net] = {'zones': zones, 'pins': {}}
    for pin in pins:
        dist = dijkstra(g, pads[('U2', pin)])
        r['pins'][pin] = {}
        for c in caps:
            num = '2' if c == 'FB101' else '1'
            n = pads.get((c, num))
            if n in dist:
                d = dist[n]
                r['pins'][pin][c] = {'len': round(d[0] - 1.6 * d[2], 2), 'l_w': round(d[1], 1), 'vias': d[2],
                                     'side': n[0], 'gnd_via': gnd_via_dist(c) if c != 'FB101' else None}
json.dump(out, open(sys.argv[2], 'w'), indent=1)
for net, r in out.items():
    print(net, 'zones:', r['zones'])
    for pin, cs in r['pins'].items():
        print(f'  pin {pin:>2}: ' + '  '.join(f'{c} {v["len"]:.1f}mm/{v["vias"]}v' for c, v in sorted(cs.items(), key=lambda x: x[1]['len'])))
