"""ledge.py TAG.. : at each armpit's height, the chest's depth (front to back) in rows 2 mm apart, at 60-85% of the chest's width; prints the largest step"""
import sys, json, numpy as np
from pathlib import Path
from dev_paths import WORK as S
def body(tag,c):
    b=(S/'ab'/tag/c/'model.glb').read_bytes(); n=int.from_bytes(b[12:16],'little'); d=json.loads(b[20:20+n]); bin_=b[28+n:]
    best=None
    for m in d['meshes']:
        for pr in m['primitives']:
            a=d['accessors'][pr['attributes']['POSITION']]
            if best is None or a['count']>best['count']: best=a
    v=d['bufferViews'][best['bufferView']]; o=v.get('byteOffset',0)+best.get('byteOffset',0); s=v.get('byteStride',12)
    return np.ndarray((best['count'],3),'<f4',bin_,o,(s,4)).astype(float)
import os
for c in [x for x in ('person','sample','walker','woman','police','doctor','mannequin','bhasuraka','shashaka') if all((S/'ab'/t/x/'model.glb').exists() for t in sys.argv[1:])]:
    out=[]
    for tag in sys.argv[1:]:
        v=body(tag,c); H=v[:,1].max()
        # armpit: highest level where the body's cross-section is in three runs across (z of glb = across)
        zs=np.arange(.5*H,.85*H,.002); pit=None
        for y in zs[::-1]:
            r=np.sort(v[np.abs(v[:,1]-y)<.004][:,2]); g=np.diff(r)
            if (g>.012).sum()>=2: pit=y; edge=min(abs(r[:-1][g>.012]).min(),abs(r[1:][g>.012]).min()); break
        if pit is None: out.append('none'); continue
        best=(0,)
        for q in (.3,.6,.75,.85):
            for sgn in (-1,1):
                d=[]
                for y in np.arange(pit-.03,pit+.03,.003):
                    k=(np.abs(v[:,1]-y)<.004)&(np.abs(v[:,2]-sgn*q*edge)<.006); d.append(v[k][:,0].max()-v[k][:,0].min() if k.sum()>3 else np.nan)
                d=np.array(d); e=np.abs(d[2:]-d[:-2]); k=int(np.nanargmax(e)); best=max(best,(e[k],q*sgn,round((k+1)*3-30),*np.round(d[max(k-1,0):k+5]*1000)))
        out.append(f'{tag}: pit {pit:.3f} step {best[0]*1000:.1f} mm at {best[1:3]} {[int(x) if x==x else None for x in best[3:]]}')
    print(c,'\n   '+'\n   '.join(out))
