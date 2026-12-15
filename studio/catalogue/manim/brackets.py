"""Manim (Community Edition): Episode 3 "are the brackets balanced?" for ( [ { } ] ) and then ( ].

Manim draws vector shapes (VMobjects: Bezier paths) with Cairo on the CPU, one frame at a time, and pipes the
frames into ffmpeg (through PyAV). A Scene's construct() is a script: self.play(animation, run_time=...) renders
that many frames; Transform morphs one shape's points into another's. Time is frame-based, so output is repeatable.
Text uses Pango (no LaTeX needed); we register the studio's OFL fonts from files.

  manim render -r 1920,1080 --fps 30 --media_dir <out> brackets.py BracketCheck
"""
from pathlib import Path
from manim import *
import manimpango

FONTS = Path(__file__).resolve().parents[2] / 'fonts'
for f in FONTS.glob('*.otf'):
    manimpango.register_font(str(f))
for f in FONTS.glob('*.ttf'):
    manimpango.register_font(str(f))
config.background_color = '#F7F3EA'
INK, INK2, OPEN, OK, BAD, CREAM = '#1B1F2A', '#4A5262', '#3B82F6', '#2EC4B6', '#EF4444', '#FFFBF2'
PAIR = {')': '(', ']': '[', '}': '{'}
MONO, SANS = 'JetBrains Mono', 'Inter'


def plate(ch):
    box = RoundedRectangle(corner_radius=0.12, width=1.6, height=0.55, fill_color=OPEN, fill_opacity=1, stroke_color=INK, stroke_width=4)
    return VGroup(box, Text(ch, font=MONO, color=CREAM, weight=BOLD).scale(0.6).move_to(box))


class BracketCheck(Scene):
    def check(self, s, y_text):
        chars = VGroup(*[Text(c, font=MONO, color=INK, weight=BOLD).scale(1.1) for c in s]).arrange(RIGHT, buff=0.35).move_to([0, y_text, 0])
        self.play(FadeIn(chars, shift=DOWN * 0.2), run_time=0.5)
        cursor = Triangle(color=INK2, fill_opacity=1).scale(0.12).rotate(PI).next_to(chars[0], UP, buff=0.15)
        self.add(cursor)
        stack = []                  # list of plate mobjects; bottom at y = -2.6
        base = Line([-1.0, -2.95, 0], [1.0, -2.95, 0], color=INK, stroke_width=8)
        self.add(base)
        for i, c in enumerate(s):
            self.play(cursor.animate.next_to(chars[i], UP, buff=0.15), run_time=0.25)
            if c in '([{':
                p = plate(c).move_to(chars[i])
                self.play(p.animate.move_to([0, -2.6 + 0.62 * len(stack), 0]), chars[i].animate.set_color(OPEN), run_time=0.45)
                stack.append(p)
            else:
                top = stack[-1] if stack else None
                ok = top is not None and top[1].text == PAIR[c]
                if ok:
                    self.play(chars[i].animate.set_color(OK), top[0].animate.set_fill(OK), run_time=0.3)
                    self.play(FadeOut(stack.pop(), shift=RIGHT * 2.5), run_time=0.35)
                else:
                    self.play(Indicate(chars[i], color=BAD), run_time=0.4)          # Indicate flashes, then restores the colour
                    self.play(chars[i].animate.set_color(BAD), *([top[0].animate.set_fill(BAD)] if top else []), run_time=0.2)
                    return False, VGroup(chars, cursor, base, *stack)
        return not stack, VGroup(chars, cursor, base, *stack)

    def construct(self):
        title = Text('Are the brackets balanced?', font=SANS, weight=BOLD, color=INK).scale(0.8).to_edge(UP, buff=0.5)
        self.play(Write(title), run_time=0.4)
        ok, g = self.check('([{}])', 1.6)
        verdict = Text('balanced: every closer met its partner on top', font=SANS, color=OK).scale(0.55).move_to([0, 0.6, 0])
        self.play(FadeIn(verdict), run_time=0.3); self.wait(0.3)
        self.play(FadeOut(g), FadeOut(verdict), run_time=0.3)
        ok, g = self.check('(]', 1.6)
        verdict = Text('not balanced: ] found ( on top', font=SANS, color=BAD).scale(0.55).move_to([0, 0.6, 0])
        self.play(FadeIn(verdict), run_time=0.3); self.wait(0.5)
