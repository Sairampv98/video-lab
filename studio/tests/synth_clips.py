"""Tiny deterministic clips for the join tests (ffmpeg lavfi, lossless H.264, 320x180 at 30 fps)."""
import subprocess as sp, json, hashlib
from pathlib import Path

W, H, FPS = 320, 180, 30


def make_clip(path, kind, seconds=2.0):
    """kind 'a' = test pattern, 'b' = a colourful mandelbrot-free gradient pattern. Same inputs -> same bytes in the decoded frames."""
    src = {'a': f'testsrc2=s={W}x{H}:r={FPS}:d={seconds}',
           'b': f'gradients=s={W}x{H}:r={FPS}:d={seconds}:seed=7:speed=0.0:c0=0x1d4ed8:c1=0xf59e0b:c2=0x10b981:c3=0xef4444:nb_colors=4',
           'c': f'smptehdbars=s={W}x{H}:r={FPS}:d={seconds}'}[kind]
    sp.run(['ffmpeg', '-hide_banner', '-v', 'error', '-y', '-f', 'lavfi', '-i', src, '-c:v', 'libx264', '-crf', '0', '-preset', 'ultrafast',
            '-pix_fmt', 'yuv420p', '-an', str(path)], check=True)
    return str(path)


def scenes_doc(types, params=None, dur=2.0, length=0.3):
    """A scene list of len(types)+1 scenes; scene i's transition (into i+1) is types[i]."""
    n = len(types) + 1
    sc = []
    for i in range(n):
        ty = types[i] if i < len(types) else 'cut'
        t = {'type': ty, 'length_s': 0.0 if ty in ('cut', 'match') else length}
        t.update((params or {}).get(ty, {}))
        sc.append({'id': f's{i:02d}', 'duration_s': dur, 'transition': t})
    return {'format': 'scenes.v1', 'scenes': sc}


def frame_hash(path, index, w=W, h=H):
    """sha256 of the raw rgb24 bytes of frame `index` of a video, plus a 16x9 thumbnail of it (list of ints)."""
    r = sp.run(['ffmpeg', '-hide_banner', '-v', 'error', '-i', str(path), '-vf', f'select=eq(n\\,{index}),format=rgb24', '-frames:v', '1',
                '-f', 'rawvideo', '-'], capture_output=True)
    raw = r.stdout
    assert len(raw) == w * h * 3, f'frame {index} not read ({len(raw)} bytes)'
    import numpy as np
    arr = np.frombuffer(raw, np.uint8).reshape(h, w, 3)
    thumb = arr.reshape(9, h // 9, 16, w // 16, 3).mean(axis=(1, 3)).round().astype(int)
    return hashlib.sha256(raw).hexdigest(), thumb.flatten().tolist()
