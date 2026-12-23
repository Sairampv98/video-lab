# score.py MODEL.glb CHAR OUT_DIR : turns a generated model (any yaw) to face +x like sheet3d's, then scores it with match_views over the 9 pictures
import sys,subprocess as sp,json
import numpy as np, trimesh
from PIL import Image
from pathlib import Path
src,ch,out=sys.argv[1],sys.argv[2],Path(sys.argv[3]); out.mkdir(parents=True,exist_ok=True); G=Path(__file__).parent
sc=trimesh.load(src)
if 'triposr' in src: sc.apply_transform(np.array([[1,0,0,0],[0,0,1,0],[0,-1,0,0],[0,0,0,1.]]))   # TripoSR is z-up
P=np.asarray(sc.dump(concatenate=True).vertices if isinstance(sc,trimesh.Scene) else sc.vertices)
F=sc.dump(concatenate=True).faces if isinstance(sc,trimesh.Scene) else sc.faces
rng=np.random.default_rng(0); t=P[F]; ar=np.linalg.norm(np.cross(t[:,1]-t[:,0],t[:,2]-t[:,0]),axis=1); i=rng.choice(len(F),90000,p=ar/ar.sum()); u=rng.random((90000,2)); f=u.sum(1)>1; u[f]=1-u[f]
Q=t[i,0]+u[:,:1]*(t[i,1]-t[i,0])+u[:,1:]*(t[i,2]-t[i,0])
def frame(m,n=96):
    ys,xs=np.where(m); m=m[ys.min():ys.max()+1,xs.min():xs.max()+1]; k=n/max(m.shape); a=Image.fromarray((m*255).astype(np.uint8)).resize((max(1,round(m.shape[1]*k)),max(1,round(m.shape[0]*k)))); o=np.zeros((n,n),bool); b=np.asarray(a)>90; y,x=(n-b.shape[0])//2,(n-b.shape[1])//2; o[y:y+b.shape[0],x:x+b.shape[1]]=b; return o
pics={v:frame(np.asarray(Image.open(G/'in'/f'{ch}_{v}.png'))[...,3]>128) for v in ('front','left','a45','a-45')}
from scipy import ndimage as ni
def sil(q,az):   # q faces +x, y up; camera at azimuth az (degrees, front=0)
    a=np.radians(az); right=np.array([-np.sin(a),0,-np.cos(a)]); x=q@right; y=q[:,1]; s=88/max(np.ptp(x),np.ptp(y)); g=np.zeros((96,96),bool); g[(92-(y-y.min())*s).astype(int).clip(0,95),(4+(x-x.min())*s).astype(int).clip(0,95)]=1; return frame(ni.binary_closing(np.pad(g,4),iterations=2))
iou=lambda a,b:(a&b).sum()/(a|b).sum()
def rot(d): a=np.radians(d); return np.array([[np.cos(a),0,np.sin(a)],[0,1,0],[-np.sin(a),0,np.cos(a)]])
def val(d):
    q=Q@rot(d).T; return max(np.mean([iou(sil(q,s*az),pics[v]) for v,az in (('front',0),('left',90),('a45',45),('a-45',-45))]) for s in (1,))
c=[(val(d),d) for d in range(0,360,15)]; b=max(c)[1]; b=max((val(d),d) for d in range(b-12,b+13,3))
print(Path(src).stem,'YAW',b[1],'quick',round(b[0],3),'runner-up',sorted(c)[-3:])

from trimesh.visual.material import PBRMaterial
for me in (sc.geometry.values() if isinstance(sc,trimesh.Scene) else [sc]):
    if me.visual.kind=='vertex':   # glTF vertex colours are linear; the generators write sRGB
        c=np.asarray(me.visual.vertex_colors)[:,:3]/255.; c=np.where(c>0.04045,((c+0.055)/1.055)**2.4,c/12.92)
        me.visual.vertex_colors=np.c_[np.round(c*255),np.full(len(c),255)].astype(np.uint8)
for tag,d in (('',0),('_r',180)):
    k=sc.copy(); M=np.eye(4); M[:3,:3]=rot(b[1]+d); k.apply_transform(M); g=str(out/(Path(src).stem+tag+'.glb')); k.export(g)
    import json,struct
    B=open(g,'rb').read(); n=struct.unpack('<I',B[12:16])[0]; J=json.loads(B[20:20+n]); rest=B[20+n:]
    if any('COLOR_0' in p['attributes'] for m in J['meshes'] for p in m['primitives']):
        J['materials']=[{'pbrMetallicRoughness':{'baseColorFactor':[1,1,1,1],'metallicFactor':0,'roughnessFactor':0.8},'doubleSided':True}]
        for m in J['meshes']:
            for p in m['primitives']: p['material']=0
        q=json.dumps(J).encode(); q+=b' '*(-len(q)%4); open(g,'wb').write(struct.pack('<4sII',b'glTF',2,20+len(q)+len(rest))+struct.pack('<I4s',len(q),b'JSON')+q+rest)
