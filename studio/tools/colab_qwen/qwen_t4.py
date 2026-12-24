"""Qwen-Image-Edit 2509 (4 steps, 4-bit) on a free Colab T4: 768 x 768 px in about 32 s, 12 GB of the card.

Runs on Colab only, from a notebook cell; how to set it up is in studio/guides/qwen-on-colab.md.

  python qwen_t4.py encode JOBS.json EMB.pt                  the words and pictures through the text encoder (Colab's own Python)
  nk/bin/python qwen_t4.py draw EMB.pt OUT [KEY ...]         the pictures, OUT/KEY.png (the Python with Nunchaku)
       --size 768x768   --seed 0   --lora FILE.safetensors=1.0
  nk/bin/python qwen_t4.py maps OUT TEXTURE.png ...          a flat texture split into OUT/TEXTURE_MAP.png: basecolor,
       --only normal,height   --side 1024                    normal, height, roughness, ao (the Comfy Tatami LoRAs)

JOBS.json: {"a45": {"pics": ["guide_a45.png", "design.png"], "words": "..."}}, pictures relative to JOBS.json. The encoder
and the picture model do not fit on the card together, so they run one after the other.

A T4 has no bfloat16, and Nunchaku's 4-bit layers in float16 give black or noisy pictures there. What was wrong and what
is done about it, each found by comparing the layers with the original weights:
- the modulation layers stay in bfloat16 whatever is asked: converted to float16;
- the sum that runs through the blocks grows past float16's 65504: carried in float32;
- the low-rank part of a layer is a product of tiny and large numbers: a power of two moves from one to the other;
- the layers' outputs grow past 65504 too (754,000 in block 30): each layer gives its output divided by 64 or more, and
  the block multiplies it back in float32.
"""
import argparse
import json
import math
import os
import sys
import time
from functools import partial
from pathlib import Path

os.environ.setdefault('PYTORCH_CUDA_ALLOC_CONF', 'expandable_segments:True')
BASE = os.environ.get('QWEN_BASE', '/content/qwen2509')          # text encoder, VAE, tokenizer
MODEL = os.environ.get('QWEN_MODEL', '/content/nkmodel/lightning-251115/svdq-int4_r32-qwen-image-edit-2509-lightning-4steps-251115.safetensors')
FULL = os.environ.get('QWEN_FULL', '/content/nkmodel/svdq-int4_r32-qwen-image-edit-2509.safetensors')      # not the 4-step one: for the maps
TATAMI = Path(os.environ.get('TATAMI', '/content/tatami'))
# map: the words' embedding and the VAE that belong to its LoRA (the table on Comfy Tatami's page)
MAPS = {'basecolor': ('albedo', 'albedo'), 'normal': ('normals', 'normals'), 'height': ('depth', 'depth_log_stage2'),
        'roughness': ('albedo', 'albedo'), 'ao': ('depth', 'depth_log_stage2')}
CEILING = 65504.0
SMALL = 64.0


def encode(jobs_file, out_file):
    import torch
    from diffusers import QwenImageEditPlusPipeline
    from diffusers.pipelines.qwenimage.pipeline_qwenimage_edit_plus import CONDITION_IMAGE_SIZE, calculate_dimensions
    from PIL import Image
    t, here = time.time(), Path(jobs_file).parent
    enc = QwenImageEditPlusPipeline.from_pretrained(BASE, transformer=None, vae=None, torch_dtype=torch.float16)
    out = {}
    with torch.inference_mode():
        for key, job in json.loads(Path(jobs_file).read_text(encoding='utf-8')).items():
            pics = []
            for f in job['pics']:
                im = Image.open(here / f).convert('RGB')
                w, h = calculate_dimensions(CONDITION_IMAGE_SIZE, im.width / im.height)
                pics.append(enc.image_processor.resize(im, h, w))
            e, m = enc.encode_prompt(prompt=job['words'], image=pics, device='cuda')
            if not torch.isfinite(e).all():
                sys.exit(f'{key}: the text encoder gave broken numbers')
            out[key] = {'e': e.float().cpu(), 'm': None if m is None else m.cpu(), 'pics': [str((here / f).resolve()) for f in job['pics']]}
    torch.save(out, out_file)
    print(f'{len(out)} prompts in {time.time() - t:.0f} s')


# ---------------------------------------------------------------- the 4-bit layers on a T4

def run(m, x, act, bias):
    """One 4-bit layer; its output is divided by `act` (which must equal `bias`, unless the input is divided already).
    output = weights x act x ascales + proj_up x lora_act + bias, so dividing those three divides it exactly."""
    import torch
    from nunchaku.ops.gemm import svdq_gemm_w4a4_cuda as gemm
    b, n, c = x.shape
    q, scales, low = m.quantize(x.reshape(b * n, c))
    out = torch.empty(b * n, m.out_features, dtype=torch.float16, device=x.device)
    gemm(act=q, wgt=m.qweight, out=out, ascales=scales / act, wscales=m.wscales, lora_act_in=low / act, lora_up=m.proj_up,
         bias=m.bias / bias, fp4=False, alpha=m.wtscale, wcscales=m.wcscales, act_unsigned=m.act_unsigned)
    return out.view(b, n, -1)


def fitting(m, give):
    """give(by) is the layer's output divided by `by`. A layer that still hits the ceiling gets a larger divisor, and keeps it."""
    while True:
        out = give(m.by)
        if out.abs().max().item() < 65000 or m.by > 1e6:
            return out
        m.by *= 16


def last(m, x):
    """The layer after the attention: its input is divided by SMALL already."""
    return fitting(m, lambda by: run(m, x, by / SMALL, by))


def mlp(m, x):
    """The two layers of an MLP with the activation between them, which Nunchaku runs in one go."""
    import torch
    from nunchaku.ops.gemm import svdq_gemm_w4a4_cuda as gemm
    f1, f2 = m.net[0].proj, m.net[2]
    b, n, c = x.shape
    q, scales, low = f1.quantize(x.reshape(b * n, c))
    pad = -(-b * n // 256) * 256
    q2 = torch.empty(pad, f1.out_features // 2, dtype=torch.uint8, device=x.device)
    s2 = torch.empty(f1.out_features // 64, pad, dtype=x.dtype, device=x.device)
    l2 = torch.empty(pad, f2.proj_down.shape[1], dtype=torch.float32, device=x.device)
    gemm(act=q, wgt=f1.qweight, qout=q2, ascales=scales, wscales=f1.wscales, oscales=s2, lora_act_in=low, lora_up=f1.proj_up,
         lora_down=f2.proj_down, lora_act_out=l2, bias=f1.bias, smooth_factor=f2.smooth_factor, fp4=False, alpha=f1.wtscale, wcscales=f1.wcscales)

    def give(by):
        out = torch.empty(b * n, f2.out_features, dtype=x.dtype, device=x.device)
        gemm(act=q2, wgt=f2.qweight, out=out, ascales=s2 / by, wscales=f2.wscales, lora_act_in=l2 / by, lora_up=f2.proj_up,
             bias=f2.bias / by, fp4=False, alpha=f2.wtscale, wcscales=f2.wcscales, act_unsigned=f2.act_unsigned)
        return out.view(b, n, -1)
    return fitting(f2, give)


def power(down, up):
    """The power of two that `down` can take over from `up`."""
    size = lambda x: x.pow(2).mean().sqrt().item()
    return math.floor(min(math.log2(8 / down.abs().max().item()), 0.5 * math.log2(size(up) / size(down) + 1e-12)))


EXTRA = {}          # a LoRA's part for the modulation layers, which are not 4-bit


def block_forward(self, hidden_states, encoder_hidden_states, encoder_hidden_states_mask, temb, image_rotary_emb=None, joint_attention_kwargs=None):
    """The block of Nunchaku's Qwen transformer, with its running sums in float32."""
    import torch
    img, txt = hidden_states.float(), encoder_hidden_states.float()

    def mods(layer):
        p = layer(temb).float()
        p = p.view(p.shape[0], -1, 6).transpose(1, 2)
        if id(layer) in EXTRA:
            down, up = EXTRA[id(layer)]
            p = p + (torch.nn.functional.silu(temb.float()) @ down.T @ up.T).view(p.shape[0], 6, -1)
        a = [q.unsqueeze(1) for q in p.unbind(1)]
        return a[:3], a[3:]

    def bend(x, q):
        return (x * (q[1] + self.scale_shift) + q[0]).clamp(-CEILING, CEILING).to(torch.float16)
    i1, i2 = mods(self.img_mod)
    t1, t2 = mods(self.txt_mod)
    ai, at = self.attn(hidden_states=bend(self.img_norm1(img), i1), encoder_hidden_states=bend(self.txt_norm1(txt), t1),
                       encoder_hidden_states_mask=encoder_hidden_states_mask, image_rotary_emb=image_rotary_emb, **(joint_attention_kwargs or {}))
    img = img + i1[2] * self.attn.to_out[0].by * ai.float()
    txt = txt + t1[2] * self.attn.to_add_out.by * at.float()
    o = self.img_mlp(bend(self.img_norm2(img), i2)).float()
    img = img + i2[2] * self.img_mlp.net[2].by * o
    o = self.txt_mlp(bend(self.txt_norm2(txt), t2)).float()
    txt = txt + t2[2] * self.txt_mlp.net[2].by * o
    return txt, img


def load_model(path=None):
    import nunchaku.models.transformers.utils as files
    import torch
    from nunchaku import NunchakuQwenImageTransformer2DModel
    from nunchaku.models.linear import AWQW4A16Linear
    from nunchaku.models.transformers.transformer_qwenimage import NunchakuQwenImageTransformerBlock
    read_file = files.load_state_dict_in_safetensors

    def balanced(*a, **k):
        sd, meta = read_file(*a, **k)
        for d in [x for x in sd if x.endswith('.proj_down')]:
            u = d[:-4] + 'up'
            down, up = sd[d].float(), sd[u].float()
            by = power(down, up) if down.any() and up.any() else 0
            if by > 0:
                sd[d], sd[u] = (down * 2.0 ** by).to(torch.bfloat16), (up * 2.0 ** -by).to(torch.bfloat16)
        return sd, meta
    files.load_state_dict_in_safetensors = balanced
    # straight to the card: Colab's 12.7 GB of memory cannot hold the file as well
    model = NunchakuQwenImageTransformer2DModel.from_pretrained(path or MODEL, torch_dtype=torch.float16, device='cuda')
    files.load_state_dict_in_safetensors = read_file
    for m in model.modules():
        if isinstance(m, AWQW4A16Linear):
            for p in m.parameters(recurse=False):
                if p.is_floating_point():
                    p.data = p.data.to(torch.float16)
    NunchakuQwenImageTransformerBlock.forward = block_forward
    for b in model.transformer_blocks:
        a = b.attn
        for m in (a.to_out[0], a.to_add_out, b.img_mlp.net[2], b.txt_mlp.net[2]):
            m.by = SMALL
        # q and k are normalised after this, and v stays small
        a.to_qkv.forward, a.add_qkv_proj.forward = partial(run, a.to_qkv, act=SMALL, bias=SMALL), partial(run, a.add_qkv_proj, act=SMALL, bias=SMALL)
        a.to_out[0].forward, a.to_add_out.forward = partial(last, a.to_out[0]), partial(last, a.to_add_out)
        b.img_mlp.forward, b.txt_mlp.forward = partial(mlp, b.img_mlp), partial(mlp, b.txt_mlp)
    model.proj_out.register_forward_hook(lambda m, i, o: o.to(torch.float16))
    for m in (model.norm_out, model.proj_out):
        for p in m.parameters():
            p.data = p.data.float()
    return model


def add_lora(model, path, strength):
    """Joins a LoRA to the low-rank part that every 4-bit layer has anyway. Returns (layers used, layers in the file)."""
    import torch
    from nunchaku.lora.flux.nunchaku_converter import pack_lowrank_weight as pack, unpack_lowrank_weight as unpack
    from safetensors.torch import load_file
    parts, used = {}, 0
    for k, v in load_file(path).items():
        k = k.removeprefix('diffusion_model.').replace('.default.weight', '').replace('.weight', '')
        if not k.endswith(('.lora_A', '.lora_B')):
            sys.exit(f'{path}: {k} is not a part this tool knows (lora_A and lora_B)')
        parts.setdefault(k[:-7], {})[k[-1]] = v         # one layer at a time goes to the card: a whole one of rank 128 does not fit
    for i, b in enumerate(model.transformer_blocks):
        at = f'transformer_blocks.{i}.'
        layers = [(b.attn.to_qkv, ['attn.to_q', 'attn.to_k', 'attn.to_v']), (b.attn.add_qkv_proj, ['attn.add_q_proj', 'attn.add_k_proj', 'attn.add_v_proj']),
                  (b.attn.to_out[0], ['attn.to_out.0']), (b.attn.to_add_out, ['attn.to_add_out'])]
        for x in ('img', 'txt'):
            net = getattr(b, x + '_mlp').net
            layers += [(net[0].proj, [f'{x}_mlp.net.0.proj']), (net[2], [f'{x}_mlp.net.2'])]
            mod = parts.get(at + f'{x}_mod.1')
            if mod:
                EXTRA[id(getattr(b, x + '_mod'))] = (mod['A'].cuda().float(), mod['B'].cuda().float() * strength)
                used += 1
        for m, names in layers:
            if not all(at + n in parts for n in names):
                continue
            down = torch.cat([parts[at + n]['A'].cuda().float() for n in names])
            up = torch.block_diag(*[parts[at + n]['B'].cuda().float() for n in names]) * strength
            by = power(down, up)
            d0, u0 = unpack(m.proj_down.data, down=True), unpack(m.proj_up.data, down=False)
            d1 = pack(torch.cat([d0, (down * 2.0 ** by).to(d0.dtype)]), down=True)
            u1 = pack(torch.cat([u0, (up * 2.0 ** -by).to(u0.dtype)], 1), down=False)
            m.proj_down, m.proj_up = torch.nn.Parameter(d1, requires_grad=False), torch.nn.Parameter(u1, requires_grad=False)
            m.rank = d1.shape[1]
            used += len(names)
    for name in ('img_in', 'txt_in', 'norm_out.linear', 'proj_out'):         # these are not 4-bit
        if name in parts:
            w = model.get_submodule(name).weight
            w.data = (w.data.float() + strength * parts[name]['B'].cuda().float() @ parts[name]['A'].cuda().float()).to(w.dtype)
            used += 1
    return used, len(parts)


def weights_of(model):
    """Everything add_lora changes, to put it back before the next LoRA."""
    from nunchaku.models.linear import SVDQW4A4Linear
    import torch
    kept = [(m, m.proj_down.data.cpu(), m.proj_up.data.cpu(), m.rank) for m in model.modules() if isinstance(m, SVDQW4A4Linear)]
    plain = [(w, w.data) for w in (model.img_in.weight, model.txt_in.weight, model.norm_out.linear.weight, model.proj_out.weight)]

    def back():
        EXTRA.clear()
        for m, d, u, r in kept:
            m.proj_down, m.proj_up = (torch.nn.Parameter(x.cuda(), requires_grad=False) for x in (d, u))
            m.rank = r
        for w, x in plain:
            w.data = x
    return back


def finished(name, y):
    """The model's answer (3 x H x W, 0 to 1) as the picture other programs expect."""
    import numpy as np
    if name == 'basecolor':                  # the answer is linear light, a PNG is sRGB
        y = np.where(y <= 0.0031308, 12.92 * y, 1.055 * np.maximum(y, 0.0031308) ** (1 / 2.4) - 0.055)
    if name in ('basecolor', 'normal'):      # the normals are OpenGL's: green points up
        return (y.transpose(1, 2, 0) * 255).round().astype(np.uint8)
    y = y.mean(0)
    if name == 'height':                     # the answer is the distance from the camera: near is dark
        y = 1 - y
    return (y * 255).round().astype(np.uint8)


def maps(a):
    """One step at t = 0.499, as in Marigold V2: the texture's latents minus what the model predicts are the map's latents."""
    import numpy as np
    import torch
    from diffusers import AutoencoderKLQwenImage, QwenImageEditPipeline
    from diffusers.loaders.single_file_utils import convert_wan_vae_to_diffusers
    from PIL import Image
    from safetensors.torch import load_file
    t, out, bad = time.time(), Path(a.out), 0
    out.mkdir(parents=True, exist_ok=True)
    model = load_model(FULL)
    back = weights_of(model)
    vae = AutoencoderKLQwenImage.from_pretrained(BASE + '/vae', torch_dtype=torch.float16).to('cuda')
    vae.enable_tiling()         # beside a LoRA of rank 128 there is no room for the whole picture at once
    mean, std = (torch.tensor(x, device='cuda').view(1, -1, 1, 1, 1) for x in (vae.config.latents_mean, vae.config.latents_std))
    print(f'loaded in {time.time() - t:.0f} s', flush=True)
    for name in a.only.split(','):
        words, eye = MAPS[name]
        t = time.time()
        back()
        used = add_lora(model, TATAMI / f'loras/comfy_tatami_{name}.safetensors', 1.0)
        torch.cuda.empty_cache()
        vae.load_state_dict(convert_wan_vae_to_diffusers(load_file(TATAMI / f'vae/marigold_v2_{eye}_vae.safetensors')))
        e = load_file(TATAMI / f'embeddings/marigold_v2_{words}_conditioning.safetensors')['conditioning'].to('cuda', torch.float16)
        print(f'{name}: LoRA layers used {used[0]} of {used[1]}, {time.time() - t:.0f} s', flush=True)
        for f in a.pictures:
            t = time.time()
            im = Image.open(f).convert('RGB').resize((a.side, a.side), Image.LANCZOS)
            x = torch.from_numpy(np.asarray(im).copy()).permute(2, 0, 1)[None, :, None].to('cuda', torch.float16) / 127.5 - 1
            with torch.inference_mode():
                z = (vae.encode(x).latent_dist.mode().float() - mean) / std
                b, c, _, h, w = z.shape
                p = model(hidden_states=QwenImageEditPipeline._pack_latents(z[:, :, 0], b, c, h, w).to(torch.float16), timestep=torch.full((b,), 0.499, device='cuda', dtype=torch.float16),
                          encoder_hidden_states=e, encoder_hidden_states_mask=torch.ones(e.shape[:2], dtype=torch.long, device='cuda'),
                          img_shapes=[[(1, h // 2, w // 2)]] * b, txt_seq_lens=[e.shape[1]] * b, return_dict=False)[0]
                p = QwenImageEditPipeline._unpack_latents(p, h * 8, w * 8, 8).float()
                y = vae.decode(((z - p) * std + mean).to(torch.float16)).sample[0, :, 0].float()
            if not torch.isfinite(y).all():
                bad += 1
                print(f'{Path(f).stem}_{name} BROKEN NUMBERS')
                continue
            y = Image.fromarray(finished(name, ((y.clamp(-1, 1) + 1) / 2).cpu().numpy()))
            y.save(out / f'{Path(f).stem}_{name}.png')
            print(f'{Path(f).stem}_{name}.png {time.time() - t:.0f} s', flush=True)
    print(f'peak {torch.cuda.max_memory_allocated() / 2 ** 30:.1f} GB of the card')
    return bad


def draw(a):
    import diffusers.pipelines.qwenimage.pipeline_qwenimage_edit_plus as plus
    import torch
    from diffusers import AutoencoderKLQwenImage, FlowMatchEulerDiscreteScheduler, QwenImageEditPlusPipeline
    from PIL import Image
    t, (w, h) = time.time(), map(int, a.size.split('x'))
    # the pictures go in as large as the picture that comes out; with smaller ones the model ignores the camera guide
    plus.VAE_IMAGE_SIZE = min(w * h, 1024 * 1024)
    model = load_model()
    for one in a.lora:
        path, _, strength = one.rpartition('=')
        print('LoRA', path, 'layers used: %d of %d' % add_lora(model, path, float(strength)))
    vae = AutoencoderKLQwenImage.from_pretrained(BASE + '/vae', torch_dtype=torch.float16).to('cuda')
    vae.enable_tiling()
    steps = FlowMatchEulerDiscreteScheduler.from_config({
        'base_image_seq_len': 256, 'base_shift': math.log(3), 'max_image_seq_len': 8192, 'max_shift': math.log(3), 'num_train_timesteps': 1000,
        'shift': 1.0, 'shift_terminal': None, 'time_shift_type': 'exponential', 'use_dynamic_shifting': True})
    pipe = QwenImageEditPlusPipeline(scheduler=steps, vae=vae, text_encoder=None, tokenizer=None, processor=None, transformer=model)
    pipe.set_progress_bar_config(disable=True)
    print(f'loaded in {time.time() - t:.0f} s', flush=True)
    jobs, out, bad = torch.load(a.emb), Path(a.out), 0
    out.mkdir(parents=True, exist_ok=True)
    for key in a.keys or jobs:
        t, j = time.time(), jobs[key]
        mask = torch.ones(j['e'].shape[:2], dtype=torch.long) if j['m'] is None else j['m']
        with torch.inference_mode():
            im = pipe(image=[Image.open(f).convert('RGB') for f in j['pics']], prompt_embeds=j['e'].to('cuda', torch.float16), prompt_embeds_mask=mask.to('cuda'),
                      height=h, width=w, num_inference_steps=4, true_cfg_scale=1.0, generator=torch.Generator('cuda').manual_seed(a.seed)).images[0]
        im.save(out / f'{key}.png')
        low, high = im.convert('L').getextrema()
        flat = high - low < 20                 # an overflow gives one colour
        bad += flat
        print(f'{key}.png {time.time() - t:.0f} s' + (' EMPTY PICTURE' if flat else ''), flush=True)
    print(f'peak {torch.cuda.max_memory_allocated() / 2 ** 30:.1f} GB of the card')
    return bad


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    s = p.add_subparsers(dest='do', required=True)
    e = s.add_parser('encode')
    e.add_argument('jobs')
    e.add_argument('emb')
    d = s.add_parser('draw')
    d.add_argument('emb')
    d.add_argument('out')
    d.add_argument('keys', nargs='*')
    d.add_argument('--size', default='768x768')
    d.add_argument('--seed', type=int, default=0)
    d.add_argument('--lora', action='append', default=[], metavar='FILE=STRENGTH')
    m = s.add_parser('maps')
    m.add_argument('out')
    m.add_argument('pictures', nargs='+')
    m.add_argument('--only', default=','.join(MAPS))
    m.add_argument('--side', type=int, default=1024)
    a = p.parse_args()
    if a.do == 'encode':
        encode(a.jobs, a.emb)
    else:
        sys.exit(1 if (maps if a.do == 'maps' else draw)(a) else 0)
