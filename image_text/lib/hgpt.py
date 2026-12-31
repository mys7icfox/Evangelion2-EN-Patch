"""HGPT texture codec (PS2). decode/encode are exact inverses on every texture in the game."""
import struct,numpy as np
from functools import lru_cache
B32=np.array([[0,1,4,5,16,17,20,21],[2,3,6,7,18,19,22,23],[8,9,12,13,24,25,28,29],[10,11,14,15,26,27,30,31]])
B8=B32.copy()
B4=np.array([[0,2,8,10],[1,3,9,11],[4,6,12,14],[5,7,13,15],[16,18,24,26],[17,19,25,27],[20,22,28,30],[21,23,29,31]])
C32=np.array([[0,1,4,5,8,9,12,13],[2,3,6,7,10,11,14,15]])
C8=np.array([[0,4,16,20,32,36,48,52,2,6,18,22,34,38,50,54],[8,12,24,28,40,44,56,60,10,14,26,30,42,46,58,62],
[33,37,49,53,1,5,17,21,35,39,51,55,3,7,19,23],[41,45,57,61,9,13,25,29,43,47,59,63,11,15,27,31]])
C4=np.array([[0,8,32,40,64,72,96,104,2,10,34,42,66,74,98,106,4,12,36,44,68,76,100,108,6,14,38,46,70,78,102,110],
[16,24,48,56,80,88,112,120,18,26,50,58,82,90,114,122,20,28,52,60,84,92,116,124,22,30,54,62,86,94,118,126],
[65,73,97,105,1,9,33,41,67,75,99,107,3,11,35,43,69,77,101,109,5,13,37,45,71,79,103,111,7,15,39,47],
[81,89,113,121,17,25,49,57,83,91,115,123,19,27,51,59,85,93,117,125,21,29,53,61,87,95,119,127,23,31,55,63]])
def _page(bpp):
    """map[y,x] = offset (in pixels of this bpp) inside an 8KB page"""
    if bpp==32: W,H,bw,bh,Bk,C,per,ch=64,32,8,8,B32,C32,64,2
    if bpp==8:  W,H,bw,bh,Bk,C,per,ch=128,64,16,16,B8,C8,256,4
    if bpp==4:  W,H,bw,bh,Bk,C,per,ch=128,128,32,16,B4,C4,512,4
    y,x=np.mgrid[0:H,0:W]; blk=Bk[y//bh,x//bw]; yy,xx=y%bh,x%bw; col=yy//ch
    pc=per//4; idx=C[yy%ch,xx]
    if bpp!=32: idx=np.where((col&1)==1,C[yy%ch,xx^4],idx)   # odd columns swap 4-pixel halves
    return blk*per+col*pc+idx
@lru_cache(None)
def perm(bpp):
    """for a CT32 upload page (flat pixel/byte/nibble order) -> array p with tex[y,x]=upload[p[y,x]]"""
    lin=_page(32); inv=np.empty(2048,int); inv[lin.ravel()]=np.arange(2048)
    k=32//bpp; m=_page(bpp); return inv[m//k]*k+m%k
def unswz(raw,sw,sh,bpp):
    k=32//bpp; units=np.frombuffer(raw,np.uint8)
    if bpp==4: units=np.stack([units&15,units>>4],1).ravel()
    P=perm(bpp); ph,pw=P.shape
    a=units.reshape(sh,sw*k); py,px=sh//32,sw//64
    out=np.empty((py*ph,px*pw),np.uint8)
    for j in range(py):
        for i in range(px):
            pg=a[j*32:j*32+32,i*64*k:(i+1)*64*k].ravel(); out[j*ph:(j+1)*ph,i*pw:(i+1)*pw]=pg[P]
    return out
def swz(img,sw,sh,bpp):
    k=32//bpp; P=perm(bpp); ph,pw=P.shape; a=np.empty((sh,sw*k),np.uint8)
    for j in range(sh//32):
        for i in range(sw//64):
            pg=np.empty(P.size,np.uint8); pg[P.ravel()]=img[j*ph:(j+1)*ph,i*pw:(i+1)*pw].ravel()
            a[j*32:j*32+32,i*64*k:(i+1)*64*k]=pg.reshape(32,64*k)
    u=a.ravel()
    return (u[0::2]|(u[1::2]<<4)).astype(np.uint8).tobytes() if bpp==4 else u.tobytes()
def csm1(p):
    q=p.copy()
    for b in range(0,256,32): q[b+8:b+16],q[b+16:b+24]=p[b+16:b+24],p[b+8:b+16].copy()
    return q
class Tex: pass
def parse_mt(d):
    """HGMT: 'PP' block, plain linear pixels straight after the 8-byte header, then the palette"""
    t=Tex(); t.raw=d; t.hs,t.ng,t.ns,t.one=struct.unpack_from('<4H',d,4); p=t.pp=t.hs
    if d[p:p+2]!=b'PP' or d[p+2]!=0x13: raise ValueError('HGMT fmt %x'%d[p+2])
    t.fmt,t.flag,t.w,t.h=struct.unpack_from('<BBHH',d,p+2); t.dfl=0x13; t.sw,t.sh=t.w,t.h; t.data=p+8; t.bpp=8; t.linear=True
    n=t.w*t.h; t.idx=np.frombuffer(d,np.uint8,n,t.data).reshape(t.h,t.w).copy(); t.pal=t.data+n-8; t.palhdr=b''
    t.clut=csm1(np.frombuffer(d,np.uint8,1024,t.data+n).reshape(256,4)); t.end=t.data+n+1024; t.tail=d[t.end:]
    return t
def parse(d):
    """d = decompressed HGPT. t.idx is the full stored index image (or RGBA for direct colour)."""
    if d[:4]==b'HGMT': return parse_mt(d)
    if d[:4]!=b'HGPT': raise ValueError('magic')
    t=Tex(); t.raw=d; t.hs,t.ng,t.ns,t.one=struct.unpack_from('<4H',d,4)
    p=t.hs
    while d[p+16-0:p+19]!=b'PPD' and p<t.hs+32: p+=2
    if d[p+16:p+19]!=b'PPD': raise ValueError('no PPD')
    t.pp=p; t.fmt,t.flag,t.w,t.h=struct.unpack_from('<BBHH',d,p+2)
    t.dfl=d[p+19]; t.sw,t.sh=struct.unpack_from('<HH',d,p+20); t.data=p+24
    t.bpp={0x13:8,0x14:4,0:32,1:24}[t.fmt]
    if t.bpp in(4,8):
        lin=t.dfl!=0; n=t.sw*t.sh*(1 if t.dfl==0x13 else 4); b=d[t.data:t.data+n]; t.linear=lin
        if t.dfl==0x13: t.idx=np.frombuffer(b,np.uint8).reshape(t.sh,t.sw).copy()
        elif t.dfl==0: t.idx=unswz(b,t.sw,t.sh,t.bpp)
        else: raise ValueError('ppd flag %x'%t.dfl)
        t.pal=t.data+n; t.palhdr=d[t.pal:t.pal+8]; c=16 if t.bpp==4 else 256
        pal=np.frombuffer(d,np.uint8,c*4,t.pal+8).reshape(c,4)
        t.end=t.pal+8+c*4
        t.clut=csm1(pal) if c==256 else pal.copy()
    else:
        k=t.bpp//8; n=t.sw*t.sh*k; t.idx=None; t.end=t.data+n
        a=np.frombuffer(d,np.uint8,n,t.data).reshape(t.sh,t.sw,k)
        t.rgba=np.dstack([a,np.full(a.shape[:2],128,np.uint8)]) if k==3 else a.copy()
    t.tail=d[t.end:]
    return t
def rgba(t,crop=True):
    im=t.clut[t.idx] if t.idx is not None else t.rgba
    im=im.copy(); im[...,3]=np.minimum(im[...,3].astype(int)*2,255)
    return im[:t.h,:t.w] if crop else im
def build(t):
    d=bytearray(t.raw)
    if t.idx is not None:
        b=t.idx.astype(np.uint8).tobytes() if t.dfl==0x13 else swz(t.idx,t.sw,t.sh,t.bpp)
        d[t.data:t.data+len(b)]=b
        c=csm1(t.clut) if t.bpp==8 else t.clut
        d[t.pal+8:t.pal+8+c.size]=c.astype(np.uint8).tobytes()
    else:
        k=t.bpp//8;b=t.rgba[...,:k].astype(np.uint8).tobytes(); d[t.data:t.data+len(b)]=b
    return bytes(d)
def groups(t):
    """sprite table: [(name, first/ids..., [(x,y,w,h),...])]"""
    d=t.raw; p=12; G=[]
    if t.ng==0: return G
    if d[p:p+4]==b'\xff\xff\xff\xff':
        p+=4
        for _ in range(t.ng):
            n,u=struct.unpack_from('<HH',d,p); nm=d[p+4:p+12].rstrip(b'\0').decode('latin1'); p+=12
            G.append((nm,u,[struct.unpack_from('<4H',d,p+8*i) for i in range(n)],p)); p+=8*n
    return G
