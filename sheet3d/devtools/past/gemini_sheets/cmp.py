import os
import subprocess as sp,re,sys,numpy as np
from pathlib import Path
from PIL import Image,ImageDraw
from concurrent.futures import ThreadPoolExecutor
O=Path(os.environ['SHEETS_OUT']); EX=str(Path(__file__).resolve().parents[4]/'sheet3d/bin/windows/sheet3d.exe'); MV=str(Path(__file__).resolve().parents[4]/'studio/tools/model_views.mjs')
S={'goblin':(['front','back','left','right','a45','a-45'],['--character','--kind','biped','--height','1.2']),'beast':(['front','back','left','a45','a-45'],['--character','--kind','quadruped','--height','1.3']),'chest':(['front','back','left','top'],['--prop','--height','0.55'])}
F=lambda m,s,v:next(iter((O/m/s).glob(v+'.*')),None)
def mask(p):
    a=np.asarray(Image.open(p).convert('RGB')).astype(int); m=a.min(2)<235; ys,xs=np.where(m)
    e=np.r_[a[:8].reshape(-1,3),a[-8:].reshape(-1,3),a[:,:8].reshape(-1,3),a[:,-8:].reshape(-1,3)]
    return m[ys.min():ys.max()+1,xs.min():xs.max()+1],100*(e.min(1)>=250).mean(),(ys.max()-ys.min()+1)/a.shape[0],a.shape[:2]
def iou(a,b):
    f=lambda x:np.asarray(Image.fromarray(x).resize((300,400)))>0
    a,b=f(a),f(b); return 100*(a&b).sum()/(a|b).sum()
def build(ms):
    m,s=ms; vs,opt=S[s]; a=[]
    for v in vs:
        p=F(m,s,v)
        if p: a+=['--angled',f'{p}:{v[1:]}'] if v[0]=='a' else ['--'+v,str(p)]
    d=O/m/f'{s}_out'; r=sp.run([EX,'build']+opt+['--detail','1']+a+['--out',str(d)],capture_output=True,text=True,timeout=150)
    if r.returncode: return ms,'BUILD FAILED '+(r.stdout+r.stderr)[-200:]
    sp.run(['node',MV,str(d/'model.glb'),'--out',str(O/f'm_{m}_{s}.png')],capture_output=True)
    return ms,[l.strip()[:210] for l in (d/'report.txt').read_text(encoding='utf-8').splitlines() if re.search(r'%|sideways|colour only|mirror|differ|agree|WARN',l)][:9]
with ThreadPoolExecutor(4) as e: R=dict(e.map(build,[(m,s) for m in('nb3','lite') for s in S]))
for s,(vs,_) in S.items():
    for m in('nb3','lite'):
        q={v:mask(F(m,s,v)) for v in vs if F(m,s,v)}; print(f'== {s} {m}: size',q['front'][3],'white edge % ',{v:round(x[1]) for v,x in q.items()},'height share',{v:round(x[2],2) for v,x in q.items()})
        if 'back' in q: print('   front/back outline match %.0f%%'%iou(q['front'][0],q['back'][0][:,::-1]),'| left/right %.0f%%'%iou(q['left'][0],q['right'][0][:,::-1]) if 'right' in q else '')
        print('   sheet3d:',R[m,s])
for s,(vs,_) in S.items():
    im=Image.new('RGB',(len(vs)*260+520,540),'white'); d=ImageDraw.Draw(im)
    for r,m in enumerate(('nb3','lite')):
        for c,v in enumerate(vs):
            p=F(m,s,v)
            if p: im.paste(Image.open(p).convert('RGB').resize((256,256)),(c*260,r*270+12))
            d.text((c*260+4,r*270),f'{m} {v}',fill='red')
        p=O/f'm_{m}_{s}.png'
        if p.exists(): g=Image.open(p).convert('RGB').crop((400,0,1200,800)); im.paste(g.resize((512,256*2)).crop((0,0,512,256)),(len(vs)*260+4,r*270+12))
    im.save(O/f'cmp_{s}.png')
im=Image.new('RGB',(1040,530),'white')
for r,m in enumerate(('nb3','lite')):
    if F(m,'plan','front'): im.paste(Image.open(F(m,'plan','front')).convert('RGB').resize((512,512)),(r*520,12)); ImageDraw.Draw(im).text((r*520,0),m,fill='red')
im.save(O/'cmp_plan.png')
