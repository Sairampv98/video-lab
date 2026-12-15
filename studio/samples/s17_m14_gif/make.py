"""Sample s17 (M14 GIF): a 6 s loop cut from sample 7 (the pointer walk), encoded with gifenc at 640 px, 12 fps.
Writes D:/video-studio-out/samples/s17_m14_gif.gif, an MP4 copy of the GIF for the comparison page, a contact sheet,
and stats.json. Usage: python -I samples/s17_m14_gif/make.py   (needs s07_m07_animejs.mp4)"""
import json, subprocess as sp, sys, time
from pathlib import Path
import psutil
HERE = Path(__file__).resolve().parent; STUDIO = HERE.parents[1]
sys.path.insert(0, str(STUDIO / 'tools'))
from paths import P
OUT = Path(P('STUDIO_OUT')) / 'samples'; W = OUT / 'work' / 's17'; W.mkdir(parents=True, exist_ok=True)
tl = json.loads((STUDIO / 'samples' / 's07_m07_animejs' / 'timeline.json').read_text(encoding='utf-8'))
start = tl['events']['walk'] - 0.45                       # the pointer walk: 13 checks, ends on the teal 63
st = {}
def run(name, cmd):
    t = time.time(); p = psutil.Popen(cmd); peak = 0
    while p.poll() is None:
        try: peak = max(peak, sum(c.memory_info().rss for c in [p] + p.children(recursive=True)))
        except psutil.Error: pass
        time.sleep(0.05)
    st[name] = {'wall_s': round(time.time() - t, 2), 'peak_tree_ram_mb': peak // 2**20}
    if p.returncode: sys.exit(f'{name} failed')
run('cut', ['ffmpeg', '-v', 'error', '-y', '-ss', f'{start:.2f}', '-t', '6', '-i', str(OUT / 's07_m07_animejs.mp4'), '-an', '-c:v', 'libx264', '-crf', '14', str(W / 'cut.mp4')])
run('gifenc', ['node', str(STUDIO / 'catalogue' / 'gifenc' / 'make_gif.mjs'), str(W / 'cut.mp4'), str(OUT / 's17_m14_gif.gif'), '640', '12'])
run('mp4', ['ffmpeg', '-v', 'error', '-y', '-stream_loop', '1', '-i', str(OUT / 's17_m14_gif.gif'), '-vf', 'scale=1280:-2:flags=lanczos,format=yuv420p', '-c:v', 'libx264', '-crf', '18',
            '-movflags', '+faststart', str(OUT / 's17_m14_gif.mp4')])
sp.run(['ffmpeg', '-v', 'error', '-y', '-i', str(OUT / 's17_m14_gif.mp4'), '-vf', 'scale=1280:-2', '-c:v', 'libx264', '-crf', '22', str(OUT / 's17_m14_gif_720p.mp4')])
sp.run(['ffmpeg', '-v', 'error', '-y', '-i', str(OUT / 's17_m14_gif.gif'), '-vf', 'fps=0.5,scale=480:-2,tile=3x1', '-frames:v', '1', '-q:v', '3', str(HERE / 'sheet.jpg')])
(HERE / 'stats.json').write_text(json.dumps(st, indent=1), encoding='utf-8')
print('GIF', OUT / 's17_m14_gif.gif', round((OUT / 's17_m14_gif.gif').stat().st_size / 1e6, 2), 'MB', st)
