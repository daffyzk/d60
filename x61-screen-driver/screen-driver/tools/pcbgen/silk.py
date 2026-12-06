import pcbnew,sys,re
b=pcbnew.LoadBoard(sys.argv[1]); n=0
for fp in b.GetFootprints():
    r=fp.GetReference()
    if re.match(r'^(R|C|FB|TP)\d',r):
        fp.Reference().SetVisible(False); n+=1
pcbnew.SaveBoard(sys.argv[2],b); print('hidden refs',n)
