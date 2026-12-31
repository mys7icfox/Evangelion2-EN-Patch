"""Write image_text/CHECKLIST.csv: every Japanese image label, its meaning, the approved English, what is drawn, status and test."""
from pathlib import Path as _P;EV=next(p for p in _P(__file__).resolve().parents if p.name=='image_text').as_posix()+'/'
import json,re,collections,csv,sys
J=lambda p:json.load(open(EV+p,encoding='utf-8'))
n=lambda s:re.sub(r'[^a-z0-9¥&]','',s.lower().replace('*',''))
clean=lambda s:' '.join(s.replace('*','').replace('\n',' / ').split())
inv={x['id']:x for x in J('inv.json')};kept=J('kept.json');rep=collections.defaultdict(list)
for g in 'cards menus battle signs'.split():
    for r in J(f'art/{g}/report.json'): rep[r['id']].append(r['en_used'] or '')
# pictures redrawn by art/signs/fix2.py and fix3.py: wording as drawn where the space needed other words
DRAWN={'MAPOBJ23_302':'HELP WANTED / PART-TIME STAFF / MORNING SHIFT / FROM ¥800/HR','X_23_39':'HELP WANTED / PART-TIME STAFF / MORNING SHIFT / FROM ¥800/HR',
 'X_21_17':'TIMETABLE, days M T W TH F, two-letter subjects (mA Maths, JP Japanese, EN English, SC Science, SS Social Studies, PE, mU Music, AR Art, HE Home Ec.)',
 'MANSION_91':'DRAFT / PETIT PACK / PREMIUM GRADE / OK / CHIBA PEARS','MANSION_93':'A / CHIBA SHIPPING CO-OP FRUIT CENTER / ODAWARA FISH CAKES / YAMANASHI GRAPES / MISHIMA FOODS / WINE / CHIBA PEARS / COFFEE',
 'MANSION_99':'PREMIUM / OK / EHIME SATSUMAS / FRUIT CENTER / APPLES NAGANO / TISSUE / WAKAYAMA IYOKAN','MANSION_107':'APPLES NAGANO / WILDCAT TRANSPORT','X_40_28':'SAFETY FIRST'}
LEFT={'F077_7':'illegible','N008_5':'illegible','N011_10':'illegible','MAPOBJ10_267':'illegible','X_19_32':'illegible','MAPOBJ01_198':'the note is only a few pixels wide; no lettering would be readable',
 'NERVMAP_5':"part of a hand scribble behind the map, not a readable label",'NERVMAP_18':"part of a hand scribble behind the map, not a readable label",'WORLDMAP_2':'illegible sign','WORLDMAP_13':'illegible sign'}
SEEN=[('BTL2D_34','seen in game: damage report'),('BTL2D_','seen in game: battle HUD and map (native, 3x)'),('SUBTITLE_','title-card set seen in game (episode 1 and 2 cards); this card checked as an image unless it is one of those'),
 ('EYECAT_','eyecatch seen in game (native)'),('TITLE_','title, load, options screens seen in game (native, title also 3x)'),('OPTION_','seen in game: options'),('SAVE_','seen in game: save and load'),
 ('SHOP_','seen in game: store (native, 3x)'),('NERVMAP_','seen in game: NERV map (native, 3x)'),('WORLDMAP_','seen in game: Tokyo-3 map (native, 3x)'),('STATUS_','seen in game: status, items, secret info (own profile only)')]
def test(i): return next((t for p,t in SEEN if i.startswith(p)),'checked as an image, not reached in game')
rows=[];C=collections.Counter()
done=set()
for f in('hgmt','telop','ui'):
    L=[x for x in J(f'tr/{f}.json') if x['id'] not in done];done|={x['id'] for x in L}
    for x in L:
        d=x['id'];U=[n(u) for u in rep[d]];edited=_P(EV+f"out/tex/{inv[d]['sha']}.hgpt").exists()
        for i in x['items']:
            en=clean(i['en'] or '');sh=clean(i.get('short') or '');where=i.get('where') or ('sprite %s'%i['sprite'] if i.get('sprite') is not None else 'whole image')
            if d in kept: st,dr,why='kept in Japanese','',kept[d]
            elif d in LEFT or not i['en']: st,dr,why='not translated','',LEFT.get(d,'illegible at the game\'s resolution')
            else:
                st,why='done',''
                if d in DRAWN and DRAWN[d]: dr=DRAWN[d]
                else:
                    a,b=n(en),n(sh) if sh else '~';dr=en if a in U or not sh or b not in U else sh
                assert edited,d
            C[st]+=1;rows.append([d,' '.join(inv[d]['locs']),where,clean(i['jp']) or '(unreadable)',clean(i.get('meaning') or ''),en,dr,st,why,('story-card set seen in game; this card checked as an image' if f=='telop' else test(d)) if st=='done' else ''])
with open(EV+'CHECKLIST.csv','w',encoding='utf-8-sig',newline='') as o:
    w=csv.writer(o);w.writerow('image,game file:record,where,japanese,meaning,approved english,as drawn,status,reason,tested'.split(','));w.writerows(rows)
print(len(rows),dict(C),'images',len({r[0] for r in rows if r[7]=='done'}))
