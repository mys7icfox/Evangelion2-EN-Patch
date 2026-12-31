from pathlib import Path as _P;EV=next(p for p in _P(__file__).resolve().parents if p.name=='image_text').as_posix()+'/'
import sys;sys.path.insert(0,EV+'lib')
from arc import *
import hgpt,collections,json
from PIL import Image
c=collections.Counter(); inv=[]
seen={}
import hashlib
root=sys.argv[1]; out=sys.argv[2]
for p in sorted(glob.glob(root+'/**/*',recursive=True)):
    if os.path.isdir(p): continue
    d=open(p,'rb').read(); it=[]
    rel=os.path.relpath(p,root).replace('\\','/')
    if d[:4]==b'HGAR':
        v,offs,hdr,R=har(d); it=[(rel,r.idx,r.name.decode('latin1').strip(),r.body) for r in R]
    elif p.endswith('ZPT'): it=[(rel,-1,'',d)]
    for f,i,nm,b in it:
        r,z,tl=payload(b)
        if not r or r[:4]!=b'HGPT': continue
        try: t=hgpt.parse(r)
        except Exception as e: c['ERR '+str(e)]+=1; print(f,i,e); continue
        if t.idx is not None: c['rt',hgpt.build(t)==r]+=1
        c['tail',t.tail.hex()[:32]]+=1; c['palhdr',getattr(t,'palhdr',b'').hex()]+=1
        h=hashlib.sha1(r).hexdigest()[:12]
        if h not in seen:
            seen[h]=1; os.makedirs(out,exist_ok=True); Image.fromarray(hgpt.rgba(t),'RGBA').save(f'{out}/{h}.png')
        inv.append(dict(file=f,rec=i,name=nm,sha=h,w=t.w,h=t.h,bpp=t.bpp,ng=t.ng,ns=t.ns,comp=bool(z),dfl=t.dfl,sprites=[list(g[:3]) for g in hgpt.groups(t)]))
print(c); json.dump(inv,open(out+'.json','w')); print(len(inv),len(seen))
