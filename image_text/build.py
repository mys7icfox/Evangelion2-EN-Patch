"""Build the full English ISO (English beta + translated images) from your own discs.

  python image_text/build.py <original_japanese.iso> <english_beta.iso> <output.iso>

1. extracts the small game files of both discs to image_text/jp and image_text/en
2. redraws every texture listed in inv.json (art/*, wording from tr/*.json) into image_text/out/tex
3. writes the textures and the text fixes (tr/left.json, tr/code.json, tr/revise.json) into a copy of the beta

Neither input is changed. Needs Windows (its fonts), Python 3 and: pip install numpy pillow opencv-python
"""
import sys,os,subprocess
H=os.path.dirname(os.path.abspath(__file__));sys.path.insert(0,os.path.join(H,'..','py_scripts'))
import iso_patch
STEPS=['telops','cards/make','menus/make','battle/make','status/make','signs/make','signs/fix','signs/fix2','signs/fix3']
def extract(iso,out):
    with open(iso,'rb') as f:
        for p,(l,n,_) in iso_patch.scan(f).items():
            if n>50_000_000 or any(k in p for k in('/SOUND','/STREAM','/VOICE')): continue
            q=os.path.join(H,out,p.lstrip('/'));os.makedirs(os.path.dirname(q),exist_ok=True)
            f.seek(l*2048);open(q,'wb').write(f.read(n))
def main(jp,beta,out):
    jp,beta,out=map(os.path.abspath,(jp,beta,out))
    if out in (jp,beta): sys.exit('The output must be a new file.')
    extract(jp,'jp');extract(beta,'en');env=dict(os.environ,PYTHONUTF8='1')
    os.makedirs(os.path.join(H,'out','tex'),exist_ok=True)
    for s in STEPS:
        print('==',s,flush=True);p=os.path.join(H,'art',s+'.py');subprocess.run([sys.executable,p],cwd=os.path.dirname(p),env=env,check=True)
    subprocess.run([sys.executable,os.path.join(H,'build_iso.py'),beta,out,'--fresh'],env=env,check=True)
if __name__=='__main__':
    if len(sys.argv)!=4: sys.exit(__doc__)
    main(*sys.argv[1:])
