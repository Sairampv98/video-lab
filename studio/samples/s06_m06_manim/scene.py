"""Sample s06 (M06 Manim CE, Cairo on the CPU): e01-08 "why halving is the limit". A binary decision tree grows from
the top centre (16 leaves = 16 possible secrets), one answer keeps half the leaves (survivors teal, the rest 30 %),
and the inequality builds in the right third: n / 2^k left, 2^k >= n, k >= log2 n, a million needs 20.
Every play() waits for its spoken word from timeline.json (no LaTeX: Pango text, TransformMatchingShapes).

  python -m manim render -r 1920,1080 --fps 30 --media_dir <out> scene.py Limit
"""
import json
from pathlib import Path
from manim import *
import manimpango
HERE = Path(__file__).resolve().parent
FONTS = HERE.parents[1] / 'fonts'
for f in list(FONTS.glob('*.otf')) + list(FONTS.glob('*.ttf')):
    manimpango.register_font(str(f))
TL = json.loads((HERE / 'timeline.json').read_text(encoding='utf-8')); E = TL['events']
config.background_color = '#F7F3EA'
INK, INK2, LOW, HIGH, MID, FOUND, OUTC, ACC = '#1B1F2A', '#4A5262', '#3B82F6', '#EF4444', '#F5B731', '#2EC4B6', '#C9C1B1', '#8B5CF6'
SANS, MONO = 'Inter', 'JetBrains Mono'


class Limit(Scene):
    def at(self, t):                       # wait until the spoken time t
        if t > self.clock + 1 / 30:
            self.wait(t - self.clock); self.clock = t
    def play_t(self, *anims, run_time=0.6):
        self.play(*anims, run_time=run_time); self.clock += run_time

    def construct(self):
        self.clock = 0.0
        title = Text('Why nothing beats halving', font=SANS, weight=BOLD, color=INK).scale(0.62).to_corner(UL, buff=0.5)
        # tree: 4 levels of questions, 16 leaves, in the left two thirds
        X0, Y0, DY, W = -2.2, 2.3, 1.15, 9.2
        nodes, edges, labels = {}, [], []
        def pos(d, i): return np.array([X0 - W / 2 + (i + 0.5) * W / 2 ** d, Y0 - d * DY, 0])
        for d in range(5):
            for i in range(2 ** d):
                p = pos(d, i)
                if d < 4: m = Circle(radius=0.2 if d else 0.3, color=INK, stroke_width=4).set_fill('#FFFBF2', 1).move_to(p)
                else: m = RoundedRectangle(corner_radius=0.06, width=0.44, height=0.44, color=INK, stroke_width=3).set_fill('#FFFBF2', 1).move_to(p)
                nodes[(d, i)] = m
                if d:
                    e = Line(pos(d - 1, i // 2), p, color=INK2, stroke_width=3).set_z_index(-1); edges.append(((d, i), e))
        q = Text('?', font=SANS, weight=BOLD, color=INK).scale(0.5).move_to(nodes[(0, 0)])
        yes = Text('yes', font=SANS, weight=BOLD, color=FOUND).scale(0.42).move_to((pos(0, 0) + pos(1, 0)) / 2 + LEFT * 0.55 + UP * 0.12)
        no = Text('no', font=SANS, weight=BOLD, color=HIGH).scale(0.42).move_to((pos(0, 0) + pos(1, 1)) / 2 + RIGHT * 0.5 + UP * 0.12)
        leaf_nums = VGroup(*[Text(str(i + 1), font=MONO, color=INK2).scale(0.3).move_to(nodes[(4, i)]) for i in range(16)])
        self.at(E['why'] - 0.3); self.play_t(FadeIn(title, shift=DOWN * 0.2), run_time=0.5)
        e01 = [e for k, e in edges if k[0] == 1]
        # the first question appears with the title ("yes-or-no questions"), so the opening is not empty
        self.play_t(GrowFromCenter(nodes[(0, 0)]), FadeIn(q), run_time=0.4)
        self.at(E['answer'] - 0.3); self.play_t(Indicate(nodes[(0, 0)], color=MID), run_time=0.5)
        self.at(E['yes'] - 0.1); self.play_t(Create(e01[0]), GrowFromCenter(nodes[(1, 0)]), FadeIn(yes), run_time=0.4)
        self.at(E['no'] - 0.1); self.play_t(Create(e01[1]), GrowFromCenter(nodes[(1, 1)]), FadeIn(no), run_time=0.4)
        # the tree grows to the leaves on "picture every possible secret ... tree"
        self.at(E['picture'])
        for d in (2, 3, 4):
            self.play_t(*[Create(e) for k, e in edges if k[0] == d], *[GrowFromCenter(nodes[(d, i)]) for i in range(2 ** d)], run_time=0.45 if d < 4 else 0.6)
        self.play_t(FadeIn(leaf_nums, lag_ratio=0.05), run_time=0.6)
        leaves_lab = Text('16 possible secrets', font=SANS, weight=BOLD, color=INK2).scale(0.42).next_to(VGroup(*[nodes[(4, i)] for i in range(16)]), DOWN, buff=0.25)
        self.at(E['leaf']); self.play_t(FadeIn(leaves_lab, shift=UP * 0.1), run_time=0.4)
        # one question splits the leaves: two groups
        L = VGroup(*[nodes[(4, i)] for i in range(8)]); R = VGroup(*[nodes[(4, i)] for i in range(8, 16)])
        bl = SurroundingRectangle(L, color=LOW, buff=0.12, corner_radius=0.12, stroke_width=5); br = SurroundingRectangle(R, color=HIGH, buff=0.12, corner_radius=0.12, stroke_width=5)
        self.at(E['splits'] - 0.2); self.play_t(Create(bl), Create(br), run_time=0.6)
        # at least half survive: one side glows teal, the other fades to 30 %
        surv = [nodes[(4, i)] for i in range(8, 16)]; gone = [nodes[(4, i)] for i in range(8)] + [leaf_nums[i] for i in range(8)]
        self.at(E['half'] - 0.2)
        self.play_t(*[m.animate.set_fill(FOUND, 1).set_stroke(FOUND) for m in surv], *[m.animate.set_opacity(0.3) for m in gone], bl.animate.set_opacity(0.3),
                    leaves_lab.animate.set_opacity(0), run_time=0.6)
        # the inequality in the right third
        eqx = 4.6
        h1 = Text('after k answers', font=SANS, weight=BOLD, color=INK2).scale(0.5).move_to([eqx, 2.4, 0])
        e1 = Text('≥ n ÷ 2ᵏ left', font=SANS, weight=BOLD, color=INK).scale(0.8).move_to([eqx, 1.6, 0])
        self.at(E['after'] - 0.2); self.play_t(FadeIn(h1, shift=LEFT * 0.2), run_time=0.4)
        self.at(E['over'] - 0.3); self.play_t(Write(e1), run_time=0.8)
        # deeper answers: path down the tree, each level halves again (8 -> 4 -> 2 -> 1)
        path_nodes = [(1, 1), (2, 2), (3, 5), (4, 11)]
        self.play_t(*[nodes[k].animate.set_stroke(MID, 7) for k in path_nodes[:3]], run_time=0.5)
        e2 = Text('2ᵏ ≥ n', font=SANS, weight=BOLD, color=INK).scale(0.95).move_to([eqx, 0.5, 0])
        self.at(E['reach'] - 0.5); self.play_t(TransformMatchingShapes(e1.copy(), e2), run_time=0.9)
        e3 = Text('k ≥ log₂ n', font=SANS, weight=BOLD, color=ACC).scale(0.95).move_to([eqx, -0.5, 0])
        self.play_t(TransformMatchingShapes(e2.copy(), e3), run_time=0.8)
        e4 = Text('1,000,000  →  k ≥ 20', font=SANS, weight=BOLD, color=INK).scale(0.6).move_to([eqx, -1.5, 0])
        e4b = Text('2²⁰ = 1,048,576', font=SANS, color=INK2).scale(0.42).next_to(e4, DOWN, buff=0.2)
        self.at(E['million'] - 0.3); self.play_t(FadeIn(e4, shift=UP * 0.15), run_time=0.5)
        self.at(E['twenty'] - 0.1); self.play_t(e4[-2:].animate.set_color(FOUND), FadeIn(e4b), run_time=0.4)
        box = SurroundingRectangle(e3, color=MID, buff=0.2, corner_radius=0.12, stroke_width=6)
        lim = Text('this is the limit', font=SANS, weight=BOLD, color=HIGH).scale(0.62).next_to(e4b, DOWN, buff=0.35)   # inside the frame, under the column
        self.at(E['trick'] - 0.2); self.play_t(Create(box), run_time=0.6)
        self.at(E['limit'] - 0.2); self.play_t(Write(lim), Indicate(e3, color=ACC, scale_factor=1.08), run_time=0.7)
        self.at(TL['duration'] - 0.05)
