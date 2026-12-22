"""Captions from the script text and the Kokoro timing JSON: SRT, VTT, ASS (optional burn-in), YouTube chapters, description with credits.

No speech recognition, no whisper: tools/voice.py already writes the sentences and the estimated word times of every scene
(<scene id>.timing.json, good to about 0.1 s), and plan_timeline.py says when each scene's voice starts (J and L cuts included).

Reads : timeline.json, DIR/<scene id>.timing.json, optional scenes.v1.json (beats, music, method ids), optional titles.json
Writes: captions.srt, captions.vtt, captions.ass, chapters.txt, description.txt (and the burned video with --burn)

Fonts: only OFL fonts from studio/fonts, by role (FONT_ROLES). The old engine's text.py asked for Segoe UI, Arial Black, Consolas,
Georgia, Impact and Bahnschrift (Microsoft fonts, not OFL); the replacements are in the table below.

Usage:
  python -I captions.py --timeline timeline.json --timing-dir DIR --out OUT [--scenes scenes.v1.json] [--titles titles.json]
         [--uses stable-audio,kokoro,godot] [--summary "text"] [--style style.json] [--burn in.mp4 burned.mp4]
  titles.json: [{"start": 3.0, "end": 6.0, "text": "FADE", "sub": "optional smaller line"}]  (only in the ASS / burn-in)
"""
import argparse, json, re, subprocess as sp, sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
STUDIO = HERE.parent
FONT_DIR = STUDIO / 'fonts'

# old text.py font -> OFL replacement from studio/fonts (role -> file). Georgia has no OFL serif in fonts/ yet: Inter Regular stands in.
FONT_ROLES = {
    'ui': 'Inter-Regular.otf',          # was Segoe UI
    'ui_semibold': 'Inter-SemiBold.otf',
    'bold': 'Inter-Bold.otf',
    'display': 'Inter-Black.otf',       # was Arial Black and Impact
    'headline': 'Inter-ExtraBold.otf',
    'medium': 'Inter-Medium.otf',       # was Bahnschrift
    'mono': 'JetBrainsMono-Regular.ttf',  # was Consolas
    'mono_bold': 'JetBrainsMono-Bold.ttf',
    'serif': 'Inter-Regular.otf',       # was Georgia (no OFL serif file in studio/fonts yet)
}
OLD_TO_ROLE = {'Segoe UI': 'ui', 'Arial Black': 'display', 'Impact': 'display', 'Consolas': 'mono', 'Georgia': 'serif', 'Bahnschrift': 'medium'}

DEFAULT_STYLE = {'width': 1920, 'height': 1080, 'caption_role': 'ui_semibold', 'caption_size': 46, 'caption_margin_v': 64, 'max_chars': 38,
                 'max_lines': 2, 'title_role': 'display', 'title_size': 84, 'sub_size': 40, 'text': '#FFFFFF', 'outline': '#000000',
                 'outline_px': 3, 'shadow_px': 1, 'box': False}


def family(role):
    """The real family name inside the font file (what libass must be asked for)."""
    from PIL import ImageFont
    f = ImageFont.truetype(str(FONT_DIR / FONT_ROLES[role]), 20)
    fam, sty = f.getname()
    return fam, sty


def tc(t, sep=','):
    ms = int(round(t * 1000)); h, ms = divmod(ms, 3600000); m, ms = divmod(ms, 60000); s, ms = divmod(ms, 1000)
    return f'{h:02d}:{m:02d}:{s:02d}{sep}{ms:03d}'


def ass_tc(t):
    cs = int(round(t * 100)); h, cs = divmod(cs, 360000); m, cs = divmod(cs, 6000); s, cs = divmod(cs, 100)
    return f'{h}:{m:02d}:{s:02d}.{cs:02d}'


def wrap(text, width, max_lines):
    words, lines, cur = text.split(), [], ''
    for w in words:
        if cur and len(cur) + 1 + len(w) > width:
            lines.append(cur); cur = w
        else:
            cur = (cur + ' ' + w).strip()
    if cur: lines.append(cur)
    if len(lines) > max_lines:       # rebalance into max_lines lines
        per = -(-len(words) // max_lines)
        lines = [' '.join(words[i:i + per]) for i in range(0, len(words), per)]
    return lines


def cues_from_timing(timing, offset, max_chars=38, max_lines=2, max_len_s=6.0):
    """Group the words of every sentence into cues of at most max_lines lines of max_chars; split at commas when a line gets long."""
    cues = []
    for s in timing['sentences']:
        words = s['words'] or [{'w': w, 'start': s['start'], 'end': s['end']} for w in s['text'].split()]
        cur = []
        def flush():
            if cur:
                cues.append({'start': offset + cur[0]['start'], 'end': offset + cur[-1]['end'], 'text': ' '.join(x['w'] for x in cur)})
                cur.clear()
        for w in words:
            txt = ' '.join(x['w'] for x in cur + [w])
            if cur and (len(txt) > max_chars * max_lines or (w['end'] - cur[0]['start']) > max_len_s):
                flush()
            cur.append(w)
            if re.search(r'[,;:]$', w['w']) and len(' '.join(x['w'] for x in cur)) >= max_chars * 0.75:
                flush()
        flush()
    return cues


def tidy(cues, lead=0.05, tail=0.15, min_len=0.8, gap=0.04):
    cues = sorted(cues, key=lambda c: c['start'])
    for i, c in enumerate(cues):
        c['start'] = max(0.0, c['start'] - lead)
        nxt = cues[i + 1]['start'] - lead if i + 1 < len(cues) else 1e9
        c['end'] = min(max(c['end'] + tail, c['start'] + min_len), nxt - gap)
        c['end'] = max(c['end'], c['start'] + 0.2)
    return cues


def fingerprint(cues):
    """what the generated cues were, so an edit knows whether the narration changed since"""
    import hashlib
    return hashlib.sha1('\n'.join(f'{c["start"]:.2f}|{c["text"]}' for c in cues).encode('utf-8')).hexdigest()[:16]


def apply_edits(cues, ed):
    """Captions edited by hand (captions_edit.v1: {"made_from", "cues": [{"was", "start", "end", "text"}]}). When the
    generated cues are still the ones the edit was made from, the edit is used whole: its times, texts, removed cues
    (empty text) and added cues. When the narration has changed since, only the texts of cues whose words are the same
    as before are changed, on the new times, and the rest are reported."""
    mine = [c for c in ed.get('cues', []) if isinstance(c, dict)]
    if ed.get('made_from') == fingerprint(cues):
        out = [{'start': float(c['start']), 'end': float(c['end']), 'text': str(c.get('text', '')).strip()} for c in mine]
        out = sorted([c for c in out if c['text'] and c['end'] > c['start']], key=lambda c: c['start'])
        return out, f'{len(out)} cues from your edit'
    by_was = {c.get('was'): c for c in mine if c.get('was')}
    n = 0
    for c in cues:
        e = by_was.get(c['text'])
        if e is not None and str(e.get('text', '')).strip() != c['text']:
            c['text'] = str(e.get('text', '')).strip()
            n += 1
    cues = [c for c in cues if c['text']]
    return cues, f'the narration changed since your edit: {n} edited texts kept on the new times; re-check the rest'


def srt(cues):
    return ''.join(f'{i}\n{tc(c["start"])} --> {tc(c["end"])}\n' + '\n'.join(wrap(c['text'], 38, 2)) + '\n\n' for i, c in enumerate(cues, 1))


def vtt(cues):
    return 'WEBVTT\n\n' + ''.join(f'{tc(c["start"], ".")} --> {tc(c["end"], ".")}\n' + '\n'.join(wrap(c['text'], 38, 2)) + '\n\n' for c in cues)


def _bgr(hexc, alpha=0):
    h = hexc.lstrip('#')
    return f'&H{alpha:02X}{h[4:6]}{h[2:4]}{h[0:2]}'


def ass(cues, titles, style):
    cap_fam, cap_sty = family(style['caption_role']); tit_fam, tit_sty = family(style['title_role'])
    bold = 0
    W, H = style['width'], style['height']
    k = H / 1080.0
    out = [f'[Script Info]\nScriptType: v4.00+\nPlayResX: {W}\nPlayResY: {H}\nWrapStyle: 0\nScaledBorderAndShadow: yes\n\n[V4+ Styles]',
           'Format: Name,Fontname,Fontsize,PrimaryColour,SecondaryColour,OutlineColour,BackColour,Bold,Italic,Underline,StrikeOut,ScaleX,ScaleY,Spacing,Angle,BorderStyle,Outline,Shadow,Alignment,MarginL,MarginR,MarginV,Encoding',
           f'Style: Default,{cap_fam} {cap_sty},{round(style["caption_size"] * k)},{_bgr(style["text"])},{_bgr(style["text"])},{_bgr(style["outline"])},{_bgr("#000000", 0x80)},{bold},0,0,0,100,100,0,0,{3 if style["box"] else 1},{style["outline_px"] * k:.1f},{style["shadow_px"] * k:.1f},2,{round(120 * k)},{round(120 * k)},{round(style["caption_margin_v"] * k)},1',
           f'Style: Title,{tit_fam} {tit_sty},{round(style["title_size"] * k)},{_bgr(style["text"])},{_bgr(style["text"])},{_bgr("#000000", 0x66)},{_bgr("#000000", 0x80)},{bold},0,0,0,100,100,0,0,3,{10 * k:.1f},0,7,{round(90 * k)},{round(90 * k)},{round(80 * k)},1',
           f'Style: Sub,{cap_fam} {cap_sty},{round(style["sub_size"] * k)},{_bgr(style["text"])},{_bgr(style["text"])},{_bgr("#000000", 0x66)},{_bgr("#000000", 0x80)},{bold},0,0,0,100,100,0,0,3,{8 * k:.1f},0,7,{round(90 * k)},{round(90 * k)},{round(172 * k)},1',
           '\n[Events]\nFormat: Layer,Start,End,Style,Name,MarginL,MarginR,MarginV,Effect,Text']
    for t in titles:
        out.append(f'Dialogue: 1,{ass_tc(t["start"])},{ass_tc(t["end"])},Title,,0,0,0,,{{\\fad(180,180)}}{t["text"]}')
        if t.get('sub'):
            out.append(f'Dialogue: 1,{ass_tc(t["start"])},{ass_tc(t["end"])},Sub,,0,0,0,,{{\\fad(180,180)}}{t["sub"]}')
    for c in cues:
        out.append(f'Dialogue: 0,{ass_tc(c["start"])},{ass_tc(c["end"])},Default,,0,0,0,,' + r'\N'.join(wrap(c['text'], style['max_chars'], style['max_lines'])))
    return '\n'.join(out) + '\n'


def ass_filter(ass_path, fonts_dir=FONT_DIR):
    """-> (filter string, cwd). Windows quoting: run ffmpeg in the .ass folder and name the file relatively, so no 'C\\:' escaping of the
    subtitle path is needed; only the fonts folder (an absolute path) is quoted, and its colon is escaped once."""
    ass_path = Path(ass_path).resolve()
    fd = str(Path(fonts_dir).resolve()).replace('\\', '/').replace(':', '\\:')
    return f"ass={ass_path.name}:fontsdir='{fd}'", str(ass_path.parent)


def burn(video, ass_path, out, crf=16):
    """Burn an .ass file into a video (one libx264 encode, audio copied)."""
    vf, cwd = ass_filter(ass_path)
    sp.run(['ffmpeg', '-hide_banner', '-v', 'error', '-y', '-i', str(Path(video).resolve()), '-vf', vf, '-c:v', 'libx264', '-crf', str(crf), '-preset', 'medium',
            '-pix_fmt', 'yuv420p', '-c:a', 'copy', str(Path(out).resolve())], cwd=cwd, check=True)


# ---------------------------------------------------------------------------- chapters and description
def chapters(tl, scenes_doc, min_len=10.0):
    """YouTube chapters: the first is 0:00, at least 3, each at least 10 s (shorter scenes join the previous chapter)."""
    beats = {s['id']: s.get('beat') or s['id'] for s in (scenes_doc or {}).get('scenes', [])}
    out = []
    for s in tl['scenes']:
        title = beats.get(s['id'], s['id'])
        if out and s['start_s'] - out[-1][0] < min_len:
            continue
        out.append((s['start_s'], title))
    if out and out[0][0] != 0:
        out[0] = (0.0, out[0][1])
    return out


def mmss(t):
    t = int(round(t)); h, r = divmod(t, 3600); m, s = divmod(r, 60)
    return f'{h}:{m:02d}:{s:02d}' if h else f'{m}:{s:02d}'


def credits(uses):
    reg = json.loads((STUDIO / 'credits.json').read_text(encoding='utf-8'))
    lines, req = [], []
    for u in uses:
        c = reg.get(u)
        if not c:
            continue
        lines.append(c['line'])
        if c.get('required'):
            req.append(c['line'])
    return lines, req


def detect_uses(scenes_doc, has_voice):
    uses = set()
    for s in (scenes_doc or {}).get('scenes', []):
        m = s.get('music')
        if isinstance(m, dict) and (m.get('prompt') or m.get('mood')):
            uses.add('stable-audio')
        if isinstance(s.get('sfx'), list) and any(isinstance(e, dict) and e.get('prompt') for e in s['sfx']):
            uses.add('stable-audio')
        uses.update(s.get('animation') or [])              # mesh2motion, unimate (tools/clip_source.py)
        mid = (s.get('method') or {}).get('id')
        if mid in ('M01', 'M02'):
            uses.add('godot')
    if has_voice:
        uses.add('kokoro')
    return sorted(uses)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--timeline', required=True); ap.add_argument('--timing-dir', dest='timing_dir', required=True); ap.add_argument('--out', required=True)
    ap.add_argument('--scenes'); ap.add_argument('--titles'); ap.add_argument('--uses', default=''); ap.add_argument('--summary', default='')
    ap.add_argument('--style'); ap.add_argument('--burn', nargs=2, metavar=('IN', 'OUT')); ap.add_argument('--title', default='')
    ap.add_argument('--edits', help='captions_edit.v1 JSON written by the review desk\'s captions editor (kept with the project)')
    a = ap.parse_args()
    tl = json.loads(Path(a.timeline).read_text(encoding='utf-8'))
    doc = json.loads(Path(a.scenes).read_text(encoding='utf-8')) if a.scenes else None
    style = dict(DEFAULT_STYLE)
    if a.style:
        style.update(json.loads(Path(a.style).read_text(encoding='utf-8')))
    out = Path(a.out); out.mkdir(parents=True, exist_ok=True)
    cues, n_voice = [], 0
    for s in tl['scenes']:
        f = Path(a.timing_dir) / f'{s["id"]}.timing.json'
        if f.exists():
            n_voice += 1
            cues += cues_from_timing(json.loads(f.read_text(encoding='utf-8')), s['voice']['start_s'], style['max_chars'], style['max_lines'])
    cues = tidy(cues)
    made_from = fingerprint(cues)
    generated = [dict(c) for c in cues]
    if a.edits and Path(a.edits).exists():
        cues, note = apply_edits(cues, json.loads(Path(a.edits).read_text(encoding='utf-8')))
        print('caption edits:', note)
    titles = json.loads(Path(a.titles).read_text(encoding='utf-8')) if a.titles else []
    (out / 'captions.srt').write_text(srt(cues), encoding='utf-8')
    (out / 'captions.vtt').write_text(vtt(cues), encoding='utf-8')
    (out / 'captions.ass').write_text(ass(cues, titles, style), encoding='utf-8')
    ch = chapters(tl, doc)
    ch_note = '' if len(ch) >= 3 else '(YouTube needs at least 3 chapters; this video has %d)' % len(ch)
    (out / 'chapters.txt').write_text('\n'.join(f'{mmss(t)} {n}' for t, n in ch) + '\n', encoding='utf-8')
    uses = sorted(set(filter(None, a.uses.split(','))) | set(detect_uses(doc, n_voice > 0)))
    cl, req = credits(uses)
    ep = (doc or {}).get('episode')
    title = a.title or (ep if isinstance(ep, str) else '')
    desc = [title, ''] + ([a.summary, ''] if a.summary else []) + ['Chapters'] + [f'{mmss(t)} {n}' for t, n in ch] + ['', 'Credits'] + cl
    (out / 'description.txt').write_text('\n'.join(desc) + '\n', encoding='utf-8')
    (out / 'captions.generated.json').write_text(json.dumps({'made_from': made_from, 'cues': generated}, indent=1), encoding='utf-8')
    (out / 'captions.report.json').write_text(json.dumps({'cues': len(cues), 'made_from': made_from, 'chapters': len(ch), 'chapter_note': ch_note, 'uses': uses, 'required_credit_lines': req,
                                                         'fonts': {r: FONT_ROLES[r] for r in (style['caption_role'], style['title_role'])}}, indent=1), encoding='utf-8')
    print(f'{len(cues)} cues, {len(ch)} chapters, credits for {uses}; required: {req or "none"} -> {out}')
    if a.burn:
        burn(a.burn[0], out / 'captions.ass', a.burn[1])
        print('burned ->', a.burn[1])


if __name__ == '__main__':
    main()
