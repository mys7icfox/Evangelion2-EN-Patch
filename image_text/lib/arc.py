"""Containers: HGAR archives and size-prefixed raw-deflate streams."""
import struct,zlib,os,glob
class Rec: __slots__=('name','ext','unk','body','off','pad','idx')
def har(d):
    ver,n=struct.unpack_from('<HH',d,4); offs=struct.unpack_from('<%dI'%n,d,8); order=sorted(offs)+[len(d)]
    R=[]
    for i,o in enumerate(offs):
        r=Rec(); r.idx=i;r.off=o;r.name=d[o:o+8];r.ext=d[o+8:o+12]; r.unk,s=struct.unpack_from('<II',d,o+12)
        r.body=d[o+20:o+20+s]; nx=order[order.index(o)+1]; r.pad=d[o+20+s:nx]; R.append(r)
    return ver,offs,d[8+4*n:order[0]],R
def longnames(ver,hdr,n):
    """version 3 table: n*(u16,u16)*? then n*(u32 idx, char[..])"""
    return None
def inflate(b):
    n=struct.unpack_from('<I',b)[0]; o=zlib.decompressobj(-15); r=o.decompress(b[4:])
    if len(r)!=n or not o.eof: raise ValueError('len')
    return r,o.unused_data
def payload(b):
    """-> (raw, compressed?, tail)"""
    if b[:4] in(b'HGPT',b'HGMT'): return b,False,b''
    try: r,t=inflate(b)
    except Exception: return None,None,None
    return r,True,t
def build_har(d,edits):
    """Rebuild archive d with {record index: new body}. No edits -> byte-identical. Records keep their order,
    original offset modulo 16, name, unk field and header tables. Table entries that share a record stay shared.
    Version 0 archives have no name field: the table points 12 bytes before the (unk,size) pair."""
    ver,offs,_,R=har(d); n=len(R); skip=12 if ver==0 else 0
    order=[]; share={}; new=[0]*n
    for r in sorted(R,key=lambda r:r.off):
        if r.off not in share: share[r.off]=[]; order.append(r)
        share[r.off].append(r.idx)
    base=order[0].off+skip; mid=d[8+4*n:base]; out=bytearray(); pos=[]
    for k,r in enumerate(order):
        s0=r.off+skip; nx=order[k+1].off+skip if k+1<len(order) else len(d)
        end=r.off+20+len(r.body); pad=d[end:nx]
        while k and (base+len(out)-s0)%16: out.append(0)
        for i in share[r.off]: new[i]=base+len(out)-skip
        b=next((edits[i] for i in share[r.off] if i in edits),r.body)
        out+=d[s0:r.off+12]+struct.pack('<II',r.unk,len(b))+b
        if b is r.body or len(b)==len(r.body): out+=pad
    while (base+len(out)-len(d))%4: out.append(0)
    return d[:8]+struct.pack('<%dI'%n,*new)+mid+bytes(out)
def deflate(raw,best=False):
    """size-prefixed raw deflate, 4-byte aligned like the originals. The game only ever sees dynamic-Huffman blocks and
    hangs on others (load screen, 2026-12-30), so every candidate with a stored or fixed block is rejected."""
    import blocks
    c=[]
    for lv,mem in((9,9),(9,8),(6,8)):
        o=zlib.compressobj(lv,zlib.DEFLATED,-15,mem,0); c.append(o.compress(raw)+o.flush())
    if best:
        import zopfli.zlib as z
        c.append(z.compress(raw,numiterations=30)[2:-4]);c.append(z.compress(raw,numiterations=30,blocksplitting=False)[2:-4])
    for x in sorted(c,key=len):
        if all(t[0]==2 for t in blocks.walk(x)): break
    else: raise ValueError('no dynamic-only stream')
    c=[x]
    b=struct.pack('<I',len(raw))+min(c,key=len)
    assert inflate(b)[0]==raw
    return b+b'\0'*(-len(b)%4)
