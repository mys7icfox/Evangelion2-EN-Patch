from pathlib import Path as _P;EV=next(p for p in _P(__file__).resolve().parents if p.name=='image_text').as_posix()+'/'
import sys,json,collections;sys.path.insert(0,EV+'lib')
from targets import *
J=json.load(open('tex_jp.json'));by={(x['file'].replace('.HAR',''),x['rec']):x for x in J}
loc=collections.defaultdict(list)
for x in J: loc[x['sha']].append(f"{x['file']}:{x['rec']}")
out={};miss=[]
for f,s in T.items():
    for r in R(s):
        x=by.get((f,r))
        if not x: miss.append((f,r));continue
        out.setdefault(x['sha'],dict(id=f"{f.split('/')[-1]}_{r}",group=f,sha=x['sha'],name=x['name'],w=x['w'],h=x['h'],bpp=x['bpp'],sprites=sum((g[2] for g in x['sprites']),[]),ng=x['ng'],locs=loc[x['sha']]))
for x in J:
    if x['file'].startswith('IM/') : print(x['file'],x['rec'],x['name'],x['w'],x['h']) if len(sys.argv)>1 else 0
print(miss);print(len(out),sum(len(v['locs']) for v in out.values()))
sz=collections.Counter((v['w'],v['h'],v['bpp']) for v in out.values() if v['group'].startswith('EVENT'));print(sz.most_common(12))
json.dump(list(out.values()),open('inv0.json','w'),indent=1)
