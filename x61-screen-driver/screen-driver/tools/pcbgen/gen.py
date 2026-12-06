import json, sys, pcbnew
from pcbnew import VECTOR2I, FromMM as MM, ToMM
PRJ='/home/daf/repos/d60/x61-screen-driver/screen-driver'
KL='/nix/store/syqk9gxbab1q3b3x2hvn6cknz0nvdaqp-kicad-footprints-b597492742/share/kicad/footprints'
d=json.load(open('nl.json'))
board=pcbnew.BOARD()
board.SetCopperLayerCount(4)
X0,Y0,W,H=100.0,100.0,42.0,40.0
netobj={}
def net(name):
    if name not in netobj:
        n=pcbnew.NETINFO_ITEM(board,name); board.Add(n); netobj[name]=n
    return netobj[name]
fps={}
for ref,c in d['comps'].items():
    lib,name=c['fp'].split(':')
    path=f'{PRJ}/connectors/footprints.pretty' if lib=='footprints' else f'{KL}/{lib}.pretty'
    fp=pcbnew.FootprintLoad(path,name)
    assert fp, (ref,c['fp'])
    fp.SetReference(ref); fp.SetValue(c['value'])
    fp.SetFPIDAsString(c['fp']) if hasattr(fp,'SetFPIDAsString') else None
    fp.SetPath(pcbnew.KIID_PATH('/'+c['uuid']))
    board.Add(fp)
    for p in fp.Pads():
        nn=d['nets'].get(ref,{}).get(p.GetNumber())
        if nn and not nn.startswith('unconnected-'): p.SetNet(net(nn))
    fps[ref]=fp
def place(ref,x,y,rot=0,bottom=False):
    fp=fps[ref]
    if bottom and not fp.IsFlipped(): fp.Flip(fp.GetPosition(),pcbnew.FLIP_DIRECTION_LEFT_RIGHT if hasattr(pcbnew,'FLIP_DIRECTION_LEFT_RIGHT') else False)
    fp.SetOrientationDegrees(rot)
    fp.SetPosition(VECTOR2I(MM(x),MM(y)))
def padpos(ref,num):
    for p in fps[ref].Pads():
        if p.GetNumber()==num: v=p.GetPosition(); return ToMM(v.x),ToMM(v.y)
json.dump({},open('/dev/null','w'))
