"""Run TRELLIS (github.com/microsoft/TRELLIS, MIT) image to 3D without a graphics card, for tools/gen3d.py.

    python trellis_cpu.py --repo DIR --weights DIR --image front.png [left.png back.png ...] --seed N --out mesh.glb
                          [--device cpu|cuda|auto]

With --device cuda the networks run on an NVIDIA card in 16-bit, still without the two libraries below, which have no build
for new Python and PyTorch versions (a free Colab T4, for example). The surface is always taken out on the processor.

TRELLIS asks for two CUDA-only libraries. This file stands in for the few parts of them it uses, in plain PyTorch, and
leaves the TRELLIS folder as it was cloned:
  spconv    the sparse 3D convolution (SubMConv3d, stride 1): each point's 27 neighbours are looked up in a table
  xformers  attention over sequences of different lengths: PyTorch's own scaled_dot_product_attention, one per sequence
The mesh extractor is rewritten to work on the cells at the surface only. The original fills a 256 x 256 x 256 grid.
Only one network is in memory at a time. They run in 32-bit, because processors without AVX512 are slow at 16-bit.

Several pictures of one subject (transparent background) are used together, in any order. The mesh has vertex colours.
The seed gives the same starting noise as on a GPU, because TRELLIS draws it on the processor there too.
"""
import argparse, gc, json, os, sys, time, types
from pathlib import Path

import torch
import torch.nn as nn
import torch.nn.functional as F

CHUNK = 64 << 20   # bytes gathered at a time in a convolution


# ---------------------------------------------------------------- spconv
class SparseConvTensor:
    """the fields TRELLIS reads and copies; indice_dict carries the neighbour tables from one layer to the next"""
    def __init__(self, features, indices, spatial_shape, batch_size, grid=None, voxel_num=None, indice_dict=None, **_):
        self._features, self._indices = features, indices
        self.spatial_shape, self.batch_size, self.grid, self.voxel_num = spatial_shape, batch_size, grid, voxel_num
        self.indice_dict = {} if indice_dict is None else indice_dict
        self.benchmark, self.benchmark_record, self.thrust_allocator, self._timer = False, {}, None, None
        self.force_algo, self.int8_scale = None, None

    @property
    def features(self):
        return self._features

    @features.setter
    def features(self, v):
        self._features = v

    @property
    def indices(self):
        return self._indices

    @indices.setter
    def indices(self, v):           # other points: their neighbours are not the ones in the table
        self._indices, self.indice_dict = v, {}

    def replace_feature(self, f):
        return SparseConvTensor(f, self._indices, self.spatial_shape, self.batch_size, self.grid, self.voxel_num, self.indice_dict)


def neighbours(coords, k):
    """[N, k*k*k] the row of each point's neighbour, N where there is none; coords are [batch, x, y, z]. The order is a
    dense convolution kernel's: x slowest, z fastest."""
    c = coords.long()
    n, r = c.shape[0], k // 2
    lo = c[:, 1:].min(0).values
    size = (c[:, 1:].max(0).values - lo + 1 + 2 * r).tolist()
    p = c[:, 1:] - lo + r
    step = torch.tensor([size[1] * size[2], size[2], 1], device=c.device)
    at = c[:, 0] * (size[0] * size[1] * size[2]) + (p * step).sum(1)
    table = torch.full(((int(c[:, 0].max()) + 1) * size[0] * size[1] * size[2],), n, dtype=torch.int32, device=c.device)
    table[at] = torch.arange(n, dtype=torch.int32, device=c.device)
    d = torch.arange(-r, r + 1, device=c.device)
    off = (torch.stack(torch.meshgrid(d, d, d, indexing='ij'), -1).reshape(-1, 3) * step).sum(1)
    return torch.stack([table[at + o] for o in off.tolist()], 1)


class SubMConv3d(nn.Module):
    """a convolution whose output has the same points as its input; weight is [out, k, k, k, in], as spconv saves it"""
    def __init__(self, in_channels, out_channels, kernel_size, dilation=1, bias=True, indice_key=None, algo=None, **_):
        super().__init__()
        if dilation != 1:
            raise NotImplementedError('dilation')
        self.in_channels, self.out_channels, self.k = in_channels, out_channels, int(kernel_size)
        self.weight = nn.Parameter(torch.zeros(out_channels, self.k, self.k, self.k, in_channels))
        self.bias = nn.Parameter(torch.zeros(out_channels)) if bias else None

    def forward(self, x):
        f = x.features
        w = self.weight.reshape(self.out_channels, -1).to(f.dtype)
        b = None if self.bias is None else self.bias.to(f.dtype)
        if self.k == 1:
            # spconv saves this weight as [out, 1, 1, 1, in] but multiplies with the same numbers read as [in, out]. The
            # networks were trained that way, so it has to be the same here: the plain reading gives grey, torn models.
            return x.replace_feature(F.linear(f, w.reshape(self.in_channels, self.out_channels).T, b))
        if self.k not in x.indice_dict:
            x.indice_dict[self.k] = neighbours(x.indices, self.k)
        idx = x.indice_dict[self.k]
        g = torch.cat([f, f.new_zeros(1, f.shape[1])])       # the last row stands for "no neighbour"
        n = max(256, CHUNK // (idx.shape[1] * f.shape[1] * f.element_size()))
        out = f.new_empty(f.shape[0], self.out_channels)
        for i in range(0, f.shape[0], n):
            j = idx[i:i + n]
            out[i:i + n] = F.linear(g.index_select(0, j.reshape(-1)).reshape(j.shape[0], -1), w, b)
        return x.replace_feature(out)


class _Unused(nn.Module):
    def __init__(self, *a, **k):
        raise NotImplementedError('this spconv layer is not used by the image-to-3D networks')


# ---------------------------------------------------------------- xformers
class BlockDiagonalMask:
    def __init__(self, q, kv):
        self.q, self.kv = q, kv

    @classmethod
    def from_seqlens(cls, q, kv=None):
        return cls([int(v) for v in q], [int(v) for v in (kv if kv is not None else q)])


def memory_efficient_attention(q, k, v, attn_bias=None):
    """[batch, points, heads, channels]; with a mask, each sequence only sees its own points"""
    q, k, v = (t.transpose(1, 2) for t in (q, k, v))
    if attn_bias is None or len(attn_bias.q) == 1:
        return F.scaled_dot_product_attention(q, k, v).transpose(1, 2)
    kk, vv = k.split(attn_bias.kv, 2), v.split(attn_bias.kv, 2)
    return torch.cat([F.scaled_dot_product_attention(a, b, c) for a, b, c in zip(q.split(attn_bias.q, 2), kk, vv)], 2).transpose(1, 2)


# ---------------------------------------------------------------- loading TRELLIS without the parts that need a GPU
def install(repo):
    """put the stand-ins in place and make `trellis` importable without its renderers and its text pipeline"""
    def module(name, **kw):
        m = types.ModuleType(name)
        m.__dict__.update(kw)
        sys.modules[name] = m
        return m
    os.environ.update(ATTN_BACKEND='sdpa', SPARSE_ATTN_BACKEND='xformers', SPARSE_BACKEND='spconv', SPCONV_ALGO='native', XFORMERS_DISABLED='1')
    algo = types.SimpleNamespace(Native=0, MaskImplicitGemm=1)
    sp = module('spconv.pytorch', SparseConvTensor=SparseConvTensor, SubMConv3d=SubMConv3d, SparseConv3d=_Unused, SparseInverseConv3d=_Unused, ConvAlgo=algo)
    module('spconv', pytorch=sp, __path__=[])
    ops = module('xformers.ops', memory_efficient_attention=memory_efficient_attention, fmha=types.SimpleNamespace(BlockDiagonalMask=BlockDiagonalMask))
    module('xformers', ops=ops, __path__=[])
    module('kaolin.utils.testing', check_tensor=lambda *a, **k: True)       # only checks shapes
    module('kaolin.utils', __path__=[])
    module('kaolin', __path__=[])
    try:
        import rembg  # noqa: F401
    except Exception:                                                       # only for pictures with a background
        module('rembg')
    root = Path(repo) / 'trellis'
    if not (root / 'pipelines' / 'trellis_image_to_3d.py').exists():
        raise SystemExit(f'TRELLIS is not in {repo}')
    for name in ('trellis', 'trellis.pipelines', 'trellis.representations'):  # their __init__ files import everything
        module(name, __path__=[str(root.joinpath(*name.split('.')[1:]))])
    import importlib
    mesh = importlib.import_module('trellis.representations.mesh')
    rep = sys.modules['trellis.representations']
    rep.mesh, rep.MeshExtractResult, rep.Gaussian, rep.Strivec, rep.Octree = mesh, mesh.MeshExtractResult, None, None, None
    dec = importlib.import_module('trellis.models.structured_latent_vae.decoder_mesh')
    dec.SparseFeatures2Mesh = surface_extractor(mesh.cube2mesh)
    return importlib.import_module('trellis.pipelines.trellis_image_to_3d').TrellisImageTo3DPipeline


def surface_extractor(c2m):
    """TRELLIS's SparseFeatures2Mesh, with only the cells the surface passes through. Cells and corners keep the full
    grid's order, so the mesh is the same one."""
    import trellis.representations.mesh.flexicubes.flexicubes as fc

    class Flexi(fc.FlexiCubes):
        def _get_case_id(self, occ, surf, res):
            ids = (occ[surf] * self.cube_corners_idx.unsqueeze(0)).sum(-1)
            cfg = self.check_table[ids]
            row = torch.nonzero(cfg[:, 0] == 1)[:, 0]
            cfg, at = cfg[row], self.cells[surf][row]
            nb = at + cfg[:, 1:4]
            ok = ((nb >= 0) & (nb < res)).all(1)
            key = lambda c: (c[:, 0] * res + c[:, 1]) * res + c[:, 2]
            have, want = key(at), key(nb)               # `have` is sorted, because the cells are
            if len(have):
                j = torch.searchsorted(have, want).clamp(max=len(have) - 1)
                flip = ok & (have[j] == want)
                ids[row[flip]] = cfg[flip][:, -1]
            return ids

    class Extractor(c2m.SparseFeatures2Mesh):
        def __init__(self, device='cpu', res=64, use_color=True):
            self.device, self.res, self.use_color = 'cpu', res, use_color
            self.sdf_bias = -1.0 / res
            self.mesh_extractor = Flexi(device='cpu')
            self._calc_layout()

        def __call__(self, x, training=False):
            res, rv, cells, f = self.res, self.res + 1, x.coords[:, 1:].long().cpu(), x.feats.float().cpu()
            get = lambda n: self.get_layout(f, n)
            pos, val, _ = c2m.sparse_cube2verts(cells.int(), torch.cat([get('sdf') + self.sdf_bias, get('deform')] + ([get('color')] if self.use_color else []), -1), training=False)
            pos = pos.long()
            vkey = (pos[:, 0] * rv + pos[:, 1]) * rv + pos[:, 2]                    # sorted: torch.unique sorts
            corner = c2m.cube_corners.long()
            # every cell with a corner inside the shape; the surface can pass through cells the network did not name
            near = (pos[val[:, 0] < 0][:, None] - corner[None]).reshape(-1, 3)
            near = near[((near >= 0) & (near < res)).all(1)]
            ckey = torch.unique((near[:, 0] * res + near[:, 1]) * res + near[:, 2])
            near = torch.stack([ckey // (res * res), ckey // res % res, ckey % res], 1)
            cv = near[:, None] + corner[None]
            cv = (cv[..., 0] * rv + cv[..., 1]) * rv + cv[..., 2]
            find = lambda keys, want: (lambda j: (j, keys[j] == want))(torch.searchsorted(keys, want).clamp(max=len(keys) - 1))
            j, has = find(vkey, cv)
            sdf = torch.where(has, val[:, 0][j], torch.ones(()))
            n_in = (sdf < 0).sum(1)
            keep = (n_in > 0) & (n_in < 8)
            near, cv, ckey = near[keep], cv[keep], ckey[keep]
            grid, cube = torch.unique(cv, return_inverse=True)
            j, has = find(vkey, grid)
            attr = torch.zeros(len(grid), val.shape[1])
            attr[:, 0] = 1                                                        # outside, where nothing is known
            attr[has] = val[j[has]]
            own = (cells[:, 0] * res + cells[:, 1]) * res + cells[:, 2]
            order = torch.argsort(own)
            j, has = find(own[order], ckey)
            wt = torch.zeros(len(ckey), 21)
            wt[has] = get('weights')[order[j[has]]]
            at = torch.stack([grid // (rv * rv), grid // rv % rv, grid % rv], 1)
            self.mesh_extractor.cells = near
            v, t, _, col = self.mesh_extractor(voxelgrid_vertices=c2m.get_defomed_verts(at, attr[:, 1:4], res), scalar_field=attr[:, 0], cube_idx=cube,
                                               resolution=res, beta=wt[:, :12], alpha=wt[:, 12:20], gamma_f=wt[:, 20],
                                               voxelgrid_colors=attr[:, 4:] if self.use_color else None, training=False)
            return c2m.MeshExtractResult(vertices=v, faces=t, vertex_attrs=col, res=res)
    return Extractor


# ---------------------------------------------------------------- the networks, one at a time
class OneAtATime:
    """the pipeline's `models`: loads a network when it is asked for and lets go of the one before"""
    def __init__(self, weights, files, log, device='cpu'):
        self.weights, self.files, self.log, self.device, self.name, self.net = Path(weights), files, log, torch.device(device), None, None

    def __getitem__(self, name):
        if name != self.name:
            self.name = self.net = None
            gc.collect()
            t = time.time()
            if self.device.type == 'cuda':
                torch.cuda.empty_cache()
            self.net = (self.picture_model() if name == 'image_cond_model' else self.load(self.weights / self.files[name])).to(self.device)
            self.name = name
            self.log(f'loaded {name} in {time.time() - t:.0f} s')
        return self.net

    def values(self):
        return [self.net] if self.net is not None else []

    def load(self, path):
        from safetensors.torch import load_file
        from trellis import models
        c = json.loads(Path(f'{path}.json').read_text())
        # on a processor the saved 16-bit numbers become 32-bit; a graphics card runs them as they are
        net = getattr(models, c['name'])(**{**c['args'], 'use_fp16': self.device.type == 'cuda' and c['args'].get('use_fp16', False)})
        net.load_state_dict(load_file(f'{path}.safetensors'))
        return net.eval()

    def picture_model(self):
        net = torch.hub.load(str(self.weights / 'dinov2'), 'dinov2_vitl14_reg', source='local', pretrained=False)
        net.load_state_dict(torch.load(self.weights / 'dinov2_vitl14_reg4_pretrain.pth', map_location='cpu', weights_only=True))
        return net.eval()


def build(repo, weights, log=print, device='cpu'):
    dev = torch.device(device)
    pipe_class = install(repo)
    from torchvision import transforms
    from trellis.pipelines import samplers
    args = json.loads((Path(weights) / 'pipeline.json').read_text())['args']

    class Pipe(pipe_class):
        device = dev
    p = Pipe()
    p.models = OneAtATime(weights, args['models'], log, dev)
    for s in ('sparse_structure_sampler', 'slat_sampler'):
        setattr(p, s, getattr(samplers, args[s]['name'])(**args[s]['args']))
        setattr(p, s + '_params', args[s]['params'])
    p.slat_normalization = args['slat_normalization']
    p.image_cond_model_transform = transforms.Compose([transforms.Normalize(mean=[0.485, 0.456, 0.406], std=[0.229, 0.224, 0.225])])
    return p


def write_glb(mesh, out):
    """y up, facing +z; glTF vertex colours are linear, the network's are sRGB"""
    import numpy as np
    import trimesh
    v, c = mesh.vertices.cpu().numpy(), mesh.vertex_attrs[:, :3].clamp(0, 1).cpu().numpy()
    c = np.where(c > 0.04045, ((c + 0.055) / 1.055) ** 2.4, c / 12.92)
    m = trimesh.Trimesh(v @ np.array([[1, 0, 0], [0, 0, -1], [0, 1, 0]]), mesh.faces.cpu().numpy(), process=False)
    m.visual = trimesh.visual.ColorVisuals(m, vertex_colors=(np.c_[c, np.ones(len(c))] * 255).round().astype(np.uint8))
    Path(out).resolve().parent.mkdir(parents=True, exist_ok=True)
    m.export(out)
    return len(v), len(mesh.faces)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--repo', required=True); ap.add_argument('--weights', required=True); ap.add_argument('--image', nargs='+', required=True)
    ap.add_argument('--seed', type=int, default=1); ap.add_argument('--out', required=True)
    ap.add_argument('--steps', type=int, default=25, help='steps in each of the two stages (TRELLIS: 25); fewer is faster and rougher')
    ap.add_argument('--device', default='cpu', choices=['cpu', 'cuda', 'auto'], help='auto: an NVIDIA card if PyTorch sees one')
    ap.add_argument('--threads', type=int, default=0, help='processor cores to use (0: all real ones)')
    a = ap.parse_args()
    if a.device == 'auto':
        a.device = 'cuda' if torch.cuda.is_available() else 'cpu'
    import psutil
    from PIL import Image
    me = psutil.Process()
    me.nice(psutil.BELOW_NORMAL_PRIORITY_CLASS if os.name == 'nt' else 10)        # the computer stays usable
    torch.set_num_threads(a.threads or psutil.cpu_count(logical=False) or 1)
    torch.set_grad_enabled(False)
    t0 = time.time()

    def log(s):
        i = me.memory_info()
        print(f'[{time.time() - t0:6.0f} s, {i.rss / 2**30:4.1f} GB now, {getattr(i, "peak_wset", i.rss) / 2**30:4.1f} GB at most] {s}', flush=True)
    p = build(a.repo, a.weights, log, a.device)
    ims = [p.preprocess_image(Image.open(f)) for f in a.image]
    cond = p.get_cond(ims)
    cond['neg_cond'] = cond['neg_cond'][:1]
    log(f'{len(ims)} picture(s) read')
    torch.manual_seed(a.seed)
    step = {'steps': a.steps}
    from contextlib import nullcontext
    several = lambda s: p.inject_sampler_multi_image(s, len(ims), a.steps, mode='multidiffusion') if len(ims) > 1 else nullcontext()
    with several('sparse_structure_sampler'):
        coords = p.sample_sparse_structure(cond, 1, step)
    log(f'shape found: {len(coords)} cells')
    if not len(coords):
        raise SystemExit('TRELLIS found no shape in the picture')
    with several('slat_sampler'):
        slat = p.sample_slat(cond, coords, step)
    log('surface and colours found')
    mesh = p.decode_slat(slat, ['mesh'])['mesh'][0]
    n = write_glb(mesh, a.out)
    log(f'TRELLIS wrote {a.out}: {n[0]} points, {n[1]} triangles')


if __name__ == '__main__':
    main()
