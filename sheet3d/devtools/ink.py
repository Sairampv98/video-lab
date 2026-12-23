"""ink.py : how much darker the edge of each picture is than the surface further in, by distance from the edge in % of the height; median and share of edge places with a clear dark line"""
import numpy as np
from PIL import Image
from scipy import ndimage as N
from rough import S
for c in "walker doctor mannequin police woman sample person bhasuraka shashaka".split():
    for v in ("front", "left"):
        d = S / "ab/f4d" / c; im = np.array(Image.open(d / f"{v}.png").convert("RGB")).astype(float); m = np.array(Image.open(d / f"{v}_mask.png").convert("L")) > 127; h = m.shape[0]
        dt, ix = N.distance_transform_edt(m, return_indices=True); L = im.mean(2); e = 100 * dt / h; near = ix[0] * m.shape[1] + ix[1]
        med = lambda lo, hi: N.median(L, np.where(m & (e > lo) & (e <= hi), near, -1), np.unique(near[m & (e > 1.6) & (e <= 2.2)]))
        inn = med(1.6, 2.2); prof = [med(a, b) for a, b in ((0, .2), (.2, .4), (.4, .6), (.6, .8), (.8, 1.1), (1.1, 1.6))]
        r = [np.nanmedian(p - inn) for p in prof]; dark = np.nanmin(prof[:4], 0) < 0.65 * inn - 5; print(f"{c:10} {v:5}", " ".join(f"{x:6.1f}" for x in r), f"  dark line on {100 * np.nanmean(dark[inn > 60]):.0f}% of the edge")
