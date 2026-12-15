"""One-command preview of a hand animation made in Blender, with no LLM in the loop (round 3, part H).

    python -I tools/anim_preview.py [--blend round3/anim/e01-01_anim.blend] [--res 960x540] [--look plain]

Steps (each one timed and printed):
  1. Blender (no window): export the reader's animation from the .blend to the fixed path
     round3/pilot/models-anim/e01-01_reader.glb, and the contact markers to round3/pilot/shots/e01-01-hands.markers.json
     (round3/anim/export_anim.py);
  2. Godot: import the new GLB (godot --headless --import);
  3. rebuild the shot e01-01-hands from round3/anim/shotspec.json (previz2godot.py --models);
  4. bake the pages (phys-presets bake_shot.gd with the markers: each page's grab handle follows the right hand's pinch point (Pinch_R) between
     its grab and release markers; the cover turns with it between grab_cover and release_cover);
  5. render in the plain look (Godot Movie Maker; the pilot project renders 1920x1080) and encode at half size,
     960x540, with the am_michael voice-over:
     D:/video-studio-out/round3/anim-preview/e01-01-hands_preview.mp4 (the path is printed at the end).
Warnings from step 4 say when the pinch point is too far (over 30 mm) from a page corner or the cover's edge at a grab
marker; that page then follows its own track. Paths come from studio.env (BLENDER, GODOT, STUDIO_OUT).
"""
import argparse, json, os, subprocess, sys, time
from pathlib import Path

STUDIO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(STUDIO / 'tools'))
from paths import P  # noqa: E402

ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
ap.add_argument('--blend', default=str(STUDIO / 'round3/anim/e01-01_anim.blend'))
ap.add_argument('--res', default='960x540')
ap.add_argument('--look', default='plain')
a = ap.parse_args()

PROJ = STUDIO / 'round3/pilot'
SID = 'e01-01-hands'
GLB = PROJ / 'models-anim/e01-01_reader.glb'
MARKERS = PROJ / f'shots/{SID}.markers.json'
SPEC = STUDIO / 'round3/anim/shotspec.json'
OUT = Path(P('STUDIO_OUT')) / 'round3/anim-preview'
VOICE = Path(P('STUDIO_OUT')) / 'round3/audio/voice/e01-01.wav'
PY = sys.executable
T0 = time.time()


def step(name, cmd, show=('ERROR', 'WARNING', 'BAKE', '  Book_', 'EXPORT', 'BUILD', 'RESULT', 'MEASURE', 'phys-presets', 'Traceback')):
    t = time.time()
    r = subprocess.run(cmd, capture_output=True, text=True, encoding='utf-8', errors='replace')
    lines = [l for l in (r.stdout + r.stderr).splitlines() if any(k in l for k in show)]
    seen = set()
    for l in lines:
        if l not in seen:
            seen.add(l)
            print('   ', l[:320])
    print(f'[{time.time() - t:6.1f} s] {name}' + ('' if r.returncode == 0 else f'  FAILED (exit {r.returncode})'), flush=True)
    if r.returncode != 0:
        sys.exit(r.returncode)


if not SPEC.exists():
    step('write the shot spec', [PY, '-I', str(STUDIO / 'round3/anim/make_spec_contact.py'), '--models', 'hi', '--handoff'])
step('1 export from Blender', [P('BLENDER'), '-b', a.blend, '--python', str(STUDIO / 'round3/anim/export_anim.py'), '--',
                               '--glb', str(GLB), '--markers', str(MARKERS)])
step('2 import in Godot', [P('GODOT'), '--headless', '--path', str(PROJ), '--import'], show=('ERROR',))
step('3 rebuild the shot', [PY, '-I', str(STUDIO / 'tools/previz2godot/previz2godot.py'), str(SPEC), '--project', str(PROJ), '--models'])
step('4 bake the pages', [P('GODOT'), '--headless', '--path', str(PROJ), '--script', 'res://addons/phys_presets/tools/bake_shot.gd', '--',
                          '--scene', f'res://shots/{SID}.tscn', '--markers', f'res://shots/{SID}.markers.json'])
OUT.mkdir(parents=True, exist_ok=True)
step('5 render', [PY, '-I', str(STUDIO / 'tools/previz2godot/render.py'), '--project', str(PROJ), '--shot', SID, '--look', a.look,
                  '--res', a.res, '--out', str(OUT), '--name', 'frames', '--label', 'r3-anim-preview'])
mp4 = OUT / f'{SID}_preview.mp4'
step('6 encode with the voice-over', ['ffmpeg', '-v', 'error', '-y', '-framerate', '24', '-i', str(OUT / 'frames/frame%08d.png'),
                                      '-i', str(VOICE), '-map', '0:v', '-map', '1:a', '-vf', f"scale={a.res.replace('x', ':')}", '-c:v', 'libx264', '-crf', '23', '-preset', 'veryfast',
                                      '-pix_fmt', 'yuv420p', '-c:a', 'aac', '-b:a', '128k', '-af', 'apad', '-shortest',
                                      '-movflags', '+faststart', str(mp4)])
print(f'PREVIEW {mp4}  ({time.time() - T0:.0f} s in all)')
