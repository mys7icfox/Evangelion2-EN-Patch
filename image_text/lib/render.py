"""Label renderer. Everything is drawn at 8x and box-filtered, then mapped to the texture's own palette."""
import numpy as np,re
from PIL import Image,ImageDraw,ImageFont
from functools import lru_cache
FD='C:/Windows/Fonts/'
FONTS=dict(serif=FD+'timesbd.ttf',serifi=FD+'timesbi.ttf',sans=FD+'arialbd.ttf',sansr=FD+'arial.ttf',narrow=FD+'ARIALNB.TTF',hand=FD+'segoepr.ttf')
SS=8
@lru_cache(None)
def font(name,px): return ImageFont.truetype(FONTS[name],px)
@lru_cache(None)
def capratio(name):
    f=font(name,1000);b=f.getbbox('H',anchor='ls');return -b[1]/1000
def run(text,cap,sx=.75,fnt='serif',track=0,embolden=0):
    """one run -> (float mask hi-res array, advance px, baseline row) at SS scale. cap = capital height in px, sx = horizontal condensing"""
    em=int(round(cap*SS/capratio(fnt)));f=font(fnt,em);n=len(text)
    w=f.getlength(text)+track*SS/sx*max(n-1,0);H=int(em*1.45);bl=int(em*1.05)
    im=Image.new('L',(int(w)+em,H),0);d=ImageDraw.Draw(im);x=em//2
    if track:
        for i,c in enumerate(text):
            d.text((x+f.getlength(text[:i+1])-f.getlength(c)+i*track*SS/sx,bl),c,fill=255,font=f,anchor='ls')
    else: d.text((x,bl),text,fill=255,font=f,anchor='ls')
    im=im.resize((max(1,int(im.width*sx)),H),Image.BILINEAR)
    if embolden:
        from PIL import ImageFilter
        a=np.asarray(im);k=int(embolden*SS);o=a.copy()
        for s in range(1,k+1): o=np.maximum(o,np.pad(a,((0,0),(s,0)))[:,:-s])
        im=Image.fromarray(o)
    return np.asarray(im),w*sx,bl,em//2*sx
def width(text,cap,sx=.75,fnt='serif',track=0):
    em=int(round(cap*SS/capratio(fnt)));return (font(fnt,em).getlength(text)*sx)/SS+track*max(len(text)-1,0)
def parse_runs(line):
    return [(t,i%2==1) for i,t in enumerate(line.split('*')) if t]
def block(W,H,lines,cap,box,big=1.0,sx=.75,align='left',valign='middle',lead=1.55,fnt='serif',minsx=.52,track=0,slant=0,embolden=0,blockalign='center',maxlead=None):
    """Draw lines (with *emphasis*) into a WxH alpha mask inside box=(x0,y0,x1,y1). Shrinks sx, then cap, until it fits. -> (mask 0..1, info)"""
    x0,y0,x1,y1=box;L=[parse_runs(l) for l in lines]
    while True:
        def lw(r,s): return sum(width(t,cap*(big if b else 1),s,fnt,track) for t,b in r)
        s=sx;m=max(lw(r,s) for r in L)+slant*cap
        if m>x1-x0: s=max(minsx,s*(x1-x0-slant*cap)/(m-slant*cap));m=max(lw(r,s) for r in L)+slant*cap
        hs=[cap*(big if any(b for _,b in r) else 1) for r in L]
        gaps=[lead*(hs[i]*.65+hs[i+1]*.35) if 0 else lead*hs[i+1] for i in range(len(hs)-1)]
        tot=hs[0]+sum(gaps)
        if m<=x1-x0+.5 and tot<=y1-y0+.5: break
        cap*=.97
        if cap<4: raise ValueError('does not fit '+repr(lines))
    top={'top':y0,'middle':(y0+y1-tot)/2,'bottom':y1-tot}[valign];y=top+hs[0]
    C=np.zeros((H*SS,W*SS),np.uint8)
    bx={'left':x0,'center':(x0+x1-m)/2,'right':x1-m}[blockalign]
    for i,r in enumerate(L):
        w=lw(r,s);x=bx+{'left':0,'center':(m-w)/2,'right':m-w}[align]
        for t,b in r:
            a,adv,bl,off=run(t,cap*(big if b else 1),s,fnt,track,embolden)
            X=int(round(x*SS-off));Y=int(round(y*SS-bl))
            if slant:
                im=Image.fromarray(a);im=im.transform((im.width+int(im.height*slant),im.height),Image.AFFINE,(1,slant,-slant*bl,0,1,0),Image.BILINEAR);a=np.asarray(im)
            sy0,sx0=max(0,-Y),max(0,-X);ey=min(a.shape[0],H*SS-Y);ex=min(a.shape[1],W*SS-X)
            if ey>sy0 and ex>sx0: v=C[Y+sy0:Y+ey,X+sx0:X+ex];np.maximum(v,a[sy0:ey,sx0:ex],out=v)
            x+=adv/SS
        if i<len(gaps): y+=gaps[i]
    M=C.reshape(H,SS,W,SS).mean((1,3))/255.
    return M,dict(cap=round(cap,1),sx=round(s,3),w=round(m),h=round(tot),top=round(top))
def nearest(rgba,clut,mask=None):
    """rgba float HxWx4 (alpha 0..255) -> palette indices. Distance on premultiplied colour + alpha."""
    c=clut.astype(float).copy();c[:,3]=np.minimum(c[:,3]*2,255)
    def pm(a): 
        o=a.astype(float).copy();o[...,:3]*=o[...,3:]/255;return o
    P=pm(c);A=pm(rgba).reshape(-1,4);out=np.empty(len(A),np.uint8)
    u,inv=np.unique(np.round(A,1),axis=0,return_inverse=True);inv=inv.ravel()
    w=np.array([1,1,1,1.3])
    for i in range(0,len(u),4096):
        d=((u[i:i+4096,None]-P[None])*w)**2;out_=d.sum(2).argmin(1)
        if i==0: r=out_
        else: r=np.concatenate([r,out_])
    return r[inv].reshape(rgba.shape[:2]).astype(np.uint8)
