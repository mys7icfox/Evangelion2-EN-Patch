"""Reproducible builder for group 'cards' (GAME/SUBTITLE + GAME/STAFF of the game).
Run:  python make.py [STAFF|SUB|SUB0|SUBH|SUBV|SUBD|ids...]
Reads tr/ui.json at run time (text may still be edited by the proofreader).
Writes out/tex/<sha>.hgpt, out/png/<id>.png and report.json in this folder."""
from pathlib import Path as _P;EV=next(p for p in _P(__file__).resolve().parents if p.name=='image_text').as_posix()+'/'
import sys, json, os, re
sys.path.insert(0,EV+'lib'); sys.path.insert(0,EV+'art/cards')
import numpy as np
import art, render, hgpt
from renderlib import block_mask, place, blur, gray_export, alpha_export, write, ROOT
from calc_staff import kind
from PIL import Image

HERE=os.path.dirname(os.path.abspath(__file__))
INV={x['id']:x for x in json.load(open(ROOT+'inv.json'))}
UI={x['id']:x['items'] for x in json.load(open(ROOT+'tr/ui.json',encoding='utf-8'))}
REPORT=[]

# =======================================================================  STAFF
FONT={'name':'serif','role':'sans'}
SX0={'name':0.72,'role':0.76}
CAP={'name':15,'role':15}
TOPY={'name':10,'role':9}          # cap-top row inside the 40px strip (= original glyph top)
GLOW=((20,64,252),4.2,2.9)         # (rgb, gaussian sigma px, gain) measured from original halo profile
RIGHT_MARGIN=5                     # keep glow inside the sprite (original leaves 5-9 px)

def draw_sprite_mask(rect, txt, cap, fnt, sx, inkx, top, emb=0.022):
    x,y,w,h=rect
    M,bb,info=block_mask([txt],cap,sx,big=1.0,lead=1.0,fnt=fnt,emb=emb,align='left')
    return place(M,bb,inkx,top,w,h)

def composite_over(c, rect, L, glow, color=(255,255,255)):
    x,y,w,h=rect
    grgb,gR,gG=glow
    G=np.clip(blur(L,gR)*gG,0,1)
    a=L+G*(1-L)                                    # new layer coverage (white over blue glow)
    prem=np.zeros((h,w,3),float)
    for k in range(3): prem[...,k]=color[k]*L+float(grgb[k])*G*(1-L)
    old=c[y:y+h,x:x+w].copy(); ba=old[...,3]/255.
    oa=a+ba*(1-a); safe=np.where(oa>0,oa,1)
    new=(prem+old[...,:3]*(ba*(1-a))[...,None])/safe[...,None]
    out=c[y:y+h,x:x+w]
    out[...,:3]=np.where(oa[...,None]>0,new,0); out[...,3]=oa*255

def fit_sprite(rect, en, short, fnt, cap, inkx, top, rm=RIGHT_MARGIN, sx0=None):
    """Choose en or short, shared cap, condense only as needed. Returns (txt, sx, L, used_short)."""
    sx0=sx0 if sx0 else SX0['name' if fnt=='serif' else 'role']
    avail=rect[2]-1-rm-inkx
    if avail<16: avail=rect[2]-2-inkx
    txt=en; w=render.width(txt,cap,sx0,fnt,0)
    used=False
    if w>avail and short and sx0*avail/w<0.55:
        txt=short; w=render.width(txt,cap,sx0,fnt,0); used=True
    sx=sx0*min(1.0,avail/max(w,1))
    for _ in range(5):
        L,bb=draw_sprite_mask(rect,txt,cap,fnt,sx,inkx,top)
        iw=bb[2]-bb[0]
        if iw>avail: sx*=avail/iw*0.992
        else: break
    return txt,sx,L,used

# special mixed JP/Latin lines: keep the existing Latin prefix, redraw only the Japanese tail
MIXED={
 'STAFF_13':{2:dict(cut=300, txt_key=None, fnt='serif', cap=16, sx0=0.76, inkx=313)},
 'STAFF_16':{1:dict(cut=244, txt_key=None, fnt='serif', cap=15, sx0=0.72, inkx=247)},
}

def build_staff(id):
    a=art.Art(id); t=a.t
    orig=a.orig.copy()
    a.c[:]=0
    p=t.clut[t.idx]; al=np.minimum(p[...,3].astype(int)*2,255); rgb=p[...,:3].astype(int)
    items=UI.get(id,[])
    used_sprites={it['sprite'] for it in items}
    # keep sprites that have no Japanese (already English / Latin only)
    for k in range(1,len(a.sprites)):
        if k not in used_sprites:
            x,y,w,h=a.sprites[k]; a.c[y:y+h,x:x+w]=orig[y:y+h,x:x+w]
    for it in items:
        k=it['sprite']; rect=list(a.sprites[k]); x,y,w,h=rect
        sub=al[y:y+h,x:x+w]; sr=rgb[y:y+h,x:x+w]
        core=(sub>200)&(sr[...,0]>200)
        xx=np.where(core.any(0))[0]
        inkx=int(xx[0]) if len(xx) else 10
        sp=MIXED.get(id,{}).get(k)
        if sp:
            a.c[y:y+h,x:x+sp['cut']]=orig[y:y+h,x:x+sp['cut']]
            fnt=sp['fnt']; cap=sp['cap']; top=TOPY['name']; inkx=sp['inkx']
            en=it['en']; short=it.get('short')
            txt,sx,L,used=fit_sprite(rect,en,short,fnt,cap,inkx,top,sx0=sp['sx0'])
            composite_over(a.c,rect,L,GLOW)
            REPORT.append(dict(id=id,sprite=k,where='rect %s, prefix kept x<%d'%(rect,sp['cut']),en_used=txt,cap=cap,sx=round(sx,3),status='done',remark='mixed line: kept original Latin prefix'))
            continue
        kd=kind(id,k); fnt=FONT[kd]; cap=CAP[kd]; top=TOPY[kd]
        en=it['en']; short=it.get('short')
        txt,sx,L,used=fit_sprite(rect,en,short,fnt,cap,inkx,top)
        composite_over(a.c,rect,L,GLOW)
        remark='font '+fnt
        if used: remark+='; short used (en too wide)'
        if sx<0.50: remark+='; heavily condensed'
        REPORT.append(dict(id=id,sprite=k,where='rect %s'%rect,en_used=txt,cap=cap,sx=round(sx,3),status='done',remark=remark))
    err=a.save()
    REPORT.append(dict(id=id,sprite=None,where='texture',en_used='',cap=None,sx=None,status='ok' if err<6 else 'check',remark='palette mean error %.2f'%err))
    print(id,'err',err)

# =======================================================================  SUBTITLE helpers
def parse_words(en):
    words=[]; state=False
    for tok in en.split():
        w=''; e=None
        for ch in tok:
            if ch=='*': state=not state
            else:
                if e is None: e=state
                w+=ch
        if w: words.append((w,bool(e)))
    return words

def lines_from_rows(words, rows):
    out=[]
    for idxs in rows:
        s=''; open_=False; cnt=0
        for i in idxs:
            w,e=words[i]
            if e:
                if not open_: s+=(' *' if cnt>0 else '*')+w; open_=True
                else: s+=' '+w
            else:
                if open_: s+='*'; open_=False
                s+=(' ' if cnt>0 else '')+w
            cnt+=1
        if open_: s+='*'
        out.append(s)
    return out

def get_lines(id, en, rows=None):
    if not rows: return en.split('\n')
    words=parse_words(en)
    if len(words)!=sum(len(r) for r in rows) or max(max(r) for r in rows)>=len(words):
        return en.split('\n')   # proofreader changed the text: fall back to their breaks
    return lines_from_rows(words, rows)

def render_sub_lines(lines, cap, sx, big=1.3, lead=1.30, fnt='serif', align='center', emb=0.022):
    M,bb,info=block_mask(lines,cap,sx,big=big,lead=lead,fnt=fnt,emb=emb,align=align)
    return M,bb,info

def draw_sub(W, H, lines, spec, en):
    x0,y0,x1,y1=spec['box']
    bw,bh=x1-x0,y1-y0
    sx=spec.get('sx',0.72); big=spec.get('big',1.3); lead=spec.get('lead',1.30)
    align=spec.get('align','center'); anchor=spec.get('anchor','center'); vanchor=spec.get('vanchor','middle')
    capmax=spec.get('capmax',90.0); capmin=spec.get('capmin',8.0)
    fnt=spec.get('fnt','serif')
    def fits(cap):
        M,bb,info=render_sub_lines(lines,cap,sx,big,lead,fnt,align)
        return M,bb,info,(bb[2]-bb[0]<=bw+0.5 and bb[3]-bb[1]<=bh+0.5)
    cap=capmax
    M,bb,info,ok=fits(cap)
    if not ok:
        lo,hi=capmin,cap
        for _ in range(18):
            mid=(lo+hi)/2
            _,_,_,o=fits(mid)
            if o: lo=mid
            else: hi=mid
        cap=lo
        M,bb,info,ok=fits(cap)
    iw,ih=bb[2]-bb[0],bb[3]-bb[1]
    if anchor=='left': ix=x0
    elif anchor=='right': ix=x1-iw
    else: ix=x0+(bw-iw)/2
    if vanchor=='top': iy=y0
    elif vanchor=='bottom': iy=y1-ih
    else: iy=y0+(bh-ih)/2
    C,bb2=place(M,bb,ix,iy,W,H)
    return C,dict(cap=round(cap,1),sx=round(sx,3),w=iw,h=ih,box=spec['box'],ink=(round(ix),round(iy),round(ix+iw),round(iy+ih)),ok=ok)

# ---- per-card layout specs for SUBTITLE_0..49 (box, alignment, position logic taken from the original)
SUB_SPEC={
 # id: box=(x0,y0,x1,y1) region, align(line align), anchor(block h-anchor), vanchor, capmax, optional rows
 0:  dict(box=(26,160,486,430), align='center', anchor='center', vanchor='middle'),
 1:  dict(box=(60,39,484,420), align='right', anchor='right', vanchor='middle', capmax=86, rows=[[0],[1]]),
 2:  dict(box=(270,29,476,424), align='right', anchor='right', vanchor='middle', capmax=86),
 3:  dict(box=(30,24,484,430), align='left', anchor='left', vanchor='middle', capmax=86, rows=[[0,1],[2,3,4],[5,6,7],[8,9]]),
 4:  dict(box=(30,29,486,244), align='center', anchor='center', vanchor='middle'),
 5:  dict(box=(24,18,488,428), align='center', anchor='center', vanchor='middle'),
 6:  dict(box=(80,176,486,432), align='center', anchor='center', vanchor='middle'),
 7:  dict(box=(170,37,478,424), align='right', anchor='right', vanchor='middle', capmax=86, rows=[[0],[1]]),
 8:  dict(box=(44,45,486,320), align='left', anchor='left', vanchor='middle', capmax=86, rows=[[0],[1]]),
 9:  dict(box=(38,37,486,420), align='left', anchor='left', vanchor='middle', capmax=86, rows=[[0],[1]]),
 10: dict(box=(150,37,478,416), align='right', anchor='right', vanchor='middle', capmax=86, rows=[[0,1],[2]]),
 11: dict(box=(34,132,482,426), align='left', anchor='left', vanchor='middle', capmax=86),
 12: dict(box=(104,34,488,420), align='center', anchor='center', vanchor='middle', capmax=86),
 13: dict(box=(30,36,486,426), align='center', anchor='center', vanchor='middle'),
 14: dict(box=(36,190,488,422), align='center', anchor='center', vanchor='middle', rows=[[0,1,2],[3,4],[5,6,7]]),
 15: dict(box=(30,42,486,424), align='right', anchor='right', vanchor='middle', capmax=86),
 16: dict(box=(34,100,486,430), align='center', anchor='center', vanchor='middle'),
 17: dict(box=(24,16,488,430), align='center', anchor='center', vanchor='middle'),
 18: dict(box=(30,21,484,420), align='center', anchor='center', vanchor='middle', capmax=86, rows=[[0,1,2],[3,4],[5,6,7],[8,9]]),
 19: dict(box=(40,226,486,426), align='center', anchor='center', vanchor='middle'),
 20: dict(box=(104,32,484,428), align='center', anchor='center', vanchor='middle'),
 21: dict(box=(26,156,486,424), align='left', anchor='left', vanchor='middle', capmax=86, rows=[[0],[1]]),
 22: dict(box=(41,45,486,420), align='left', anchor='left', vanchor='middle', capmax=86, rows=[[0,1],[2]]),
 23: dict(box=(24,134,488,250), align='center', anchor='center', vanchor='middle'),
 24: dict(box=(80,22,482,426), align='center', anchor='center', vanchor='middle', capmax=86, rows=[[0,1,2],[3,4],[5,6]]),
 25: dict(box=(30,32,486,420), align='center', anchor='center', vanchor='middle', capmax=86, rows=[[0,1],[2,3,4],[5,6,7],[8,9,10]]),
 26: dict(box=(22,34,486,288), align='center', anchor='center', vanchor='middle'),
 27: dict(box=(100,29,486,426), align='center', anchor='center', vanchor='middle', capmax=86, rows=[[0,1,2],[3,4,5],[6,7,8],[9,10],[11]]),
 28: dict(box=(17,24,492,426), align='center', anchor='center', vanchor='middle'),
 29: dict(box=(30,31,486,262), align='center', anchor='center', vanchor='middle', capmax=86, rows=[[0],[1],[2]]),
 30: dict(box=(34,41,486,426), align='center', anchor='center', vanchor='middle'),
 31: dict(box=(40,38,472,426), align='center', anchor='center', vanchor='middle', capmax=86, rows=[[0,1],[2]]),
 32: dict(box=(34,272,486,428), align='center', anchor='center', vanchor='middle'),
 33: dict(box=(30,132,470,312), align='center', anchor='center', vanchor='middle'),
 34: dict(box=(36,62,486,294), align='center', anchor='center', vanchor='middle'),
 35: dict(box=(30,142,486,426), align='center', anchor='center', vanchor='middle', capmax=86, rows=[[0,1],[2,3,4]]),
 36: dict(box=(34,37,486,426), align='center', anchor='center', vanchor='middle'),
 37: dict(box=(34,296,486,430), align='center', anchor='center', vanchor='middle'),
 38: dict(box=(26,37,488,426), align='center', anchor='center', vanchor='middle', capmax=86, rows=[[0,1],[2]]),
 39: dict(box=(36,47,488,422), align='left', anchor='left', vanchor='middle', capmax=86, rows=[[0,1,2],[3]]),
 40: dict(box=(24,32,488,426), align='center', anchor='center', vanchor='middle', capmax=86, rows=[[0,1],[2]]),
 41: dict(box=(30,42,486,426), align='center', anchor='center', vanchor='middle', capmax=86, rows=[[0,1],[2,3]]),
 42: dict(box=(26,58,488,420), align='center', anchor='center', vanchor='middle', capmax=86, rows=[[0,1,2],[3,4]]),
 43: dict(box=(45,44,486,426), align='center', anchor='center', vanchor='middle', capmax=86),
 44: dict(box=(34,38,488,426), align='center', anchor='center', vanchor='middle'),
 45: dict(box=(36,66,486,426), align='left', anchor='left', vanchor='middle', capmax=86, rows=[[0,1],[2]]),
 46: dict(box=(30,37,486,426), align='left', anchor='left', vanchor='middle', capmax=86, rows=[[0,1],[2]]),
 47: dict(box=(40,156,486,420), align='center', anchor='center', vanchor='middle', capmax=86),
 48: dict(box=(38,72,486,424), align='left', anchor='left', vanchor='middle', capmax=86),
 49: dict(box=(150,48,482,424), align='right', anchor='right', vanchor='middle', capmax=86, rows=[[0,1],[2]]),
}

def build_sub_title(id):
    num=int(id.split('_')[1])
    a=art.Art(id); W,H=a.t.w,a.t.h
    en=UI[id][0]['en']
    spec=SUB_SPEC[num]
    lines=get_lines(id,en,spec.get('rows'))
    C,info=draw_sub(W,H,lines,spec,en)
    gray_export(a,C)
    status='ok' if info['cap']>=24 and info['ok'] else 'check'
    REPORT.append(dict(id=id,sprite=None,where='512x448 card',en_used=' / '.join(lines),cap=info['cap'],sx=info['sx'],status=status,remark='lines=%d ink=%s box=%s'%(len(lines),info['ink'],info['box'])))
    print(id,'cap',info['cap'],'sx',info['sx'],'ink',info['ink'],'ok',info['ok'],lines)

# ---- horizontal episode number cards 50-69
def build_sub_ep():
    ids=[f'SUBTITLE_{i}' for i in range(50,70) if f'SUBTITLE_{i}' in UI]
    items=[(id,UI[id][0]['en']) for id in ids]
    # shared cap & sx: fit the tightest card (160x60, "EPISODE 9") inside 2px side margins
    sx=0.58; cap=50.0; lo,hi=10.0,54.0
    for _ in range(20):
        mid=(lo+hi)/2
        ok=True
        for id,en in items:
            if int(id.split('_')[1])<60:
                M,bb,_=block_mask([en],mid,sx,big=1.0,lead=1.0,fnt='serif',emb=0.022,align='center')
                if bb[2]-bb[0]>160-4: ok=False
        if ok: lo=mid
        else: hi=mid
    cap=lo
    for id,en in items:
        a=art.Art(id); W,H=a.t.w,a.t.h
        M,bb,info=block_mask([en],cap,sx,big=1.0,lead=1.0,fnt='serif',emb=0.022,align='center')
        iw,ih=bb[2]-bb[0],bb[3]-bb[1]
        C,_=place(M,bb,(W-iw)/2,(H-ih)/2,W,H)
        gray_export(a,C)
        REPORT.append(dict(id=id,sprite=None,where='%dx%d card'%(W,H),en_used=en,cap=round(cap,2),sx=sx,status='ok',remark='horizontal episode card, shared cap/sx'))
        print(id,'cap %.2f'%cap,'sx',sx,'ink',round(iw),'x',round(ih),en)

# ---- vertical episode cards 70-89 (rotated 90 deg clockwise, same for all 20)
def build_sub_epv():
    ids=[f'SUBTITLE_{i}' for i in range(70,90) if f'SUBTITLE_{i}' in UI]
    sx=0.58
    # shared cap: fit tightest (60x160 cards, length 160-6, thickness 60-6)
    def rot_mask(en,cap,W,H):
        # render horizontally with width H (length after rotation), height W (thickness after rotation)
        M,bb,info=block_mask([en],cap,sx,big=1.0,lead=1.0,fnt='serif',emb=0.022,align='center')
        iw,ih=bb[2]-bb[0],bb[3]-bb[1]
        C,_=place(M,bb,(H-iw)/2,(W-ih)/2,H,W)
        return C,iw,ih
    lo,hi=10.0,54.0
    for _ in range(20):
        mid=(lo+hi)/2; ok=True
        for id in ids:
            en=UI[id][0]['en']; a=INV[id]
            C,iw,ih=rot_mask(en,mid,a['w'],a['h'])
            if iw>a['h']-4 or ih>a['w']-4: ok=False
        if ok: lo=mid
        else: hi=mid
    cap=lo
    for id in ids:
        ai=art.Art(id); W,H=ai.t.w,ai.t.h   # W=60, H=160/210
        en=UI[id][0]['en']
        C,iw,ih=rot_mask(en,cap,W,H)
        R=np.rot90(C,-1)                    # 90 deg clockwise: reads top -> bottom, letter tops to the right
        assert R.shape==(H,W)
        gray_export(ai,R)
        REPORT.append(dict(id=id,sprite=None,where='%dx%d card'%(W,H),en_used=en,cap=round(cap,2),sx=sx,status='ok',remark='vertical episode card, rotated 90deg CW, shared cap/sx'))
        print(id,'cap %.2f'%cap,'sx',sx,'len',round(iw),'thick',round(ih),en)

# ---- day labels 100-102 (preceded by separately drawn digits: keep the original left edge)
def build_sub_day():
    ids=[f'SUBTITLE_{i}' for i in (100,101,102) if f'SUBTITLE_{i}' in UI]
    sxmin=0.56
    def fit(id,cap,sx):
        a=art.Art(id); W,H=a.t.w,a.t.h
        al=a.orig[...,3]; xs=np.where((al>32).any(0))[0]; ys=np.where((al>32).any(1))[0]
        left=int(xs[0]); cy=(ys[0]+ys[-1]+1)/2
        en=UI[id][0]['en']
        M,bb,info=block_mask([en],cap,sx,big=1.0,lead=1.0,fnt='serif',emb=0.022,align='left')
        iw,ih=bb[2]-bb[0],bb[3]-bb[1]
        return (a,W,H,en,left,cy,M,bb,iw,ih,'ok' if (iw<=W-2-left and ih<=H-3) else 'no')
    # one shared cap height for the set: fit tightest member at minimum sx
    lo,hi=8.0,60.0
    for _ in range(22):
        mid=(lo+hi)/2; ok=all(fit(id,mid,sxmin)[-1]=='ok' for id in ids)
        if ok: lo=mid
        else: hi=mid
    cap=lo
    for id in ids:
        a,W,H,en,left,cy,M,bb,iw,ih,_=fit(id,cap,sxmin)
        # condense no more than needed for this member at the shared cap (never above 0.72)
        lo2,hi2=sxmin,0.72
        if fit(id,cap,0.72)[-1]=='ok': sx=0.72
        else:
            for _ in range(18):
                mid=(lo2+hi2)/2
                if fit(id,cap,mid)[-1]=='ok': lo2=mid
                else: hi2=mid
            sx=lo2
        a,W,H,en,left,cy,M,bb,iw,ih,_=fit(id,cap,sx)
        x=left; y=cy-ih/2
        C,_=place(M,bb,x,y,W,H)
        alpha_export(a,C)
        REPORT.append(dict(id=id,sprite=None,where='%dx%d card'%(W,H),en_used=en,cap=round(cap,1),sx=round(sx,3),status='ok' if cap>=10 else 'check',remark='left ink edge kept at original x=%d; shared cap over 100-102'%left))
        print(id,'cap %.1f'%cap,'sx %.3f'%sx,'ink w',round(iw),'h',round(ih),'at x',left,'y',round(y,1),en)

# =======================================================================  main
if __name__=='__main__':
    args=sys.argv[1:]
    want=set(args)
    staff_ids=[x['id'] for x in INV.values() if x['group']=='GAME/STAFF' and x['id'] in UI]
    staff_ids=sorted(staff_ids,key=lambda s:int(s.split('_')[1]))
    def sel(tag): return (not want) or (tag in want)
    if sel('STAFF'):
        for id in staff_ids:
            if want & set(staff_ids) and id not in want: continue
            build_staff(id)
    if sel('SUB0') or sel('SUB'):
        for i in range(50):
            id=f'SUBTITLE_{i}'
            if id not in UI: continue
            if want & {f'SUBTITLE_{i}' for i in range(50)} and id not in want: continue
            build_sub_title(id)
    if sel('SUBH') or sel('SUB'):
        build_sub_ep()
    if sel('SUBV') or sel('SUB'):
        build_sub_epv()
    if sel('SUBD') or sel('SUB'):
        build_sub_day()
    # merge report with previous runs when partial
    rp=os.path.join(HERE,'report.json')
    old=[]
    if want and os.path.exists(rp):
        try: old=json.load(open(rp,encoding='utf-8'))
        except Exception: old=[]
    newids={(r['id'],r.get('sprite')) for r in REPORT}
    merged=[r for r in old if (r['id'],r.get('sprite')) not in newids]+REPORT
    order={id:k for k,id in enumerate([x['id'] for x in INV.values()])}
    merged.sort(key=lambda r:(order.get(r['id'],9999), -1 if r.get('sprite') is None else r['sprite']))
    json.dump(merged,open(rp,'w',encoding='utf-8'),ensure_ascii=False,indent=1)
