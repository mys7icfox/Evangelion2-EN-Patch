"""Natural-wording pass + overrides -> tr/revise.json [{file,off,old,new,note}] (applied last by build_iso.py)."""
from pathlib import Path as _P;EV=next(p for p in _P(__file__).resolve().parents if p.name=='image_text').as_posix()+'/'
import json,struct,os
W=EV;A={x['n']:x for x in json.load(open(W+'tr/wording/strings.json',encoding='utf8'))}
src={}
for x in json.load(open(W+'tr/wording/src_items.json',encoding='utf8'))+json.load(open(W+'tr/wording/src_menus.json',encoding='utf8')): src.setdefault((x['ja'],),[]).append(x)
left={(x['file'],int(x['off'],16)):x['en'] for x in json.load(open(W+'tr/left.json',encoding='utf8')) if x['max_bytes'] and x['en']}
code=[c for c in json.load(open(W+'tr/code.json',encoding='utf8'))]
new={}
for f in('items','menu'):
    p=W+f'tr/wording/{f}.json'
    if os.path.exists(p): new.update({int(k):v.replace('⏎','\n') for k,v in json.load(open(p,encoding='utf8')).items()})
new.update({int(k):v for k,v in json.load(open(W+'tr/override.json',encoding='utf8')).items()})
F={}
def data(f):
    if f not in F: F[f]=open(W+'en/'+f,'rb').read()
    return F[f]
out=[];tails=[];done=0
for n,t in new.items():
    r=A[n]
    for x in src[(r['ja'],)]:
        off=int(x['off'],16);cur=left.get((x['file'],off),x['en'])
        if cur!=r['en']: continue
        if any(c['file']==x['file'] and int(c['off'],16)<off+x['max_bytes'] and off<int(c['off'],16)+len(c['old'])//2 for c in code):
            if r['kind']=='item': continue
            print('touches code patch',n,cur,'->',t);continue
        N=x['max_bytes']+1;o=cur.encode('cp932').ljust(N,b'\0');b=t.encode('cp932')
        if len(b)>=N: print('too long here',x['file'],hex(off),N-1,t);continue
        out.append(dict(file=x['file'],off=hex(off),old=o.hex(),new=b.ljust(N,b'\0').hex(),note=f'{r["ja"]!r}: {cur!r} -> {t!r}'));done+=1
        if r['kind']=='item':
            s=(off+len(b)+8)&~7
            if off+N-s>=16: tails.append([off+N-s,s,out[-1]])
tails.sort(key=lambda t:t[0])
D=0x1d2780-0xd3780
for off,name in json.load(open(W+'tr/longname.json',encoding='utf8')).items():
    off=int(off,16);b=name.encode()+b'\0';t=next(t for t in tails if t[0]>=len(b));e=bytearray.fromhex(t[2]['new']);k=t[1]-int(t[2]['off'],16)
    e[k:k+len(b)]=b;t[2]['new']=e.hex();d=data('SLPS_252.99');q=struct.pack('<I',off+D);at=[i for i in range(0,len(d)-3,4) if d[i:i+4]==q];assert at and len(at)<4,(name,at)
    if len(at)>1: print('pointers',name,[hex(i) for i in at])
    for i in at: out.append(dict(file='SLPS_252.99',off=hex(i),old=q.hex(),new=struct.pack('<I',t[1]+D).hex(),note=f'name moved to spare space -> {name}'))
    u=(len(b)+7)&~7;t[1]+=u;t[0]-=u;tails.sort(key=lambda t:t[0])
json.dump(out,open(W+'tr/revise.json','w',encoding='utf8'),indent=1,ensure_ascii=False);print(done,'strings',len(out),'patches')
