"""relief.py TAG CHAR ZLO ZHI GENTAG : does the fine relief of a generated model (ab/GENTAG, say trellis8) match the true one better than the build's?
Relief: the distance from the body's axis less a smooth copy of it, between two heights in metres. Picture ab/TAG/CHAR/relief.png, front in the
middle of both edges: truth, build, generated, one under the other."""
import sys; import numpy as np, true_distance as T
from scipy.spatial import cKDTree; from scipy.ndimage import gaussian_filter as GF; from PIL import Image
tag,c,z0,z1,gen=sys.argv[1],sys.argv[2],float(sys.argv[3]),float(sys.argv[4]),sys.argv[5]; name,H=T.WHO[c]
L=lambda t:T.load(T.REPO/f"dl/sheet3d_tests/tools/ab/{t}/{c}/model.glb")
p,f,k=T.load(T.SRC/f"{name}.glb",50); p=np.c_[p[:,2],p[:,1],-p[:,0]]; p*=H/np.ptp(p[:,1]); m,g,mk=L(tag); t,tf,_=L(gen)
q,qt=T.sample(m,g,900000,2); A=cKDTree(q); r=np.random.default_rng(3)
def fit(p,f):
    p=p+(m.max(0)+m.min(0))/2-(p.max(0)+p.min(0))/2; s,st=T.sample(p,f,900000)
    for _ in range(15):
        x=s[r.choice(len(s),20000)]; d,i=A.query(x); o=d<np.quantile(d,.8); s=s+np.median(q[i[o]]-x[o],axis=0)
    return s,st
def rad(v,arm):
    ok=(v[:,1]>z0-.05)&(v[:,1]<z1+.05)&(abs(v[:,2])<.235)&~arm; v=v[ok]; th=np.degrees(np.arctan2(-v[:,2],v[:,0]+.03))%360; R=np.hypot(v[:,0]+.03,v[:,2]); nz=int((z1-z0)/.004); G=np.full((nz,180),np.nan); a=(th/2).astype(int)%180; j=((v[:,1]-z0)/.004).astype(int); o=(j>=0)&(j<nz); np.fmax.at(G,(j[o],a[o]),R[o]); return G
s,st=fit(p,f); a=rad(s,np.isin(k[f[st,0]],(1,2))); b=rad(q,np.isin(mk[g[qt,0]],(1,2))); u,ut=fit(t,tf); e=rad(u,np.zeros(len(u),bool))
def fill(G):
    G=G.copy(); w=np.isfinite(G); x=np.where(w,G,0); n=GF(w.astype(float),1.5,mode=('nearest','wrap')); y=GF(x,1.5,mode=('nearest','wrap'))/np.maximum(n,1e-6); G[~w]=y[~w]; return G
a,b,e=map(fill,(a,b,e)); det=lambda G:G-GF(G,(10,8),mode=('nearest','wrap'))
da,db,de=(det(x)*1000 for x in (a,b,e)); ok=(abs(da)<25)&(abs(de)<25)&(abs(db)<25)
print(c,gen,'relief rms mm: truth %.1f build %.1f generated %.1f'%tuple(np.sqrt((x[ok]**2).mean()) for x in (da,db,de)),' like the truth: build %.2f generated %.2f'%(np.corrcoef(da[ok],db[ok])[0,1],np.corrcoef(da[ok],de[ok])[0,1]))
for w in (0,.5,1): print('  error of the relief with %.1f of the generated one: %.2f mm'%(w,np.sqrt(((da-db-w*(de-db))[ok]**2).mean())))
im=np.concatenate([np.clip(128+x[::-1]*9,0,255) for x in (da,db,de)]).astype(np.uint8); Image.fromarray(im).resize((1260,im.shape[0]*6),0).save(T.REPO/f'dl/sheet3d_tests/tools/ab/{tag}/{c}/relief.png')
