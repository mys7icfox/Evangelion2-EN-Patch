from pathlib import Path as _P;EV=next(p for p in _P(__file__).resolve().parents if p.name=='image_text').as_posix()+'/'
import sys, json, numpy as np
sys.path.insert(0,EV+'lib'); sys.path.insert(0,EV+'art/cards')
import render, art
ui={x['id']:x['items'] for x in json.load(open(EV+'tr/ui.json',encoding='utf-8'))}

# classification: True = role heading (sans), False = name (serif)
# keyed by (id, sprite)
SANS={
 ('STAFF_0',1):'role',   # title heading Neon Genesis Evangelion 2
 ('STAFF_0',2):'role',   # GAINAX (company)
 ('STAFF_2',1):'name',   # Kensuke's Father (character name)
 ('STAFF_2',9):'name',   # Toji's Sister
 ('STAFF_4',1):'role',   # Intelligence Agent
 ('STAFF_4',3):'role',   # Clerk
 ('STAFF_4',5):'role',   # Male Operator
 ('STAFF_4',7):'role',   # Female Operator
 ('STAFF_5',11):'role',  # Alfa System (company)
 ('STAFF_8',3):'name',   # Ryuichi Saito
 ('STAFF_8',8):'role',   # Charatex (company)
 ('STAFF_8',9):'role',   # These Days (company)
 ('STAFF_9',5):'role',   # Studio D.O.A.
 ('STAFF_9',6):'role',   # Audio Tanaka
 ('STAFF_10',5):'role',  # Bandai Co., Ltd.
 ('STAFF_10',6):'role',  # Original Work
 ('STAFF_10',7):'role',  # Cast
 ('STAFF_10',8):'role',  # Staff
 ('STAFF_10',9):'role',  # Production Coordinator
 ('STAFF_10',10):'role', # Chief Producer
 ('STAFF_11',1):'role',('STAFF_11',2):'role',('STAFF_11',3):'role',('STAFF_11',4):'role',('STAFF_11',5):'role',
 ('STAFF_11',6):'role',('STAFF_11',7):'role',('STAFF_11',8):'role',('STAFF_11',9):'role',('STAFF_11',10):'role',
 ('STAFF_12',1):'role',('STAFF_12',2):'role',('STAFF_12',3):'role',('STAFF_12',4):'role',('STAFF_12',5):'role',
 ('STAFF_12',6):'role',('STAFF_12',7):'role',('STAFF_12',8):'role',('STAFF_12',9):'role',
 ('STAFF_12',10):'name', # Ken Matsumoto
 ('STAFF_15',1):'role',  # Special Thanks
 ('STAFF_15',2):'name',('STAFF_15',3):'name',
}
def kind(id,sp):
    return SANS.get((id,sp),'name')
if __name__=='__main__':
    rows=[]
    for id,items in ui.items():
        if not id.startswith('STAFF_'): continue
        a=art.Art(id); t=a.t
        p=t.clut[t.idx]; al=np.minimum(p[...,3].astype(int)*2,255); rgb=p[...,:3].astype(int)
        for it in items:
            k=it['sprite']
            if (id,k) not in SANS and id in ('STAFF_0','STAFF_1','STAFF_2','STAFF_3','STAFF_4'): pass
            x,y,w,h=a.sprites[k]
            sub=al[y:y+h,x:x+w]; sr=rgb[y:y+h,x:x+w]
            core=(sub>200)&(sr[...,0]>200)
            xx=np.where(core.any(0))[0]; yy=np.where(core.any(1))[0]
            rows.append((id,k,kind(id,k),it['en'],w,h,int(xx[0]),int(xx[-1]),int(yy[0]),int(yy[-1])))
    for kindname,fnt in (('name','serif'),('role','sans')):
        print('==',kindname,fnt)
        rs=[r for r in rows if r[2]==kindname]
        for cap in (20,19,18,17,16,15):
            worst=None
            for r in rs:
                id,k,_,en,w,h,x0,x1,y0,y1=r
                avail=w-1-max(1,x0)  # from ink start to right margin 1
                ww=render.width(en,cap,.72,fnt,0)
                # required sx to fit
                sx_need=cap/.72*render.width(en,cap,.72,fnt,0)  # placeholder
                sx_need=.72*avail/ww if ww>0 else 9
                if worst is None or sx_need<worst[0]: worst=(sx_need,id,k,en,w,avail,ww)
            print(f' cap{cap}: worst sx_need={worst[0]:.2f} {worst[1]} s{worst[2]} {worst[3]!r} rectw={worst[4]} avail={worst[5]} w@.72={worst[6]:.1f}')
        # list all items sorted by sx need at cap 18
        for cap in (18,):
            arr=[]
            for r in rs:
                id,k,_,en,w,h,x0,x1,y0,y1=r
                avail=w-1-x0
                ww=render.width(en,cap,.72,fnt,0)
                arr.append((.72*avail/ww if ww>0 else 9,id,k,en,w,x0,avail))
            arr.sort()
            print(' tightest at cap18:')
            for z in arr[:12]:
                print(f'   sxneed {z[0]:.2f} {z[1]} s{z[2]} {z[3]!r} rectw={z[4]} x0={z[5]} avail={z[6]}')
