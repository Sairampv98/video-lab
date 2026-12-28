"""The record of one training run. Standard library only.
python check_record.py new DIR      writes DIR/record.json with every question, to be filled in
python check_record.py check DIR    says what is missing or wrong; ends with RECORD OK or RECORD INCOMPLETE
python check_record.py all RUNS     checks every run folder in RUNS
Every file of weights must name the script that made it (recreate.made_by), and that script must lie in the folder: a notebook cell
that was never saved counts as missing.
An answer nobody knows is written as "unknown: why". An empty answer is an error."""
import hashlib, json, sys
from pathlib import Path

ASK = {
 'goal': {'item': 'T1 to T17', 'problem': 'what is slow or impossible today', 'intended_use': 'film, comic, game; where it runs', 'pass_mark': 'written before the training', 'other_uses': 'what else this data or network could serve, at least two', 'not_for': 'where it must not be used'},
 'data': {'sources': 'list: name, link, version or date, licence line word for word, may a trained network be sold', 'how_made': 'script and command that make or fetch it again', 'size': 'samples and bytes', 'format': 'files, shapes, units, colour space, axes, frame rate', 'preparation': 'cleaning, scaling, augmentation, what was left out and why', 'split': 'train, validation, test, and how it was kept apart', 'gaps': 'what the data does not contain, known bias', 'people': 'real people in it, and their consent', 'kept_where': 'path of the data or of the script that makes it'},
 'method': {'architecture': 'layers, widths, activations, weights', 'inputs_outputs': 'names, order, ranges, units', 'start_weights': 'random, or model with link and licence', 'loss': 'formula and weights of its parts', 'optimiser': 'name, learning rate and its plan, batch size, steps', 'why_this_way': 'ideas behind it, papers with links', 'teacher': 'name and licence, or none'},
 'run': {'command': 'exact', 'code_commit': 'video-lab commit and own script version', 'seed': 'number', 'machine': 'card, driver, CUDA, processor', 'packages': 'path of the pip freeze file', 'hours': 'measured', 'memory_gb': 'peak', 'date': 'YYYY-MM-DD', 'repeat': 'result of a second seed, or why not done'},
 'result': {'numbers': 'per measure: video-lab now, finished tool, ours', 'pictures': 'paths', 'fails_on': 'examples with pictures', 'speed': 'T4, processor with 1 and all threads, input size', 'verdict': 'KEEP, DROP or POSSIBLE WITH THIS CHANGE, and why'},
 'recreate': {'steps': 'list: exact commands from the main folder of the training repo', 'made_by': 'for each file of weights the script in this folder that made it', 'proved': 'when, where and with what result it was run again from this record, or no: why'},
 'future': {'status': 'OPEN (more training is planned) or CLOSED (no training is planned)', 'plan': 'OPEN: what comes next and its pass mark. CLOSED: why, and what would open it again'},
 'later': {'tried_and_dropped': 'other forms, settings, numbers', 'next_ideas': 'what to try with more time', 'train_again': 'steps for a new material, face, garment or motion', 'licence_of_result': 'under which terms we may use the weights, credits we owe'},
}


def sha(p):
    h = hashlib.sha256()
    with open(p, 'rb') as f:
        for b in iter(lambda: f.read(1 << 20), b''): h.update(b)
    return h.hexdigest()


def new(d):
    d.mkdir(parents=True, exist_ok=True); f = d / 'record.json'
    if f.exists(): sys.exit(f'{f} exists already')
    r = {a: {k: '' for k in q} for a, q in ASK.items()}; r['files'] = {'scripts': [], 'weights': [], 'log': [], 'configs': []}
    f.write_text(json.dumps(r, indent=1), encoding='utf-8'); (d / 'QUESTIONS.json').write_text(json.dumps(ASK, indent=1), encoding='utf-8'); print('written', f)


def check(d):
    r = json.loads((d / 'record.json').read_text(encoding='utf-8')); bad = []
    for a, q in ASK.items():
        for k, what in q.items():
            v = r.get(a, {}).get(k)
            if v is None or v == [] or v == {} or (isinstance(v, str) and (not v.strip() or v.strip().lower() in ('unknown', 'todo', 'tbd', 'n/a'))): bad.append(f'{a}.{k}: {what}')
    made = r.get('recreate', {}).get('made_by') or {}
    for w in r.get('files', {}).get('weights') or []:
        m = made.get(w) if isinstance(made, dict) else None
        if not m: bad.append(f'recreate.made_by: no script named for {w}')
        elif not (d / m).is_file(): bad.append(f'recreate.made_by: {w} was made by {m}, which is not in the folder')
    if str(r.get('future', {}).get('status', '')).split(' ')[0] not in ('OPEN', 'CLOSED'): bad.append('future.status: must begin with OPEN or CLOSED')
    sums = {}
    for kind in ('scripts', 'weights', 'log', 'configs'):
        names = r.get('files', {}).get(kind) or []
        if not names: bad.append(f'files.{kind}: no file named')
        for n in names:
            p = d / n
            if p.is_file(): sums[n] = {'bytes': p.stat().st_size, 'sha256': sha(p)}
            else: bad.append(f'files.{kind}: {n} is not in the folder')
    (d / 'files.sha256.json').write_text(json.dumps(sums, indent=1), encoding='utf-8')
    print('\n'.join('MISSING ' + b for b in bad)); print('RECORD INCOMPLETE' if bad else 'RECORD OK'); return bool(bad)


if __name__ == '__main__':
    if len(sys.argv) != 3 or sys.argv[1] not in ('new', 'check', 'all'): sys.exit(__doc__)
    d = Path(sys.argv[2])
    if sys.argv[1] == 'new': new(d)
    elif sys.argv[1] == 'check': sys.exit(check(d))
    else:
        n = 0
        for x in sorted(p for p in d.iterdir() if p.is_dir()): print('==', x.name); n += check(x)
        print(n, 'incomplete'); sys.exit(bool(n))
