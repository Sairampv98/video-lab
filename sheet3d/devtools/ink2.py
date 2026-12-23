"""ink2.py : share of the edge with a drawn line: dark (under 0.7 of the colour behind it) in the outer 0.4% of the height and back to 0.88 of it by 0.9%"""
import glob, os
import numpy as np
from PIL import Image
from scipy import ndimage as N
from rough import S
for c in "walker doctor mannequin police woman sample person bhasuraka shashaka".split():
    out = []
    for f in sorted(glob.glob(str(S / "ab/f4d" / c / "*_mask.png"))):
        if "hull" in f or "top" in f: continue
        im = np.array(Image.open(f.replace("_mask", "")).convert("RGB")).astype(float).mean(2); m = np.array(Image.open(f).convert("L")) > 127; h = m.shape[0]
        dt, ix = N.distance_transform_edt(m, return_indices=True); e = 100 * dt / h; near = ix[0] * m.shape[1] + ix[1]; ids = np.unique(near[m & (e > 1.2) & (e < 1.8)])
        g = lambda lo, hi, fn: fn(im, np.where(m & (e > lo) & (e <= hi), near, -1), ids)
        inn = g(1.0, 1.8, N.median); lo = g(0, .4, N.minimum); back = g(.5, .9, N.maximum); ok = inn > 35
        out.append(f"{os.path.basename(f)[:-9]} {100 * np.mean((lo[ok] < .7 * inn[ok]) & (back[ok] > .88 * inn[ok])):.0f} ({100 * ok.mean():.0f})")
    print(f"{c:10}", " | ".join(out))
