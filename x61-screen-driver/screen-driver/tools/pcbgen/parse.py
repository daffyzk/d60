import re,sys,json
s=open(sys.argv[1]).read()
def tok(s):
    return re.findall(r'\(|\)|"(?:[^"\\]|\\.)*"|[^\s()]+',s)
def parse(t,i=0):
    out=[];i+=1
    while t[i]!=')':
        if t[i]=='(':
            sub,i=parse(t,i);out.append(sub)
        else:
            v=t[i]; out.append(v[1:-1] if v.startswith('"') else v); i+=1
    return out,i+1
tree,_=parse(tok(s))
def find(n,key): return [x for x in n if isinstance(x,list) and x and x[0]==key]
comps={}
for c in find(find(tree,'components')[0],'comp'):
    g=lambda k:(find(c,k) or [[k,'']])[0][1]
    ts=find(c,'tstamps'); sp=find(c,'sheetpath')
    comps[g('ref')]=dict(value=g('value'),fp=g('footprint'),uuid=ts[0][1] if ts else '',sheet=find(sp[0],'tstamps')[0][1] if sp else '/')
nets={}
for n in find(find(tree,'nets')[0],'net'):
    name=find(n,'name')[0][1]
    for nd in find(n,'node'):
        ref=find(nd,'ref')[0][1]; pin=find(nd,'pin')[0][1]
        nets.setdefault(ref,{})[pin]=name
json.dump(dict(comps=comps,nets=nets),open(sys.argv[2],'w'),indent=1)
print(len(comps),'comps')
