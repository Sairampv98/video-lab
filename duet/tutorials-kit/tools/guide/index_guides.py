"""Build studio/guides/index.html: one card per tool guide, with a thumbnail and one line.

Usage: python -I tools/guide/index_guides.py
Reads the front matter of every catalogue/<tool>/NOTES.md (title, group, verdict, hero) and links
catalogue/<tool>/guide/index.html and guide.pdf. Thumbnails are 480x270 JPEGs made from each hero picture
with ffmpeg into guides/thumbs/. Tools without a built guide are listed at the end, without a link.
"""
import html, re, subprocess as sp
from pathlib import Path

STUDIO = Path(__file__).resolve().parents[2]
OUT = STUDIO / 'guides'
THUMBS = OUT / 'thumbs'

ORDER = ['Flagship', '3D', 'Maths', '2D', 'Charts', 'Code', 'Keyframe', 'Shader', 'Creative', 'Styles', 'Design',
         'Audio', 'Delivery', 'Edit']


def front(path):
    m = re.match(r'---\n(.*?)\n---\n', path.read_text(encoding='utf-8'), re.S)
    return dict(l.split(': ', 1) for l in m.group(1).splitlines() if ': ' in l) if m else {}


def first_sentence(s):
    s = s.strip()
    i = s.find('. ')
    return s if i < 0 else s[:i + 1]


def rank(group):
    for i, k in enumerate(ORDER):
        if group.startswith(k):
            return i
    return len(ORDER)


def main():
    THUMBS.mkdir(parents=True, exist_ok=True)
    cards, missing = [], []
    for notes in sorted((STUDIO / 'catalogue').glob('*/NOTES.md')):
        t = notes.parent.name
        f = front(notes)
        guide = notes.parent / 'guide' / 'index.html'
        if not guide.exists() or not f:
            missing.append((t, f.get('title', t)))
            continue
        hero = notes.parent / f.get('hero', '')
        thumb = THUMBS / f'{t}.jpg'
        if hero.is_file() and (not thumb.exists() or thumb.stat().st_mtime < hero.stat().st_mtime):
            sp.run(['ffmpeg', '-v', 'error', '-y', '-i', str(hero), '-vf', 'scale=480:270:force_original_aspect_ratio=decrease,'
                    'pad=480:270:(ow-iw)/2:(oh-ih)/2:color=0xF3F6F4', '-q:v', '4', '-frames:v', '1', str(thumb)], check=True)
        cards.append(dict(t=t, title=f.get('title', t), group=f.get('group', ''), line=first_sentence(f.get('verdict', f.get('summary', ''))),
                          thumb=f'thumbs/{t}.jpg' if thumb.exists() else '', pdf=(notes.parent / 'guide' / 'guide.pdf').exists()))
    cards.sort(key=lambda c: (rank(c['group']), c['group'], c['title']))
    e = html.escape
    items = []
    for c in cards:
        img = f'<img src="{e(c["thumb"])}" alt="" loading="lazy">' if c['thumb'] else '<div class="noimg"></div>'
        pdf = f' · <a href="../catalogue/{c["t"]}/guide/guide.pdf">PDF</a>' if c['pdf'] else ''
        items.append(f'<li><a class="card" href="../catalogue/{c["t"]}/guide/index.html">{img}<span class="g">{e(c["group"])}</span>'
                     f'<b>{e(c["title"])}</b></a><p>{e(c["line"])}{pdf}</p></li>')
    miss = ''.join(f'<li>{e(title)} <code>{e(t)}</code></li>' for t, title in missing)
    page = f"""<!doctype html><html lang="en"><head><meta charset="utf-8"><title>Studio guides</title>
<meta name="viewport" content="width=device-width,initial-scale=1">
<style>
@font-face{{font-family:Inter;src:url(../fonts/Inter-Regular.otf);font-weight:400}}
@font-face{{font-family:Inter;src:url(../fonts/Inter-SemiBold.otf);font-weight:600}}
@font-face{{font-family:Inter;src:url(../fonts/Inter-Bold.otf);font-weight:700}}
body{{margin:0;font-family:Inter,sans-serif;color:#1E2A28;background:#fff;line-height:1.5}}
header{{background:#0F4C3A;color:#fff;padding:40px 48px}}h1{{margin:0;font-size:36px}}header p{{margin:8px 0 0;opacity:.85}}
ul.grid{{list-style:none;margin:0;padding:32px 48px;display:grid;grid-template-columns:repeat(auto-fill,minmax(300px,1fr));gap:28px}}
.card{{display:block;color:inherit;text-decoration:none}}.card img,.noimg{{width:100%;aspect-ratio:16/9;object-fit:cover;border-radius:10px;border:1px solid #E3E7E4;background:#F3F6F4}}
.card:hover img{{outline:3px solid #F26B5B}}.g{{display:block;margin-top:10px;font-size:12px;font-weight:600;color:#5B6765;text-transform:uppercase;letter-spacing:.05em}}
b{{display:block;font-size:17px;margin-top:2px}}li p{{margin:6px 0 0;font-size:14px;color:#5B6765}}a{{color:#0F4C3A}}
section{{padding:0 48px 48px}}code{{background:#F3F6F4;padding:1px 6px;border-radius:4px}}
</style></head><body>
<header><h1>Studio guides</h1><p>{len(cards)} illustrated guides, one per tool. Each guide has the steps, the real commands and output, the measured timings on this laptop, and a verdict.</p></header>
<ul class="grid">{''.join(items)}</ul>
{f'<section><h2>Notes without a built guide</h2><ul>{miss}</ul></section>' if miss else ''}
</body></html>
"""
    (OUT / 'index.html').write_text(page, encoding='utf-8')
    print(f'guides/index.html: {len(cards)} guides, {len(missing)} without a guide')


if __name__ == '__main__':
    main()
