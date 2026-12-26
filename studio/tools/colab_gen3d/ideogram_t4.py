"""Edits pictures with Ideogram 4.6 dev in 4 bit (OzzyGT/ideogram_4_6_dev_sdnq_dynamic_4bit) on a free Colab T4.

    ideo/bin/python ideogram_t4.py encode JOBS.json EMB.pt
    ideo/bin/python ideogram_t4.py draw EMB.pt OUT [--size 768x1024] [--seed 1] [--dtype fp16]

JOBS.json as for qwen_t4.py: {"doctor_back": {"pics": ["doctor.png"], "words": "..."}}. The text encoder (5.7 GB) and the picture network
(5.4 GB) are never in memory together: the first command reads words and pictures and ends, the second draws.
Weights: non-commercial licence; commercial use only below US$1M of revenue a year.
"""
import argparse
import json
import time
from pathlib import Path

import sdnq  # noqa: F401  registers the 4-bit layers
import torch
from diffusers import Ideogram46Pipeline as Pipe
from PIL import Image

W = '/content/weights/ideogram'
a = argparse.ArgumentParser(); a.add_argument('do', choices=['encode', 'draw']); a.add_argument('src'); a.add_argument('out')
a.add_argument('--size', default='768x1024'); a.add_argument('--seed', type=int, default=1); a.add_argument('--steps', type=int, default=12); a.add_argument('--dtype', default='fp16', choices=['fp16', 'bf16'])
o = a.parse_args(); D = {'fp16': torch.float16, 'bf16': torch.bfloat16}[o.dtype]; w, h = map(int, o.size.split('x')); t0 = time.time()


def note(s): print(f'[{time.time() - t0:5.0f} s, {torch.cuda.max_memory_allocated() / 1e9:4.1f} GB at most] {s}', flush=True)


if o.do == 'encode':
    p = Pipe.from_pretrained(W, transformer=None, dtype=D).to('cuda'); p.vae.to(torch.float32); note('text encoder loaded')      # the VAE overflows in fp16
    Pipe._ae_channels = json.loads(Path(W + '/transformer/config.json').read_text())['in_channels'] // p.patch_size ** 2      # the pipeline asks the picture network, which is not here
    side = p.vae_scale_factor * p.patch_size; got = {}
    for k, j in json.loads(Path(o.src).read_text()).items():
        pics = [Image.open(Path(o.src).parent / f).convert('RGB') for f in j['pics']]
        with torch.no_grad(): e = p.encode_prompt([j['words']], [pics], h // side, w // side, p.config.max_sequence_length, torch.device('cuda'))
        assert e[0].isfinite().all() and e[1].isfinite().all(), k
        got[k] = [x.cpu() if torch.is_tensor(x) else x for x in e]; note(k)
    torch.save({'size': (w, h), 'jobs': got}, o.out)
else:
    s = torch.load(o.src); w, h = s['size']; Path(o.out).mkdir(parents=True, exist_ok=True)
    p = Pipe.from_pretrained(W, text_encoder=None, dtype=D).to('cuda'); p.vae.to(torch.float32); p.set_progress_bar_config(disable=True); note('picture network loaded')
    dummy = Image.new('RGB', (256, 256))
    for k, e in s['jobs'].items():
        p.encode_prompt = lambda *x, e=e, **y: tuple(v.cuda() if torch.is_tensor(v) else v for v in e)
        # snapback puts the reference's own pixels back where little changed: wrong for another view
        im = p(prompt=['x'], reference_images=[[dummy]], width=w, height=h, num_inference_steps=o.steps, snapback=False, generator=torch.Generator('cuda').manual_seed(o.seed)).images[0]
        im.save(Path(o.out) / f'{k}.png'); lo, hi = im.convert('L').getextrema(); note(f'{k}' + (' EMPTY PICTURE, try --dtype bf16' if hi - lo < 10 else ''))
