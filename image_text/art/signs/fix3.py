"""Second version of the eyecatch collages, the two notes and the operations plan."""
from pathlib import Path as _P;EV=next(p for p in _P(__file__).resolve().parents if p.name=='image_text').as_posix()+'/'
import sys;sys.path.insert(0,EV+'art/signs');from fix import *
R.clear()
def tile(a,x,y,txt,cap,k=1.,x1=None,sx=.8):
    "caption tile of the eyecatch collage: blank it and set the English in the original caption's own colour"
    x0=max(x,0);X=min(x+80,a.W);t=a.orig[y:y+40,x0:X].reshape(-1,4);l=t[:,:3].sum(1);c=np.median(t[l>=np.percentile(l,97)],0)[:3]*k;bg=np.median(t[l<=np.percentile(l,40)],0)
    a.fill((x0,y,X,y+40),bg);a.text(txt,(x0+2,y+2,X-2,y+38),cap,tuple(c),fnt='serif',sx=sx,minsx=.42,align='center',blockalign='center',valign='middle',embolden=.35);print('  ',txt.replace('\n','|'),'cap %.1f sx %.2f'%(a.info['cap'],a.info['sx']),c)
@reg('EYECAT_4')
def e4(a):
    tile(a,136,204,'MAGI: No\nanswer possible',9.5);tile(a,376,84,'Intercept systems\nengaged at the\ndefense line',7.5);tile(a,-24,124,'The Angel\nattacked\nthe city.',7.5);tile(a,296,324,'Unit-01 destroyed\nthe target.',8);tile(a,216,44,'No enemy data.\nClose combat\navoided.',7.5)
@reg('EYECAT_5')
def e5(a):
    tile(a,376,44,'Angel\ndestroyed',9.5);tile(a,56,84,'Mission\naccomplished',10.5);tile(a,216,164,'Emergency\nCall-Up',11.5);tile(a,296,284,'Operation\nlaunched',9.5);tile(a,56,364,'Evangelion\nactivated',9)
    o=a.orig;S=8;from PIL import ImageDraw;im=Image.new('L',(a.W*S,a.H*S));ImageDraw.Draw(im).polygon([(x*S,y*S) for x,y in((486.5,166),(514,176),(514,194.5),(483,183.5))],fill=255);P=np.asarray(im.resize((a.W,a.H),Image.BOX))/255.
    q=o[P>.9][:,:3];l=q.sum(1);lo=np.median(q[l<=np.percentile(l,25)],0);hi=np.median(q[l>=np.percentile(l,95)],0);a.over(P,lo)
    U,V=rot(19.5);tilt(a,'DENIED',(486.5,167.2),U,(-.17,.98),31,16.5,12.5,hi*1.15,fnt='serif',sx=.6,minsx=.3,align='left',embolden=.3)
@reg('EYECAT_6')
def e6(a):
    tile(a,216,204,'Attack',17,sx=.9);tile(a,376,164,'Stalemate',11);tile(a,56,324,'Shamshel',13);tile(a,-24,84,'dalphon',13);tile(a,136,124,'Angel self-repair\nand power boosts\nconfirmed',7);tile(a,376,324,'The Angel\nattacked the city.',8)
@reg('N013_11')
def dang(a):
    o=a.orig;L=cv2.GaussianBlur(lum(a),(0,0),.7);g=np.random.default_rng(3)
    for y0,y1,yt in((0,18,-46),(229,256,231)):
        b=boxm(a,(190,y0,317,y1));cl=boxm(a,(150,26,186,40) if y0==0 else (150,216,186,256));base=np.median(o[cl][:,:3],0);line=b&(L>np.median(L[cl])*1.16)
        cp=o[cl][:,:3];cp=cp[np.abs(cp-base).max(1)<26];f=b&~line;a.c[f,:3]=cp[g.integers(0,len(cp),f.sum())]
        m,i=render.block(a.W,a.H+100,['DANGER'],44,(192,50+yt,315,50+yt+61),fnt='sans',sx=.8,minsx=.5,align='center',valign='middle')
        a.over(m[50:50+a.H]*b,np.median(o[b&(L<np.percentile(L[b],6))][:,:3],0));a.c[line]=o[line]
@reg('F094_4')
def note(a):
    P=np.zeros((a.H,a.W),np.uint8);cv2.fillPoly(P,[np.array([(88,24),(240,0),(399,0),(405,110),(405,180),(365,186),(300,193),(215,207),(170,214),(120,216)],np.int32)],1)
    c=a.c;ink=(P>0)&(lum(a)<188)&(c[...,0]-c[...,1]<45);m=grow(ink,3)&(P>0)&(c[...,0]-c[...,1]<45);harm(a,m,.7)
    U,V=rot(-8.2);col=(52,51,48)
    for o,t,cap,w in(((100,45),'No entry without permission.',17,292),((107,92),'Come in without asking',21.5,284),((116,140),'and I\'ll kill you!',25,270)): tilt(a,t,o,U,V,w,54,cap,col,blur=.6,fnt='hand',sx=1,minsx=.7,align='center' if cap>20 else 'left',embolden=.5)
@reg('BS004_7')
def plan(a):
    o=a.orig.copy();c=o;L=lum(a);yy,xx=np.mgrid[:a.H,:a.W];red=(c[...,0]-c[...,1]>50)
    d=(yy-153)-(xx-97)*(40-153)/302.                       # height above/below the ruled line
    bar=(np.abs(d)<8)&(xx>92)&(xx<404);leaf=(yy>184)&(xx>232)&(d>40)&~((yy<197)&(xx<278))
    zone=(xx>84)&(xx<420)&~bar&~leaf&(yy<212);loc=cv2.GaussianBlur(np.where(L>90,L,np.nan_to_num(L*0+130)),(0,0),12)
    ink=zone&(L<loc*.86)&~red;m=grow(ink,4)&zone&~grow(red&~grow(ink,1),0)
    rc=cv2.morphologyEx((red&(xx>325)).astype(np.uint8),cv2.MORPH_CLOSE,np.ones((5,5),np.uint8))>0;hole=rc&~red
    harm(a,(m|grow(red,3))&zone,.4,it=3000);R0=np.median(o[red&(c[...,1]<40)][:,:3],0)
    keep=red&(xx>325);a.c[keep]=o[keep];h=hole&(L<110);a.c[h,:3]=R0
    e=grow(keep|h,1)&~(keep|h);a.c[e,:3]=a.c[e,:3]*.6+R0*.4
    U,_=rot(-20.5);V=(.24,.97);k=(8,8,9);up=lambda p,q:(p[0]-V[0]*q,p[1]-V[1]*q)
    for t,p,w,cap in((T[a.id][0],(113,134),282,36),(T[a.id][1],(127,191),258,14),(T[a.id][2],(190,205),166,11)):
        tilt(a,t,up(p,cap*2-cap/2),U,V,w,cap*2,cap,k,blur=.55,fnt='serif',sx=.9,minsx=.4,align='left',blockalign='left',valign='middle',embolden=.6)
@reg('F001_3')
def party(a):
    P=boxm(a,(88,24,425,236));o=a.orig;L0=lum(a);tape=(o[...,0]-o[...,2]>12)&(L0>60)&(boxm(a,(60,0,106,46),(60,216,106,256),(400,0,460,46),(400,216,460,256)));ink=(lum(a)<150)&~tape&boxm(a,(84,24,426,239));ink&=~(boxm(a,(82,24,88,237))&(lum(a)>70))
    m=grow(ink,3)&boxm(a,(86,24,424,238))&~grow(tape,1)&~((np.mgrid[:a.H,:a.W][0]>235)&(L0>75));harm(a,m,.9)
    for i,(p,w,cap) in enumerate((((96,34),322,20),((120,92),272,28),((98,164),318,21))): tilt(a,T[a.id][i],p,*rot(1),w,56,cap,(14,14,16),blur=.5,fnt='hand',sx=1,minsx=.6,align='center',embolden=.9)
if __name__=='__main__':
    for i in (sys.argv[1:] or R): print(i);a=art.Art(i);R[i](a);print('  err',a.save())
