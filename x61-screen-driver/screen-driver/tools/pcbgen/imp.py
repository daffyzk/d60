import pcbnew, sys
b=pcbnew.LoadBoard(sys.argv[1])
print('ses', pcbnew.ImportSpecctraSES(b, sys.argv[2]))
pcbnew.ZONE_FILLER(b).Fill(b.Zones())
pcbnew.SaveBoard(sys.argv[3],b)
t=[x for x in b.GetTracks()]; print('tracks',sum(1 for x in t if x.GetClass()=='PCB_TRACK'),'vias',sum(1 for x in t if x.GetClass()=='PCB_VIA'))
