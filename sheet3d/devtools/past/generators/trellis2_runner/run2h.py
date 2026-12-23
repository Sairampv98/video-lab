
import os,sys,time,types,json,gc
os.environ.update(ATTN_BACKEND='sdpa',SPARSE_ATTN_BACKEND='xformers',PYTORCH_CUDA_ALLOC_CONF='expandable_segments:True',PYTORCH_ALLOC_CONF='expandable_segments:True')
sys.path[:0]=['/content/g','/content/g/t2']
import torch, numpy as np, trimesh, torch.nn.functional as F
from PIL import Image
torch.set_grad_enabled(False)
class Mask:
    def __init__(s,q,kv): s.q,s.kv=q,kv
    @classmethod
    def from_seqlens(c,q,kv=None): return c([int(v) for v in q],[int(v) for v in (kv if kv is not None else q)])
def mea(q,k,v,attn_bias=None):
    q,k,v=(t.transpose(1,2) for t in (q,k,v))
    if attn_bias is None or len(attn_bias.q)==1: return F.scaled_dot_product_attention(q,k,v).transpose(1,2)
    return torch.cat([F.scaled_dot_product_attention(a,b,c) for a,b,c in zip(q.split(attn_bias.q,2),k.split(attn_bias.kv,2),v.split(attn_bias.kv,2))],2).transpose(1,2)
x=types.ModuleType('xformers'); xo=types.ModuleType('xformers.ops'); xo.memory_efficient_attention=mea; xo.fmha=types.SimpleNamespace(BlockDiagonalMask=Mask); x.ops=xo; x.__path__=[]
sys.modules.update({'xformers':x,'xformers.ops':xo})
PART=os.environ['PART']   # sample: the three generating stages; decode: latents to a model (needs the compiled libraries)
nv=types.ModuleType('nvdiffrast'); nv.torch=types.ModuleType('nvdiffrast.torch'); sys.modules.update({'nvdiffrast':nv,'nvdiffrast.torch':nv.torch})   # only for baking textures
if PART=='sample':
    from unittest.mock import MagicMock
    pass
from trellis2 import models
from trellis2.pipelines import samplers
from trellis2.pipelines.trellis2_image_to_3d import Trellis2ImageTo3DPipeline as P
from d3feat import Dino3
T0=time.time(); W='/content/g/w2/'
def note(m): print(f'[{time.time()-T0:6.0f} s, GPU at most {torch.cuda.max_memory_allocated()/2**30:.1f} GB] {m}',flush=True); torch.cuda.reset_peak_memory_stats()
A=json.load(open(W+'pipeline.json'))['args']
p=P(models={}); p.models={}; p._device=torch.device('cuda'); p.low_vram=True
for n in ('sparse_structure','shape_slat','tex_slat'):
    a=A[n+'_sampler']; setattr(p,n+'_sampler',getattr(samplers,a['name'])(**a['args'])); setattr(p,n+'_sampler_params',a['params'])
p.shape_slat_normalization=A['shape_slat_normalization']; p.tex_slat_normalization=A['tex_slat_normalization']
if not hasattr(p,'pbr_attr_layout'): p.pbr_attr_layout={'base_color':slice(0,3),'metallic':slice(3,4),'roughness':slice(4,5),'alpha':slice(5,6)}
STEPS=int(os.environ.get('STEPS','0')); K={'steps':STEPS} if STEPS else {}
class Item: pass
items=[]
if PART=='sample':
  CF='/content/g/cond1024.pt'; cache=torch.load(CF) if os.path.exists(CF) else {}
  d=p.image_cond_model=None if all(n in cache for n in sys.argv[1:]) else Dino3(); note('DINOv3 loaded')
  for n in sys.argv[1:]:
    i=Item(); i.n=n; i.t=0; im=p.preprocess_image(Image.open(f'/content/g/in/{n}.png')); torch.manual_seed(1); i.rng=torch.get_rng_state(); cache[n]=cache[n] if n in cache else {k:v.float().cpu() for k,v in p.get_cond([im],1024).items()}; i.cond={k:v.cuda() for k,v in cache[n].items()}; items.append(i)
  torch.save(cache,CF); note(f'{len(items)} pictures read'); del d; p.image_cond_model=None; gc.collect()
CK='/content/g/stageh.pt'
def keep(k): torch.save([dict(n=i.n,t=i.t,rng=i.rng,c=i.c.cpu(),s=(i.s.feats.cpu(),i.s.coords.cpu()) if hasattr(i,'s') else None,x=(i.x.feats.cpu(),i.x.coords.cpu()) if hasattr(i,'x') else None,k=k) for i in items],CK)
def stage(names,f):
    if PART=='sample' and os.path.exists(CK):
        from trellis2.modules.sparse import SparseTensor as ST
        old={q['n']:q for q in torch.load(CK,weights_only=False)}
        if all(i.n in old and old[i.n]['k']>=f.k for i in items):
            for i in items:
                q=old[i.n]; i.t,i.rng,i.c=q['t'],q['rng'],q['c'].cuda()
                if q['s']: i.s=ST(feats=q['s'][0].cuda(),coords=q['s'][1].cuda())
                if q['x']: i.x=ST(feats=q['x'][0].cuda(),coords=q['x'][1].cuda())
            note(f'stage {f.k} was done before'); return
    for k,path in names.items(): p.models[k]=models.from_pretrained(path).eval()
    for k in names:
        m=p.models[k]
        if 'flow' in type(m).__name__.lower():
            m.convert_to(torch.float16); m.n=0; g=m.forward     # the T4 has no bf16 of its own: fp16 is 6 to 10 times faster
            def fw(*a,m=m,g=g,**q):
                o=g(*a,**q); m.n+=1
                if m.n in (1,14):
                    m.convert_to(torch.bfloat16); r=g(*a,**q); m.convert_to(torch.float16); x,y=(getattr(z,'feats',z).float() for z in (o,r))
                    print(f'  fp16 against bf16, call {m.n}: difference {float((x-y).abs().mean()/y.abs().mean())*100:.2f} %, all finite {bool(x.isfinite().all())}',flush=True)
                return o
            m.forward=fw
    note('loaded '+', '.join(names))
    for i in list(items):
        torch.set_rng_state(i.rng); t=time.time()
        try: f(i); torch.cuda.synchronize(); i.t+=time.time()-t; note(f'{i.n} {time.time()-t:.0f} s')
        except torch.OutOfMemoryError as e: note(f'{i.n} FAILED out of memory: {str(e)[:160]}'); items.remove(i)
        i.rng=torch.get_rng_state(); gc.collect(); torch.cuda.empty_cache()
    for k in names: del p.models[k]
    gc.collect(); torch.cuda.empty_cache()
    if PART=='sample': keep(f.k)
C=W+'ckpts/'
from trellis2.modules.sparse import SparseTensor as ST
import flex_gemm.utils.autotuner as au
au.PersistentCacheAutoTuner._benchmark=lambda self,args,kw,c: next((x for x in c if x.get('SPLITK')==1),list(c)[0])
def pick(self,kw,p0=au.TritonPersistentCacheAutotuner.prune_configs):
    c=list(p0(self,kw)); return [min(c,key=lambda x: abs(x.kwargs.get('B1',0)-128)+abs(x.kwargs.get('B2',0)-32)+abs(x.kwargs.get('BK',0)-32))]
au.TritonPersistentCacheAutotuner.prune_configs=pick; au.TritonPersistentCacheAutotuner._bench=lambda self,*a,config=None,**k: 0.0
low={q['n']:q for q in torch.load('/content/g/stage.pt',weights_only=False)} if PART=='sample' else {}
def s1(i):      # the finer cells, from the 512 shape made before
    q=low[i.n]; d=p.models['d']; d.set_resolution(512); d.cuda(); d.low_vram=True
    h=d.upsample(ST(feats=q['s'][0].cuda(),coords=q['s'][1].cuda()),upsample_times=4); d.cpu(); i.rng=q['rng']
    i.c=torch.cat([h[:,:1],((h[:,1:]+0.5)/512*64).int()],1).unique(dim=0); print(i.n,'cells',len(q['c']),'then',len(i.c))
s1.k=1
if PART=='sample': stage({'d':C+'shape_dec_next_dc_f16c32_fp16'},s1)
def s2(i): i.s=p.sample_shape_slat(i.cond,p.models['f'],i.c,K)
s2.k=2
if PART=='sample': stage({'f':C+'slat_flow_img2shape_dit_1_3B_1024_bf16'},s2)
def s3(i): i.x=p.sample_tex_slat(i.cond,p.models['f'],i.s,K)
s3.k=3
if PART=='sample': stage({'f':C+'slat_flow_imgshape2tex_dit_1_3B_1024_bf16'},s3)
if PART=='sample':
    torch.save([dict(n=i.n,t=i.t,rng=i.rng,c=i.s.coords.cpu(),s=i.s.feats.cpu(),x=i.x.feats.cpu()) for i in items],'/content/g/lath.pt'); print('SAMPLED'); sys.exit()
# FlexGEMM tries every setting for every layer width, many minutes on a T4; settings change its speed only, so a few are enough
import flex_gemm.utils.autotuner as au
au.PersistentCacheAutoTuner._benchmark=lambda self,args,kw,c: next((x for x in c if x.get('SPLITK')==1),list(c)[0])
def pick(self,kw,p0=au.TritonPersistentCacheAutotuner.prune_configs):     # the setting the tuning chose for the first layer on this T4
    c=list(p0(self,kw)); return [min(c,key=lambda x: abs(x.kwargs.get('B1',0)-128)+abs(x.kwargs.get('B2',0)-32)+abs(x.kwargs.get('BK',0)-32))]
au.TritonPersistentCacheAutotuner.prune_configs=pick; au.TritonPersistentCacheAutotuner._bench=lambda self,*a,config=None,**k: 0.0
from trellis2.modules.sparse import SparseTensor
for q in torch.load('/content/g/lath.pt',weights_only=False):
    i=Item(); i.n,i.t,i.rng=q['n'],q['t'],q['rng']; i.s=SparseTensor(feats=q['s'].cuda(),coords=q['c'].cuda()); i.x=SparseTensor(feats=q['x'].cuda(),coords=q['c'].cuda()); items.append(i)
def s4(i):
    m=p.decode_latent(i.s,i.x,1024)[0]; raw=len(m.faces)
    if raw>300000: m.simplify(300000)
    a=m.query_vertex_attrs().float().clamp(0,1).cpu().numpy(); V=m.vertices.cpu().numpy()@np.array([[1,0,0],[0,0,-1],[0,1,0]]); f=m.faces.cpu().numpy()
    print(i.n,'triangles',raw,'then',len(f),'mean colour',a[:,:3].mean(0).round(2),'metal',a[:,3].mean().round(2),'opacity',a[:,5].mean().round(2))
    trimesh.Trimesh(V,f,vertex_colors=(a[:,:3]*255).astype(np.uint8),process=False).export(f'/content/g/out/trellis2h_{i.n}.glb')
stage({'shape_slat_decoder':C+'shape_dec_next_dc_f16c32_fp16','tex_slat_decoder':C+'tex_dec_next_dc_f16c32_fp16'},s4)
for i in items: print(f'TIME {i.n} {i.t:.0f} s')
print('RUN2DONE')
