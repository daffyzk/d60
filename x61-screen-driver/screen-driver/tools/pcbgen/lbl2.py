import pcbnew,sys
from pcbnew import VECTOR2I, FromMM as MM
b=pcbnew.LoadBoard(sys.argv[1])
for d in b.GetDrawings():
    if isinstance(d,pcbnew.PCB_TEXT) and d.GetText()=='J1 eDP IN - Framework':
        d.SetHorizJustify(pcbnew.GR_TEXT_H_ALIGN_RIGHT); d.SetText('J1 eDP IN'); d.SetTextSize(VECTOR2I(MM(0.8),MM(0.8))); d.SetTextThickness(MM(0.15))
        d.SetPosition(VECTOR2I(MM(111.9),MM(108.3)))
u3=[f for f in b.GetFootprints() if f.GetReference()=='U3'][0]
u3.Reference().SetTextAngleDegrees(0); u3.Reference().SetPosition(VECTOR2I(MM(112.5),MM(119.7)))
pcbnew.SaveBoard(sys.argv[2],b)
