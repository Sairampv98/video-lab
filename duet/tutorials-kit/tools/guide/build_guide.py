"""Build an illustrated guide (index.html + guide.pdf) from a tool's NOTES.md, in the owner's guide style.

One source, two outputs: catalogue/<tool>/NOTES.md is the notes file AND the guide text.
  * Front matter between '---' lines: title, summary, tool, group, licence, verdict, hero, clip, repo
  * '<!-- timings: label1, label2 -->' ... '<!-- /timings -->' is refilled from catalogue/timings.jsonl
    (latest run of each label) every build, so the numbers in the notes and the guide always match.
  * '### 1. Step title' headings become numbered steps; ```fences``` get a Copy button;
    '![caption](file.mp4)' becomes a video with a poster still (the PDF shows the still).
Then headless Chrome prints index.html to guide.pdf (--print-to-pdf).

Usage: python -I build_guide.py catalogue/<tool> [catalogue/<tool2> ...]   (or 'all')
"""
import html, json, re, subprocess as sp, sys
from pathlib import Path
import markdown

STUDIO = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from paths import P
CHROME = P('CHROME_PATH')
TIMINGS = STUDIO / 'catalogue' / 'timings.jsonl'

CSS = """
@font-face{font-family:Inter;src:url(FONTS/Inter-Regular.otf);font-weight:400}
@font-face{font-family:Inter;src:url(FONTS/Inter-Medium.otf);font-weight:500}
@font-face{font-family:Inter;src:url(FONTS/Inter-SemiBold.otf);font-weight:600}
@font-face{font-family:Inter;src:url(FONTS/Inter-Bold.otf);font-weight:700}
@font-face{font-family:Mono;src:url(FONTS/JetBrainsMono-Regular.ttf)}
:root{--green:#0F4C3A;--coral:#F26B5B;--ink:#1E2A28;--grey:#5B6765;--line:#E3E7E4;--soft:#F3F6F4}
*{box-sizing:border-box}body{margin:0;font-family:Inter,sans-serif;color:var(--ink);line-height:1.6;font-size:16px;background:#fff}
.hero{background:var(--green);color:#fff;display:grid;grid-template-columns:1.05fr 1fr;gap:28px;padding:44px 48px;align-items:center}
.hero h1{font-size:40px;line-height:1.1;margin:0 0 14px;font-weight:700;letter-spacing:-.02em}
.hero p{margin:0 0 16px;color:#DDEBE5}.hero img{width:100%;border-radius:10px;display:block}
.pills a{display:inline-block;border:1px solid #6FA593;color:#fff;border-radius:6px;padding:2px 10px;margin:0 6px 6px 0;font-size:13px;text-decoration:none}
.meta{font-size:13px;color:#BFD8CF}.meta b{color:#fff}
main{max-width:940px;margin:0 auto;padding:10px 32px 60px}
h2{font-size:26px;margin:56px 0 10px;letter-spacing:-.01em;padding-top:12px;border-top:1px solid var(--line)}
h2:before{content:attr(data-k);display:block;width:max-content;background:var(--coral);color:#fff;font-size:12px;font-weight:600;padding:1px 9px;border-radius:5px;margin-bottom:10px}
h3{font-size:20px;margin:34px 0 8px;display:flex;gap:12px;align-items:center}
h3 .n{background:var(--coral);color:#fff;font-size:14px;min-width:28px;height:28px;border-radius:6px;display:inline-flex;align-items:center;justify-content:center}
code{font-family:Mono,monospace;font-size:.86em;background:var(--soft);padding:1px 5px;border-radius:4px}
.code{position:relative;margin:14px 0}.code pre{background:#11181C;color:#E6EDF3;padding:18px 20px;border-radius:10px;overflow-x:auto;font-size:13.5px;line-height:1.55;white-space:pre-wrap;word-break:break-all}
.code pre code{background:none;padding:0;color:inherit}.code button{position:absolute;top:10px;right:10px;background:#FFE3DC;border:0;border-radius:6px;font:600 12px Inter;padding:4px 10px;cursor:pointer}
blockquote{margin:18px 0;padding:12px 18px;background:var(--soft);border-left:4px solid var(--coral);border-radius:0 8px 8px 0}
blockquote p{margin:4px 0}
table{border-collapse:collapse;width:100%;margin:14px 0;font-size:14.5px}th,td{text-align:left;padding:7px 10px;border-bottom:1px solid var(--line);vertical-align:top}th{color:var(--grey);font-weight:600}
figure{margin:18px 0}figure img,figure video{width:100%;border-radius:8px;border:1px solid var(--line);display:block}figcaption{font-size:13px;color:var(--grey);margin-top:6px}
.bars{margin:10px 0 18px}.bar{display:grid;grid-template-columns:260px 1fr 120px;gap:10px;align-items:center;font-size:14px;margin:6px 0}
.bar span.b{display:block;height:14px;background:var(--coral);border-radius:3px}.bar .v{text-align:right;font-weight:600}
footer{max-width:940px;margin:0 auto;padding:0 32px 40px;color:var(--grey);font-size:12.5px}
.printonly{display:none}
@page{size:Letter;margin:12mm}
@media print{.hero{-webkit-print-color-adjust:exact;print-color-adjust:exact}h2:before,.bar span.b,h3 .n,.code pre{-webkit-print-color-adjust:exact;print-color-adjust:exact}
 video{display:none}.printonly{display:block}.code button{display:none}h2,h3{break-after:avoid;break-inside:avoid}figure,.code,table{break-inside:avoid}}
"""


def front(text):
    m = re.match(r'---\n(.*?)\n---\n', text, re.S)
    meta = {}
    if m:
        for ln in m.group(1).split('\n'):
            if ':' in ln:
                k, v = ln.split(':', 1); meta[k.strip()] = v.strip()
        text = text[m.end():]
    return meta, text


def latest_timings():
    rows = {}
    if TIMINGS.exists():
        for ln in TIMINGS.read_text(encoding='utf-8').splitlines():
            if ln.strip():
                r = json.loads(ln); rows[r['label']] = r
    return rows


def fill_timings(notes_path):
    """Refill the timings block inside NOTES.md from timings.jsonl."""
    t = notes_path.read_text(encoding='utf-8')
    rows = latest_timings()

    def repl(m):
        labels = [x.strip() for x in m.group(1).split(',') if x.strip()]
        out = ['| Run | Frames | Wall time | Seconds per frame | Peak RAM (process tree) | Lowest free RAM |', '|---|---|---|---|---|---|']
        for lb in labels:
            r = rows.get(lb)
            if not r:
                out.append(f'| {lb} | not run yet | | | | |'); continue
            spf = f"{r['s_per_frame']:.3f}" if r.get('s_per_frame') else '-'
            out.append(f"| {lb} | {r.get('frames') or '-'} | {r['wall_s']:.1f} s | {spf} | {r['peak_tree_ram_mb']} MB | {r['min_free_sys_gb']} GB |")
        return f'<!-- timings: {m.group(1)} -->\n' + '\n'.join(out) + '\n<!-- /timings -->'
    t2 = re.sub(r'<!-- timings: (.*?) -->.*?<!-- /timings -->', repl, t, flags=re.S)
    if t2 != t:
        notes_path.write_text(t2, encoding='utf-8')
    return t2


def bars(labels, rows):
    items = [(lb, rows[lb]) for lb in labels if lb in rows and rows[lb].get('s_per_frame')]
    if not items:
        return ''
    top = max(r['s_per_frame'] for _, r in items)
    h = ['<div class="bars">']
    for lb, r in items:
        h.append(f'<div class="bar"><span>{html.escape(lb)}</span><span><span class="b" style="width:{max(2, 100 * r["s_per_frame"] / top):.1f}%"></span></span>'
                 f'<span class="v">{r["s_per_frame"]:.3f} s/frame</span></div>')
    return '\n'.join(h) + '</div>'


def poster(tool_dir, clip):
    src = tool_dir / clip
    out = tool_dir / 'guide' / 'img' / (Path(clip).stem + '_poster.jpg')
    if src.exists() and (not out.exists() or out.stat().st_mtime < src.stat().st_mtime):
        out.parent.mkdir(parents=True, exist_ok=True)
        dur = float(sp.run(['ffprobe', '-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', str(src)], capture_output=True, text=True).stdout.strip() or 2)
        sp.run(['ffmpeg', '-v', 'error', '-y', '-ss', f'{dur * 0.6:.2f}', '-i', str(src), '-frames:v', '1', '-q:v', '3', str(out)])
    return 'img/' + out.name


def build(tool_dir):
    tool_dir = Path(tool_dir).resolve()
    notes = tool_dir / 'NOTES.md'
    meta, body = front(fill_timings(notes))
    rows = latest_timings()
    gdir = tool_dir / 'guide'; (gdir / 'img').mkdir(parents=True, exist_ok=True)

    def media(m):                                   # images and clips, paths re-rooted from the tool folder to guide/
        cap, path = m.group(1), m.group(2)
        rel = path[6:] if path.startswith('guide/') else '../' + path
        if path.endswith('.mp4'):
            p = poster(tool_dir, path)
            return (f'<figure><video controls preload="metadata" poster="{p}" src="{rel}"></video>'
                    f'<img class="printonly" src="{p}" alt=""><figcaption>{html.escape(cap)} (clip: <code>{html.escape(path)}</code>)</figcaption></figure>')
        return f'<figure><img src="{rel}" alt=""><figcaption>{html.escape(cap)}</figcaption></figure>'
    body = re.sub(r'^!\[(.*?)\]\((.*?)\)\s*$', media, body, flags=re.M)
    tim_labels = []
    for m in re.finditer(r'<!-- timings: (.*?) -->', body):
        tim_labels += [x.strip() for x in m.group(1).split(',')]
    h = markdown.markdown(body, extensions=['tables', 'fenced_code'])
    h = re.sub(r'<h3>(\d+)\.\s*(.*?)</h3>', r'<h3><span class="n">\1</span>\2</h3>', h)
    h = re.sub(r'<pre><code( class="[^"]*")?>(.*?)</code></pre>',
               lambda m: f'<div class="code"><button onclick="navigator.clipboard.writeText(this.nextElementSibling.innerText)">Copy</button><pre><code>{m.group(2)}</code></pre></div>', h, flags=re.S)
    nav = []

    def h2(m):
        title = re.sub('<[^>]+>', '', m.group(1)); anchor = re.sub(r'[^a-z0-9]+', '-', title.lower()).strip('-')
        nav.append((anchor, title))
        kicker = {'what': 'Idea', 'how': 'First principles', 'install': 'Set up once', 'steps': 'Make it', 'result': 'Result',
                  'timings': 'Measured here', 'pitfalls': 'What went wrong', 'licence': 'Licence', 'strengths': 'Verdict',
                  'weaknesses': 'Verdict', 'fits': 'Use it for', 'scene': 'Use it for'}
        k = next((v for kk, v in kicker.items() if title.lower().startswith(kk)), 'Notes')
        return f'<h2 id="{anchor}" data-k="{k}">{m.group(1)}</h2>'
    h = re.sub(r'<h2>(.*?)</h2>', h2, h)
    h = h.replace('<!-- /timings -->', bars(tim_labels, rows))
    fonts = Path('..', '..', '..', 'fonts').as_posix() if tool_dir.parent.name == 'catalogue' else '../../fonts'
    hero_img = meta.get('hero', '')
    hero_rel = (hero_img[6:] if hero_img.startswith('guide/') else '../' + hero_img) if hero_img else ''
    pills = ''.join(f'<a href="#{a}">{html.escape(t)}</a>' for a, t in nav)
    page = f"""<!doctype html><html lang="en"><head><meta charset="utf-8"><title>{html.escape(meta.get('title', tool_dir.name))}</title>
<meta name="viewport" content="width=device-width,initial-scale=1"><style>{CSS.replace('FONTS', fonts)}</style></head><body>
<section class="hero"><div><h1>{html.escape(meta.get('title', tool_dir.name))}</h1><p>{html.escape(meta.get('summary', ''))}</p>
<p class="meta"><b>Tool:</b> {html.escape(meta.get('tool', ''))} &nbsp; <b>Licence:</b> {html.escape(meta.get('licence', ''))}<br><b>Verdict:</b> {html.escape(meta.get('verdict', ''))}</p>
<div class="pills">{pills}</div></div><div>{f'<img src="{hero_rel}" alt="">' if hero_rel else ''}</div></section>
<main>{h}</main><footer>Part of the DSA video studio (phase 1). Source: <code>catalogue/{tool_dir.name}/NOTES.md</code>. Built {__import__('datetime').date.today()}.</footer></body></html>"""
    (gdir / 'index.html').write_text(page, encoding='utf-8')
    pdf = gdir / 'guide.pdf'
    sp.run([CHROME, '--headless=new', '--disable-gpu', '--no-pdf-header-footer', '--virtual-time-budget=8000',
            f'--print-to-pdf={pdf}', (gdir / 'index.html').as_uri()], capture_output=True, timeout=180)
    print('guide', gdir / 'index.html', 'pdf' if pdf.exists() else 'NO PDF')
    return meta


if __name__ == '__main__':
    targets = sys.argv[1:]
    if targets == ['all']:
        targets = [str(p.parent) for p in sorted((STUDIO / 'catalogue').glob('*/NOTES.md'))]
    for t in targets:
        build(t)
