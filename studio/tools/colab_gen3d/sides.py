"""Checks the side views that a network drew, before a model is built from them: python sides.py PICTURES_DIR FRONTS_DIR [--fix]

A side view must be narrower than the front, and its feet show the way it faces: left to the picture's left, right to its right. --fix exchanges two swapped views and
replaces one that faces the wrong way by its mirror image (the first one is kept as WHO_VIEW_drawn.png). A front view in place of a side cannot be put right: draw it again, with another seed.
With feet far apart, as in a step, the toes can mislead it: look at the picture before you use --fix."""
import sys
from pathlib import Path
import numpy as np
from PIL import Image, ImageOps


def shape(f):
    a = np.asarray(Image.open(f).convert('RGBA'))[..., 3] > 128; y, x = np.nonzero(a); return a[y.min():y.max() + 1, x.min():x.max() + 1]


def faces(a):
    """-1 to 1: how far the toes stand out to the right (or left, below 0) of the legs above them, in feet"""
    h = len(a); mid = lambda r: np.nonzero(r)[1]; foot, leg = mid(a[int(h * .965):]), mid(a[int(h * .86):int(h * .92)])
    return ((foot.min() + foot.max()) / 2 - (leg.min() + leg.max()) / 2) / (np.ptp(foot) + 1)


def look(d, fronts, fix=False):
    bad = {}
    for l in sorted(d.glob('*_left.png')):
        w = l.name[:-9]; r = d / f'{w}_right.png'; A, L, R = shape(fronts / f'{w}_front.png'), shape(l), shape(r); body = lambda a: np.median(a[int(len(a) * .55):int(len(a) * .95)].sum(1)) / len(a)
        wide = [v for v, a in (('left', L), ('right', R)) if (a.shape == A.shape or np.mean(np.asarray(Image.fromarray(a).resize((64, 128))) != np.asarray(Image.fromarray(A).resize((64, 128)))) < .06)]
        fl, fr = faces(L), faces(R); said = [f'{v} is the front view' for v in wide]
        if not wide:
            if fl > 0 > fr: said.append('left and right are swapped')
            elif fl > 0: said.append('left shows the right side')
            elif fr < 0: said.append('right shows the left side')
        print(f'{w:8} toes left {fl:+.2f} right {fr:+.2f}  {"; ".join(said) or "good"}')
        if said: bad[w] = said
        if fix and said and not wide:
            a, b = Image.open(l).copy(), Image.open(r).copy()
            for v, im in (('left', a), ('right', b)):
                if (v == 'left' and fl > 0) or (v == 'right' and fr < 0): im.save(d / f'{w}_{v}_drawn.png')
            if fl > 0 > fr: b.save(l); a.save(r)
            elif fl > 0: ImageOps.mirror(b).save(l)
            else: ImageOps.mirror(a).save(r)
    return bad


if __name__ == '__main__':
    p = [Path(x) for x in sys.argv[1:] if x != '--fix']; sys.exit(3 if look(*p, fix='--fix' in sys.argv) and '--fix' not in sys.argv else 0)
