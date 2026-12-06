exec(open('gen.py').read())
X1,Y1=X0+W,Y0+H   # 142,140
# --- fixed placements (top unless noted)
place('J1',118,104,180)                 # eDP in, top edge
place('J2',X0+6.55,122,-90)             # LVDS out, notch on left edge
place('U2',122.5,116,-90,bottom=True)   # PTN3460 on bottom: eDP up, LVDS left
place('J3',138.6,111,90)                # Qwiic
place('J5',138.6,124,90)                # board link
place('J6',131,136.3,0)                 # ThinkLight power
place('U3',112.5,116.5,90)              # panel power switch
place('F301',124.4,132.5,0); place('C302',124.4,135.2,0)
place('FB101',115.5,109.6,90); place('C117',113.2,109.6,90)
for i,r in enumerate(['C101','C102','C103','C104','C105','C106'][::-1]):
    pass
# AC caps under the eDP lanes, bottom side, row at y=109.3
for x,r in zip((118.6,119.8,121.0,122.2,123.4,124.6),('C105','C106','C101','C102','C103','C104')):
    place(r,x,109.6,90,bottom=True)
for x,r in zip((113.5,116.0,118.5,121.0),('TP301','TP302','TP303','TP304')): place(r,x,137.2,0)
place('C301',113.5,134.6,0)
for x,r in zip((126.5,128.0,129.5,131.0),('R116','R117','R118','R119')): place(r,x,128.5,90)
# --- grid filler
def bbox(fp):
    b=fp.GetCourtyard(pcbnew.F_CrtYd if not fp.IsFlipped() else pcbnew.B_CrtYd).BBox() if hasattr(fp,'GetCourtyard') else None
    if b is None or b.GetWidth()==0: b=fp.GetBoundingBox(False)
    return (ToMM(b.GetLeft()),ToMM(b.GetTop()),ToMM(b.GetRight()),ToMM(b.GetBottom()))
placed=set(['J1','J2','U2','J3','J5','J6','U3','F301','C302','FB101','C117','C101','C102','C103','C104','C105','C106','TP301','TP302','TP303','TP304','C301','R116','R117','R118','R119'])
def side(fp): return 'B' if fp.IsFlipped() else 'F'
def collides(ref,margin=0.25):
    a=bbox(fps[ref]); s=side(fps[ref])
    if a[0]<X0+0.4 or a[2]>X1-0.4 or a[1]<Y0+0.4 or a[3]>Y1-0.4: return True
    for o in placed:
        if o==ref: continue
        f=fps[o]
        if side(f)!=s and o not in ('J1','J2'): continue   # J1/J2 occupy both sides mechanically (notch / tall)
        b=bbox(f)
        if a[0]<b[2]+margin and a[2]>b[0]-margin and a[1]<b[3]+margin and a[3]>b[1]-margin: return True
    return False
def fill(refs,region,rot,bottom,step=(1.3,1.3)):
    x0,y0,x1,y1=region
    for r in refs:
        ok=False; y=y0
        while y<=y1 and not ok:
            x=x0
            while x<=x1:
                place(r,x,y,rot,bottom)
                if not collides(r): placed.add(r); ok=True; break
                x+=step[0]
            y+=step[1]
        if not ok: print('NO ROOM',r)
# U2 neighbours on bottom: decaps first (closest), then config resistors
dec=['C108','C109','C110','C111','C113','C114','C115','C112','C107','C116']
fill(dec,(127.0,111.0,136,125),90,True)
res=['R101','R102','R103','R104','R105','R106','R107','R108','R113','R114','R115','R109','R110','R111','R112']
fill(res,(119.0,121.0,137,127),90,True)
# panel-power bits near U3 (top)
fill(['C119','R120','C118'],(109.5,113.0,117,121),90,False)
fill(['TP101','TP102','TP103'],(128.0,113.5,134,122),0,False,step=(2.6,2.6))
# --- board outline with left-edge notch gap from J2
notch=[]
for g in fps['J2'].GraphicalItems():
    if g.GetLayer()==pcbnew.Edge_Cuts:
        for pt in (g.GetStart(),g.GetEnd()):
            if abs(ToMM(pt.x)-X0)<0.01: notch.append(ToMM(pt.y))
ny0,ny1=min(notch),max(notch)
def seg(a,b):
    s=pcbnew.PCB_SHAPE(board); s.SetShape(pcbnew.SHAPE_T_SEGMENT); s.SetLayer(pcbnew.Edge_Cuts); s.SetWidth(MM(0.05))
    s.SetStart(VECTOR2I(MM(a[0]),MM(a[1]))); s.SetEnd(VECTOR2I(MM(b[0]),MM(b[1]))); board.Add(s)
seg((X0,Y0),(X1,Y0)); seg((X1,Y0),(X1,Y1)); seg((X1,Y1),(X0,Y1)); seg((X0,Y1),(X0,ny1)); seg((X0,ny0),(X0,Y0))
print('notch y',ny0,ny1)
out=sys.argv[1] if len(sys.argv)>1 else 'out.kicad_pcb'
pcbnew.SaveBoard(out,board)
for r in sorted(fps): 
    b=bbox(fps[r]); print(r,side(fps[r]),[round(v,2) for v in b])
