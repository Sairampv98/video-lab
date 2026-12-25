"""Binary search on a sorted array, as one explainer scene in Manim CE (Cairo, on the CPU): cloud batch 33, method M06.

The array, the number looked for, the length and the title come from params.json beside this file (or --params FILE through
the environment variable PARAMS), so the same scene class serves any array: low and high pointers stand under the ends, the
middle cell lights up and is compared with the target, the half that can't hold it greys out, and the pointers move in,
until the middle is the target. The steps share the length evenly; no LaTeX (Pango text).

  python -m manim render -r 960,540 --fps 24 --media_dir OUT scene.py BinarySearch
"""
import json
import os
from pathlib import Path

import manimpango
from manim import *

HERE = Path(__file__).resolve().parent
FONTS = HERE.parents[1] / 'fonts'
for f in list(FONTS.glob('*.otf')) + list(FONTS.glob('*.ttf')):
    manimpango.register_font(str(f))
P = json.loads(Path(os.environ.get('PARAMS', HERE / 'params.json')).read_text(encoding='utf-8'))
config.background_color = '#F7F3EA'
INK, DIM, LOW, HIGH, MID, FOUND = '#1B1F2A', '#C9C1B1', '#3B82F6', '#EF4444', '#F5B731', '#2EC4B6'
SANS, MONO = 'Inter', 'JetBrains Mono'


def steps(a, target):
    """the (low, mid, high) of each look, in order, ending where a[mid] == target (or the last look when it isn't there)"""
    lo, hi, out = 0, len(a) - 1, []
    while lo <= hi:
        mid = (lo + hi) // 2
        out.append((lo, mid, hi))
        if a[mid] == target:
            break
        lo, hi = (mid + 1, hi) if a[mid] < target else (lo, mid - 1)
    return out


class BinarySearch(Scene):
    def construct(self):
        a, target, total = P['array'], P['target'], float(P.get('length_s', 10.0))
        looks = steps(a, target)
        n = len(a)
        w = min(1.0, 13.0 / n)
        cells = VGroup(*[Square(w, stroke_color=INK, stroke_width=3) for _ in a]).arrange(RIGHT, buff=0.06).shift(UP * 0.2)
        nums = VGroup(*[Text(str(v), font=MONO, color=INK).scale(0.42).move_to(c) for v, c in zip(a, cells)])
        idx = VGroup(*[Text(str(i), font=MONO, color=DIM).scale(0.24).next_to(c, UP, buff=0.1) for i, c in enumerate(cells)])
        title = Text(P.get('title', f'Binary search: find {target}'), font=SANS, weight=BOLD, color=INK).scale(0.6).to_edge(UP, buff=0.5)
        note = Text(' ', font=SANS, color=INK).scale(0.45).to_edge(DOWN, buff=0.7)
        intro, outro = 1.2, 1.0
        per = (total - intro - outro) / len(looks)
        self.play(FadeIn(title), LaggedStart(*[FadeIn(VGroup(c, t, i)) for c, t, i in zip(cells, nums, idx)], lag_ratio=0.04),
                  run_time=intro)
        lo_m = Text('low', font=SANS, color=LOW).scale(0.36).next_to(cells[0], DOWN, buff=0.25)
        hi_m = Text('high', font=SANS, color=HIGH).scale(0.36).next_to(cells[-1], DOWN, buff=0.25)
        gone = set()
        for k, (lo, mid, hi) in enumerate(looks):
            mid_m = Text('mid', font=SANS, color=MID).scale(0.36).next_to(cells[mid], DOWN, buff=0.62)
            apart = 0.34 if lo == hi else 0.0                          # low and high on one cell stand side by side
            to_lo = cells[lo].get_bottom() + DOWN * 0.37 + LEFT * apart
            to_hi = cells[hi].get_bottom() + DOWN * 0.37 + RIGHT * apart
            moves = [lo_m.animate.move_to(to_lo), hi_m.animate.move_to(to_hi)] if k else [FadeIn(lo_m), FadeIn(hi_m)]
            self.play(*moves, FadeIn(mid_m), cells[mid].animate.set_fill(MID, 0.55), run_time=per * 0.4)
            v = a[mid]
            if v == target:
                said, colour = f'{v} = {target}: found at index {mid}', FOUND
            else:
                said, colour = (f'{v} < {target}: drop the left half', INK) if v < target else (f'{v} > {target}: drop the right half', INK)
            new_note = Text(said, font=SANS, color=colour).scale(0.45).to_edge(DOWN, buff=0.7)
            self.play(Transform(note, new_note), run_time=per * 0.25)
            if v == target:
                self.play(cells[mid].animate.set_fill(FOUND, 0.9), Indicate(nums[mid], color=INK), run_time=per * 0.35)
            else:
                drop = range(lo, mid + 1) if v < target else range(mid, hi + 1)
                fade = [m for i in drop if i not in gone for m in (cells[i].animate.set_fill(DIM, 0.5).set_stroke(DIM), nums[i].animate.set_color(DIM))]
                gone.update(drop)
                self.play(*fade, FadeOut(mid_m), run_time=per * 0.35)
        if a[looks[-1][1]] != target:                       # low passed high: it isn't there
            self.play(Transform(note, Text(f'low passed high: {target} is not in the array', font=SANS, color=HIGH).scale(0.45)
                                     .to_edge(DOWN, buff=0.7)), run_time=0.3)
        self.wait(max(1 / config.frame_rate, total - self.renderer.time))      # end at the asked length
