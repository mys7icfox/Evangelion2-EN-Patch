"""Insert out/tex/<sha>.hgpt into every archive that holds that texture, on top of the English beta, and write an ISO.
usage: build_iso.py <beta.iso> <out.iso> [--fresh]"""
from pathlib import Path as _P;EV=next(p for p in _P(__file__).resolve().parents if p.name=='image_text').as_posix()+'/'
import sys,os,json,struct,hashlib,shutil,collections
sys.path.insert(0,EV+'lib');sys.path.insert(0,EV+'../py_scripts')
import arc,hgpt,iso_patch
from concurrent.futures import ProcessPoolExecutor
R=EV;S=2048
def pack(a):
    sha,d=a;return sha,arc.deflate(d,True)
CODE=json.load(open(R+'tr/code.json',encoding='utf-8'))+json.load(open(R+'tr/revise.json',encoding='utf-8'))
CODEF={x['file'] for x in CODE}
def left_text(files_read):
    "tr/left.json -> {file:{off:bytes}} for fixed-slot strings and {file:{(rec,block):text}} for choice lists"
    fixed=collections.defaultdict(dict);ch=collections.defaultdict(dict)
    for x in json.load(open(R+'tr/left.json',encoding='utf-8')):
        if not x['en']: continue
        if x['max_bytes'] is None: a,b=map(int,x['off'].split(':'));ch[x['file']][a,b]=(x['ja'],x['en'])
        else: fixed[x['file']][int(x['off'],16)]=(x['ja'].encode('cp932'),x['en'].encode('cp932'),x['max_bytes'])
    return fixed,ch
def patch_text(f,old,fixed,ch):
    import har_text
    if f in fixed or f in CODEF:
        d=bytearray(old)
        for o,(ja,en,n) in fixed.get(f,{}).items():
            assert d[o:o+len(ja)+1]==ja+b'\0' and len(en)<=n and not any(d[o+len(ja):o+n+1]),(f,hex(o))
            d[o:o+n+1]=en.ljust(n+1,b'\0')
        for x in CODE:
            if x['file']==f:
                o=int(x['off'],16);a=bytes.fromhex(x['old']);assert d[o:o+len(a)]==a;d[o:o+len(a)]=bytes.fromhex(x['new'])
        return bytes(d)
    if f in ch:
        v,_,_,recs=arc.har(old);e={}
        for ri in {a for a,_ in ch[f]}:
            bl=har_text.parse_evs(recs[ri].body)
            for (a,b),(ja,en) in ch[f].items():
                if a!=ri: continue
                k=bl[b];assert k['op']==0x95 and k['raw'][4:4+k['plen']].rstrip(b'\0')==ja.encode('cp932')
                p=en.encode('cp932')+b'\0';raw=struct.pack('<HH',0x95,len(p))+p;k['raw']=raw+b'\0'*(-len(raw)%4)
            e[ri]=har_text.build_evs(bl)
        return arc.build_har(old,e)
    return old
def main(src,dst,fresh):
    inv=json.load(open(R+'inv.json'));tex={};kept=json.load(open(R+'kept.json'))
    for x in inv:
        if x['id'] in kept: continue
        p=R+f"out/tex/{x['sha']}.hgpt"
        if os.path.exists(p): tex[x['sha']]=(x,open(p,'rb').read())
    cp=R+'out/cache.json';cache={};os.makedirs(R+'out/z',exist_ok=True)
    todo=[]
    for sha,(x,d) in tex.items():
        h=hashlib.sha1(d).hexdigest();
        if not os.path.exists(R+f'out/z/{h}'): todo.append((h,d))
    print('textures',len(tex),'to compress',len(todo),flush=True)
    with ProcessPoolExecutor(8) as ex:
        for h,z in ex.map(pack,todo): open(R+f'out/z/{h}','wb').write(z)
    files=collections.defaultdict(dict)
    for sha,(x,d) in tex.items():
        h=hashlib.sha1(d).hexdigest();z=open(R+f'out/z/{h}','rb').read()
        for l in x['locs']:
            f,r=l.split(':');files[f][int(r)]=(sha,d,z)
    fixed,ch=left_text(0)
    for f in [*fixed,*ch,*CODEF]: files[f]
    if fresh or not os.path.exists(dst): shutil.copyfile(src,dst)
    log=[]
    with open(src,'rb') as fs,open(dst,'r+b') as fd:
        base=iso_patch.scan(fs);fd.seek(0,2);end0=os.path.getsize(src);fd.truncate(end0);end=end0
        for f,ed in sorted(files.items()):
            lba,size,rec=base['/'+f.upper()];fs.seek(lba*S);old=patch_text(f,fs.read(size),fixed,ch)
            if not ed: new=old
            elif -1 in ed:
                raw,c,_=arc.payload(old);assert hashlib.sha1(raw).hexdigest()[:12]==ed[-1][0];new=ed[-1][2] if c else ed[-1][1]
            else:
                _,_,_,recs=arc.har(old);e={}
                for i,(sha,d,z) in ed.items():
                    raw,c,_=arc.payload(recs[i].body);assert hashlib.sha1(raw).hexdigest()[:12]==sha,(f,i);e[i]=z if c else d
                new=arc.build_har(old,e);chk=arc.har(new)[3];assert len(chk)==len(recs)
                for r0,r1 in zip(recs,chk):
                    assert ((r0.name,r0.ext)==(r1.name,r1.ext) or not struct.unpack_from('<H',old,4)[0]) and r0.unk==r1.unk and r1.body==e.get(r0.idx,r0.body if r0.idx in e else r1.body),(f,r0.idx,r0.name,r1.name,r0.unk,r1.unk,len(r1.body))
                    if r0.idx not in e: assert any(r0.off==recs[k].off for k in e) or r0.body==r1.body,(f,r0.idx)
            room=-(-size//S)*S
            if len(new)<=room: pos=lba;fd.seek(lba*S);fd.write(new+b'\0'*(room-len(new)))
            else: pos=-(-end//S);fd.seek(pos*S);fd.write(new+b'\0'*(-len(new)%S));end=fd.tell()
            for v,o in((pos,2),(max(len(new),1),10)):
                fd.seek(rec+o);fd.write(struct.pack('<I',v)+struct.pack('>I',v))
            log.append((f,size,len(new),'moved' if pos!=lba else 'in place'))
        fd.seek(16*S+80);v=fd.read(8);fd.seek(16*S+80);n=-(-end//S);fd.write(struct.pack('<I',n)+struct.pack('>I',n))
    print(len(log),'files',sum(l[3]=='moved' for l in log),'moved; size',end,'pvd was',struct.unpack('<I',v[:4])[0],end0//S)
    json.dump(log,open(R+'out/build_log.json','w'))
if __name__=='__main__': main(sys.argv[1],sys.argv[2],'--fresh' in sys.argv)
