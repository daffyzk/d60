import pcbnew
from pcbnew import VECTOR2I, FromMM as MM
src='/home/daf/repos/d60/x61-screen-driver/screen-driver/screen-driver.kicad_pcb'
b=pcbnew.LoadBoard(src)
fix={'J1 - eDP':'J1','J2 - panel':'J2','J3 PTN i2c':'J3','J5 lid-aux':'J5','J6 - thinklight':'J6'}
for fp in b.GetFootprints():
    if fp.GetReference() in fix: fp.SetReference(fix[fp.GetReference()])
for fp in b.GetFootprints():
    if fp.GetReference() in ('J1','J2','J3','J5','J6') or fp.GetReference().startswith('TP'):
        fp.Reference().SetVisible(False)
# drop labels from a previous run
for d in list(b.GetDrawings()):
    if isinstance(d,pcbnew.PCB_TEXT) and d.GetLayer() in (pcbnew.F_SilkS,pcbnew.B_SilkS): b.Remove(d)
def txt(s,x,y,rot=0,size=0.9,layer=pcbnew.F_SilkS,just=0):
    t=pcbnew.PCB_TEXT(b); t.SetText(s); t.SetLayer(layer)
    t.SetPosition(VECTOR2I(MM(x),MM(y))); t.SetTextAngleDegrees(rot)
    t.SetTextSize(VECTOR2I(MM(size),MM(size))); t.SetTextThickness(MM(0.15))
    if layer==pcbnew.B_SilkS: t.SetMirrored(True)
    if just<0: t.SetHorizJustify(pcbnew.GR_TEXT_H_ALIGN_LEFT)
    if just>0: t.SetHorizJustify(pcbnew.GR_TEXT_H_ALIGN_RIGHT)
    b.Add(t)
txt('J1 eDP IN - Framework',126.4,108.7)
txt('J2 LVDS OUT - X61 XGA',109.2,125.6,90)
txt('1',109.0,111.6,0,0.8)
txt('J3 PTN I2C',138.3,106.1,0,0.8)
txt('J5 BL+USB > lid-aux',134.4,124.0,90,0.8)
txt('J6 THINKLIGHT',131.0,132.3,0,0.8)
for x,s in zip((113.5,116.0,118.5,121.0),('VTS','D-','D+','GND')): txt(s,x,139.1,0,0.8)
txt('1V8',128.0,111.4,0,0.8); txt('RST',133.2,111.4,0,0.8); txt('PNL',128.0,121.1,0,0.8)
txt('x61 screen-driver proto v0.1',118,137.5,0,1.0,pcbnew.B_SilkS)
pcbnew.SaveBoard('outb/labeled.kicad_pcb',b)
print('saved')
