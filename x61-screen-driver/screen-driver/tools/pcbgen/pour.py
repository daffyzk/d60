"""Add top/bottom GND pours and grid stitching vias.  Usage: pour.py <in> <out>"""
import sys

import pcbnew
from pcbnew import VECTOR2I, FromMM as MM

b = pcbnew.LoadBoard(sys.argv[1])
gnd = b.FindNet('GND')
X0, Y0, X1, Y1 = 100, 100, 142, 140

for z in list(b.Zones()):
    if z.GetLayer() in (pcbnew.F_Cu, pcbnew.B_Cu) and not z.GetIsRuleArea():
        b.Remove(z)
for layer in (pcbnew.F_Cu, pcbnew.B_Cu):
    z = pcbnew.ZONE(b)
    z.SetLayer(layer)
    z.SetNet(gnd)
    o = z.Outline()
    o.NewOutline()
    for x, y in ((X0, Y0), (X1, Y0), (X1, Y1), (X0, Y1)):
        o.Append(MM(x), MM(y))
    z.SetLocalClearance(MM(0.2))
    z.SetMinThickness(MM(0.2))
    z.SetPadConnection(pcbnew.ZONE_CONNECTION_THERMAL)
    z.SetThermalReliefGap(MM(0.2))
    z.SetThermalReliefSpokeWidth(MM(0.25))
    z.SetIslandRemovalMode(pcbnew.ISLAND_REMOVAL_MODE_ALWAYS)
    z.SetAssignedPriority(0)
    b.Add(z)

filler = pcbnew.ZONE_FILLER(b)
filler.Fill(b.Zones())

# stitching: a via wherever F and B pours are solid with room to spare (inner layers are solid GND)
outer = [z for z in b.Zones() if z.GetNetname() == 'GND' and z.GetLayer() in (pcbnew.F_Cu, pcbnew.B_Cu)]
R = MM(0.225 + 0.25)
existing = [t.GetPosition() for t in b.GetTracks() if t.GetClass() == 'PCB_VIA']
n = 0
pitch = 2.0
y = Y0 + 1.0
while y < Y1 - 0.9:
    x = X0 + 1.0
    while x < X1 - 0.9:
        p = VECTOR2I(MM(x), MM(y))
        ok = all(any(z.HitTestFilledArea(z.GetLayer(), p + VECTOR2I(dx, dy)) for z in outer if z.GetLayer() == L)
                 for L in (pcbnew.F_Cu, pcbnew.B_Cu)
                 for dx, dy in ((0, 0), (R, 0), (-R, 0), (0, R), (0, -R), (R * 7 // 10, R * 7 // 10),
                                (-R * 7 // 10, R * 7 // 10), (R * 7 // 10, -R * 7 // 10), (-R * 7 // 10, -R * 7 // 10)))
        if ok and all((p - e).EuclideanNorm() > MM(0.9) for e in existing):
            v = pcbnew.PCB_VIA(b)
            v.SetPosition(p)
            v.SetWidth(MM(0.45))
            v.SetDrill(MM(0.2))
            v.SetNet(gnd)
            b.Add(v)
            existing.append(p)
            n += 1
        x += pitch
    y += pitch
filler.Fill(b.Zones())
pcbnew.SaveBoard(sys.argv[2], b)
print('stitching vias', n)
