"""Build the comparison page D:/video-studio-out/samples/index.html from samples.json and each sample's stats.json.
For every finished sample: the 720p preview (link to 1080p), poster still, contact sheet, method, tools, render time
per stage, peak RAM, best-for line, guide link. Plus the voice A/B clip. Usage: python -I samples/make_index.py
"""
import html, json, shutil, subprocess as sp, sys
from pathlib import Path
HERE = Path(__file__).resolve().parent
STUDIO = HERE.parent
sys.path.insert(0, str(STUDIO / 'tools'))
from paths import P
OUT = Path(P('STUDIO_OUT')) / 'samples'
SPEC = json.loads((HERE / 'samples.json').read_text(encoding='utf-8'))
(OUT / 'posters').mkdir(parents=True, exist_ok=True); (OUT / 'sheets').mkdir(exist_ok=True)
def dur(f):
    r = sp.run(['ffprobe', '-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', str(f)], capture_output=True, text=True)
    return float(r.stdout.strip() or 0)
cards = []
total_peak = 0
for s in SPEC['samples']:
    slug = s['slug']; mp4 = OUT / f'{slug}.mp4'; prev = OUT / f'{slug}_720p.mp4'
    stats = {}
    sf = HERE / slug / 'stats.json'
    if sf.exists(): stats = json.loads(sf.read_text(encoding='utf-8'))
    rows, tot, peak = [], 0.0, 0
    for k, v in stats.items():
        if not isinstance(v, dict) or 'wall_s' not in v: continue
        rows.append(f"<tr><td>{html.escape(k)}</td><td>{v['wall_s']:.1f} s</td><td>{v.get('peak_tree_ram_mb', 0)} MB</td></tr>")
        tot += v['wall_s']; peak = max(peak, v.get('peak_tree_ram_mb', 0))
    total_peak = max(total_peak, peak)
    done = mp4.exists()
    media = ''
    if done:
        L = dur(mp4); poster = OUT / 'posters' / f'{slug}.jpg'
        if not poster.exists():
            sp.run(['ffmpeg', '-y', '-v', 'error', '-ss', f'{L * 0.45:.2f}', '-i', str(mp4), '-frames:v', '1', '-vf', 'scale=960:-2', '-q:v', '3', str(poster)])
        sheet = HERE / slug / 'sheet.jpg'
        if sheet.exists(): shutil.copy2(sheet, OUT / 'sheets' / f'{slug}.jpg')
        src = prev.name if prev.exists() else mp4.name
        media = (f'<video controls preload="none" poster="posters/{slug}.jpg" src="{src}"></video>'
                 f'<div class="links"><a href="{mp4.name}">1080p MP4</a> · <a href="sheets/{slug}.jpg">contact sheet</a>'
                 + (f' · <a href="guides/{slug}/index.html">guide</a>' if (OUT / 'guides' / slug / 'index.html').exists() else '') + f' · {L:.1f} s</div>')
    else:
        media = '<div class="todo">not rendered yet</div>'
    cards.append(f"""<section class="card{'' if done else ' off'}"><div class="hd"><span class="id">{s['id'].upper()} · {html.escape(s['method'])}</span>
<h2>{html.escape(s['name'])}</h2></div>{media}
<p class="best"><b>Best for:</b> {html.escape(s.get('best_for', ''))}</p>
<p class="tools"><b>Tools:</b> {html.escape(', '.join(s.get('tools', [])) if isinstance(s.get('tools'), list) else str(s.get('tools', '')))}</p>
<table><tr><th>stage</th><th>time</th><th>peak RAM</th></tr>{''.join(rows)}<tr class="sum"><td>total</td><td>{tot:.1f} s</td><td>{peak} MB</td></tr></table></section>""")
ab = ''
abf = OUT / 'voice_ab.mp4'
if abf.exists():
    ab = '<section class="ab"><h2>Voice A/B (e01-01, about 20 s each)</h2><p>First am_michael (the channel voice), then af_heart.</p><video controls preload="none" src="voice_ab.mp4"></video></section>'
page = f"""<!doctype html><html><head><meta charset="utf-8"><title>Episode 1 · one sample per method</title>
<style>body{{margin:0;font:16px/1.5 Inter,system-ui,sans-serif;background:#F7F3EA;color:#1B1F2A}}
header{{background:#1B1F2A;color:#F7F3EA;padding:36px 48px}}header h1{{margin:0 0 6px;font-size:34px}}header p{{margin:0;color:#C9C1B1}}
main{{display:grid;grid-template-columns:repeat(auto-fill,minmax(560px,1fr));gap:24px;padding:32px 48px}}
.card{{background:#fff;border-radius:16px;box-shadow:0 2px 0 rgba(27,31,42,.08);padding:18px 20px}}.card.off{{opacity:.55}}
.id{{font:600 13px 'JetBrains Mono',monospace;color:#8B5CF6}}h2{{margin:2px 0 12px;font-size:21px}}
video{{width:100%;border-radius:10px;background:#000;aspect-ratio:16/9}}.links{{font-size:14px;margin:6px 0 4px}}a{{color:#3B82F6}}
.best,.tools{{margin:8px 0;font-size:15px}}table{{border-collapse:collapse;font-size:13px;width:100%;margin-top:8px}}td,th{{padding:3px 8px;border-bottom:1px solid #EDE6D8;text-align:left}}
.sum td{{font-weight:700}}.todo{{padding:60px;text-align:center;background:#EDE6D8;border-radius:10px}}
.ab{{margin:0 48px 48px;background:#fff;border-radius:16px;padding:18px 20px;max-width:900px}}</style></head>
<body><header><h1>Episode 1, "The dictionary problem": one sample per method</h1>
<p>1920x1080 at 30 fps · Kokoro am_michael · Stable Audio music and SFX · mixed to −14 LUFS, −1 dBTP · peak RAM of any stage: {total_peak} MB · Music: Powered by Stability AI</p></header>
<main>{''.join(cards)}</main>{ab}</body></html>"""
(OUT / 'index.html').write_text(page, encoding='utf-8')
print('INDEX', OUT / 'index.html', sum(1 for c in cards if 'class="card"' in c), 'done of', len(cards))
