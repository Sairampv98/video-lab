"""Puts 8-bit weights into a model on the card. A layer keeps its whole numbers and turns them into fp16 only while it works, which is what
ComfyUI's GGUF nodes do too: about half the memory of fp16, a little slower, slightly different results.
"""
import torch
import torch.nn as nn
import torch.nn.functional as F


class Rows(nn.Module):
    """int8 and one scale for each row (safetensors with NAME.weight and NAME.weight_scale)"""
    def __init__(self, w, scale, bias, dtype):
        super().__init__(); self.register_buffer('w', w); self.register_buffer('s', scale); self.bias = None if bias is None else nn.Parameter(bias.to(dtype), requires_grad=False)
        self.out_features, self.in_features = w.shape; self.dtype = dtype; self.lora = []; self.by = 1.0

    @property
    def weight(self): return (self.w.float() * self.s).to(self.dtype)
    def forward(self, x):
        if hasattr(x, 'feats'): return x.replace(self.forward(x.feats))          # TRELLIS's sparse tensors
        if x.dtype == self.dtype: y = F.linear(x, self.weight, None if self.bias is None else self.bias)
        else: y = self.wide(x)
        for down, up in self.lora: y = y + F.linear(F.linear(x.to(down.dtype), down), up).to(y.dtype)
        return y

    def wide(self, x):
        """The numbers around the layer are float32, the multiplication itself is fp16, which a T4 does several times faster. fp16 ends at 65504:
        a layer whose result goes past that gets its input divided by 16, and keeps that."""
        w = self.weight
        while True:
            y = F.linear((x / self.by).to(self.dtype), w).to(x.dtype)
            if self.by > 1e6 or y.abs().max() < 65000: break              # also false for nan
            self.by *= 16
        y = y * self.by
        return y if self.bias is None else y + self.bias.to(x.dtype)

    def _apply(self, fn, recurse=True):                          # .to(fp16) must not touch the whole numbers or round the scales
        self.w, self.s = (t.to(fn(torch.empty(0)).device) for t in (self.w, self.s))
        if self.bias is not None: self.bias.data = fn(self.bias.data)
        return self


class Blocks(Rows):
    """GGUF's Q8_0: 32 whole numbers share one scale"""
    @property
    def weight(self): return (self.w.view(self.w.shape[0], -1, 32).float() * self.s[..., None]).view(self.w.shape).to(self.dtype)


def put(model, name, layer):
    up, _, last = name.rpartition('.'); setattr(model.get_submodule(up), last, layer)


def rest(model, plain, dtype, may_lack=()):
    """the weights that are not 8-bit; every weight of the model has to come from the file"""
    have = dict(model.named_parameters()) | dict(model.named_buffers()); lack = []
    left = {k: v for k, v in plain.items() if k in have}
    for k, p in have.items():
        owner = model.get_submodule(k.rpartition('.')[0])
        if isinstance(owner, Rows): continue
        if k in left:
            v = left[k].reshape(p.shape) if left[k].numel() == p.numel() else left[k]; assert v.shape == p.shape, (k, v.shape, p.shape)
            new = v.to(dtype if v.is_floating_point() else v.dtype)
            owner._parameters[k.rpartition('.')[2]] = nn.Parameter(new, requires_grad=False) if k.rpartition('.')[2] in owner._parameters else None
            if owner._parameters[k.rpartition('.')[2]] is None: del owner._parameters[k.rpartition('.')[2]]; owner._buffers[k.rpartition('.')[2]] = new
        elif k in dict(model.named_parameters()): lack.append(k)
    unknown = [k for k in plain if k not in have]
    assert not [k for k in lack if not k.startswith(tuple(may_lack) or ('\0',))], ('not in the file:', lack[:8]); return lack, unknown


def from_safetensors(model, path, dtype=torch.float16, only=lambda k: True):
    from safetensors import safe_open
    f = safe_open(path, 'pt'); keys = [k for k in f.keys() if only(k)]; plain, n = {}, 0
    for k in keys:
        if k.endswith('.weight') and k + '_scale' in keys:
            b = k[:-6] + 'bias'; put(model, k[:-7], Rows(f.get_tensor(k), f.get_tensor(k + '_scale').float().view(-1, 1), f.get_tensor(b) if b in keys else None, dtype)); n += 1
    done = {k for k in keys if k + '_scale' in keys or k.endswith('_scale') or (k.endswith('.bias') and k[:-4] + 'weight_scale' in keys)}
    for k in keys:
        if k not in done: plain[k] = f.get_tensor(k)
    lack, unknown = rest(model, plain, dtype); print(f'{n} layers of 8 bit, {len(plain)} other weights, unknown to the model: {unknown[:5]}', flush=True); return model


# files that keep two layers in one, and the layers in the order of its rows (checked against Qwen's own weights)
FUSED = {'gate_up': ('gate_layer', 'proj')}


def add_lora(model, path, strength=1.0):
    """lora_A/lora_B, lora_down/lora_up or lora.down/lora.up; every part has to find its layer"""
    from safetensors.torch import load_file
    sd, n = load_file(path), 0
    for k, up in sd.items():
        cut = next((c for c in ('.lora_B', '.lora_up', '.lora.up') if c in k), None)
        if cut is None: continue
        name = k.split(cut)[0]; down = sd[k.replace(cut, {'.lora_B': '.lora_A', '.lora_up': '.lora_down', '.lora.up': '.lora.down'}[cut])]
        scale = strength * (float(sd[name + '.alpha']) / down.shape[0] if name + '.alpha' in sd else 1)
        name = name.removeprefix('transformer.').removeprefix('diffusion_model.'); head, _, last = name.rpartition('.'); names = [f'{head}.{x}' for x in FUSED[last]] if last in FUSED else [name]
        for name, part in zip(names, up.chunk(len(names), 0)):
            layer = model.get_submodule(name); assert isinstance(layer, Rows), name
            at = layer.w.device; layer.lora.append((down.to(at, torch.float32), part.to(at, torch.float32) * scale)); n += 1
    print(f'{path.split("/")[-1]}: {n} layers', flush=True); assert n


def from_gguf(model, path, dtype=torch.float16, others=None, prefix='', device='cpu', names=()):
    """`others`: the type of the weights that are not 8-bit; `device`: where the 8-bit layers go at once, to spare the memory;
    `names`: pairs of beginnings, the file's and the model's, where they differ"""
    import numpy as np
    from gguf import GGUFReader
    r = GGUFReader(path); ours = lambda k: next((b + k[len(a):] for a, b in names if k.startswith(a)), k); at = {ours(t.name.removeprefix(prefix)): t for t in r.tensors}; plain, n, done = {}, 0, set()
    def dense(t):
        a = np.array(t.data); shape = [int(x) for x in reversed(t.shape)]; kind = t.tensor_type.name
        if kind == 'BF16': return (torch.from_numpy(a.view(np.uint8).reshape(-1, 2).copy()).view(torch.uint8).reshape(-1).view(torch.bfloat16)).reshape(shape).float()
        assert kind in ('F16', 'F32'), (t.name, kind); return torch.from_numpy(a.reshape(shape).copy())
    for k, t in at.items():
        if t.tensor_type.name != 'Q8_0': continue
        rows, cols = (int(x) for x in reversed(t.shape)); raw = np.array(t.data).view(np.uint8).reshape(rows, cols // 32, 34)      # a scale in fp16, then 32 numbers
        s = torch.from_numpy(raw[..., :2].copy().view(np.float16)[..., 0].astype(np.float32)); w = torch.from_numpy(raw[..., 2:].copy().view(np.int8).reshape(rows, cols))
        b = k[:-6] + 'bias'; head, _, last = k[:-7].rpartition('.')
        if last in FUSED:
            assert b not in at, k; N = [f'{head}.{x}' for x in FUSED[last]]; n += len(N); done.add(k)
            for x, w2, s2 in zip(N, w.chunk(len(N), 0), s.chunk(len(N), 0)):
                assert model.get_submodule(x).weight.shape == w2.shape, x; put(model, x, Blocks(w2.to(device), s2.to(device), None, dtype))
            continue
        assert k.endswith('.weight') and isinstance(model.get_submodule(k[:-7]), nn.Linear), k
        put(model, k[:-7], Blocks(w.to(device), s.to(device), dense(at[b]) if b in at else None, dtype)); n += 1; done |= {k, b}
    for k, t in at.items():
        if k not in done: plain[k] = dense(t)
    lack, unknown = rest(model, plain, others or dtype); print(f'{n} layers of 8 bit, {len(plain)} other weights, unknown to the model: {unknown[:5]}', flush=True); return model
