"""Motion blur from sub-frames: render.py --sub N draws N pictures for every frame (shot_driver.gd spreads their times over the
shutter) and this averages each group of N into one frame, in linear light, as a film's shutter does."""
from pathlib import Path

import numpy as np
from PIL import Image


def to_linear(x):
    return np.where(x <= 0.04045, x / 12.92, ((x + 0.055) / 1.055) ** 2.4)


def to_srgb(x):
    return np.where(x <= 0.0031308, x * 12.92, 1.055 * np.power(np.maximum(x, 0.0), 1 / 2.4) - 0.055)


def mean_of(files):
    acc = None
    for f in files:
        x = to_linear(np.asarray(Image.open(f).convert('RGB'), np.float32) / 255.0)
        acc = x if acc is None else acc + x
    return Image.fromarray(np.clip(np.round(to_srgb(acc / len(files)) * 255.0), 0, 255).astype(np.uint8))


def average(seq, sub):
    """seq: a folder of frameNNNNNNNN.png, sub of them a frame; leaves one frameNNNNNNNN.png a frame. Returns (sub-frames, frames)."""
    seq = Path(seq)
    raw = sorted(seq.glob('frame*.png'))
    n = len(raw) // sub
    for f in range(n):
        mean_of(raw[f * sub:(f + 1) * sub]).save(seq / f'blur{f:08d}.png')
    for p in raw:
        p.unlink()
    for f, p in enumerate(sorted(seq.glob('blur*.png'))):
        p.rename(seq / f'frame{f:08d}.png')
    return len(raw), n
