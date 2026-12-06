import pcbnew
from pcbnew import VECTOR2I, FromMM as MM
src='/home/daf/repos/d60/x61-screen-driver/screen-driver/screen-driver.kicad_pcb'
b=pcbnew.LoadBoard(src)
for fp in list(b.GetFootprints()):
    if fp.GetReference()=='LOGO1': b.Remove(fp)
fp=pcbnew.FootprintLoad('/home/daf/repos/d60/x61-screen-driver/screen-driver/connectors/footprints.pretty','daffy-logo-silk')
fp.SetReference('LOGO1'); fp.SetValue('daffy-logo-silk')
fp.SetFPIDAsString('footprints:daffy-logo-silk')
fp.SetBoardOnly(True); fp.SetExcludedFromBOM(True); fp.SetExcludedFromPosFiles(True)
fp.Reference().SetVisible(False); fp.Value().SetVisible(False)
fp.SetPosition(VECTOR2I(MM(127.0),MM(130.0)))
b.Add(fp)
pcbnew.SaveBoard('outb/logo.kicad_pcb',b)
print('ok')
