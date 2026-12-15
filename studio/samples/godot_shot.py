"""Helpers to write Godot shot lists (catalogue/godot/project/main.gd format) from a sample's timeline.json.

Times are sample seconds; main.gd frames are 1-based at the timeline's fps (frame 1 = t 0).
"""
import json, math
from pathlib import Path

STUDIO = Path(__file__).resolve().parents[1]
# default scene file; a non-DSA scene passes its own GLB (Shot(..., glb=path)), so nothing here is episode-specific
GLB = (STUDIO / 'catalogue/godot/project/assets/ep01_binary_search.glb').as_posix()


class Shot:
    def __init__(self, tl, sid, hide, glb=None):
        self.tl, self.fps, self.glb = tl, tl['fps'], (Path(glb).as_posix() if glb else GLB)
        self.s = {'id': sid, 'frames': tl['frames'], 'fps': self.fps, 'hide': hide, 'cam_interp': 'hermite',
                  'keys': [], 'mat': [], 'emit': [], 'cam': []}

    def f(self, t):
        return 1 + int(round(t * self.fps))

    def ev(self, name):
        return self.tl['events'][name]

    def cam(self, t, pos, tgt, lens):
        self.s['cam'].append([self.f(t), pos, tgt, lens])

    def key(self, node, prop, t, value):
        self.s['keys'].append([node, prop, value, self.f(t)])

    def mat(self, name, t, rgba):
        self.s['mat'].append([name, rgba, self.f(t)])

    def emit(self, name, t, energy):
        self.s['emit'].append([name, energy, self.f(t)])

    def hinge(self, node, t0, t1, a0, a1, half=1.1, steps=10, ease=lambda p: p * p * (3 - 2 * p)):
        """Rotate a lid about its left edge (Blender Y axis) from a0 to a1 degrees between t0 and t1, as dloc + drot keys."""
        for k in range(steps + 1):
            p = ease(k / steps); th = math.radians(a0 + (a1 - a0) * p)
            t = t0 + (t1 - t0) * k / steps
            self.key(node, 'drot', t, [0, -math.degrees(th), 0])
            self.key(node, 'dloc', t, [half * math.cos(th) - half, 0, half * math.sin(th)])

    def save(self, path, **extra):
        self.s.update(extra)
        spec = {'glb': self.glb, 'shots': [self.s]}
        Path(path).write_text(json.dumps(spec, indent=1), encoding='utf-8')
        return path
