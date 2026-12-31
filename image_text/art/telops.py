from pathlib import Path as _P;EV=next(p for p in _P(__file__).resolve().parents if p.name=='image_text').as_posix()+'/'
import sys,json,os;sys.path.insert(0,EV+'lib')
import numpy as np,arc,hgpt,render
from PIL import Image
inv={x['id']:x for x in json.load(open(EV+'inv.json'))};tr=json.load(open(EV+'tr/telop.json',encoding='utf-8'))
os.makedirs(EV+'out/tex',exist_ok=True);os.makedirs(EV+'out/png',exist_ok=True)
def load(x):
    f,r=x['locs'][0].split(':');d=open(EV+'jp/'+f,'rb').read()
    b=d if int(r)<0 else arc.har(d)[3][int(r)].body
    return hgpt.parse(arc.payload(b)[0])
def do(x,en):
    t=load(x);im=t.clut[t.idx].astype(int);a=np.minimum(im[...,3]*2,255);lum=im[...,:3].max(2)*a//255
    m=lum[:t.h,:t.w]>40;ys=np.where(m.any(1))[0];xs=np.where(m.any(0))[0]
    # original glyph size: line heights from row profile
    rows=m.any(1);runs=[];s=None
    for y in range(len(rows)):
        if rows[y] and s is None:s=y
        if not rows[y] and s is not None: runs.append(y-s);s=None
    gl=max(runs);bgi=t.idx[0,0];bg=t.clut[bgi].astype(float)
    lines=en.split('\n');n=len(lines);cy=(ys[0]+ys[-1])/2;cy=min(max(cy,180),245)
    ow=xs[-1]-xs[0];single=n==1 and '\n' not in en
    if gl>95: cap=min(gl*.62,96)       # one-word titles (Angel names, ordinals)
    elif gl>60: cap=min(gl*.52,46)
    else: cap=34 if n<=4 else 30
    sx=.64;big=1.28
    if single and en.startswith('*') and en.count('*')==2: lines=[en.strip('*')];cap*=1.2
    if gl>95 and single and n==1 and x['id'][0] in 'ANF':
        lines=[lines[0].upper()]
        if lines[0].endswith(' ANGEL'): lines=lines[0].split(' ');cap=78;sx=.62
    if n==2 and lines[0]=='Episode 1': cap=52;big=1.35
    M,info=render.block(t.w,t.h,lines,cap,(24,cy-160 if cy>160 else 0,t.w-24,cy+160),big=big,sx=sx,lead=1.55 if lines[-1]!='ANGEL' else 1.3,embolden=cap*.022)
    M=M**.85
    fg=np.array([255,255,255,128.]) if im[...,:3].max()>240 else t.clut[lum.argmax()]
    out=bg*(1-M[...,None])+fg*M[...,None]
    if bg[3]==0: out[...,:3]=255;out[...,3]=128*M
    out[...,3]=np.minimum(out[...,3]*2,255)
    idx=t.idx.copy();idx[:]=bgi;idx[:t.h,:t.w]=np.where(M>0.01,render.nearest(out,t.clut),bgi)
    t.idx=idx;return t,info
OV={'S001_30':"*I mustn't*\n*run away.*",'S011_6':'Episode 1\n*Human*\n*Instrumentality Project*','F000_39':"Episode 1\n*The Beginning and the End,*\nor *Knockin' on Heaven's Door*"}
if __name__=='__main__':
    only=set(sys.argv[1:])
    for x in tr:
        if only and x['id'] not in only: continue
        v=inv[x['id']];t,info=do(v,OV.get(x['id'],x['items'][0]['en']))
        open(EV+f"out/tex/{v['sha']}.hgpt",'wb').write(hgpt.build(t))
        im=Image.fromarray(hgpt.rgba(t),'RGBA');b=Image.new('RGBA',im.size,(0,0,0,255));b.alpha_composite(im);b.convert('RGB').save(EV+f"out/png/{x['id']}.png")
        if info['cap']<20 or info['sx']<.6: print(x['id'],info)
