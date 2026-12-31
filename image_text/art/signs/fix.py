"""Second version of the picture edits that were not good enough. Each starts from the ORIGINAL texture (or, with cur(), from the previous edit)."""
from pathlib import Path as _P;EV=next(p for p in _P(__file__).resolve().parents if p.name=='image_text').as_posix()+'/'
import sys,json;sys.path.insert(0,EV+'lib');import art,render,hgpt,numpy as np,cv2
from PIL import Image
R={}
def reg(*ids):
    def d(f):
        for i in ids: R[i]=f
        return f
    return d
T={x['id']:[i['en'].replace('*','') for i in x['items']] for x in json.load(open(EV+'tr/ui.json',encoding='utf-8'))}
def cur(a): a.c=hgpt.rgba(hgpt.parse(open(EV+f"out/tex/{a.x['sha']}.hgpt",'rb').read())).astype(float)
def lum(a): return a.c[...,:3]@np.array([.3,.59,.11])
def boxm(a,*b):
    m=np.zeros((a.H,a.W),bool)
    for x0,y0,x1,y1 in b: m[y0:y1,x0:x1]=True
    return m
def grow(m,r): return cv2.dilate(m.astype(np.uint8),cv2.getStructuringElement(cv2.MORPH_ELLIPSE,(2*r+1,)*2))>0
def harm(a,m,noise=0,it=1500):
    "smooth (Laplace) fill of mask m from its surroundings; noise = re-added grain"
    ys,xs=np.where(m);y0,y1,x0,x1=max(ys.min()-2,0),min(ys.max()+3,a.H),max(xs.min()-2,0),min(xs.max()+3,a.W)
    I=a.c[y0:y1,x0:x1,:3].copy();k=m[y0:y1,x0:x1];w=(~k).astype(float)
    F=I*w[...,None];s=1.;out=None                      # coarse start: normalised blurs from wide to narrow
    I0=np.zeros_like(I);done=np.zeros_like(k)
    for g in(2,4,8,16,32,64):
        n=cv2.GaussianBlur(w,(0,0),g);b=cv2.GaussianBlur(F,(0,0),g);ok=(n>.05)&~done;I0[ok]=(b/np.maximum(n,1e-6)[...,None])[ok];done|=ok
    I[k]=I0[k];K=np.array([[0,1,0],[1,0,1],[0,1,0]])/4.
    for _ in range(it): I[k]=cv2.filter2D(I,-1,K,borderType=cv2.BORDER_REPLICATE)[k]
    if noise: I[k]+=np.random.default_rng(1).normal(0,noise,(k.sum(),1))
    a.c[y0:y1,x0:x1,:3]=I
def warp(a,M,o,u,v):
    "place mask M (h,w) so that its corner is at o, its x axis along unit vector u and y axis along v"
    A=np.array([[u[0],v[0],o[0]],[u[1],v[1],o[1]]],np.float32);S=4
    B=cv2.warpAffine(M.astype(np.float32),np.diag([S,S]).astype(np.float32)@A,(a.W*S,a.H*S),flags=cv2.INTER_LINEAR);return cv2.resize(B,(a.W,a.H),interpolation=cv2.INTER_AREA)
def tilt(a,txt,o,u,v,w,h,cap,color,blur=0,op=1.,**k):
    m,info=render.block(int(w*3),int(h*3),txt.split('\n'),cap*3,(0,0,int(w*3),int(h*3)),**k)
    M=warp(a,m,o,np.array(u)/3,np.array(v)/3)
    if blur: M=cv2.GaussianBlur(M,(0,0),blur)
    a.over(np.clip(M*op,0,1),np.array(color,float));print('  ',txt.replace('\n','|'),'cap %.1f sx %.2f'%(info['cap']/3,info['sx']));return M
def rot(d): r=np.deg2rad(d);return (np.cos(r),np.sin(r)),(-np.sin(r),np.cos(r))

@reg('E001_53','F053_1')
def contract(a):
    ref=art.Art('E001_53').orig;U,V=rot(22.5);yy,xx=np.mgrid[:a.H,:a.W];dx,dy=xx-182,yy-22;u=dx*U[0]+dy*U[1];v=dx*V[0]+dy*V[1]
    dark=ref[...,0]<226;band=((v>31)&(v<194)&(u>-9)&(u<138))|((v>-82)&(v<-40)&(u>30)&(u<246))
    m=grow(dark&band,2)&band
    st=(ref[...,0]-ref[...,2]>45)&band                                   # red seals: only the strokes crossing them
    m&=~(st&(ref[...,0]>205));keep=a.c.copy();harm(a,m)
    col=(62,62,66) if a.id=='E001_53' else (74,44,4)
    pt=lambda uu,vv:(182+uu*U[0]+vv*V[0],22+uu*U[1]+vv*V[1])
    for k,n in enumerate(T[a.id][2:7]): tilt(a,n,pt(0,42.4+33.7*k-14),U,V,107,28,12.5,col,blur=1.1,fnt='serif',sx=.95,minsx=.55,align='left',blockalign='left')
    tilt(a,T[a.id][0],pt(98,-60-13),U,V,140,26,17.5,col if a.id!='E001_53' else (45,45,48),blur=1.3,fnt='serif',sx=.9,minsx=.5,track=1,align='center')
@reg('F002_2')
def movers(a):
    cur(a);teal=a.orig[125,130].copy();brown=a.orig[90,260].copy()
    for x in range(178,336):
        a.c[96:122,x]=teal
        if 211<=x<=313: e=103+int(2.2*np.sin(x*.9)+1.5*np.sin(x*.37));a.c[96:e,x]=brown
    a.text(T[a.id][0],(182,99,332,121),13.5,(62,60,58),fnt='sans',sx=.95,minsx=.7,align='center',valign='middle',outline=((250,250,240,255),2.6))
@reg('F000_31')
def bucket(a):
    b=boxm(a,(156,205,297,256));o=a.c;m=grow(b&(o[...,1]<30)&(o[...,0]>=o[...,1]-14),2)&boxm(a,(154,204,298,256));harm(a,m,.6)
    U,V=rot(6);tilt(a,T[a.id][0],(163,219),U,V,132,26,17,(22,3,3),blur=.5,fnt='sans',sx=.95,minsx=.5,align='center')
@reg('F042_25')
def denied(a):
    TL,TR,BL=np.array((185.,3)),np.array((381.,80)),np.array((161.,120));eu,ev=TR-TL,BL-TL
    yy,xx=np.mgrid[:a.H,:a.W];inv=np.linalg.inv(np.array([eu,ev]).T);uv=np.stack([xx-TL[0],yy-TL[1]],-1)@inv.T
    ins=(uv[...,0]>.03)&(uv[...,0]<.97)&(uv[...,1]>.05)&(uv[...,1]<.955)
    a.c[ins]=(74,0,0,255);gx=np.minimum(uv[...,0],1-uv[...,0]);gy=np.minimum(uv[...,1],1-uv[...,1])
    k=np.clip(1-np.minimum(gx*210,gy*120)/9,0,1)[...,None]*.25;a.c[ins]=(a.c*(1-k)+np.array((40,0,0,255))*k)[ins]
    w,h=np.hypot(*eu),np.hypot(*ev);M=tilt(a,T[a.id][0],TL+eu*.045+ev*.07,eu/w,ev/h,w*.91,h*.86,62,(255,0,8),blur=.6,fnt='serif',sx=.9,minsx=.42,align='center',embolden=1.2)
@reg('F094_3')
def heart(a):
    P=np.zeros((a.H,a.W),np.uint8);cv2.fillPoly(P,[np.array([(192,72),(246,72),(252,82),(270,82),(276,72),(330,72),(340,108),(328,140),(312,164),(298,180),(226,180),(208,162),(194,138),(186,108)],np.int32)],1);k=~((a.c[...,0]>165)&(a.c[...,0]-a.c[...,1]>45));m=grow((P>0)&(lum(a)<196)&k,3)&(P>0)&k;harm(a,m,.8)
    U,V=rot(-3);tilt(a,'Shin-chan\'s',(192,93),U,V,140,32,20,(30,28,34),blur=.45,fnt='hand',sx=1,minsx=.6,align='center')
    tilt(a,'Room',(192,133),U,V,140,36,22,(30,28,34),blur=.45,fnt='hand',sx=1,align='center')
@reg('F013_3')
def party(a):
    b=boxm(a,(96,11,418,40));harm(a,grow(b&(lum(a)<222),2)&b&boxm(a,(108,11,406,40)))
    a.text(T[a.id][0],(100,10,416,41),17.5,(28,28,30),fnt='serif',sx=.9,minsx=.6,align='center',valign='middle')
    S=[(7,37,'J.A. Unveiling'),(93,123,'J.A. Unveiling'),(411,441,'J.A. Unveiling'),(489,512,'J.A. Unveiling')]
    for x0,x1,t in S:
        b=boxm(a,(x0,179,x1,240));o=a.c;ink=(lum(a)<205)|(o[...,0]-o[...,2]>35);harm(a,grow(b&ink,1)&b)
        w=x1-x0;half=15
        a.text('Congratulations',(x1-half if w>25 else x0+11,181,x1 if w>25 else x0+23,239),7.5,(214,58,38),rot=-90,fnt='serif',sx=.8,minsx=.55,align='left',blockalign='left',valign='middle')
        a.text(t,(x0,181,x0+half if w>25 else x0+12,239),7.5,(40,40,42),rot=-90,fnt='serif',sx=.8,minsx=.5,align='left',blockalign='left',valign='middle')
@reg('S002_9')
def safety(a):
    y=8;m=np.zeros((a.H,a.W),bool);row=a.orig[7];l=lum(a);cream=a.orig[6:8,300:420].reshape(-1,4);cream=np.median(cream[cream[:,:3].mean(1)>190],0)
    x0=next(x for x in range(220,260) if l[6,x]>190);x1=next(x for x in range(450,300,-1) if l[7,x]>190 and l[7,x-1]>190)
    print('  sign',x0,x1,cream);a.c[0:6,x0+1:x1]=cream
@reg('BS094_1')
def hope(a):
    a.fill((150,140,370,256),(4,2,0,255));b=(168,150,344,232)
    a.text(T[a.id][-1],b,66,(255,150,10),fnt='sans',sx=.8,minsx=.6,align='center',valign='middle',outline=((255,96,0,255),1.6),glow=((190,20,0,255),3.2,1.7))
@reg('F000_27','F000_28','F000_29')
def danger(a):
    for y in(21,293):
        c=a.orig[y+8,250-0*1];bg=np.median(a.orig[y+4:y+12,195:310].reshape(-1,4),0);a.fill((192,y+7,312,y+64),bg)
        a.text('DANGER',(192,y+5,312,y+66),36,(10,8,8),fnt='sans',sx=.8,minsx=.5,align='center',valign='middle')
if __name__=='__main__':
    for i in (sys.argv[1:] or R): print(i);a=art.Art(i);R[i](a);print('  err',a.save())
