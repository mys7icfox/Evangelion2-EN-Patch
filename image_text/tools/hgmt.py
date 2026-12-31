from pathlib import Path as _P;EV=next(p for p in _P(__file__).resolve().parents if p.name=='image_text').as_posix()+'/'
import sys,glob,os,struct,hashlib,json;sys.path[:0]=[EV+'lib']
import arc,hgpt_ref
from nest_un import un
seen={}
def go(b,path):
    r,c=un(b);m=r[:4]
    if m==b'HGAR':
        for i,x in enumerate(arc.har(r)[3]): go(x.body,path+[i])
    elif m==b'HGMT':
        s=hashlib.sha1(r).hexdigest()[:12];seen.setdefault(s,[r,[]])[1].append(path+[c])
for f in glob.glob('jp/**/*',recursive=True):
    if os.path.isfile(f) and os.path.getsize(f)<4e7:
        d=open(f,'rb').read(); go(d,[f[3:].replace('\\','/')])
L=[]
for s,(r,p) in seen.items():
    im=hgpt_ref.decode(r);im,meta=im[0],im[3]
    im.save(f'hgmt/{s}.png');open(f'hgmt/{s}.bin','wb').write(r);L.append(dict(sha=s,locs=p,w=im.width,h=im.height,hdr=r[:0x40].hex(),size=len(r)))
json.dump(L,open('hgmt.json','w'),indent=1)
for x in L: print(x['sha'],x['w'],x['h'],x['locs'][:2],x['size'])
