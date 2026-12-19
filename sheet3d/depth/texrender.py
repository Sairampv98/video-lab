# Texture-aware GLB loader + renderer (orthographic), shared by compare tools.
import json, struct, io, numpy as np
from PIL import Image
def load_tex(path):
    b = open(path, 'rb').read()
    jl = struct.unpack('<I', b[12:16])[0]; j = json.loads(b[20:20+jl]); bn = b[20+jl+8:]
    def acc(i):
        a = j['accessors'][i]; bv = j['bufferViews'][a['bufferView']]
        n = {'SCALAR':1,'VEC2':2,'VEC3':3,'VEC4':4}[a['type']]
        dt = {5126:np.float32,5125:np.uint32,5123:np.uint16,5121:np.uint8}[a['componentType']]
        off = bv.get('byteOffset',0)+a.get('byteOffset',0)
        return np.frombuffer(bn, dt, a['count']*n, off).reshape(a['count'], n).astype(np.float64)
    Ts=[];Cs=[];UVs=[]
    # node world matrices (a prop parented under a bone sits where its node chain puts it)
    def local(nd):
        if 'matrix' in nd: return np.array(nd['matrix'],float).reshape(4,4).T
        t=np.array(nd.get('translation',[0,0,0]),float); x,y,z,w=nd.get('rotation',[0,0,0,1]); sc=np.array(nd.get('scale',[1,1,1]),float)
        R=np.array([[1-2*(y*y+z*z),2*(x*y-z*w),2*(x*z+y*w)],[2*(x*y+z*w),1-2*(x*x+z*z),2*(y*z-x*w)],[2*(x*z-y*w),2*(y*z+x*w),1-2*(x*x+y*y)]])
        M=np.eye(4); M[:3,:3]=R*sc; M[:3,3]=t; return M
    nodes=j.get('nodes',[]); parent={c:i for i,nd in enumerate(nodes) for c in nd.get('children',[])}
    def world(i):
        M=local(nodes[i])
        while i in parent: i=parent[i]; M=local(nodes[i])@M
        return M
    mesh_xf={}
    for i,nd in enumerate(nodes):
        if 'mesh' in nd: mesh_xf[nd['mesh']] = np.eye(4) if 'skin' in nd else world(i)
    for mi,m in enumerate(j['meshes']):
        Mx=mesh_xf.get(mi,np.eye(4))
        for p in m['primitives']:
            P = acc(p['attributes']['POSITION']); I = acc(p['indices']).astype(int).ravel()
            P = P@Mx[:3,:3].T + Mx[:3,3]
            Cc = acc(p['attributes']['COLOR_0'])[:, :3] if 'COLOR_0' in p['attributes'] else np.ones((len(P),3))
            Cc = np.where(Cc <= 0.0031308, Cc*12.92, 1.055*np.power(np.clip(Cc,0,1),1/2.4)-0.055)
            if 'TEXCOORD_0' in p['attributes']:
                U = acc(p['attributes']['TEXCOORD_0'])[I].reshape(-1,3,2)  # glTF: texture x vertex colour
                try: src = j['textures'][j['materials'][p['material']]['pbrMetallicRoughness']['baseColorTexture']['index']]['source']
                except Exception: src = 0
                U = np.concatenate([U, np.full(U.shape[:2]+(1,), float(src))], -1)
            else:
                U = np.full((len(I)//3,3,3), np.nan)
            Ts.append(P[I].reshape(-1,3,3)); Cs.append(Cc[I].reshape(-1,3,3)); UVs.append(U)
    P = np.concatenate(Ts).reshape(-1,3); I = np.arange(len(P)); C = np.concatenate(Cs).reshape(-1,3)
    UV = np.concatenate(UVs)
    if np.isnan(UV).all(): UV = None
    img = None
    if 'images' in j:
        # every image stacked into one tall picture, the UVs moved onto each one's part
        ims=[]
        for im in j['images']:
            bv = j['bufferViews'][im['bufferView']]; o = bv.get('byteOffset',0)
            ims.append(np.asarray(Image.open(io.BytesIO(bn[o:o+bv['byteLength']])).convert('RGB')).astype(np.float64)/255)
        Wm=max(a.shape[1] for a in ims); Ht=sum(a.shape[0] for a in ims); img=np.ones((Ht,Wm,3)); y0=[]; y=0
        for a in ims: img[y:y+a.shape[0], :a.shape[1]]=a; y0.append(y); y+=a.shape[0]
        if UV is not None:
            ok=~np.isnan(UV[...,2]); k=np.where(ok, UV[...,2], 0).astype(int)
            hs=np.array([a.shape[0] for a in ims]); ws=np.array([a.shape[1] for a in ims]); y0=np.array(y0)
            UV=np.stack([UV[...,0]*ws[k]/Wm, (y0[k]+UV[...,1]*hs[k])/Ht], -1); UV[~ok]=np.nan
    T = P[I].reshape(-1,3,3); T = np.stack([T[...,0], -T[...,2], T[...,1]], -1)
    return T, C.reshape(-1,3,3), UV, img
def render(T, C, UV, img, right, up, size, lo, hi, bg=238):
    fwd = np.cross(right, up); W, H = size
    out = np.full((H, W, 3), bg/255.0); zb = np.full((H, W), -1e9)
    pr = T @ right; pu = T @ up; pz = T @ fwd
    sx = (pr - lo[0]) / (hi[0]-lo[0]) * W; sy = (1 - (pu - lo[1]) / (hi[1]-lo[1])) * H
    n = np.cross(T[:,1]-T[:,0], T[:,2]-T[:,0]); n /= np.linalg.norm(n, axis=1, keepdims=True) + 1e-12
    L = np.array([0.4, 0.5, 0.75]); L = L/np.linalg.norm(L)
    lit = 0.6 + 0.4*np.clip(np.abs(n @ fwd)*0.6 + (n @ L).clip(0)*0.4, 0, 1)
    ih, iw = (img.shape[:2] if img is not None else (1,1))
    for k in range(len(T)):
        x, y, z = sx[k], sy[k], pz[k]
        x0, x1 = int(max(0, np.floor(x.min()))), int(min(W-1, np.ceil(x.max())))
        y0, y1 = int(max(0, np.floor(y.min()))), int(min(H-1, np.ceil(y.max())))
        if x0 > x1 or y0 > y1: continue
        X, Y = np.meshgrid(np.arange(x0, x1+1)+0.5, np.arange(y0, y1+1)+0.5)
        d = (x[1]-x[0])*(y[2]-y[0]) - (x[2]-x[0])*(y[1]-y[0])
        if abs(d) < 1e-12: continue
        w1 = ((X-x[0])*(y[2]-y[0]) - (x[2]-x[0])*(Y-y[0]))/d
        w2 = ((x[1]-x[0])*(Y-y[0]) - (X-x[0])*(y[1]-y[0]))/d
        w0 = 1-w1-w2
        m = (w0 >= -1e-6) & (w1 >= -1e-6) & (w2 >= -1e-6)
        if not m.any(): continue
        zz = w0*z[0]+w1*z[1]+w2*z[2]
        sub = zb[y0:y1+1, x0:x1+1]; m &= zz > sub
        if not m.any(): continue
        sub[m] = zz[m]
        col = w0[...,None]*C[k,0] + w1[...,None]*C[k,1] + w2[...,None]*C[k,2]
        if UV is not None and img is not None and not np.isnan(UV[k,0,0]):
            u = w0*UV[k,0,0]+w1*UV[k,1,0]+w2*UV[k,2,0]; v = w0*UV[k,0,1]+w1*UV[k,1,1]+w2*UV[k,2,1]
            tx = np.clip((u*iw).astype(int), 0, iw-1); ty = np.clip((v*ih).astype(int), 0, ih-1)
            col = col * img[ty, tx]
        out[y0:y1+1, x0:x1+1][m] = (col*lit[k])[m]
    return (out*255).clip(0,255).astype(np.uint8)
