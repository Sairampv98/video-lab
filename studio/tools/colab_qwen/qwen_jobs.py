"""The files for qwen_t4.py on this computer: a character sheet painted over the rough 3D model, one picture per view.

  python studio/tools/sheet_pictures.py repaint MODEL.glb --pictures DIR --out DIR2 --dry-run     films the rough model
  python studio/tools/colab_qwen/qwen_jobs.py make DIR2                    DIR2/qwen: nine guides, the design, jobs.json
  python studio/tools/colab_qwen/qwen_jobs.py take DIR2 DOWNLOADED         the nine PNG become DIR2/VIEW.jpg, and are checked

Between `make` and `take`, qwen_t4.py runs on Colab (studio/guides/qwen-on-colab.md).
"""
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
import sheet_pictures as SP  # noqa: E402

SIDE = 1024
WORDS = ('Colour the grey figure of Picture 1 so that it becomes the character of Picture 2: {about}. Keep the figure of Picture 1 exactly as it is: '
         'the same outline, the same pose, the same direction, the same size and the same place, {seen}. Do not turn it. {hands}'
         'Plain white background, flat even light, no shadow, no text.')
HANDS = 'Draw clean hands with a thumb and four fingers. '
SEEN = {
    'front': 'seen from the front',
    'back': 'seen from directly behind, only the back of the head, no face',
    'left': 'seen from the side in exact profile, the nose points to the left edge of the picture',
    'right': 'seen from the side in exact profile, the nose points to the right edge of the picture',
    'a45': 'turned 45 degrees, the face and the chest point to the lower left',
    'a-45': 'turned 45 degrees, the face and the chest point to the lower right',
    'a135': 'seen from behind at 45 degrees, looking away to the left, almost no face',
    'a-135': 'seen from behind at 45 degrees, looking away to the right, almost no face',
    'top': 'seen from straight above, only what a camera above the head sees, no face',
}


def grey(im):
    """the guide without its colours, so that the colours come from the design alone; white stays white"""
    return im.convert('L').point(lambda x: x if x > 250 else min(235, int(x * 0.8 + 70))).convert('RGB')


def make(d):
    from PIL import Image
    about = json.loads((d / 'about.json').read_text(encoding='utf-8'))
    out, jobs = d / 'qwen', {}
    out.mkdir(exist_ok=True)
    im = Image.open(d / 'design_front.jpg').convert('RGB')
    s = max(im.size)
    q = Image.new('RGB', (s, s), 'white')
    q.paste(im, ((s - im.width) // 2, (s - im.height) // 2))
    q.resize((SIDE, SIDE), Image.LANCZOS).save(out / 'design.png')
    for v in SP.VIEWS:
        grey(Image.open(d / 'renders' / f'{v}.png').convert('RGB')).resize((SIDE, SIDE), Image.LANCZOS).save(out / f'guide_{v}.png')
        words = WORDS.format(about=about['about'], seen=SEEN[v], hands=HANDS if about.get('kind', '') in ('person', 'two_legs_tail') else '')
        jobs[v] = {'pics': [f'guide_{v}.png', 'design.png'], 'words': words}
    (out / 'jobs.json').write_text(json.dumps(jobs, indent=1), encoding='utf-8')
    print(f'{len(jobs)} jobs in {out}')


def take(d, got):
    from PIL import Image
    missing = [v for v in SP.VIEWS if not (got / f'{v}.png').exists()]
    if missing:
        raise SystemExit(f'{got} has no picture for: {", ".join(missing)}')
    for v in SP.VIEWS:
        Image.open(got / f'{v}.png').convert('RGB').save(d / f'{v}.jpg', quality=95)
    SP.report(d)


if __name__ == '__main__':
    if len(sys.argv) == 3 and sys.argv[1] == 'make':
        make(Path(sys.argv[2]))
    elif len(sys.argv) == 4 and sys.argv[1] == 'take':
        take(Path(sys.argv[2]), Path(sys.argv[3]))
    else:
        sys.exit(__doc__)
