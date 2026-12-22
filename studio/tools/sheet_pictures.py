"""Reference pictures for sheet3d from an image model: all nine views on one sheet, cut into one picture per view.

  python -I tools/sheet_pictures.py make --kind four_legs --about "a red fox ..." --tail "bushy" --out DIR [--size 4K]
  python -I tools/sheet_pictures.py cut SHEET.jpg --out DIR            a sheet made anywhere (a chat works too)
  python -I tools/sheet_pictures.py redo a135 --out DIR                one bad view again, as its own 1K picture

make and redo cost money: they call the Gemini API with the key in GEMINI_API_KEY. One 4K sheet cost $0.13 on 22 Dec
2026 and gives nine views of 1360 px; the same nine as separate 1K pictures cost about $0.45 (gemini-nano-banana-3) or
$0.30 (gemini-3.1-flash-lite-image). DIR gets front.jpg, back.jpg ... top.jpg, the sheet and prompt.txt.
The words come from sheet3d/prompts/CHARACTER_SHEET_PROMPT.md, so a change there counts here too; --kind adds the words of
its section 9 for that kind of subject. --dry-run shows the prompt and costs nothing.
"""
import argparse, base64, json, os, re, sys, urllib.error, urllib.request
from pathlib import Path

HERE = Path(__file__).resolve().parent
PROMPTS = HERE.parent.parent / 'sheet3d' / 'prompts' / 'CHARACTER_SHEET_PROMPT.md'
MODEL = 'gemini-nano-banana-3'
STYLE = 'matte clay figure, simple rounded forms, solid colours, almost no texture'
VIEWS = {      # in the order they stand on the sheet, left to right and top to bottom
    'front': ('FRONT', 'the {thing} faces the camera'),
    'back': ('BACK', 'the camera is directly behind the {thing}; no part of its front is visible'),
    'left': ('LEFT SIDE', "exact profile of the {thing}'s own left side; it faces the LEFT edge of its cell"),
    'right': ('RIGHT SIDE', "exact profile of the {thing}'s own right side; it faces the RIGHT edge of its cell"),
    'a45': ('FRONT-LEFT 45', "the camera has moved exactly 45 degrees toward the {thing}'s own left; it faces the lower left of its cell"),
    'a-45': ('FRONT-RIGHT 45', "the camera has moved exactly 45 degrees toward the {thing}'s own right; it faces the lower right of its cell"),
    'a135': ('BACK-LEFT 45', 'seen from behind and from its own left; it faces away to the left'),
    'a-135': ('BACK-RIGHT 45', 'seen from behind and from its own right; it faces away to the right'),
    'top': ('TOP', 'seen from straight above like a map, no perspective; its front points to the TOP edge of its cell'),
}
ANGLED = ('a45', 'a-45', 'a135', 'a-135')
BUILD = {      # how sheet3d builds each kind: its flags, and whether it is given the 45 degree pictures; None = it can't yet
    'person': ('--character --kind biped', True),
    'two_legs_tail': ('--character --kind biped', False),       # 45s made both dinosaurs worse; sheet3d leaves them out itself
    'four_legs': ('--character --kind quadruped', True),
    'bird': ('--character --kind biped', False),                # they put a hawk's beak on the back of its head
    'winged_four_legs': ('--character --kind quadruped', True),
    'prop': ('--prop', False),
    'fish': ('--character --kind legless', False), 'snake': ('--character --kind legless', False),     # their 45s only gave hard seams
    'many_legs': ('--character --kind many-legs', True), 'tentacles': ('--character --kind many-legs', True),   # the 45s place the legs
}


def section(n):
    return re.search(rf'(?s)\n## {n}\. .*?(?=\n## )', PROMPTS.read_text(encoding='utf-8'))[0]


def words(kind):
    """section 9's words for one kind: the pose, the extra rules, and what to add to each view"""
    if not kind:
        return '', [], {}
    m = re.search(rf'(?s)\n### {kind}\n.*?```\n(.*?)```', section(9))
    if not m:
        raise SystemExit(f'{PROMPTS.name}: section 9 has no words for {kind}')
    pose, rules, views = '', [], {}
    names = {a: v for v, (a, _) in VIEWS.items()}
    for line in m[1].strip().splitlines():
        head, _, text = line.partition(': ')
        if head == 'Pose':
            pose = text
        elif head == 'Rule':
            rules.append(text)
        elif head in names:
            views[names[head]] = text
        else:
            raise SystemExit(f'{PROMPTS.name}, section 9, {kind}: a line starts with Pose, Rule or a view\'s name, not "{head}"')
    return pose, rules, views


def view_words(v, thing, kind):
    what, more = VIEWS[v][1].format(thing=thing), words(kind)[2].get(v)
    return what + (f'; {more}' if more else '')


def base(about, tail, style, prop, kind=None):
    """the main prompt of the prompt file with this subject filled in, without its 'one view per message' parts"""
    t = re.findall(r'(?s)```\n(.*?)```', section(5 if prop else 1))[0]
    t, n = re.subn(r'(?m)^(Object|Character): \[.*\]$', lambda m: f'{m[1]}: {about}', t)
    if n != 1:
        raise SystemExit(f'{PROMPTS.name}: the subject line was not found')
    t = re.sub(r'(?m)^Tail \(if any\): \[.*\]$', lambda m: f'Tail: {tail}', t)
    t = re.sub(r'(?m)^Style: .*$', lambda m: f'Style: {style}', t)
    t = t.rsplit('Now draw', 1)[0]
    pose, rules, _ = words(kind)
    if pose:
        t, n = re.subn(r'(?m)^5\. Always the same pose.*$', lambda m: f'5. Always the same pose in every picture, the side views included. {pose}', t)
        if n != 1:
            raise SystemExit(f'{PROMPTS.name}: the pose rule was not found')
    if rules:
        last = int(re.findall(r'(?m)^(\d+)\. ', t)[-1])
        t = t.rstrip() + '\n' + '\n'.join(f'{i}. {x}' for i, x in enumerate(rules, last + 1)) + '\n\n'
    return t


def sheet_prompt(about, tail='none', style=STYLE, prop=False, kind=None):
    thing = 'object' if prop else 'character'
    t = base(about, tail, style, prop, kind)
    t = t.replace('In this chat I will ask for one view per message. Start with the FRONT view.', f'Draw all nine views in ONE picture, as a {thing} sheet.')
    t = re.sub(r'(?m)^1\. One view only.*$', f'1. Nine views of one {thing} on one sheet, one view in each cell. No labels, no text.', t)
    t = re.sub(r'(?m)^2\. Square picture, at least 1024 x 1024 pixels\. ', '2. Square picture. ', t)
    cells = '\n'.join(f'{i}. {VIEWS[v][0]}: {view_words(v, thing, kind)}.' for i, v in enumerate(VIEWS, 1))
    return (t.rstrip() + f'\n\nThe picture is a square sheet: a grid of 3 columns and 3 rows of equal square cells, separated by thin straight black '
            f'lines. Each cell holds exactly one view of the SAME {thing}, standing still in the same pose; only the camera moves round it. It is the '
            f'same size in every cell, centred, with a white margin all round, and never touches or crosses a line.\n'
            f'The cells, left to right and top to bottom:\n{cells}')


def build_command(kind, out):
    """the sheet3d command for this kind, with the pictures that help it"""
    if not BUILD.get(kind):
        return f"sheet3d can't build {kind} yet (docs/DECISIONS.md, row 15b-11)"
    flags, angled = BUILD[kind]
    d = Path(out).as_posix()
    pics = [f'--{v} "{d}/{v}.jpg"' for v in ('front', 'back', 'left', 'right', 'top')] + [f'--angled "{d}/{v}.jpg:{v[1:]}"' for v in ANGLED if angled]
    return f'sheet3d build {flags} --height METRES {" ".join(pics)} --out "{d}/model"'


def ask(model, parts, size):
    key = os.environ.get('GEMINI_API_KEY')
    if not key:
        raise SystemExit('GEMINI_API_KEY is not set')
    body = {'contents': [{'role': 'user', 'parts': parts}], 'generationConfig': {'responseModalities': ['IMAGE'], 'imageConfig': {'aspectRatio': '1:1', 'imageSize': size}}}
    req = urllib.request.Request(f'https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent', json.dumps(body).encode(),
                                 {'x-goog-api-key': key, 'Content-Type': 'application/json'})
    try:
        r = json.load(urllib.request.urlopen(req, timeout=300))
    except urllib.error.HTTPError as e:
        raise SystemExit(f'the image service answered {e.code}: ' + json.loads(e.read() or b'{}').get('error', {}).get('message', '')[:300])
    c = (r.get('candidates') or [{}])[0]
    im = next((p['inlineData'] for p in c.get('content', {}).get('parts', []) if 'inlineData' in p), None)
    if not im:
        raise SystemExit(f'no picture came back ({c.get("finishReason") or r.get("promptFeedback")})')
    return base64.b64decode(im['data'])


def cut(sheet, out):
    """one picture per cell, cut along the sheet's black lines (or its thirds, where there is no line)"""
    import numpy as np
    from PIL import Image
    im = Image.open(sheet).convert('RGB')
    dark = np.asarray(im.convert('L')) < 170

    def lines(share):
        n, at = len(share), [0]
        for t in (1, 2):
            lo, hi = int(n * (t / 3 - 0.06)), int(n * (t / 3 + 0.06))
            k = lo + int(np.argmax(share[lo:hi]))
            at.append(k if share[k] > 0.5 else round(n * t / 3))
        return at + [n]
    ys, xs, m = lines(dark.mean(1)), lines(dark.mean(0)), max(6, im.width // 110)
    out.mkdir(parents=True, exist_ok=True)
    warn = []
    for i, v in enumerate(VIEWS):
        r, c = divmod(i, 3)
        cell = im.crop((xs[c] + m, ys[r] + m, xs[c + 1] - m, ys[r + 1] - m))
        edge = np.asarray(cell.convert('L')) < 200
        if edge[:2].any() or edge[-2:].any() or edge[:, :2].any() or edge[:, -2:].any():
            warn.append(v)
        cell.save(out / f'{v}.jpg', quality=95)
    return warn


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest='cmd', required=True)
    p = sub.add_parser('make'); p.add_argument('--about', required=True); p.add_argument('--tail', default='none'); p.add_argument('--style', default=STYLE)
    p.add_argument('--prop', action='store_true'); p.add_argument('--kind', choices=list(BUILD), help='adds the words for this kind of subject')
    p.add_argument('--dry-run', action='store_true', help='show the prompt, make nothing'); p.add_argument('--size', choices=['2K', '4K', '8K'], default='4K')
    c = sub.add_parser('cut'); c.add_argument('sheet')
    r = sub.add_parser('redo'); r.add_argument('view', choices=list(VIEWS))
    for q in (p, c, r):
        q.add_argument('--out', required=True); q.add_argument('--model', default=MODEL)
    a = ap.parse_args()
    out = Path(a.out)
    if a.cmd == 'redo':
        about = json.loads((out / 'about.json').read_text(encoding='utf-8'))
        thing = 'object' if about['prop'] else 'character'
        name, what = VIEWS[a.view][0], view_words(a.view, thing, about.get('kind'))
        text = base(**about) + (f'\nThe pictures above show this {thing} from the front and from the side. Draw the same {thing}, in the same pose, size, colours and light, '
                                f'from one other side. {name}: {what.replace("its cell", "the picture")}.')
        pics = [v for v in ('front', 'left', 'back') if v != a.view and (out / f'{v}.jpg').exists()][:2]
        parts = [{'inlineData': {'mimeType': 'image/jpeg', 'data': base64.b64encode((out / f'{v}.jpg').read_bytes()).decode()}} for v in pics]
        data = ask(a.model, parts + [{'text': text}], '1K')
        old = out / f'{a.view}.jpg'
        if old.exists():
            old.replace(out / f'{a.view}_before.jpg')
        old.write_bytes(data)
        print(f'REDO {a.view}: {old} (the old one is {a.view}_before.jpg)')
        return 0
    if a.cmd == 'make':
        about = {'about': a.about, 'tail': a.tail, 'style': a.style, 'prop': a.prop or a.kind == 'prop', 'kind': a.kind}
        if a.prop and a.kind not in (None, 'prop'):
            raise SystemExit(f'--prop and --kind {a.kind} do not go together')
        text = sheet_prompt(**about)
        if a.dry_run:
            print(text)
            return 0
        data = ask(a.model, [{'text': text}], a.size)
        out.mkdir(parents=True, exist_ok=True)
        (out / 'about.json').write_text(json.dumps(about, indent=1), encoding='utf-8')
        (out / 'prompt.txt').write_text(text, encoding='utf-8')
        sheet = out / 'sheet.jpg'
        sheet.write_bytes(data)
    else:
        sheet = Path(a.sheet)
    warn = cut(sheet, out)
    print(f'SHEET {len(VIEWS)} views in {out}' + (f'; WARN: touches the edge of its cell, look at it and redo it: {", ".join(warn)}' if warn else ''))
    if a.cmd == 'make' and a.kind:
        print('BUILD ' + build_command(a.kind, out))
    return 0


if __name__ == '__main__':
    sys.exit(main())
