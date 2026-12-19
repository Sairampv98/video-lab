"""Build the Round 5 comparison sheets from the fx_bench outputs.

Reads $STUDIO_OUT/round5/fx_bench/godot_<fx>.avi (frame 6) and blender_<fx>/frame_0006.png, scales
each to 480x270 and writes two 2-row sheets (Godot top, Blender bottom) into _compare/.
Usage: <venv python> -I round5/fx_bench/make_sheets.py
"""
import subprocess
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

HERE = Path(__file__).resolve().parent
STUDIO = HERE.parents[1]
sys.path.insert(0, str(STUDIO / 'tools'))
from paths import out_dir  # noqa: E402

TW, TH = 480, 270
SHEETS = {
    'sheet1_base_sky': ['none', 'clouds', 'fog', 'water'],
    'sheet2_light_post': ['grade', 'bloom', 'ssr', 'dof'],
}
FRAME = 6


def font(size=18):
    try:
        return ImageFont.load_default(size=size)
    except Exception:
        return ImageFont.load_default()


def main():
    out = out_dir('round5', 'fx_bench')
    cmp_dir = out / '_compare'
    cmp_dir.mkdir(exist_ok=True)
    f = font(18)
    tiles = {}
    for eng, fx in [(e, x) for e in ('godot', 'blender')
                    for x in ['none', 'clouds', 'fog', 'water', 'grade', 'bloom', 'ssr', 'dof', 'motionblur']]:
        dst = cmp_dir / f'{eng}_{fx}.png'
        if eng == 'godot':
            src = out / f'godot_{fx}.avi'
            if not src.exists():
                continue
            cmd = ['ffmpeg', '-v', 'error', '-y', '-i', str(src), '-vf',
                   f'select=eq(n\\,{FRAME}),scale={TW}:{TH}', '-frames:v', '1', str(dst)]
        else:
            src = out / f'blender_{fx}' / f'frame_{FRAME:04d}.png'
            if not src.exists():
                continue
            cmd = ['ffmpeg', '-v', 'error', '-y', '-i', str(src), '-vf', f'scale={TW}:{TH}', '-frames:v', '1', str(dst)]
        subprocess.run(cmd, check=True)
        tiles[(eng, fx)] = dst
    for name, fxs in SHEETS.items():
        sheet = Image.new('RGB', (TW * len(fxs), TH * 2 + 28), (12, 12, 16))
        dr = ImageDraw.Draw(sheet)
        dr.text((8, 4), f'Round 5 FX bench: {name}  (top: Godot 4.8 Forward+, bottom: Blender 5.3 EEVEE)',
                fill=(230, 230, 235), font=f)
        for i, fx in enumerate(fxs):
            for r, eng in enumerate(('godot', 'blender')):
                p = tiles.get((eng, fx))
                if p:
                    sheet.paste(Image.open(p).convert('RGB'), (i * TW, 28 + r * TH))
            dr.text((8 + 0, 30), fx, fill=(255, 255, 255), font=f)
            dr.rectangle((i * TW + 6, 32, i * TW + 150, 54), fill=(0, 0, 0))
            dr.text((i * TW + 10, 34), fx, fill=(255, 255, 255), font=f)
        dst = cmp_dir / f'{name}.png'
        sheet.save(dst)
        print('SHEET', dst)
    # motion blur single row: godot has none
    mb = tiles.get(('blender', 'motionblur'))
    if mb:
        sheet = Image.new('RGB', (TW, TH + 28), (12, 12, 16))
        dr = ImageDraw.Draw(sheet)
        dr.text((8, 4), 'motionblur: Blender EEVEE only (Godot: not built in)', fill=(230, 230, 235), font=f)
        sheet.paste(Image.open(mb).convert('RGB'), (0, 28))
        sheet.save(cmp_dir / 'sheet3_motionblur_blender.png')
        print('SHEET', cmp_dir / 'sheet3_motionblur_blender.png')


if __name__ == '__main__':
    main()
