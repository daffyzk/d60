import pcbnew, sys
b=pcbnew.LoadBoard(sys.argv[1])
vias=[t for t in b.GetTracks() if t.GetClass()=='PCB_VIA']
pads=[p for fp in b.GetFootprints() for p in fp.Pads() if p.GetAttribute()==pcbnew.PAD_ATTRIB_SMD]
n=0
for v in vias:
    for p in pads:
        if p.GetNetname()==v.GetNetname() and p.HitTest(v.GetPosition()) and not (p.GetParentFootprint().GetReference()=='U2' and p.GetNumber()=='57'):
            n+=1; print('VIP',v.GetNetname(),p.GetParentFootprint().GetReference(),p.GetNumber())
print('vias in pads:',n)
