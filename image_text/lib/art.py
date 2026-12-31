"""Editing helper for one texture. Canvas is float RGBA with alpha 0..255 (PS2 0x80 -> 255)."""
from pathlib import Path as _P;EV=next(p for p in _P(__file__).resolve().parents if p.name=='image_text').as_posix()+'/'
import sys,json,os
ROOT=EV;sys.path.insert(0,ROOT+'lib')
import numpy as np,arc,hgpt,render
from PIL import Image,ImageFilter
INV={x['id']:x for x in json.load(open(ROOT+'inv.json'))}
class Art:
    def __init__(s,id):
        s.id=id;s.x=INV[id];f,r=s.x['locs'][0].split(':');d=open(ROOT+'jp/'+f,'rb').read()
        b=d if int(r)<0 else arc.har(d)[3][int(r)].body
        s.t=hgpt.parse(arc.payload(b)[0]);s.orig=hgpt.rgba(s.t).astype(float);s.c=s.orig.copy();s.H,s.W=s.c.shape[:2]
        s.sprites=[tuple(q) for q in s.x['sprites']]
    def box(s,k,pad=0):
        "sprite k -> (x0,y0,x1,y1)"
        x,y,w,h=s.sprites[k];return (x+pad,y+pad,x+w-pad,y+h-pad)
    # ---- removing the Japanese
    def fill(s,box,color=None):
        "flat fill; color None = fully transparent (keeps RGB of the box's most common transparent pixel)"
        x0,y0,x1,y1=map(int,box)
        if color is None:
            reg=s.c[y0:y1,x0:x1].reshape(-1,4);tr=reg[reg[:,3]==0]
            color=np.array([*(np.median(tr[:,:3],0) if len(tr) else (0,0,0)),0])
        s.c[y0:y1,x0:x1]=np.array(color,float)
    def rows(s,box,clean_rows):
        "background whose colour depends on x only (horizontal gradient): rebuild box from the mean of clean rows (absolute y list)"
        x0,y0,x1,y1=map(int,box);s.c[y0:y1,x0:x1]=s.orig[list(clean_rows),x0:x1].mean(0)[None]
    def cols(s,box,clean_cols):
        "background whose colour depends on y only"
        x0,y0,x1,y1=map(int,box);s.c[y0:y1,x0:x1]=s.orig[y0:y1][:,list(clean_cols)].mean(1)[:,None]
    def lerp(s,box,axis='x'):
        "linear interpolation between the pixels just outside the box"
        x0,y0,x1,y1=map(int,box)
        if axis=='x': k=np.linspace(0,1,x1-x0+2)[1:-1][None,:,None];s.c[y0:y1,x0:x1]=s.c[y0:y1,x0-1][:,None]*(1-k)+s.c[y0:y1,x1][:,None]*k
        else: k=np.linspace(0,1,y1-y0+2)[1:-1][:,None,None];s.c[y0:y1,x0:x1]=s.c[y0-1,x0:x1][None]*(1-k)+s.c[y1,x0:x1][None]*k
    def inpaint(s,box,mask,radius=3,grow=1):
        "photo/painted background: remove True pixels of mask (box-sized) with OpenCV"
        import cv2
        x0,y0,x1,y1=map(int,box);m=np.zeros((s.H,s.W),np.uint8);m[y0:y1,x0:x1]=mask.astype(np.uint8)*255
        if grow: m=cv2.dilate(m,np.ones((2*grow+1,)*2,np.uint8))
        rgb=cv2.inpaint(s.c[...,:3].clip(0,255).astype(np.uint8),m,radius,cv2.INPAINT_TELEA);k=m>0;s.c[...,:3][k]=rgb[k]
    # ---- drawing
    def text(s,txt,box,cap,color,**kw):
        """txt with \\n and *emphasis*. cap = capital height px. color RGB(A) or function(mask HxW)->HxWx3 for gradients.
        kw: fnt serif|serifi|sans|sansr|narrow|hand, sx condensing, minsx, align, valign, blockalign, big, lead, slant, track, embolden,
        outline=(rgba,px), shadow=(rgba,dx,dy,blur), glow=(rgba,radius,gain), rot=90|-90|180 (drawn upright then rotated into box)"""
        out=kw.pop('outline',None);sh=kw.pop('shadow',None);gl=kw.pop('glow',None);rot=kw.pop('rot',0);gamma=kw.pop('gamma',.9)
        if rot in(90,-90):
            x0,y0,x1,y1=map(int,box);w,h=x1-x0,y1-y0
            m,info=render.block(h,w,txt.split('\n'),cap,(0,0,h,w),**kw);M=np.zeros((s.H,s.W));M[y0:y1,x0:x1]=np.rot90(m,1 if rot==90 else -1)
        else:
            M,info=render.block(s.W,s.H,txt.split('\n'),cap,box,**kw)
            if rot==180: x0,y0,x1,y1=map(int,box);M[y0:y1,x0:x1]=M[y0:y1,x0:x1][::-1,::-1].copy()
        M=M**gamma
        def blur(a,r): return np.asarray(Image.fromarray((a*255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(r)))/255.
        if gl: s.over(np.clip(blur(M,gl[1])*gl[2],0,1),gl[0])
        if sh:
            S=np.roll(M,(int(sh[2]),int(sh[1])),(0,1));S=blur(S,sh[3]) if sh[3] else S;s.over(S,sh[0])
        if out:
            p=out[1];yy,xx=np.mgrid[-int(np.ceil(p)):int(np.ceil(p))+1,-int(np.ceil(p)):int(np.ceil(p))+1];O=M.copy()
            for dy,dx in zip(yy.ravel(),xx.ravel()):
                w=np.clip(p+.5-np.hypot(dy,dx),0,1)
                if w>0: O=np.maximum(O,np.roll(M,(dy,dx),(0,1))*w)
            s.over(O,out[0])
        s.over(M,color(M) if callable(color) else color);s.info=info;return info
    def over(s,M,col):
        "alpha-composite colour with coverage M"
        col=np.asarray(col,float);a=M*((col[...,3] if col.shape[-1]==4 else 255.)/255.);rgb=col[...,:3]
        ba=s.c[...,3]/255.;oa=a+ba*(1-a);safe=np.where(oa>0,oa,1)
        new=(rgb*a[...,None]+s.c[...,:3]*(ba*(1-a))[...,None])/safe[...,None]
        k=a>0;s.c[...,:3][k]=new[k];s.c[...,3][k]=(oa*255)[k]
    # ---- saving
    def save(s,requant=False):
        """map changed pixels to the palette, write out/tex and out/png. Returns mean colour error of changed pixels (keep < ~6).
        requant=True builds a new 256-colour palette from the whole picture (only when the error is visibly bad)."""
        t=s.t;ch=np.abs(s.c-s.orig).max(2)>.5;err=0;c=s.c.clip(0,255)
        if t.idx is None:
            t.rgba[:s.H,:s.W,:3][ch]=np.round(c[...,:3])[ch]
        else:
            if requant:
                full=np.minimum(t.clut[t.idx].astype(float)*[1,1,1,2],255);full[:s.H,:s.W]=c
                n=len(t.clut);im=Image.fromarray(full.round().astype(np.uint8),'RGBA').quantize(n,method=Image.Quantize.FASTOCTREE,dither=0)
                p=np.array(im.getpalette('RGBA'),float).reshape(-1,4);p=np.vstack([p,np.zeros((n-len(p),4))])[:n]
                a=np.asarray(im);
                for k in range(n):   # refine to cluster means
                    q=full[a==k]
                    if len(q): p[k]=q.mean(0)
                p[:,3]=np.ceil(p[:,3]/2);t.clut=p.round().clip(0,255).astype(np.uint8);t.idx=render.nearest(full,t.clut)
            else:
                idx=render.nearest(c,t.clut);t.idx[:s.H,:s.W][ch]=idx[ch]
            got=hgpt.rgba(t).astype(float)
            if ch.any(): err=(np.abs(got-c)*(c[...,3:]/255+.01)).mean(2)[ch].mean()
        os.makedirs(ROOT+'out/tex',exist_ok=True);os.makedirs(ROOT+'out/png',exist_ok=True)
        d=hgpt.build(t);assert len(d)==len(t.raw);hgpt.parse(d);open(ROOT+f"out/tex/{s.x['sha']}.hgpt",'wb').write(d)
        im=Image.fromarray(hgpt.rgba(t).astype(np.uint8),'RGBA')
        k=3 if max(im.size)<=256 else (2 if max(im.size)<=400 else 1)
        def show(a):
            b=Image.new('RGBA',a.size,(70,70,110,255));b.alpha_composite(a);return b.convert('RGB').resize((a.width*k,a.height*k),0)
        A=show(Image.fromarray(s.orig.astype(np.uint8),'RGBA'));B=show(im);o=Image.new('RGB',(A.width+B.width+8,A.height),(255,0,255));o.paste(A,(0,0));o.paste(B,(A.width+8,0));o.save(ROOT+f'out/png/{s.id}.png')
        s.err=round(float(err),2);return s.err
