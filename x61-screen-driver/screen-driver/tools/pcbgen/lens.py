import pcbnew,sys,collections
b=pcbnew.LoadBoard(sys.argv[1]); L=collections.Counter(); V=collections.Counter()
for t in b.GetTracks():
    n=t.GetNetname()
    if t.GetClass()=='PCB_VIA': V[n]+=1
    else: L[n]+=pcbnew.ToMM(t.GetLength())
def tot(*ns): return sum(L[n] for n in ns), sum(V[n] for n in ns)
pairs={'AUX':('AUX_P','AUX_P_C'),'DP0':('DP0_P','DP0_P_C'),'DP1':('DP1_P','DP1_P_C')}
for k,(p,pc) in pairs.items():
    lp,vp=tot(p,pc); ln,vn=tot(p.replace('_P','_N'),pc.replace('_P','_N'))
    print('%-8s P %5.1f mm (%d via)  N %5.1f mm (%d via)  skew %4.2f mm'%(k,lp,vp,ln,vn,abs(lp-ln)))
for k in ('A','B','C','CLK'):
    lp,vp=tot(f'LVDS_{k}_P'); ln,vn=tot(f'LVDS_{k}_N')
    print('LVDS %-3s P %5.1f mm (%d via)  N %5.1f mm (%d via)  skew %4.2f mm'%(k,lp,vp,ln,vn,abs(lp-ln)))
