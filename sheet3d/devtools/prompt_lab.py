"""prompt_lab.py : tries prompts for the nine-view sheet on a picture model and measures what comes back.

  python prompt_lab.py guide [MODEL.glb NAME [SHEET.jpg]]      the camera guide: a grey CC0 mannequin from nine exact cameras,
                                                               or a character's own first model as guide_NAME (for "own"), with
                                                               the sheet that model was built from (for "two")
  python prompt_lab.py draw VARIANTS TRIES [--model M] [--size 2K] [--who person] [--cap 5]     PAID, see PRICE
  python prompt_lab.py score [--jobs 4]                        builds and scores every sheet that has no score yet
  python prompt_lab.py table

Sheets go to WORK/prompt_lab/WHO/MODEL/VARIANT_N. Every paid answer is written to WORK/prompt_lab/spent.jsonl, and draw
stops before a picture that could pass the cap (dollars, all runs together). The score is match_views.py's: at the labels,
which asks whether the picture model turned the camera as told, and at the true angles, which asks whether the views agree.
"""
import argparse, base64, io, json, re, shutil, subprocess as sp, sys, threading, time, urllib.error, urllib.request, os
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from dev_paths import EXE, PY, REPO, STUDIO, WORK

sys.path.insert(0, str(STUDIO / 'tools'))
import sheet_pictures as SP  # noqa: E402

LAB = WORK / 'prompt_lab'
# dollars per million output tokens and the most one answer costs at 2K and 4K (Google's price page, 24 Dec 2026)
PRICE = {'gemini-nano-banana-3': (30, 0.06, 0.12), 'gemini-nano-banana-2.1': (30, 0.06, 0.12)}
WHO = {
    'person': dict(kind='person', height=1.75, about='an adult market trader, 1.75 m tall, average build, short brown hair, short beard, rust-red long-sleeved shirt, '
                   'dark green waistcoat, brown belt, navy trousers, black ankle boots'),
    'police': dict(kind='person', height=1.70, about='a police officer, brown hair tied back, short-sleeved dark navy uniform shirt with a silver star badge, '
                   'black belt with pouches, dark navy trousers, black shoes'),
    'baker': dict(kind='person', height=1.62, about='an adult woman baker, 1.62 m tall, stocky build, black hair in a low bun, short-sleeved cream blouse, blue knee-length '
                  'apron dress, bare lower legs, brown clogs'),
}
# what can be seen in a picture at the right angle, so that the picture model can check itself
TURN = {
    'a45': 'FRONT-LEFT 45: exactly halfway between the FRONT cell and the LEFT SIDE cell. The chest, the hips, the nose and both boots all point to the lower left. The nose tip '
           'touches or passes the outline of the far cheek; the far ear is hidden. The shoulders look about 70% as wide as in the FRONT cell. The far arm is partly hidden behind the body',
    'a-45': 'FRONT-RIGHT 45: exactly halfway between the FRONT cell and the RIGHT SIDE cell; the mirror image of the cell before it. Chest, hips, nose and boots point to the lower '
            'right; the far ear is hidden; the shoulders look about 70% as wide as in the FRONT cell',
    'a135': 'BACK-LEFT 45: exactly halfway between the BACK cell and the LEFT SIDE cell. The back is turned to the camera, chest and boots point away to the upper left. Of the '
            'face only the edge of the near cheek can be seen, no eye. The shoulders look about 70% as wide as in the BACK cell',
    'a-135': 'BACK-RIGHT 45: exactly halfway between the BACK cell and the RIGHT SIDE cell; the mirror image of the cell before it',
    'top': 'TOP: a plan drawing from straight overhead, infinitely far away. Only the top of the hair, the tops of the shoulders, the arms and hands and the toes of the boots can be seen. '
           'No face, no chest, no belt. The head covers the middle of the shoulders. The figure is as wide from hand to hand as in the FRONT cell and very flat from front to back. '
           'Its toes point to the TOP edge of the cell',
}
GUIDE = '''Picture 1 is a camera guide: a grey mannequin photographed by nine exact cameras, on a grid of 3 columns and 3 rows. Draw the character described below in the place of the mannequin.

Take from picture 1, cell by cell: the grid and its lines, the direction of the camera, how far the body is turned, the pose of the arms, hands, legs and feet, and the place in the cell. In the four 45 degree cells the mannequin is turned by exactly 45 degrees: turn the character just as far, not less. The last cell looks straight down on the head.
Do not take from picture 1: its grey colour, its smooth head, its body shape or its sex. Build, face, hair and clothes come from the description only.

'''

# the mannequin is slim, and pictures drawn over it came out slim too
BUILD = '''The mannequin is slim and has a small head. Do not copy how wide it is: give the character the full width of the build in the description, so that the head, the neck, the chest, the waist, the arms and the legs are clearly wider than the mannequin's.

'''
OWN = '''Picture 1 is a grey 3D model of the character described below, photographed by nine exact cameras, on a grid of 3 columns and 3 rows. Paint the finished character over it.

Keep from picture 1, cell by cell: the grid and its lines, the direction of the camera, how far the body is turned, the pose, the build, the outline and the place in the cell. In the four 45 degree cells the body is turned by exactly 45 degrees. The last cell looks straight down on the head.
Do not keep its grey colour or its rough spots: draw clean hands with five fingers, a clean face and smooth clothes, all from the description.

'''

# "own" also copies what our model does badly, such as hands without fingers: the first sheet shows how they should look
TWO = '''Picture 1 is a rough grey 3D model of a character, photographed by nine exact cameras, on a grid of 3 columns and 3 rows. Picture 2 is the first drawing of the same character. Draw the finished sheet: the character of picture 2 in the nine camera views of picture 1.

Take from picture 1, cell by cell: the grid and its lines, the direction of the camera, how far the body is turned, the pose, the width of the body and the place in the cell. In the four 45 degree cells the body is turned by exactly 45 degrees. The last cell looks straight down on the head.
Take from picture 2: the face, the hair, the hands, the clothes, the shoes, the colours and the style. Its own camera angles are wrong, do not copy them.
The hands of picture 1 are unfinished blocks without fingers. In every cell draw the real hands of picture 2 in their place, with a thumb and four fingers, as large as in picture 2 and at the end of the same arms.

'''


def words(variant, who):
    if variant == 'repaint':        # what sheet_pictures.py repaint sends today
        return SP.over_words(0, {'about': WHO[who]['about'], 'prop': False})
    t = SP.sheet_prompt(WHO[who]['about'], kind=WHO[who]['kind'])
    if variant != 'now':
        for i, v in enumerate(SP.VIEWS, 1):
            if v in TURN:
                t, n = re.subn(rf'(?m)^{i}\. {re.escape(SP.VIEWS[v][0])}: .*$', lambda _: f'{i}. {TURN[v]}.', t)
                assert n == 1, v
    return {'guide': GUIDE, 'build': GUIDE + BUILD, 'own': OWN, 'two': TWO}.get(variant, '') + t


def guide_of(variant, who):
    return {'guide': LAB / 'guide', 'build': LAB / 'guide', 'own': LAB / f'guide_{who}', 'two': LAB / f'guide_{who}', 'repaint': LAB / f'guide_{who}'}.get(variant)


def guide(model=None, name=None, first=None):
    from PIL import Image
    d = LAB / (f'guide_{name}' if name else 'guide')
    (d / 'renders').mkdir(parents=True, exist_ok=True)
    SP.film(Path(model) if model else WORK / 'ab/r54/mannequin/model.glb', d)
    if model:       # in its own colours, for "repaint"
        SP.rough_sheet(d, 2048)
        (d / 'rough_sheet.jpg').replace(d / 'colour_sheet.jpg')
    for f in (d / 'renders').glob('*.png'):
        Image.open(f).convert('L').point(lambda x: x if x > 250 else min(235, int(x * 0.8 + 70) if model else int(x * 1.15 + 40))).convert('RGB').save(f)
    SP.rough_sheet(d, 2048)
    if first:
        shutil.copy(first, d / 'first_sheet.jpg')
        im = Image.open(first).convert('RGB')
        im.crop((8, 8, im.width // 3 - 8, im.height // 3 - 8)).save(d / 'front.jpg', quality=95)
    print(d / 'rough_sheet.jpg')


def ask(model, parts, size):
    body = {'contents': [{'role': 'user', 'parts': parts}], 'generationConfig': {'responseModalities': ['IMAGE'], 'imageConfig': {'aspectRatio': '1:1', 'imageSize': size}}}
    req = urllib.request.Request(f'https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent', json.dumps(body).encode(),
                                 {'x-goog-api-key': os.environ['GEMINI_API_KEY'], 'Content-Type': 'application/json'})
    r = json.load(urllib.request.urlopen(req, timeout=300))
    c = (r.get('candidates') or [{}])[0]
    im = next((p['inlineData'] for p in c.get('content', {}).get('parts', []) if 'inlineData' in p), None)
    return (base64.b64decode(im['data']) if im else None), r.get('usageMetadata', {}), c.get('finishReason') or str(r.get('promptFeedback'))


def spent():
    f = LAB / 'spent.jsonl'
    return sum(json.loads(x)['dollars'] for x in f.read_text(encoding='utf-8').splitlines()) if f.exists() else 0.0


def draw(a):
    rate, most2, most4 = PRICE[a.model]
    most, lock, held = most4 if a.size == '4K' else most2, threading.Lock(), [0.0]

    def one(job):
        variant, n = job
        out = LAB / a.who / f'{a.model}_{a.size}' / f'{variant}_{n}'
        if (out / 'sheet.jpg').exists():
            return f'{variant}_{n} is there already'
        with lock:
            if spent() + held[0] + most > a.cap:
                return f'{variant}_{n} NOT drawn: the cap of ${a.cap} would be passed'
            held[0] += most
        try:
            out.mkdir(parents=True, exist_ok=True)
            text = words(variant, a.who)
            (out / 'prompt.txt').write_text(text, encoding='utf-8')
            g = guide_of(variant, a.who)
            pics = {'two': ['rough_sheet.jpg', 'first_sheet.jpg'], 'repaint': ['colour_sheet.jpg', 'front.jpg']}.get(variant, ['rough_sheet.jpg'] if g else [])
            parts = [SP.part(g / f, 2048) for f in pics] + [{'text': text}]
            t = time.time()
            try:
                data, use, why = ask(a.model, parts, a.size)
            except urllib.error.HTTPError as e:
                return f'{variant}_{n} FAILED {e.code}: {e.read()[:200]!r}'
            cost = use.get('candidatesTokenCount', 0) * rate / 1e6 + use.get('promptTokenCount', 0) * 0.5 / 1e6
            with lock, open(LAB / 'spent.jsonl', 'a', encoding='utf-8') as f:
                f.write(json.dumps({'when': time.strftime('%F %T'), 'model': a.model, 'size': a.size, 'who': a.who, 'variant': variant, 'n': n, 'dollars': round(cost, 4), 'use': use}) + '\n')
            if not data:
                return f'{variant}_{n}: no picture came back ({why}), ${cost:.3f}'
            (out / 'sheet.jpg').write_bytes(data)
            SP.cut(out / 'sheet.jpg', out)
            return f'{variant}_{n} ok {time.time() - t:.0f}s ${cost:.3f}'
        finally:
            with lock:
                held[0] -= most

    with ThreadPoolExecutor(4) as ex:
        for r in ex.map(one, [(v, n) for n in range(1, a.tries + 1) for v in a.variants.split(',')]):
            print(r, flush=True)
    print(f'spent so far ${spent():.2f} of ${a.cap}')


def score_one(d):
    who = WHO[d.parent.parent.name]
    pics = [x for v in ('front', 'back', 'left', 'right', 'top') for x in (f'--{v}', str(d / f'{v}.jpg'))] + [x for v in SP.ANGLED for x in ('--angled', f'{d / v}.jpg:{v[1:]}')]
    exe = REPO / 'sheet3d/bin/windows' / f'sheet3d{EXE}'
    r = sp.run([str(exe), 'build', '--character', '--kind', 'biped', '--height', str(who['height']), *pics, '--out', str(d / 'model')], capture_output=True, text=True, encoding='utf-8', errors='replace', timeout=600)
    if not (d / 'model/model.glb').exists():
        return f'{d.name}: no model: {(r.stdout + r.stderr)[-250:]}'
    m = sp.run([PY, '-I', str(STUDIO / 'tools/match_views.py'), str(d / 'model/model.glb'), '--pictures', str(d), '--json', str(d / 'match.json')], capture_output=True, text=True, encoding='utf-8', timeout=400)
    return f'{d.name} ' + ('scored' if m.returncode == 0 else m.stderr[-250:])


def table():
    rows = []
    for f in sorted(LAB.glob('*/*/*/match.json')):
        m = json.loads(f.read_text(encoding='utf-8')); t = m['true']
        rows.append((f.parent.parent.parent.name, f.parent.parent.name, f.parent.name, m['mean'], t['mean'], [t['views'][v].get('at', '?') for v in SP.ANGLED if v in t['views']],
                     m['views']['top']['outline'], 'top' in t['views']))
    for who, model, name, l, t, at, top, kept in rows:
        print(f"{who:7} {model:30} {name:12} labels {l['outline']:.1f} / {l['colour']:.1f}  true {t['outline']:.1f} / {t['colour']:.1f}  drawn at {at}  top {top:.0f}{'' if kept else ' rejected'}")


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter); s = p.add_subparsers(dest='do', required=True)
    g = s.add_parser('guide'); g.add_argument('model', nargs='?'); g.add_argument('name', nargs='?'); g.add_argument('first', nargs='?'); s.add_parser('table'); q = s.add_parser('score'); q.add_argument('--jobs', type=int, default=4)
    d = s.add_parser('draw'); d.add_argument('variants'); d.add_argument('tries', type=int); d.add_argument('--model', choices=list(PRICE), default='gemini-nano-banana-3')
    d.add_argument('--size', choices=['2K', '4K'], default='2K'); d.add_argument('--who', choices=list(WHO), default='person'); d.add_argument('--cap', type=float, default=5.0)
    a = p.parse_args()
    if a.do == 'score':
        todo = [f.parent for f in sorted(LAB.glob('*/*/*/a45.jpg')) if not (f.parent / 'match.json').exists()]
        with ThreadPoolExecutor(a.jobs) as ex:
            for r in ex.map(score_one, todo):
                print(r, flush=True)
    {'guide': lambda: guide(a.model, a.name, a.first), 'draw': lambda: draw(a), 'table': table, 'score': table}[a.do]()


if __name__ == '__main__':
    main()
