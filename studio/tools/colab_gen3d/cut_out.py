"""Cuts the subject out of its plain background, so that every generator gets the same transparent picture.

    python cut_out.py OUT_DIR PICTURES_DIR WHO [PICTURES_DIR WHO ...]      # WHO_front.png, WHO_left.png ... become WHO_front.png ...

Background is what is close to the colour of the edge and touches the edge, and every larger patch of exactly that colour; the outline gets a soft edge one pixel wide.
"""
import sys
from pathlib import Path
import numpy as np
from PIL import Image
from scipy import ndimage as ni

VIEWS = ('front', 'left', 'back', 'right', 'a45', 'a-45', 'a135', 'a-135')


def cut(im, near=1, speck=0.002):
    """im: a path or a picture. near: how close to the background's colour a shut-in patch has to be; more for pictures that a network drew.
    speck: what is smaller than this share of the body goes"""
    a = np.asarray((im if isinstance(im, Image.Image) else Image.open(im)).convert('RGB')).astype(np.float32)
    edge = np.concatenate([a[0], a[-1], a[:, 0], a[:, -1]])
    off = np.abs(a - np.median(edge, 0)).max(2); lab, _ = ni.label(off <= 10)
    rim = np.unique(np.concatenate([lab[0], lab[-1], lab[:, 0], lab[:, -1]]))
    solid = ~np.isin(lab, rim[rim > 0])
    lab, _ = ni.label((off <= near) & solid)                    # the gap between the legs: background, shut in on all sides
    solid &= ~np.isin(lab, 1 + np.flatnonzero(np.bincount(lab.ravel())[1:] > 60))
    lab, n = ni.label(solid)
    if n > 1:                                                   # specks beside the body go
        size = np.bincount(lab.ravel()); size[0] = 0
        solid = size[lab] > speck * size.max()
    inner = ni.binary_erosion(solid, iterations=1)
    alpha = np.where(inner, 255, np.where(solid, 160, 0)).astype(np.uint8)
    at = ni.distance_transform_edt(~inner, return_distances=False, return_indices=True)         # no rim of the background's colour
    return Image.fromarray(np.dstack([a[at[0], at[1]].astype(np.uint8), alpha]), 'RGBA')


if __name__ == '__main__':
    if len(sys.argv) < 4: sys.exit(__doc__)
    out = Path(sys.argv[1]); out.mkdir(parents=True, exist_ok=True)
    for d, who in zip(sys.argv[2::2], sys.argv[3::2]):
        for v in VIEWS:
            im = cut(Path(d) / f'{who}_{v}.png'); im.save(out / f'{who}_{v}.png')
        print(who, 'front covers', f'{(np.asarray(cut(Path(d) / f"{who}_front.png"))[..., 3] > 0).mean():.1%}')
