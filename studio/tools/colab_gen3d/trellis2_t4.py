"""TRELLIS.2 at 512 on a T4, one network on the card at a time: at most 4.4 GB. Called by gen3d_t4.py.

    python trellis2_t4.py sample SEED OUT WHO [WHO ...]      the three generating stages, to OUT/latents.pt
    python trellis2_t4.py decode SEED OUT WHO [WHO ...]      latents to OUT/WHO.glb; needs the compiled libraries of setup2.sh

From sheet3d's test of 22 December 2026, which used the full weights. Here the three generating networks are the 8-bit GGUF files of Aero-Ex/Trellis2-GGUF.
"""
import os,sys,time,types,json,gc
from pathlib import Path
os.environ.update(ATTN_BACKEND='sdpa',SPARSE_ATTN_BACKEND='xformers',PYTORCH_CUDA_ALLOC_CONF='expandable_segments:True',PYTORCH_ALLOC_CONF='expandable_segments:True')
sys.path[:0]=['/content','/content/src/trellis2']
PART,SEED,OUT,PEOPLE=sys.argv[1],int(sys.argv[2]),Path(sys.argv[3]),sys.argv[4:]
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
# sample: the three generating stages; decode: latents to a model (needs the compiled libraries)
nv=types.ModuleType('nvdiffrast'); nv.torch=types.ModuleType('nvdiffrast.torch'); sys.modules.update({'nvdiffrast':nv,'nvdiffrast.torch':nv.torch})   # only for baking textures
if PART=='sample':
    from unittest.mock import MagicMock
    for n in ('cumesh','flex_gemm','flex_gemm.ops','flex_gemm.ops.grid_sample','flex_gemm.ops.spconv','o_voxel','o_voxel.convert'): sys.modules[n]=MagicMock()
from trellis2 import models
from trellis2.pipelines import samplers
from trellis2.pipelines.trellis2_image_to_3d import Trellis2ImageTo3DPipeline as P
# TRELLIS.2 reads DINOv3's tokens before its last learned norm, then normalises them without learned numbers.
# The ONNX copy gives them after that norm (LN(h)*w+b, eps 1e-5), so the same tokens are (out-b)/w.
import onnx, onnxruntime as ort
from onnx import numpy_helper
from onnx import numpy_helper
D='/content/weights/dinov3/onnx/'
class Dino3:
    image_size=512
    def __init__(s):
        g=onnx.load(D+'model.onnx',load_external_data=False).graph
        names=[i.name for i in g.initializer]; nw=[n for n in names if n.endswith('norm.weight') and 'layer.' not in n]; nb=[n for n in names if n.endswith('norm.bias') and 'layer.' not in n]
        t={i.name:i for i in g.initializer}
        from onnx.external_data_helper import load_external_data_for_tensor as L
        def get(n):
            i=t[n]
            if i.data_location==1: L(i,D)
            return numpy_helper.to_array(i).copy()
        s.w,s.b=(torch.from_numpy(get(x[0])).float() for x in (nw,nb))
        s.s=ort.InferenceSession(D+'model.onnx',providers=['CPUExecutionProvider'])
    def to(s,d): return s
    cuda=cpu=lambda s,*a: s
    def raw(s,ims):
        x=np.stack([np.asarray(i.convert('RGB').resize((s.image_size,)*2,Image.LANCZOS),np.float32)/255 for i in ims])
        x=((x-[0.485,0.456,0.406])/[0.229,0.224,0.225]).astype(np.float32).transpose(0,3,1,2)
        return torch.from_numpy(s.s.run(['last_hidden_state'],{'pixel_values':x})[0])
    def __call__(s,ims):
        return ((s.raw(ims)-s.b)/s.w)
T0=time.time(); W='/content/weights/trellis2/'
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
  cache={}
  d=p.image_cond_model=Dino3(); note('DINOv3 loaded')
  for n in PEOPLE:
    i=Item(); i.n=n; i.t=0; im=p.preprocess_image(Image.open(f'/content/in/{n}_front.png')); torch.manual_seed(SEED); i.rng=torch.get_rng_state(); cache[n]=cache[n] if n in cache else {k:v.float().cpu() for k,v in p.get_cond([im],512).items()}; i.cond={k:v.cuda() for k,v in cache[n].items()}; items.append(i)
  note(f'{len(items)} pictures read'); del d; p.image_cond_model=None; gc.collect()
def eight(path):
    from eight_bit import from_gguf
    c=json.load(open(W+'ckpts/'+Path(path).stem.replace('_Q8_0','')+'.json')); return from_gguf(models.__getattr__(c['name'])(**c['args']),path,names=(('time_in.','t_embedder.'),('guidance_in.','adaLN_modulation.1.'),('img_in.','input_layer.'),('final_layer.','out_layer.')),others=torch.float32).eval()     # that file's own names
def stage(names,f):
    for k,path in names.items(): p.models[k]=eight(path) if path.endswith('.gguf') else models.from_pretrained(path).eval()
    for k in names:
        if 'flow' in type(p.models[k]).__name__.lower(): p.models[k].convert_to(torch.float16)     # the T4 has no bf16 of its own: fp16 is 6 to 10 times faster
    note('loaded '+', '.join(names))
    for i in list(items):
        torch.set_rng_state(i.rng); t=time.time()
        try: f(i); torch.cuda.synchronize(); i.t+=time.time()-t; note(f'{i.n} {time.time()-t:.0f} s')
        except torch.OutOfMemoryError as e: note(f'{i.n} FAILED out of memory: {str(e)[:160]}'); items.remove(i)
        i.rng=torch.get_rng_state(); gc.collect(); torch.cuda.empty_cache()
    for k in names: del p.models[k]
    gc.collect(); torch.cuda.empty_cache()
C=W+'ckpts/'
def s1(i): i.c=p.sample_sparse_structure(i.cond,32,1,K); print(i.n,'cells',len(i.c))
if PART=='sample': stage({'sparse_structure_flow_model':'/content/weights/trellis2_q8/refiner/ss_flow_img_dit_1_3B_64_bf16_Q8_0.gguf','sparse_structure_decoder':'/content/weights/trellis/ckpts/ss_dec_conv3d_16l8_fp16'},s1)
def s2(i): i.s=p.sample_shape_slat(i.cond,p.models['f'],i.c,K)
if PART=='sample': stage({'f':'/content/weights/trellis2_q8/shape/slat_flow_img2shape_dit_1_3B_512_bf16_Q8_0.gguf'},s2)
def s3(i): i.x=p.sample_tex_slat(i.cond,p.models['f'],i.s,K)
if PART=='sample': stage({'f':'/content/weights/trellis2_q8/texture/slat_flow_imgshape2tex_dit_1_3B_512_bf16_Q8_0.gguf'},s3)
if PART=='sample':
    torch.save([dict(n=i.n,t=i.t,rng=i.rng,c=i.s.coords.cpu(),s=i.s.feats.cpu(),x=i.x.feats.cpu()) for i in items],str(OUT/'latents.pt')); print('SAMPLED'); sys.exit()
# FlexGEMM tries every setting for every layer width, many minutes on a T4; settings change its speed only, so a few are enough
import flex_gemm.utils.autotuner as au
au.PersistentCacheAutoTuner._benchmark=lambda self,args,kw,c: next((x for x in c if x.get('SPLITK')==1),list(c)[0])
def pick(self,kw,p0=au.TritonPersistentCacheAutotuner.prune_configs):     # the setting the tuning chose for the first layer on this T4
    c=list(p0(self,kw)); return [min(c,key=lambda x: abs(x.kwargs.get('B1',0)-128)+abs(x.kwargs.get('B2',0)-32)+abs(x.kwargs.get('BK',0)-32))]
au.TritonPersistentCacheAutotuner.prune_configs=pick; au.TritonPersistentCacheAutotuner._bench=lambda self,*a,config=None,**k: 0.0
from trellis2.modules.sparse import SparseTensor
for q in torch.load(str(OUT/'latents.pt'),weights_only=False):
    i=Item(); i.n,i.t,i.rng=q['n'],q['t'],q['rng']; i.s=SparseTensor(feats=q['s'].cuda(),coords=q['c'].cuda()); i.x=SparseTensor(feats=q['x'].cuda(),coords=q['c'].cuda()); items.append(i)
def s4(i):
    m=p.decode_latent(i.s,i.x,512)[0]; raw=len(m.faces)
    if raw>300000: m.simplify(300000)
    from outer_colour import outer,linear
    n=lambda t: t.detach().float().cpu().numpy() if torch.is_tensor(t) else np.asarray(t,np.float32)
    v,co,at,o,z=n(m.vertices),n(m.coords),n(m.attrs),n(m.origin),float(np.ravel(n(m.voxel_size))[0]); a=outer(v,co,at,o,z)      # a plain look-up reads the skin below the cloth
    V=v@np.array([[1,0,0],[0,0,-1],[0,1,0]]); f=m.faces.cpu().numpy()
    print(i.n,'triangles',raw,'then',len(f),'mean colour',a[:,:3].mean(0).round(2),'metal',a[:,3].mean().round(2),'opacity',a[:,5].mean().round(2))
    np.savez_compressed(OUT/f'{i.n}_maps.npz',v=V.astype(np.float32),f=f.astype(np.int32),a=(a*255).round().astype(np.uint8))      # colour, metalness, roughness, opacity of every point
    np.savez_compressed(OUT/f'{i.n}_cells.npz',coords=co.astype(np.int16),attrs=(at.clip(0,1)*255).round().astype(np.uint8),origin=o,voxel_size=z)
    trimesh.Trimesh(V,f,vertex_colors=(linear(a[:,:3])*255).round().astype(np.uint8),process=False).export(OUT/f'{i.n}.glb')
stage({'shape_slat_decoder':C+'shape_dec_next_dc_f16c32_fp16','tex_slat_decoder':C+'tex_dec_next_dc_f16c32_fp16'},s4)
(OUT/'seconds.json').write_text(json.dumps({i.n:{'s':round(i.t,1)} for i in items}))
