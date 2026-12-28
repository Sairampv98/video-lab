"""Puts the astra hand mesh in place of a sheet3d character's built hands (own test, local).
python astra_on_character.py CHARACTER.glb hand-v6.glb OUT.glb     the hand is scaled, posed to the old finger joints, skinned to the character's own bones"""
import io,json,struct,sys,numpy as np; sys.path.insert(0,'scripts'); import hand_export as hx
from scipy.spatial import cKDTree
CT={5126:np.float32,5123:np.uint16,5125:np.uint32,5121:np.uint8}; NC={'SCALAR':1,'VEC2':2,'VEC3':3,'VEC4':4,'MAT4':16}
class Glb:
    def __init__(s,p):
        b=open(p,'rb').read(); L=struct.unpack('<I',b[12:16])[0]; s.j=json.loads(b[20:20+L]); s.b=bytearray(b[28+L:])
    def get(s,i):
        a=s.j['accessors'][i]; v=s.j['bufferViews'][a['bufferView']]; return np.frombuffer(bytes(s.b),CT[a['componentType']],a['count']*NC[a['type']],v.get('byteOffset',0)+a.get('byteOffset',0)).reshape(-1,NC[a['type']])
    def add(s,a,kind):
        while len(s.b)%4: s.b.append(0)
        s.j['bufferViews'].append(dict(buffer=0,byteOffset=len(s.b),byteLength=a.nbytes)); s.b+=a.tobytes()
        d=dict(bufferView=len(s.j['bufferViews'])-1,componentType={np.dtype(v):k for k,v in CT.items()}[a.dtype],count=len(a),type=kind)
        if kind=='VEC3': d['min'],d['max']=a.min(0).tolist(),a.max(0).tolist()
        s.j['accessors'].append(d); return len(s.j['accessors'])-1
    def save(s,p):
        while len(s.b)%4: s.b.append(0)
        s.j['buffers']=[dict(byteLength=len(s.b))]; t=json.dumps(s.j).encode(); t+=b' '*(-len(t)%4)
        open(p,'wb').write(struct.pack('<III',0x46546C67,2,28+len(t)+len(s.b))+struct.pack('<II',len(t),0x4E4F534A)+t+struct.pack('<II',len(s.b),0x4E4942)+bytes(s.b))
C,A=Glb(sys.argv[1]),Glb(sys.argv[2])
def binds(g):
    k=g.j['skins'][0]; return [g.j['nodes'][n]['name'] for n in k['joints']],np.stack([np.linalg.inv(m.reshape(4,4).T) for m in g.get(k['inverseBindMatrices'])])
cn,CB=binds(C); an,AB=binds(A); F=('thumb','index','middle','ring','pinky')
def fr(y,x): y=y/np.linalg.norm(y); x=x-y*(x@y); x/=np.linalg.norm(x); return np.stack([x,y,np.cross(x,y)],1)
pr=A.j['meshes'][0]['primitives'][0]; at=pr['attributes']; P,N,J,W,T=(A.get(at['POSITION']),A.get(at['NORMAL']),A.get(at['JOINTS_0']),A.get(at['WEIGHTS_0']),A.get(pr['indices']).reshape(-1,3))
WF=np.zeros((len(P),17)); np.put_along_axis(WF,J.astype(int),W,1)
for s in 'rl':
    mir=np.diag([1,1,1.]) if s=='r' else np.diag([-1,1,1.])           # the astra hand is a right one
    a=lambda n:mir@AB[an.index(n)][:3,3]; c=lambda n:CB[cn.index(n)][:3,3]
    aw,cw=a('hand_r'),c(f'hand_{s}'); AF={(f,k):a(f'{f}_0{k}_r') for f in F for k in(1,2,3)}; CF={(f,k):c(f'{f}_{k}_{s}') for f in F for k in(1,2,3)}
    Ha,Hc=fr(AF['middle',1]-aw,AF['pinky',1]-AF['index',1]),fr(CF['middle',1]-cw,CF['pinky',1]-CF['index',1]); Q=Hc@Ha.T
    tip=(mir@(P[WF[:,an.index('middle_03_r')]>.5].T)).T; L=np.linalg.norm(tip-aw,axis=1).max(); hgt=1.70; k=.108*hgt/L; print(s,'astra hand mm',round(L*1000),'scale',round(k,3))
    Pm,Nm=P@mir.T,N@mir.T; V=(Pm-aw)@Q.T*k+cw; NN=Nm@Q.T
    B=[None]*17; B[an.index('hand_r')]=cn.index(f'hand_{s}'); B[an.index('lowerarm_r')]=cn.index(f'arm_2_{s}')
    for f in F:
        up_=CB[cn.index(f'hand_{s}')]
        for i in(1,2,3):
            m=AB[an.index(f'{f}_0{i}_r')]; X=np.eye(4); X[:3,:3]=Q@mir@m[:3,:3]@mir; X[:3,3]=Q@(mir@m[:3,3]-aw)*k+cw; ci=cn.index(f'{f}_{i}_{s}'); B[an.index(f'{f}_0{i}_r')]=ci
            l=np.linalg.inv(up_)@X; n=C.j['nodes'][C.j['skins'][0]['joints'][ci]]; n.pop('matrix',None); n['translation']=l[:3,3].tolist(); n['rotation']=[float(v) for v in hx.quat(l[:3,:3])]; n.pop('scale',None); CB[ci]=X; up_=X
    if s=='r':
        pose={'bones':[f'{f}_{i}_r' for f in F for i in(1,2,3)],'anims':{}}; Rh=CB[cn.index('hand_r')][:3,:3].T@Q@AB[an.index('hand_r')][:3,:3]
        for ai,name in enumerate(hx.ACTIONS,1):
            pb=open(f'work/poses-v6-a{ai}.bin','rb').read(); off=0; rows=[]
            for t in range(96):
                bb,oo,off=hx.read_pose(pb,off); g=hx.bones(bb,oo); row=[]
                for f in F:
                    pr_=g[0][:3,:3]
                    for i in(1,2,3):
                        me=g[an.index(f'{f}_0{i}_r')][:3,:3]; l=pr_.T@me; l=Rh@l if i==1 else l; row.append([float(v) for v in hx.quat(l)]); pr_=me
                rows.append(row)
            pose['anims'][name]=rows
        json.dump(pose,open(sys.argv[3]+'.json','w'))
    axis=cw-c(f'arm_2_{s}'); axis/=np.linalg.norm(axis); up=(V-cw)@axis
    mesh=next(m for m in C.j['meshes'] if m['name']==f'hand_{s}'); q=mesh['primitives'][0]; OP=C.get(q['attributes']['POSITION']); OC=C.get(q['attributes']['COLOR_0'])[:,:3].astype(float); OC=np.median(OC/(1 if OC.max()<=1 else 65535 if OC.max()>255 else 255),0); print(' colour',OC.round(2))
    # the forearm of the astra hand goes into the sleeve: cut 45 mm above the wrist and shrink it to the old wrist's width there
    rad=lambda X:np.median(np.linalg.norm((X-cw)-((X-cw)@axis)[:,None]*axis,axis=1)); lo=(OP-cw)@axis; ring=OP[(lo<-.012)&(lo>-.03)]; mine=V[(up<-.012)&(up>-.03)]
    print(' wrist radius mm: old',(rad(ring)*1000).round(1) if len(ring) else None,'astra',(rad(mine)*1000).round(1))
    f_=1-(1-rad(ring)/rad(mine))*np.clip(1-(up+.01)/.035,0,1)[:,None]; al=((V-cw)@axis)[:,None]*axis; V=cw+al+(V-cw-al)*f_
    keep=(up[T]>-.045).all(1); Tt=T[keep]; Tt=Tt if s=='r' else Tt[:,::-1]; u,inv=np.unique(Tt,return_inverse=True); Tt=inv.reshape(-1,3)
    WC=np.zeros((len(u),len(cn))); 
    for b in range(17): WC[:,B[b]]+=WF[u,b]
    jj=np.argsort(-WC,1)[:,:4]; ww=np.take_along_axis(WC,jj,1); ww/=ww.sum(1,keepdims=True)
    q['attributes']=dict(POSITION=C.add(V[u].astype(np.float32),'VEC3'),NORMAL=C.add(NN[u].astype(np.float32),'VEC3'),JOINTS_0=C.add(jj.astype(np.uint16),'VEC4'),WEIGHTS_0=C.add(ww.astype(np.float32),'VEC4')); q['indices']=C.add(Tt.astype(np.uint32).reshape(-1,1),'SCALAR'); q.pop('targets',None); print(' triangles',len(Tt))
    mt=C.j['materials'][q['material']]; p=mt.setdefault('pbrMetallicRoughness',{}); print(json.dumps(mt)[:300]); tx=p.pop('baseColorTexture',None); p['metallicFactor']=0; p['roughnessFactor']=.6; [mt.pop(x,None) for x in('normalTexture','occlusionTexture')]; p.pop('metallicRoughnessTexture',None)
    p['baseColorFactor']=OC.tolist()+[1.]
    if tx is not None:
        from PIL import Image
        v=C.j['bufferViews'][C.j['images'][C.j['textures'][tx['index']]['source']]['bufferView']]; o=v.get('byteOffset',0); im=np.asarray(Image.open(io.BytesIO(bytes(C.b[o:o+v['byteLength']]))).convert('RGB')).reshape(-1,3)/255.; col=np.median(im[im.sum(1)>.3],0)**2.2; p['baseColorFactor']=col.tolist()+[1.]
C.b+=b'\0'*(-len(C.b)%4); C.j['bufferViews'].append(dict(buffer=0,byteOffset=len(C.b),byteLength=len(cn)*64)); C.b+=np.stack([np.linalg.inv(m).T for m in CB]).astype(np.float32).tobytes(); C.j['accessors'].append(dict(bufferView=len(C.j['bufferViews'])-1,componentType=5126,count=len(cn),type='MAT4')); C.j['skins'][0]['inverseBindMatrices']=len(C.j['accessors'])-1
C.save(sys.argv[3])
