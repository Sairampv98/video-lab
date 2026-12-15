"""s16 video: the thumbnail (slow push) until the voice starts, a 0.6 s crossfade, then the end card (slow push).
Usage: python -I make_video.py <thumb.png> <end.png> <out.mp4>"""
import json, subprocess as sp, sys
from pathlib import Path
HERE = Path(__file__).resolve().parent
tl = json.loads((HERE / 'timeline.json').read_text(encoding='utf-8')); D = tl['duration']; cut = tl['events']['next'] - 0.5
n1, n2 = int((cut + 0.6) * 30), int((D - cut) * 30) + 2
zp = lambda n, z: f"scale=3840:-2,zoompan=z='1+{z}*on/{n}':x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':d={n}:s=1920x1080:fps=30"
f = f"[0:v]{zp(n1, 0.06)},trim=end_frame={n1}[a];[1:v]{zp(n2, 0.05)},trim=end_frame={n2}[b];[a][b]xfade=transition=fade:duration=0.6:offset={cut:.3f},format=yuv420p[v]"
sys.exit(sp.run(['ffmpeg', '-v', 'error', '-y', '-loop', '1', '-i', sys.argv[1], '-loop', '1', '-i', sys.argv[2], '-filter_complex', f, '-map', '[v]',
                 '-t', f'{D:.3f}', '-c:v', 'libx264', '-crf', '14', '-preset', 'medium', sys.argv[3]]).returncode)
