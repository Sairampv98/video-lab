"""Draws with Qwen-Image 2.1 in 8 bit on a free Colab T4, with LoRAs.

    ideo/bin/python qwen21_t4.py encode JOBS.json EMB.pt [--size 768x1024]
    ideo/bin/python qwen21_t4.py draw EMB.pt OUT [--lora FILE=1.0 ...] [--seed 1] [--steps 4]

JOBS.json as for qwen_t4.py. The text encoder (4 bit, 6.7 GB) and the picture network (GGUF Q8_0, 7.6 GB) are never in memory together: the first
command reads words and pictures and ends, the second draws. 4 steps need lightx2v's Lightning LoRA; without it take 40.
Weights: Qwen Research License, for research and evaluation only.
"""
import argparse
import json
import sys
import time
from pathlib import Path

import torch
from diffusers import FlowMatchEulerDiscreteScheduler, QwenImage21Pipeline as Pipe, QwenImage21Transformer2DModel as Net
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parent))
from eight_bit import add_lora, from_gguf  # noqa: E402

W = '/content/weights/qwen21'
a = argparse.ArgumentParser(); a.add_argument('do', choices=['encode', 'draw']); a.add_argument('src'); a.add_argument('out'); a.add_argument('--size', default='768x1024')
a.add_argument('--seed', type=int, default=1); a.add_argument('--steps', type=int, default=4); a.add_argument('--lora', action='append', default=[])
o = a.parse_args(); w, h = map(int, o.size.split('x')); t0 = time.time()


def note(s): print(f'[{time.time() - t0:5.0f} s, {torch.cuda.max_memory_allocated() / 1e9:4.1f} GB at most] {s}', flush=True)


class Enough(Exception): pass


with torch.device('meta'): net = Net.from_config(Net.load_config(W, subfolder='transformer'))            # its settings; the weights come below
if o.do == 'encode':
    p = Pipe.from_pretrained(W, transformer=net, vae=None, torch_dtype=torch.float16, device_map=None); note('text encoder loaded'); got = {}; plain = p.encode_prompt
    if p.text_encoder.device.type != 'cuda': p.text_encoder.to('cuda')
    for x in (*p.text_encoder.parameters(), *p.text_encoder.buffers()):      # the parts that are not in 4 bit come in two half-size formats, which one layer cannot mix
        if x.dtype in (torch.float16, torch.bfloat16): x.data = x.data.to(torch.float32)
    Pipe._execution_device = property(lambda s: torch.device('cuda'))

    def keep(*x, **y): raise Enough(plain(*x, **y))                       # the pipeline sizes the pictures itself, so let it run up to here
    p.encode_prompt = keep
    for k, j in json.loads(Path(o.src).read_text()).items():
        pics = [Image.open(Path(o.src).parent / f).convert('RGB') for f in j['pics']]
        try:
            with torch.no_grad(): p(prompt=j['words'], image=pics if len(pics) > 1 else pics[0], width=w, height=h)
        except Enough as e: r = e.args[0]
        assert r[0].isfinite().all(), k
        got[k] = ([x.cpu() if torch.is_tensor(x) else x for x in r], [str((Path(o.src).parent / f).resolve()) for f in j['pics']]); note(k)
    torch.save({'size': (w, h), 'jobs': got}, o.out)
else:
    s = torch.load(o.src); w, h = s['size']; Path(o.out).mkdir(parents=True, exist_ok=True); del net
    from accelerate import init_empty_weights
    with init_empty_weights(): net = Net.from_config(Net.load_config(W, subfolder='transformer'))
    # 8-bit layers multiply in fp16, everything between them is float32: sums inside the network grow past what fp16 can hold
    net = from_gguf(net, W + '/qwen-image-2.1-Q8_0.gguf', torch.float16, others=torch.float32, prefix='model.diffusion_model.', device='cuda').eval()
    assert not [k for k, v in (*net.named_parameters(), *net.named_buffers()) if v.is_meta]
    net.to('cuda'); note('picture network loaded')
    for x in o.lora: f, _, k = x.rpartition('='); add_lora(net, f, float(k))
    p = Pipe.from_pretrained(W, transformer=net, text_encoder=None, torch_dtype=torch.float32); p.vae.to('cuda'); p.set_progress_bar_config(disable=True)
    Pipe._execution_device = property(lambda s: torch.device('cuda')); more = {}
    if o.steps == 4:                                                     # the Lightning LoRA's own schedule
        p.scheduler = FlowMatchEulerDiscreteScheduler.from_config(p.scheduler.config, num_train_timesteps=1000, use_dynamic_shifting=True, time_shift_type='exponential',
                                                                  base_image_seq_len=256, max_image_seq_len=8192, base_shift=0.5, max_shift=0.9, shift_terminal=None)
        more = dict(sigmas=[1.0, 0.75, 0.5, 0.25], use_kv_cache=False)
    plain, raw = p.vae.decode, {}                                        # decoding needs the room the network takes, so it waits until all are drawn

    def keep(z, *x, **y): raise Enough(z.cpu())
    p.vae.decode = keep
    for k, (e, pics) in s['jobs'].items():
        p.encode_prompt = lambda *x, e=e, **y: tuple(v.cuda().float() if torch.is_tensor(v) and v.is_floating_point() else v.cuda() if torch.is_tensor(v) else v for v in e)
        pics = [Image.open(f).convert('RGB') for f in pics]
        try:
            with torch.no_grad(): p(prompt='x', image=pics if len(pics) > 1 else pics[0], width=w, height=h, num_inference_steps=o.steps, generator=torch.Generator('cuda').manual_seed(o.seed), **more)
        except Enough as r: raw[k] = r.args[0]; note(k + ' drawn')
    big = {n: m.by for n, m in net.named_modules() if getattr(m, 'by', 1) > 1}; note(f'layers past the end of fp16: {len(big)}')
    p.transformer = None; del net; import gc; gc.collect(); torch.cuda.empty_cache()
    for k, z in raw.items():
        with torch.no_grad(): d = plain(z.cuda(), return_dict=False)[0]
        im = p.image_processor.postprocess((d[:, :, 0] if d.ndim == 5 else d).float().cpu(), output_type='pil')[0]
        im.convert('RGB').save(Path(o.out) / f'{k}.png'); lo, hi = im.convert('L').getextrema(); note(k + (' EMPTY PICTURE' if hi - lo < 10 else ''))
