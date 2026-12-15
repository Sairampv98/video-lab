"""Burn the few labels of s03 into the style-pass video with ffmpeg drawtext (Inter, the studio palette), timed from
timeline.json. Usage: python -I labels.py <in.mp4> <out.mp4>"""
import json, subprocess as sp, sys
from pathlib import Path
HERE = Path(__file__).resolve().parent; STUDIO = HERE.parents[1]
E = json.loads((HERE / 'timeline.json').read_text(encoding='utf-8'))['events']
font = (STUDIO / 'fonts' / 'Inter-ExtraBold.otf').as_posix().replace(':', '\\:')
def dt(text, x, y, size, color, a, b, box=None):
    alpha = f"if(lt(t\\,{a})\\,0\\,if(lt(t\\,{a + 0.3})\\,(t-{a})/0.3\\,if(lt(t\\,{b - 0.3})\\,1\\,if(lt(t\\,{b})\\,({b}-t)/0.3\\,0))))"
    bx = f":box=1:boxcolor={box}:boxborderw=22" if box else ''
    return f"drawtext=fontfile='{font}':text='{text}':x={x}:y={y}:fontsize={size}:fontcolor={color}:alpha='{alpha}'{bx}"
END = 1e4
L = [dt('1 to 100', 96, 80, 72, '0x1B1F2A', E['number'] - 0.2, E['guess'] - 0.3),
     dt('higher or lower?', 96, 170, 52, '0x3B82F6', E['higher'], E['guess'] - 0.3),
     dt('first guess\\: 50', 96, 80, 72, '0xB07A00', E['fifty'], E['half'] - 0.3),
     dt('half the numbers are gone', 96, 80, 66, '0x1B1F2A', E['half'], E['other'] - 0.3),
     dt('higher → 1 to 50 are dead', 96, 170, 52, '0xEF4444', E['dead'] - 0.2, E['other'] - 0.3),
     dt('guess 30 → 70 may be left', 'w-tw-96', 80, 66, '0x1B1F2A', E['risk'] - 0.2, END),
     dt('the bigger piece', 'w-tw-96', 170, 52, '0xEF4444', E['bigger'] - 0.2, END)]
flt = HERE / 'labels.ffscript'; flt.write_text(','.join(L), encoding='utf-8')
r = sp.run(['ffmpeg', '-v', 'error', '-y', '-i', sys.argv[1], '-/vf', str(flt), '-c:v', 'libx264', '-crf', '14', '-preset', 'medium', '-pix_fmt', 'yuv420p', sys.argv[2]])
sys.exit(r.returncode)
