"""Second version of the small map-texture signs, drawn with a hand-made 5-row pixel font like the original artwork."""
from pathlib import Path as _P;EV=next(p for p in _P(__file__).resolve().parents if p.name=='image_text').as_posix()+'/'
import sys;sys.path.insert(0,EV+'art/signs');from fix import *
R.clear()
F={k:v.split('/') for k,v in dict(
A='.#./#.#/###/#.#/#.#',B='##./#.#/##./#.#/##.',C='.##/#../#../#../.##',D='##./#.#/#.#/#.#/##.',E='###/#../##./#../###',F='###/#../##./#../#..',G='.##/#../#.#/#.#/.##',H='#.#/#.#/###/#.#/#.#',I='#/#/#/#/#',J='..#/..#/..#/#.#/.#.',K='#.#/#.#/##./#.#/#.#',L='#../#../#../#../###',M='#...#/##.##/#.#.#/#...#/#...#',N='#..#/##.#/#.##/#..#/#..#',O='###/#.#/#.#/#.#/###',P='##./#.#/##./#../#..',R='##./#.#/##./#.#/#.#',S='.##/#../.#./..#/##.',T='###/.#./.#./.#./.#.',U='#.#/#.#/#.#/#.#/###',V='#.#/#.#/#.#/#.#/.#.',W='#...#/#...#/#.#.#/##.##/#...#',X='#.#/#.#/.#./#.#/#.#',Y='#.#/#.#/.#./.#./.#.',Z='###/..#/.#./#../###',
n='##./#.#/#.#/#.#/#.#',m='#.#/###/###/#.#/#.#').items()}
F.update({' ':['..']*5,'-':['..','..','##','..','..'],'/':['..#','..#','.#.','#..','#..'],'¥':['#.#','.#.','###','.#.','###'],'8':['###','#.#','###','#.#','###'],'0':['###','#.#','#.#','#.#','###'],'.':['.','.','.','.','#']})
def bm(t,s=1,gap=1):
    L=[]
    for i,ch in enumerate(t):
        if i: L.append(np.zeros((5*s,int(gap*s) if gap*s<3 else 2)))
        L.append(np.kron(np.array([[c=='#' for c in r] for r in F[ch]],float),np.ones((s,s))))
    return np.concatenate(L,1)
def px(a,t,x,y,col,s=1,rot=0,gap=1,al='c',op=1.):
    "x = centre (al c) or left; rot 90 reads upwards, -90 reads downwards (then y is the centre, x the left edge)"
    m=bm(t,s,gap)
    if rot: m=np.rot90(m,1 if rot==90 else -1);y=int(round(y-m.shape[0]/2))
    elif al=='c': x=int(round(x-m.shape[1]/2))
    M=np.zeros((a.H,a.W));M[y:y+m.shape[0],x:x+m.shape[1]]=m;a.over(M*op,np.array(col,float))
def ink(a,b,g=1,k=14,light=False,fill=True):
    "colour of the ink in box b, and wipe it: ink = pixels that differ from the box's median"
    m=boxm(a,b);p=a.c[m][:,:3];med=np.median(p,0);d=np.abs(a.c[...,:3]-med).max(-1);i=m&(d>k);q=a.c[i][:,:3];l=q@np.array([.3,.59,.11]);q=q[np.argsort(-l if light else l)][:max(4,len(q)//4)];col=np.median(q,0)
    if fill: harm(a,(grow(i,g)&m) if g else i,it=400)
    return col
@reg('MANSION_91')
def m91(a):
    c=ink(a,(213,62,232,70),0,fill=False);a.fill((212,62,233,70),np.median(a.orig[58:78,206:209].reshape(-1,4),0));px(a,'DRAFT',222,64,c)
    c=ink(a,(20,153,42,163));px(a,'PETIT PACK',30,155,c)
    c=ink(a,(78,150,96,166),1);ink(a,(78,184,96,199),1);px(a,'PREMIUM',76,174,c,rot=90);px(a,'GRADE',91,174,c,rot=90)
    d=a.orig[165,97].copy();a.fill((98,155,107,164),np.median(a.orig[170:172,99:106].reshape(-1,4),0));px(a,'OK',100,159,c,rot=90)
    c=ink(a,(114,178,151,190));px(a,'CHIBA',132,179,c);px(a,'PEARS',132,185,c)
@reg('MANSION_93')
def m93(a):
    c=ink(a,(183,3,195,15));px(a,'A',189,4,c,2)
    c=ink(a,(182,20,244,32));px(a,'CHIBA SHIPPING',213,21,c);px(a,'CO-OP',213,27,c)
    c=ink(a,(190,32,240,40));px(a,'FRUIT CENTER',213,34,c)
    c=ink(a,(181,49,247,67));px(a,'ODAWARA',214,49,c,2);px(a,'FISH CAKES',214,61,c)
    for y in(75,119):
        c=ink(a,(191,y,246,y+14));px(a,'YAMANASHI',217,y+1,c);px(a,'GRAPES',217,y+7,c)
    c=ink(a,(195,95,223,105));px(a,'MISHIMA',208,95,c);px(a,'FOODS',208,101,c)
    c=ink(a,(140,172,155,188),light=True,fill=False);a.fill((140,172,155,189),np.median(a.orig[187:190,143:151].reshape(-1,4),0));px(a,'WINE',147,177,c)
    c=ink(a,(181,201,204,220));px(a,'CHIBA',195,210,c,rot=-90);px(a,'PEARS',187,210,c,rot=-90)
    c=ink(a,(242,226,250,249),light=True);px(a,'COFFEE',243,237,c,rot=-90)
@reg('MANSION_99')
def m99(a):
    c=ink(a,(212,1,226,15));ink(a,(240,1,254,15));px(a,'PREMIUM',233,14,c)
    a.fill((242,21,251,30),a.orig[22,239]);px(a,'OK',246.4,23,a.orig[20,245][:3])
    c=ink(a,(149,24,172,35));px(a,'EHIME',160,27,c)
    c=ink(a,(173,36,208,48));px(a,'SATSUMAS',190,39,c);c=ink(a,(172,49,208,59));px(a,'FRUIT',190,47,c);px(a,'CENTER',190,53,c)
    c=ink(a,(149,82,163,97));ink(a,(195,82,209,97));red=a.orig[84,180][:3];bg=np.median(a.orig[86:93,164:196].reshape(-1,4)[a.orig[86:93,164:196].reshape(-1,4)[:,1]>40],0);a.fill((165,87,195,94),bg);px(a,'APPLES',180,88,red);px(a,'NAGANO',151,105,c,al='l')
    c=a.orig[95,231][:3]*0;a.fill((231,87,255,97),np.median(a.orig[62:112,218:255].reshape(-1,4),0));px(a,'TISSUE',243,90,c)
    c=ink(a,(192,173,222,192),k=6);px(a,'WAKAYAMA',212,176,c);px(a,'IYOKAN',212,183,c)
@reg('MANSION_107')
def m107(a):
    c=ink(a,(167,14,180,26));ink(a,(213,14,227,26));red=a.orig[9,195][:3];q=a.orig[12:18,181:211].reshape(-1,4);a.fill((181,11,211,19),np.median(q[q[:,1]>45],0));px(a,'APPLES',196,13,red);px(a,'nAGAnO',160,21,c,al='l')
    c=ink(a,(172,46,226,56));px(a,'WILDCAT TRANSPORT',197,49,c)
@reg('MANSION_96')
def geo(a):
    c=ink(a,(111,79,124,103));px(a,'GEOGRAPHY',118,97,c,rot=-90)
@reg('MANSION_106','MAPOBJ01_296')
def math(a):
    c=ink(a,(76,134,104,143),fill=False);a.fill((76,133,104,150) if a.id!='MANSION_106' else (76,133,106,150),np.median(a.orig[134:150,106:112].reshape(-1,4)[a.orig[134:150,106:112].reshape(-1,4)[:,0]>150],0));px(a,'mATH',76,135 if a.id=='MANSION_106' else 134,c,2,gap=.5,al='l')
@reg('MAPOBJ23_302','X_23_39')
def help(a):
    cur(a);a.c[36:104,0:64]=a.orig[36:104,0:64];a.c[104:128]=a.orig[104:128];b=a.orig[41,30].copy();c=a.orig[95,30][:3];a.fill((4,41,59,92),b)
    px(a,'HELP',31,42,c,2);px(a,'WANTED',31,54,c,2,gap=.5);px(a,'PART-TIME',31,67,c);px(a,'STAFF',31,73,c);px(a,'MORNING SHIFT',31,80,c);px(a,'FROM ¥800/HR',31,87,c)
@reg('X_11_19')
def noent(a):
    b=a.orig[88,40].copy();red=(186,48,32);c=(66,64,58);a.fill((20,71,62,87),b);a.fill((20,87,62,102),b)
    a.text('NO ENTRY',(20,71,62,85),12.5,red,fnt='sans',sx=.62,minsx=.4,align='center',valign='middle')
    for i,t in enumerate(('AUTHORIZED','PERSONNEL','ONLY')): px(a,t,41,86+6*i,c)
@reg('X_21_22')
def hyd(a):
    c=np.median(a.orig[93:114,49:55].reshape(-1,4)[a.orig[93:114,49:55].reshape(-1,4)[:,1]>120],0)[:3];harm(a,grow(boxm(a,(48,92,56,115))&(a.c[...,1]>75),1));px(a,'FIRE',46,103,c,rot=90);px(a,'HYDRANT',52,103,c,rot=90)
@reg('X_21_17')
def ttable(a):
    it=json.load(open(EV+'tr/ui.json',encoding='utf-8'));it=next(x for x in it if x['id']=='X_21_17')['items'];bg=np.median(a.orig[150:152,2:78].reshape(-1,4),0);ln=a.orig[156,18][:3]*.9
    a.fill((1,152,17,204),bg);px(a,'TIMETABLE',1,175,ln,rot=90)
    D='Mon Tue Wed Thu Fri'.split();S={'Math':'mA','Jpn':'JP','Eng':'EN','Sci':'SC','Soc':'SS','PE':'PE','Mus':'mU','Art':'AR','Home':'HE'}
    for d,h in enumerate(('M','T','W','TH','F')): px(a,h,10,193-9*d,ln,rot=90)
    for t in it:
        w=t['where'].split()
        if w[0]!='period': continue
        p,d=int(w[1]),D.index(w[2]);x=19+10*(p-1);yc=193-9*d;print(t['en'],t.get('short'),end='; ')
        a.fill((x,yc-4,x+9,yc+4),bg)
        if t['en']: px(a,S.get(t['en'],t['en'][:2].upper()),x+2,yc,ln,rot=90)
    for k in range(6): a.c[152:198,18+10*k]=(*ln,255)
    a.c[152:198,78]=(*ln,255)
@reg('IM059801','IM059802','IM059803')
def train(a):
    S=8;im=Image.new('L',(a.W*S,a.H*S));from PIL import ImageDraw
    d=2.6;q=[(195.5+d,31+d),(312-d,21.4+d),(313-d,40-d),(197+d,49.6-d)];ImageDraw.Draw(im).polygon([(x*S+4,y*S+4) for x,y in q],fill=255);P=np.asarray(im.resize((a.W,a.H),Image.BOX))/255.
    s=a.orig[P>.9][:,:3];l=s.mean(1);hi=np.median(s[l>=np.percentile(l,60)],0);lo=np.median(s[l<=np.percentile(l,6)],0);a.over(P,hi)
    e=np.array((116.5,-9.6));u=e/np.hypot(*e);tilt(a,T[a.id][0],(196.8,31.6),u,(.05,1),116,18,8.6,lo,blur=.3,fnt='sans',sx=.8,minsx=.6,align='center',blockalign='center')
if __name__=='__main__':
    for i in (sys.argv[1:] or R): print(i);a=art.Art(i);R[i](a);print('  err',a.save())
