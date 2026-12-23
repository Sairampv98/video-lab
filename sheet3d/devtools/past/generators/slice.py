# compares cross-sections of the biggest piece: fill = area / (width x depth); box 1.00, ellipse 0.785
import sys, numpy as np, trimesh
def load(f):
    s=trimesh.load(f); m=s.dump(concatenate=True) if isinstance(s,trimesh.Scene) else s
    m=trimesh.Trimesh(np.asarray(m.vertices),np.asarray(m.faces),process=False); m.merge_vertices(merge_tex=True,merge_norm=True)
    lo,hi=m.bounds; m.apply_translation([-(lo[0]+hi[0])/2,-lo[1],-(lo[2]+hi[2])/2]); m.apply_scale(1/(hi[1]-lo[1])); return m
def cut(m,ax,at):
    n=np.zeros(3); n[ax]=1; o=n*at; s=m.section(plane_origin=o,plane_normal=n)
    if s is None: return None
    keep=[i for i in range(3) if i!=ax]; best=None
    for d in s.discrete:
        p=np.asarray(d)[:,keep]; a=abs(np.sum(p[:-1,0]*p[1:,1]-p[1:,0]*p[:-1,1]))/2
        if best is None or a>best[0]: best=(a,np.ptp(p[:,0]),np.ptp(p[:,1]))
    return best
for ch,ax,ats in (('person',1,(.12,.3,.45,.52,.6,.68,.75,.84,.9,.95)),('fox',0,None)):
    A,B=load(f's3d_{ch}.glb'),load(f'al/trellis_{ch}_4views.glb')
    print(ch,'size sheet3d',np.round(A.extents,2),'trellis',np.round(B.extents,2)); 
    for f in (ats or np.linspace(.08,.94,11)):
        r=[]
        for m in (A,B):
            lo,hi=m.bounds; c=cut(m,ax,lo[ax]+f*(hi[ax]-lo[ax])); r.append('none' if c is None else f'{c[1]:.3f} x {c[2]:.3f} fill {c[0]/(c[1]*c[2]):.2f}')
        print(f'  at {f:.2f}  sheet3d {r[0]:28} trellis {r[1]}')
