import pcbnew, sys
from pcbnew import VECTOR2I, FromMM as MM
b=pcbnew.LoadBoard(sys.argv[1])
gnd=b.FindNet('GND')
from pcbnew import EDA_ANGLE, DEGREES_T
for r,x in (('C106',118.6),('C105',119.8),('C101',121.0),('C102',122.2),('C103',123.4),('C104',124.6)):
    fp=b.FindFootprintByReference(r)
    fp.SetPosition(VECTOR2I(MM(x),fp.GetPosition().y))
    fp.SetOrientation(EDA_ANGLE(-90.0,DEGREES_T))
for z in list(b.Zones()): b.Remove(z)
def zone(layer,prio):
    z=pcbnew.ZONE(b); z.SetLayer(layer); z.SetNet(gnd)
    o=z.Outline(); o.NewOutline()
    for x,y in ((100,100),(142,100),(142,140),(100,140)): o.Append(MM(x),MM(y))
    z.SetLocalClearance(MM(0.2)); z.SetMinThickness(MM(0.15))
    z.SetPadConnection(pcbnew.ZONE_CONNECTION_THERMAL); z.SetThermalReliefGap(MM(0.2)); z.SetThermalReliefSpokeWidth(MM(0.25))
    z.SetAssignedPriority(prio); z.SetIsFilled(False)
    b.Add(z)
for l in (pcbnew.In1_Cu,pcbnew.In2_Cu): zone(l,1)
ko=pcbnew.ZONE(b); ko.SetIsRuleArea(True); ko.SetDoNotAllowTracks(True); ko.SetDoNotAllowVias(True)
ko.SetDoNotAllowPads(False); ko.SetDoNotAllowZoneFills(False); ko.SetDoNotAllowFootprints(False)
ls=pcbnew.LSET(); ls.AddLayer(pcbnew.F_Cu); ls.AddLayer(pcbnew.B_Cu); ko.SetLayerSet(ls)
o=ko.Outline(); o.NewOutline()
for x,y in ((105.0,109.5),(105.7,109.5),(105.7,134.3),(105.0,134.3)): o.Append(MM(x),MM(y))
b.Add(ko)
u2=b.FindFootprintByReference('U2')
for v in [t for t in b.GetTracks() if t.GetClass()=='PCB_VIA']: b.Remove(v)
ep=[p for p in u2.Pads() if p.GetNumber()=='57'][0]
c=ep.GetPosition(); bb=ep.GetBoundingBox()
print('EP',pcbnew.ToMM(bb.GetWidth()),pcbnew.ToMM(bb.GetHeight()))
for i in (-1,0,1):
  for j in (-1,0,1):
    v=pcbnew.PCB_VIA(b); v.SetPosition(VECTOR2I(c.x+i*MM(1.2),c.y+j*MM(1.4))); v.SetWidth(MM(0.5)); v.SetDrill(MM(0.25)); v.SetNet(gnd); b.Add(v)
pcbnew.ZONE_FILLER(b).Fill(b.Zones())
pcbnew.SaveBoard(sys.argv[2],b)
print('dsn', pcbnew.ExportSpecctraDSN(b, sys.argv[3]))
