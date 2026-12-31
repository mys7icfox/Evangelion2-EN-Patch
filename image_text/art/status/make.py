"""Status / Item / Secret Info screens (FREE/STATUS.HAR, HGMT textures) and the train sign IM059800. Text comes from tr/hgmt.json."""
from pathlib import Path as _P;EV=next(p for p in _P(__file__).resolve().parents if p.name=='image_text').as_posix()+'/'
import sys,json;sys.path.insert(0,EV+'lib');import art,render,numpy as np
CREAM=(252,227,125);TR=(252,227,125,0)
T={x['id']:{i['sprite']:i for i in x['items']} for x in json.load(open(EV+'tr/hgmt.json',encoding='utf-8'))}
E=lambda i,k:T[i][k]['en']
def rep(a,k,txt): print(a.id,k,txt.replace('\n','|'),'cap %.1f sx %.2f'%(a.info['cap'],a.info['sx']))
tpl=art.Art('STATUS_39').orig
for n in range(24,42):
    a=art.Art(f'STATUS_{n}');t=E(a.id,1)
    if n<40: a.c[20:58,330:512]=(252,227,125,0);a.c[20:58,330:362]=tpl[20:58,330:362];box=(352,25,503,57)
    else: a.c[21:55,350:512]=(*(CREAM if n==41 else(252,232,146)),0);box=(352,21,492,55)
    a.text(t,box,22,CREAM if n!=40 else(252,232,146),fnt='serifi',sx=.85,minsx=.55,embolden=.7,align='right',blockalign='right',valign='middle');rep(a,1,t);print(a.save())
def label(a,k,cap,sx=.8,big=False):
    x0,y0,x1,y1=a.box(k);x1=min(x1,a.W);pad=4 if big else 0;a.fill((x0,y0,x1,y1+pad),TR)
    a.text(E(a.id,k),(x0+2,y0+1,x1-1,y1-1),cap,CREAM,fnt='serifi',sx=sx,minsx=.5,embolden=.7 if big else .25,align='right' if big else 'left',blockalign='right' if big else 'left',valign='middle');rep(a,k,E(a.id,k))
def button(a,k):
    x0,y0,w,h=a.sprites[k];o=a.orig;G=o[y0+24,x0:x0+w].copy();H=o[y0,x0:x0+w].copy();G[w-6:]=G[w-7];H[w-6:]=H[w-7]
    G[:7]=G[7];H[:7]=H[7];L=o[y0+12,x0:x0+3].copy()
    for y in range(h):
        for x in range(w):
            if o[y0+y,x0+x,3]==0: continue
            a.c[y0+y,x0+x,:3]=(H[x] if y<2 else L[x] if x<3 else G[x])[:3]
    a.text(E(a.id,k),(x0+6,y0+2,x0+w-6,y0+23),13,CREAM,fnt='serif',sx=.68,minsx=.5,embolden=.25,align='left',blockalign='left',valign='middle',shadow=((69,59,0,255),2,1,0));rep(a,k,E(a.id,k))
for i,ks,bs in(('STATUS_18',(2,3),(5,6,7,8)),('STATUS_19',(2,3),(5,6))):
    a=art.Art(i);label(a,1,23,.85,True)
    for k in ks: label(a,k,11,.72)
    for k in bs: button(a,k)
    print(a.save())
a=art.Art('STATUS_1')
for k in range(1,9):
    if k not in T[a.id]: continue
    x0,y0,x1,y1=a.box(k);col=a.orig[y0,x0+10,:3];a.fill((x0+3,y0+3,x1-3,y1-3),(*col,0))
    a.text(E(a.id,k),(x0+3,y0+4,x1-3,y1-4),10,col,fnt='narrow',sx=1,minsx=.7,align='center',valign='middle');rep(a,k,E(a.id,k))
a.fill((104,28,300,50),TR)
for k in(10,11,12,13): label(a,k,11,.72)
print(a.save())
if 'IM059800' in T:
    a=art.Art('IM059800');x=next(iter(T['IM059800'].values()));t=x['en'];M=np.zeros((a.H,a.W))
    from PIL import Image,ImageDraw
    def poly(d):   # plate corners, inset d px (measured on the original)
        S=8;im=Image.new('L',(a.W*S,a.H*S));q=[(197+d,32+d),(313.6-d,23+d),(313.6-d,40.6-d),(197+d,48-d)];ImageDraw.Draw(im).polygon([(x*S,y*S) for x,y in q],fill=255)
        return np.asarray(im.resize((a.W,a.H),Image.BOX))/255.
    a.over(poly(2.2),np.array([250,245,219.]))
    m,info=render.block(116,17,[t],8.5,(2,0,114,17),fnt='sans',sx=.8,minsx=.6,align='center',blockalign='center',valign='middle')
    A=Image.fromarray((m*255).astype(np.uint8));k=(23-32)/116.6
    M=np.asarray(A.transform((a.W,a.H),Image.AFFINE,(1,0,-197,-k,1,-32+k*197),Image.BICUBIC))/255.
    a.over(M,np.array([26,27,28.]));a.info=info;rep(a,None,t);print(a.save())
