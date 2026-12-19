"""Manim Community scene for e05-10: John McCarthy, Lisp (1958-1960), IBM 704 36-bit word -> car / cdr / cons.

Timing aligns strictly to `head_s = 0.5`, `dur_s = 63.1`, `tail_s = 0.5` (total 64.10 s @ 30 fps = 1923 frames).
File time t = 0.5 corresponds to VO local time 0.0.
"""
import json
from pathlib import Path
from manim import *
import manimpango

ROOT = Path(__file__).resolve().parents[2]
FONTS = ROOT / 'studio' / 'fonts'
for name in ['Inter-Bold.otf', 'Inter-Regular.otf', 'Inter-SemiBold.otf', 'JetBrainsMono-Bold.ttf', 'JetBrainsMono-Regular.ttf']:
    fp = FONTS / name
    if fp.exists():
        manimpango.register_font(str(fp))

DATA = json.loads((ROOT / 'studio' / 'episodes' / 'ep05' / 'data' / 'ep05_data.json').read_text(encoding='utf-8'))
SCENE = next(s for s in DATA['scenes'] if s['id'] == 'e05-10')
PARAMS = SCENE.get('params', {})

config.background_color = '#F7F3EA'
INK = '#1B1F2A'
INK2 = '#4A5262'
BLUE = '#3B82F6'
TEAL = '#2EC4B6'
AMBER = '#F5B731'
SLATE = '#64748B'
RED = '#EF4444'
CREAM = '#FFFBF2'
MONO = 'JetBrains Mono'
SANS = 'Inter'


class LispIBM704(Scene):
    def construct(self):
        elapsed = 0.0

        def wait_until(target_s):
            nonlocal elapsed
            dt = target_s - elapsed
            if dt > 0.01:
                self.wait(dt)
                elapsed += dt

        def play_sync(*anims, run_time=1.0):
            nonlocal elapsed
            self.play(*anims, run_time=run_time)
            elapsed += run_time

        # 0.0 .. 0.5s: Head handle gently present
        badge = VGroup(
            RoundedRectangle(corner_radius=0.22, width=6.4, height=0.52, fill_color=INK, fill_opacity=1, stroke_width=0),
            Text('ORIGINS · PART III · MIT LISP (1958–1960)', font=SANS, weight=BOLD, color=CREAM).scale(0.36)
        ).to_corner(UL, buff=0.55)
        badge[1].move_to(badge[0])
        self.add(badge)
        wait_until(0.5)

        # VO 0.25 (file 0.75) .. 14.78 (file 15.28): 1956 Dartmouth Workshop + John McCarthy + functional list idea
        title = Text('1956 Dartmouth Workshop · John McCarthy', font=SANS, weight=BOLD, color=INK).scale(0.68)
        title.next_to(badge, DOWN, buff=0.28, aligned_edge=LEFT)
        card_left = VGroup(
            RoundedRectangle(corner_radius=0.18, width=5.6, height=1.8, fill_color=CREAM, fill_opacity=1, stroke_color=INK, stroke_width=3),
            Text('Low-level IPL cells', font=SANS, weight=BOLD, color=INK2).scale(0.45),
        ).shift(LEFT * 3.3 + UP * 0.5)
        card_left[1].move_to(card_left[0])

        card_right = VGroup(
            RoundedRectangle(corner_radius=0.18, width=5.6, height=1.8, fill_color='#DBEAFE', fill_opacity=1, stroke_color=BLUE, stroke_width=3),
            Text('f(list)  Clean Functions', font=SANS, weight=BOLD, color=BLUE).scale(0.45),
        ).shift(RIGHT * 3.3 + UP * 0.5)
        card_right[1].move_to(card_right[0])
        arrow_mc = Arrow(card_left.get_right(), card_right.get_left(), buff=0.2, color=INK, stroke_width=5)

        play_sync(FadeIn(title, shift=RIGHT * 0.2), FadeIn(card_left), run_time=1.4)
        wait_until(6.5)
        play_sync(GrowArrow(arrow_mc), FadeIn(card_right, shift=RIGHT * 0.2), run_time=1.4)

        # VO 15.06 (file 15.56) .. 23.68 (file 24.18): Lisp 1958 -> CACM 1960
        wait_until(15.3)
        lisp_banner = VGroup(
            RoundedRectangle(corner_radius=0.22, width=11.8, height=1.35, fill_color=INK, fill_opacity=1, stroke_color=AMBER, stroke_width=3),
            Text('LISP · List Processor (MIT 1958, CACM 1960)', font=SANS, weight=BOLD, color=AMBER).scale(0.58),
        ).shift(DOWN * 1.65)
        lisp_banner[1].move_to(lisp_banner[0])
        play_sync(FadeIn(lisp_banner, shift=UP * 0.2), run_time=1.0)
        wait_until(23.5)

        # Clear intro cards smoothly for IBM 704 36-bit register diagram
        play_sync(FadeOut(card_left), FadeOut(card_right), FadeOut(arrow_mc), FadeOut(lisp_banner),
                  Transform(title, Text(f"{PARAMS.get('machine', 'IBM 704 (1958–1960)')} · {PARAMS.get('word_bits', 36)}-bit Word", font=SANS, weight=BOLD, color=INK).scale(0.68).next_to(badge, DOWN, buff=0.28, aligned_edge=LEFT)),
                  run_time=1.0)

        # VO 23.96 (file 24.46) .. 30.53 (file 31.03): 36-bit Memory Word Bar (ticks placed cleanly along bottom rim)
        word_rect = RoundedRectangle(corner_radius=0.14, width=11.6, height=1.3, fill_color='#E2E8F0', fill_opacity=1, stroke_color=INK, stroke_width=4).shift(UP * 0.85)
        word_lbl = Text('Single 36-bit IBM 704 Memory Word  (bits 0..35)', font=MONO, weight=BOLD, color=INK).scale(0.42).move_to(word_rect.get_center() + UP * 0.08)
        ticks = VGroup(*[Line(word_rect.get_bottom() + RIGHT * (i * 11.6 / 12.0 - 5.8), word_rect.get_bottom() + UP * 0.22 + RIGHT * (i * 11.6 / 12.0 - 5.8), stroke_color=SLATE, stroke_width=2) for i in range(1, 12)])
        play_sync(FadeIn(word_rect), FadeIn(word_lbl), FadeIn(ticks), run_time=1.2)
        wait_until(31.0)

        # VO 30.81 (file 31.31) .. 40.37 (file 40.87): Split 36-bit word into Prefix(3) | cdr/Decrement(15) | Tag(3) | car/Address(15)
        seg_specs = [
            ('PRE', '3b', 1.1, SLATE, '#E2E8F0'),
            ('DECREMENT  (cdr)', f"{PARAMS.get('cdr_bits', 15)} bits -> next*", 4.6, TEAL, '#CCFBF1'),
            ('TAG', '3b', 1.1, SLATE, '#E2E8F0'),
            ('ADDRESS  (car)', f"{PARAMS.get('car_bits', 15)} bits -> value", 4.8, BLUE, '#DBEAFE'),
        ]
        blocks = VGroup()
        for nm, sub, w, col, bg in seg_specs:
            r = RoundedRectangle(corner_radius=0.12, width=w, height=1.55, fill_color=bg, fill_opacity=1, stroke_color=col, stroke_width=4)
            t1 = Text(nm, font=MONO, weight=BOLD, color=INK).scale(0.32 if w > 2 else 0.28).move_to(r.get_center() + UP * 0.25)
            t2 = Text(sub, font=MONO, weight=BOLD, color=col if col != SLATE else INK2).scale(0.30 if w > 2 else 0.24).move_to(r.get_center() + DOWN * 0.25)
            blocks.add(VGroup(r, t1, t2))
        blocks.arrange(RIGHT, buff=0.14).move_to(word_rect.get_center())

        play_sync(FadeOut(word_lbl), FadeOut(ticks), FadeOut(word_rect), FadeIn(blocks, lag_ratio=0.12), run_time=1.4)
        wait_until(41.0)

        # VO 40.65 (file 41.15) .. 54.04 (file 54.54): cdr on LEFT under Decrement, car on RIGHT under Address (straight vertical arrows, zero overlap!)
        cdr_box_bg = RoundedRectangle(corner_radius=0.16, width=5.6, height=1.35, fill_color='#F0FDFA', fill_opacity=1, stroke_color=TEAL, stroke_width=3.5)
        cdr_t1 = Text('cdr  (Decrement Register)', font=SANS, weight=BOLD, color='#0F766E').scale(0.38).move_to(cdr_box_bg.get_center() + UP * 0.26)
        cdr_t2 = Text('15-bit link to NEXT cell', font=SANS, color=INK).scale(0.34).move_to(cdr_box_bg.get_center() + DOWN * 0.26)
        cdr_box = VGroup(cdr_box_bg, cdr_t1, cdr_t2).shift(LEFT * 3.15 + DOWN * 1.1)

        car_box_bg = RoundedRectangle(corner_radius=0.16, width=5.6, height=1.35, fill_color='#EFF6FF', fill_opacity=1, stroke_color=BLUE, stroke_width=3.5)
        car_t1 = Text('car  (Address Register)', font=SANS, weight=BOLD, color=BLUE).scale(0.38).move_to(car_box_bg.get_center() + UP * 0.26)
        car_t2 = Text('15-bit VALUE payload', font=SANS, color=INK).scale(0.34).move_to(car_box_bg.get_center() + DOWN * 0.26)
        car_box = VGroup(car_box_bg, car_t1, car_t2).shift(RIGHT * 3.15 + DOWN * 1.1)

        arr_car = Arrow(blocks[3].get_bottom(), car_box.get_top(), buff=0.12, color=BLUE, stroke_width=4)
        arr_cdr = Arrow(blocks[1].get_bottom(), cdr_box.get_top(), buff=0.12, color=TEAL, stroke_width=4)

        play_sync(GrowArrow(arr_car), FadeIn(car_box, shift=DOWN * 0.15), run_time=1.4)
        wait_until(47.0)
        play_sync(GrowArrow(arr_cdr), FadeIn(cdr_box, shift=DOWN * 0.15), run_time=1.4)
        wait_until(54.2)

        # VO 54.32 (file 54.82) .. 64.1: cons pair chain lives on today
        cons_lbl = Text('(cons "Mail" (cons "Sleeper" (cons "Guard" nil)))', font=MONO, weight=BOLD, color=INK).scale(0.46).shift(DOWN * 2.55)
        pair_group = VGroup()
        for idx, nm in enumerate(['Mail', 'Sleeper', 'Guard']):
            bx = VGroup(
                RoundedRectangle(corner_radius=0.1, width=2.4, height=0.72, fill_color=CREAM, fill_opacity=1, stroke_color=INK, stroke_width=3),
                Line(UP * 0.36, DOWN * 0.36, color=INK, stroke_width=2.5).shift(RIGHT * 0.32),
                Text(nm, font=SANS, weight=BOLD, color=INK).scale(0.34).shift(LEFT * 0.42),
                Text('ptr' if idx < 2 else 'nil', font=MONO, weight=BOLD, color=TEAL if idx < 2 else RED).scale(0.30).shift(RIGHT * 0.76),
            )
            pair_group.add(bx)
        pair_group.arrange(RIGHT, buff=0.55).shift(DOWN * 3.3)
        pair_arrows = VGroup(
            Arrow(pair_group[0].get_right(), pair_group[1].get_left(), buff=0.06, color=TEAL, stroke_width=4),
            Arrow(pair_group[1].get_right(), pair_group[2].get_left(), buff=0.06, color=TEAL, stroke_width=4),
        )
        play_sync(FadeIn(cons_lbl), FadeIn(pair_group), Create(pair_arrows), run_time=1.6)
        wait_until(64.10)
