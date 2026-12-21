"""Page scenes and cards of a video script: the story channel's hand-drawn maps, word cards and sketch strips, made generic.

    python -I tools/pages.py SCRIPT.json --out OUT [--only s02,s03] [--force] [--still 0.5]
    (also: python -I tools/script3d.py pages SCRIPT.json --out OUT)

Runs after `shots` (which gives every scene its length and handles) and before `vfx`.
  * A scene with "kind": "page" becomes OUT/clips/<scene>.mp4, filmed from tools/story/page.html by tools/capture.mjs.
    Page types: map, words, strip, end_card, or html (your own page file that follows capture.mjs's contract).
  * A scene with "kind": "layout" gets its paper background here; tools/vfx.py lays the other scenes' clips on it.
  * Every "cards" entry, on any scene, becomes transparent PNG frames in OUT/work/cards/<scene>_<n>/ (tools/story/card.html);
    tools/vfx.py places them in the scene's EffectCraft project as auto_card_<n> layers.
Times. Anything that appears takes "on_word" (a word of the scene's narration, or {"word": "brought", "nth": 2}), "t" (a fraction
of the scene, 0 to 1) or "at_s" (seconds into the scene). Word times come from the narration timing (voice/<scene>.timing.json).
The resolved page specs are in OUT/work/pages/<scene>.json; a page is filmed again only when its spec changes (or --force).
Sound cues: OUT/work/cues.json lists, per scene in clip seconds, when something appears that should make a sound (a pin drops,
a stamp lands, a route is drawn, a card or a line of words pops in, a splash from the scene's "vfx"); tools/sfx_cuts.py places
the sounds. A thing can set "sound": "none" (or another kind) to change its own.
Maps: places by name with [longitude, latitude] (top-level "places" or the page's own); scenes with the same "map_id" share one
map, so pins and routes drawn in an earlier scene are already there. Map data: Natural Earth 1:50m land (public domain).
"""
import argparse, hashlib, json, math, re, shutil, subprocess as sp, sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
STUDIO = HERE.parent
sys.path.insert(0, str(HERE))
from paths import P  # noqa: E402
import script3d as S  # noqa: E402

CARD_SIZE = {'note': (900, 900), 'default': (1600, 900)}


def jload(p):
    return json.loads(Path(p).read_text(encoding='utf-8'))


def jsave(p, d):
    Path(p).parent.mkdir(parents=True, exist_ok=True)
    Path(p).write_text(json.dumps(d, indent=1, ensure_ascii=False) + '\n', encoding='utf-8')


def norm(w):
    return re.sub(r"[^a-z0-9']", '', w.lower())


class Timing:
    """clip times for one scene: words of its narration, its fractions and seconds"""
    def __init__(self, out, sid, clip, lead):
        tj = out / 'voice' / f'{sid}.timing.json'
        self.words = [w for sen in jload(tj)['sentences'] for w in sen['words']] if tj.exists() else []
        self.head, self.use, self.total, self.lead, self.sid = clip['in_s'], clip['dur_s'], clip['media_dur_s'], lead, sid

    def word(self, w, nth=0):
        hits = [x for x in self.words if x['w'] == w] or [x for x in self.words if norm(x['w']) == norm(w)]
        if len(hits) <= nth:
            raise SystemExit(f'scene {self.sid}: the word "{w}" (#{nth + 1}) is not in its narration')
        return round(self.head + hits[nth]['start'] - self.lead, 3)

    def at(self, cue, default=None, key='on_word'):
        """when a thing happens, in clip seconds; None when the cue gives no time and there is no default"""
        if isinstance(cue, dict) and cue.get(key) is not None:
            v = cue[key]
            return self.word(v['word'], v.get('nth', 1) - 1) if isinstance(v, dict) else self.word(v)
        if isinstance(cue, dict) and cue.get('t') is not None and key == 'on_word':
            return round(self.head + float(cue['t']) * self.use, 3)
        if isinstance(cue, dict) and cue.get('at_s') is not None and key == 'on_word':
            return round(self.head + float(cue['at_s']), 3)
        return default

    def until(self, cue):
        if isinstance(cue, dict) and cue.get('until_word') is not None:
            return self.at(cue, key='until_word')
        if isinstance(cue, dict) and cue.get('until_t') is not None:
            return round(self.head + float(cue['until_t']) * self.use, 3)
        return None


# ---------------------------------------------------------------- sound cues
VFX_SOUND = {'splash': 'splash', 'flash': 'impact', 'sparkle': 'chime', 'glow': 'chime'}


def sound_cues(sc, spec, tm, cards):
    """[(clip time, kind, length)] for what appears on this scene: pins, stamps, routes, cards, word lines, titles, splashes"""
    cues = []

    def add(item, t, kind, dur=0.3):
        k = (item or {}).get('sound', kind) if isinstance(item, dict) else kind
        if t is not None and t >= 0 and k and k != 'none':
            cues.append({'t': round(float(t), 3), 'kind': k, 'dur': round(float(dur), 3)})
    pg = sc.get('page') or {}
    if spec:
        if spec.get('title'):
            add(pg.get('title'), spec['title']['t'], 'pop')
        for i, p in enumerate(x for x in spec.get('pins', []) if x['t'] >= 0):
            add((pg.get('pins') or [{}])[min(i, len(pg.get('pins') or [{}]) - 1)], p['t'], 'pin')
        for r in (x for x in spec.get('routes', []) if x['t'] >= 0):
            add(None, r['t'], 'pen', r.get('draw_s', 1.6))
        for i, ln in enumerate(spec.get('lines', [])):
            add((pg.get('lines') or [{}] * (i + 1))[i], ln['t'], 'pop')
        for i, pn in enumerate(spec.get('panels', [])):
            add(None, pn['t'], 'pop')
            if pn.get('stamp'):
                add((pg.get('panels') or [{}] * (i + 1))[i].get('stamp'), pn['stamp']['t'], 'stamp')
        if spec.get('type') == 'end_card':
            add(pg, spec.get('t'), 'pop')
    for n, card, place in cards:
        add(sc['cards'][n - 1], place['t_on'] + 0.1, 'pop')
    for fx in sc.get('vfx', []):
        kind = VFX_SOUND.get(fx.get('type'))
        t = fx.get('t', 0.5)
        if kind and not isinstance(t, list):
            add(fx, tm.head + float(t) * tm.use, kind, 1.0)
    return sorted(cues, key=lambda c: c['t'])


# ---------------------------------------------------------------- page specs
def fit_view(places, names, pad=1.35):
    pts = [places[n] for n in names if n in places]
    if not pts:
        return {'center': [20, 20], 'span_deg': 160}
    lo = [min(p[0] for p in pts), max(p[0] for p in pts)]; la = [min(p[1] for p in pts), max(p[1] for p in pts)]
    span = max(25.0, (lo[1] - lo[0]) * pad, (la[1] - la[0]) * pad * 16 / 9 * 1.15)
    return {'center': [(lo[0] + lo[1]) / 2, (la[0] + la[1]) / 2], 'span_deg': round(span, 2)}


def map_parts(pg, tm, places, done):
    """this scene's pins, routes, labels, rivers with clip times; `done` = earlier scenes on the same map (already drawn)"""
    out = {'pins': [], 'routes': [], 'labels': [], 'rivers': []}
    for x in done['pins']:
        out['pins'].append(dict(x, t=-2.0))
    for x in done['routes']:
        out['routes'].append(dict(x, t=-5.0))
    for x in done['rivers']:
        out['rivers'].append(dict(x, t=-5.0))
    for p in pg.get('pins', []):
        out['pins'].append({'place': p['place'], 'label': p.get('label', p['place']), 'side': p.get('side', 'below'), 'icon': p.get('icon'),
                            't': tm.at(p, tm.head + 0.3)})
    for r in pg.get('routes', []):
        tos = r['to'] if isinstance(r['to'], list) else [r['to']]
        words = r.get('on_word') if isinstance(r.get('on_word'), list) else [r.get('on_word')] * len(tos)
        frm = r['from']
        for i, to in enumerate(tos):
            cue = dict(r, on_word=words[i] if i < len(words) else words[-1])
            out['routes'].append({'from': frm, 'to': to, 't': tm.at(cue, tm.head + 0.5 + i), 'draw_s': r.get('draw_s', 1.6)})
            if r.get('chain'):
                frm = to
    for l_ in pg.get('labels', []):
        out['labels'].append({'at': l_['at'], 'text': l_['text'], 't': tm.at(l_, tm.head + 0.5), 'until': tm.until(l_),
                              'dx': l_.get('dx'), 'dy': l_.get('dy'), 'anchor': l_.get('anchor')})
    for rv in pg.get('rivers', []):
        out['rivers'].append({'name': rv.get('name'), 'points': rv['points'], 't': tm.at(rv, tm.head + 0.5)})
    for k in ('pins', 'routes'):
        for x in out[k]:
            for n in ([x['place']] if k == 'pins' else [x['from'], x['to']]):
                if n not in places:
                    raise SystemExit(f'scene {tm.sid}: place "{n}" has no [longitude, latitude] in "places"')
    return out


def page_spec(s, sc, tm, ctx):
    pg = dict(sc.get('page') or {})
    kind = S.kind_of(sc)
    typ = pg.get('type') if kind == 'page' else 'blank'
    spec = {'type': typ, 'fps': int(s.d.get('fps', 24)), 'duration': tm.total, 'background': pg.get('background') or (sc.get('layout') or {}).get('background')}
    ttl = pg.get('title') or (sc.get('layout') or {}).get('title')
    if ttl:
        ttl = {'text': ttl} if isinstance(ttl, str) else ttl
        spec['title'] = {'text': ttl['text'], 't': tm.at(ttl, tm.head + 0.2), 'until': tm.until(ttl), 'size': ttl.get('size'), 'color': ttl.get('color')}
    if typ == 'map':
        places = dict(s.d.get('places', {})); places.update(pg.get('places', {}))
        mid = pg.get('map_id')
        done = ctx.setdefault(('map', mid), {'pins': [], 'routes': [], 'rivers': [], 'view': None}) if mid else {'pins': [], 'routes': [], 'rivers': [], 'view': None}
        parts = map_parts(pg, tm, places, done)
        view = []
        for v in pg.get('view', []):
            k = {'center': v.get('center'), 'span_deg': v.get('span_deg')}
            if v.get('fit'):
                k = fit_view(places, v['fit'])
            view.append(dict(k, t=tm.at(v, tm.head)))
        if not view:
            names = [p['place'] for p in parts['pins']] + [n for r in parts['routes'] for n in (r['from'], r['to'])]
            view = [dict(fit_view(places, names), t=0.0)]
        if done['view'] and view[0]['t'] > 0.05:
            view.insert(0, dict(done['view'], t=0.0))          # carry on from where the last scene on this map left the camera
        view.sort(key=lambda k: k['t'])
        spec.update(places=places, view=view, **parts)
        if pg.get('ending'):
            e = pg['ending']
            spec['ending'] = {'t': tm.at(e, tm.head + tm.use - 2.0), 'glow_t': tm.at(e, tm.head + tm.use - 3.0, key='glow_word')}
        if pg.get('note'):
            spec['note'] = {'text': pg['note'] if isinstance(pg['note'], str) else pg['note']['text'], 't': tm.at(pg['note'] if isinstance(pg['note'], dict) else {}, tm.head + 0.5)}
        if mid:   # what the next scene on this map starts with
            done['pins'] = [{k: p[k] for k in ('place', 'label', 'side', 'icon')} for p in parts['pins']]
            done['routes'] = [{k: r[k] for k in ('from', 'to', 'draw_s')} for r in parts['routes']]
            done['rivers'] = [{k: r[k] for k in ('name', 'points')} for r in parts['rivers']]
            done['view'] = {k: view[-1][k] for k in ('center', 'span_deg')}
    elif typ == 'words':
        spec['lines'] = [{'text': x['text'], 't': tm.at(x, tm.head + 0.4 + 0.8 * i), 'until': tm.until(x), 'style': x.get('style'),
                          'size': x.get('size'), 'doodle': x.get('doodle'), 'tilt': x.get('tilt')} for i, x in enumerate(pg.get('lines', []))]
    elif typ == 'strip':
        spec['panels'] = [{'doodle': x.get('doodle', 'none'), 'caption': x.get('caption', ''), 'style': x.get('style'),
                           't': tm.at(x, tm.head + 0.4 + 0.6 * i),
                           'stamp': ({'text': x['stamp']['text'], 't': tm.at(x['stamp'], tm.head + 0.8 + 0.6 * i)} if x.get('stamp') else None)}
                          for i, x in enumerate(pg.get('panels', []))]
    elif typ == 'end_card':
        spec.update(text=pg.get('text', ''), t=tm.at(pg, tm.head + 0.3), slots=pg.get('slots', []), guides=bool(pg.get('guides')))
    return spec


def card_specs(s, sc, tm):
    """the scene's cards: [(n, card spec for card.html, placement for vfx.py)]"""
    res = []
    for n, c in enumerate(sc.get('cards', []), 1):
        style = c.get('style', 'cream')
        w, h = CARD_SIZE['note' if style.startswith('note') else 'default']
        w, h = c.get('w', w), c.get('h', h)
        t_on = tm.at(c, tm.head + 0.3) - 0.1
        t_off = tm.until(c) or tm.head + tm.use + 0.05
        if c.get('for_s'):
            t_off = t_on + float(c['for_s'])
        dur = round(max(1.2, t_off - t_on), 3)
        seed = int(hashlib.sha1(f'{sc["id"]}/{n}/{c["text"]}'.encode()).hexdigest()[:6], 16) % 99991 + 1
        card = {'id': f'{sc["id"]}_{n}', 'text': c['text'], 'w': w, 'h': h, 'style': style, 'doodle': c.get('doodle', 'none'),
                'tilt': c.get('tilt', 0), 'size': c.get('size'), 'seed': seed, 'draw_s': c.get('draw_s', 1.0), 'duration': dur,
                'fps': int(s.d.get('fps', 24))}
        place = {'t_on': round(t_on, 3), 'duration': dur, 'w': w, 'h': h, 'at': c.get('at', 'center'), 'width': c.get('width', 0.5)}
        res.append((n, card, place))
    return res


# ---------------------------------------------------------------- filming
def capture(page, spec_path, out_args, res='1920x1080'):
    root = Path(P('STUDIO_OUT')).resolve()
    sp_abs = spec_path.resolve()
    if not sp_abs.is_relative_to(root):          # a project whose output is outside STUDIO_OUT: serve the spec's folder
        root = sp_abs.parent
    rel = sp_abs.relative_to(root).as_posix()
    node = shutil.which('node') or 'node'
    args = [node, str(STUDIO / 'tools' / 'capture.mjs'), '--page', str(page), '--query', f'spec=/out/{rel}', '--res', res,
            '--out-root', str(root)] + out_args
    r = sp.run(args, capture_output=True, text=True, cwd=STUDIO, timeout=7200)
    res_line = next((x for x in r.stdout.splitlines() if x.startswith('RESULT')), '')
    if r.returncode != 0 or 'not ready' in r.stdout or '"jsErrors":0' not in res_line and res_line:
        raise SystemExit(f'capture failed for {spec_path.name}:\n{(r.stdout + r.stderr)[-1500:]}')
    return res_line


def changed(spec_path, spec, force, extra=''):
    h = hashlib.sha256((json.dumps(spec, sort_keys=True) + extra).encode()).hexdigest()[:16]
    hp = spec_path.with_suffix('.hash')
    same = spec_path.exists() and hp.exists() and hp.read_text().strip() == h
    jsave(spec_path, spec)
    return (not same) or force, (lambda: hp.write_text(h))


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('script'); ap.add_argument('--out', required=True); ap.add_argument('--only'); ap.add_argument('--force', action='store_true')
    ap.add_argument('--still', type=float, help='write one still per page at this fraction of the scene, instead of filming')
    a = ap.parse_args(argv)
    s = S.Script(a.script)
    if s.errors:
        print('SCRIPT has problems:\n  ' + '\n  '.join(s.errors)); return 2
    out = Path(a.out).resolve()
    clips = jload(out / 'clips.json')
    scenes = {x['id']: x for x in jload(out / f'{s.d["id"]}.scenes.v1.json')['scenes']}
    work = out / 'work'
    page_html, card_html = STUDIO / 'tools' / 'story' / 'page.html', STUDIO / 'tools' / 'story' / 'card.html'
    ctx, n_pages, n_cards, placed, cues = {}, 0, 0, {}, {}
    for sc in s.scenes:                       # in script order, so shared maps carry over from scene to scene
        sid, kind = sc['id'], S.kind_of(sc)
        tm = Timing(out, sid, clips[sid], scenes[sid].get('vo_lead_s', 0.0))
        todo = not a.only or sid in a.only.split(',')
        spec = None
        if kind in ('page', 'layout'):
            spec = page_spec(s, sc, tm, ctx)
            pg = sc.get('page') or {}
            page = page_html
            if spec['type'] == 'html':
                page = (s.path.parent / pg['src']).resolve()
                spec.update({k: v for k, v in pg.items() if k not in ('type', 'src')})
                spec['words'] = [{'w': w['w'], 't': round(tm.head + w['start'] - tm.lead, 3)} for w in tm.words]
            sp_path = work / 'pages' / f'{sid}.json'
            go, mark = changed(sp_path, spec, a.force, extra=page.read_text(encoding='utf-8') if page.exists() else '')
            if todo and a.still is not None:
                png = work / 'pages' / f'{sid}_{a.still:.2f}.png'
                capture(page, sp_path, ['--still', f'{tm.head + a.still * tm.use:.3f}:{png}'])
                print(f'PAGE {sid}: still -> {png}')
            elif todo and (go or not (out / 'clips' / f'{sid}.mp4').exists()):
                mp4 = out / 'clips' / f'{sid}.mp4'
                mp4.parent.mkdir(parents=True, exist_ok=True)
                line = capture(page, sp_path, ['--out', str(mp4), '--fps', str(spec['fps']), '--dur', str(spec['duration']), '--crf', '16'])
                mark()
                r = json.loads(line[len('RESULT '):]) if line else {}
                print(f'PAGE {sid}: {spec["type"]}, {r.get("frames")} frames in {r.get("seconds")} s -> {mp4}')
                n_pages += 1
            elif todo:
                print(f'PAGE {sid}: {spec["type"]}, unchanged')
        cards = card_specs(s, sc, tm)
        sc_cues = sound_cues(sc, spec, tm, cards)
        if spec and spec.get('type') in ('strip', 'words', 'end_card') and todo:
            first = min([c['t'] for c in sc_cues], default=None)        # a page with only its paper on screen looks broken
            if first is None or first - tm.head > 2.0:
                print(f'WARN {sid}: nothing appears on this page for its first '
                      f'{(first - tm.head) if first is not None else tm.use:.1f} s; give its title or first item an earlier on_word')
        if sc_cues:
            cues[sid] = sc_cues
        for n, card, place in cards:
            cdir = work / 'cards' / f'{sid}_{n}'
            sp_path = work / 'cards' / f'{sid}_{n}.json'
            go, mark = changed(sp_path, card, a.force, extra=card_html.read_text(encoding='utf-8'))
            frames = int(round(card['duration'] * card['fps']))
            if todo and a.still is None and (go or len(list(cdir.glob('frame*.png'))) != frames):
                if cdir.exists():
                    shutil.rmtree(cdir)
                capture(card_html, sp_path, ['--png-dir', str(cdir), '--fps', str(card['fps']), '--dur', str(card['duration'])],
                        res=f'{card["w"]}x{card["h"]}')
                mark()
                print(f'CARD {sid}_{n}: "{card["text"]}", {frames} frames')
                n_cards += 1
            placed.setdefault(sid, []).append(dict(place, n=n, dir=cdir.as_posix(), frames=frames, text=card['text']))
    if a.still is None:
        jsave(work / 'cards' / 'cards.json', placed)
        jsave(work / 'cues.json', {'about': 'sound cues in clip seconds per scene (tools/pages.py); tools/sfx_cuts.py --cues places them',
                                   'scenes': cues})
    print(f'PAGES {n_pages} filmed, CARDS {n_cards} drawn')
    return 0


if __name__ == '__main__':
    sys.exit(main())
