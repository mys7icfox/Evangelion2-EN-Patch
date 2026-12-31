from pathlib import Path as _P;EV=next(p for p in _P(__file__).resolve().parents if p.name=='image_text').as_posix()+'/'
import sys, json, os
import numpy as np
sys.path.insert(0,EV+'lib'); sys.path.insert(0,EV+'art/cards')
import render, art, hgpt
from PIL import Image, ImageFilter
ROOT=EV

def block_mask(lines, cap, sx, big=1.3, lead=1.32, fnt='serif', emb=0.022, align='left', track=0, slant=0, fntbig=None):
    """Render lines (with *emphasis*) at given cap/sx on a padded canvas.
    Returns (M float 0..1, info dict with ink bbox x0,y0,x1,y1 within padded canvas, block w/h)."""
    L=[render.parse_runs(l) for l in lines]
    hs=[cap*(big if any(b for _,b in r) else 1) for r in L]
    tot=hs[0]+sum(lead*hs[i+1] for i in range(len(hs)-1))
    def lw(r):
        return sum(render.width(t,cap*(big if b else 1),sx,fnt,track) for t,b in r)
    mw=max(lw(r) for r in L)+slant*cap
    W=int(mw+260); H=int(tot+cap*1.2+220)
    M,info=render.block(W,H,lines,cap,(40,40,W-40,H-40),big=big,sx=sx,align=align,valign='top',lead=lead,fnt=fnt,minsx=0.05,track=track,embolden=cap*emb,slant=slant)
    m=M>0.015
    ys=np.where(m.any(1))[0]; xs=np.where(m.any(0))[0]
    bb=(int(xs[0]),int(ys[0]),int(xs[-1])+1,int(ys[-1])+1)
    return M,bb,info

def place(M,bb,x,y,W,H,mode='min'):
    """Place mask cropped to bbox at (x,y) on WxH canvas; returns canvas + actual placed ink bbox."""
    x0,y0,x1,y1=bb
    crop=M[y0:y1,x0:x1]
    C=np.zeros((H,W),np.float32)
    dx,dy=int(round(x)),int(round(y))
    h,w=crop.shape
    # clip
    sx0=max(0,-dx); sy0=max(0,-dy); ex=min(w,W-dx); ey=min(h,H-dy)
    if ex>sx0 and ey>sy0:
        if mode=='max': np.maximum(C[dy+sy0:dy+ey,dx+sx0:dx+ex],crop[sy0:ey,sx0:ex],out=C[dy+sy0:dy+ey,dx+sx0:dx+ex])
        else: C[dy+sy0:dy+ey,dx+sx0:dx+ex]=crop[sy0:ey,sx0:ex]
    return C,(dx,dy,dx+w,dy+h)

def blur(a,r):
    return np.asarray(Image.fromarray((np.clip(a,0,1)*255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(r)))/255.

# ---------------------------------------------------------------- subtitle export
def gray_export(a, M, tag_extra=''):
    """For 4bpp grayscale-palette title cards (SUBTITLE_0..99): set texture to transparent (index 15)
    and map coverage mask M (HxW 0..1, full texture) to gray ramp indices via nearest gray value."""
    t=a.t; H,W=t.h,t.w
    clut=t.clut.astype(float)
    # opaque gray indices 0..14, transparent index = the one with alpha 0
    al=clut[:,3]; tr=np.where(al==0)[0]; op=np.where(al>0)[0]
    g=clut[op,0]
    idx=np.full((H,W),tr[0],np.uint8)
    val=M[:H,:W]*255.0
    nz=val>0.5
    if nz.any():
        d=np.abs(val[nz][:,None]-g[None,:])
        idx[nz]=op[d.argmin(1)]
    # pad if texture bigger than t.h/t.w
    full=np.full(t.idx.shape,tr[0],np.uint8)
    full[:H,:W]=idx
    t.idx=full
    write(a,t)

def alpha_export(a, M):
    """For 8bpp alpha-gradient white textures (SUBTITLE_100..102): RGB stays 255, alpha = M*255 mapped to nearest palette alpha."""
    t=a.t; H,W=t.h,t.w
    clut=t.clut.astype(float)
    # displayed alpha = min(raw*2,255); choose per pixel
    dalpha=np.minimum(clut[:,3]*2,255)
    # sort palette by displayed alpha
    o=np.argsort(dalpha); da=dalpha[o]
    val=np.clip(M[:H,:W]*255.0,0,255)
    pos=np.searchsorted(da,val)
    pos=np.clip(pos,1,len(da)-1)
    lo=o[pos-1]; hi=o[pos]
    pick=np.where(np.abs(da[pos-1]-val)<=np.abs(da[pos]-val),lo,hi)
    # where val==0 choose the alpha-0 index
    z=np.where(dalpha==0)[0][0]
    pick=np.where(val<0.5,z,pick)
    full=np.full(t.idx.shape,z,np.uint8); full[:H,:W]=pick
    t.idx=full
    write(a,t)

def write(a,t):
    d=hgpt.build(t); hgpt.parse(d)
    open(ROOT+f"out/tex/{a.x['sha']}.hgpt",'wb').write(d)
    im=Image.fromarray(hgpt.rgba(t).astype(np.uint8),'RGBA')
    save_ba(a.id, Image.fromarray(a.orig.astype(np.uint8),'RGBA'), im)

def save_ba(id, orig_im, new_im, bg=None):
    """before|after picture at out/png/<id>.png"""
    if bg is None:
        w=max(orig_im.width,new_im.width); bg=Image.new('RGBA',(w,max(orig_im.height,new_im.height)),(70,70,110,255))
    A=Image.new('RGBA',orig_im.size,(70,70,110,255)); A.alpha_composite(orig_im); A=A.convert('RGB')
    B=Image.new('RGBA',new_im.size,(70,70,110,255)); B.alpha_composite(new_im); B=B.convert('RGB')
    o=Image.new('RGB',(A.width+B.width+8,max(A.height,B.height)),(255,0,255)); o.paste(A,(0,0)); o.paste(B,(A.width+8,0))
    o.save(ROOT+f'out/png/{id}.png')
