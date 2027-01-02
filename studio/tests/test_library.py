"""Spec library (spec/library/SPEC.md), batch 94: every asset is kept once and can be found again.

A1  one library folder for all films, outside the repo, set in one place (paths.py): a fresh clone works with an empty
    library, and with one on another drive
A2  "Keep in library" on each model, picture and sound of a film; the desk fills in the card, you correct name and words:
    a fox from film 1 is kept in under a minute, without a file or a command (the page in headless Chrome)
A4  a Library page: search by words, filter by kind, licence and film, with pictures, sizes and "used in": 2,000 made-up
    cards give a result in under 0.3 s
A5  search looks in name, title, words and notes, and forgives small typing mistakes ("foks" finds the fox), with no model
    and no internet: of 30 searches with an expected first result, at least 27 are right
A8  the same file is never kept twice: keeping the same model again shows the one that is there
A11 the list can be built again from the cards alone (the same results), and a check finds missing or changed files
A12 the same by command, library.py find "red fox", in the same order as the page; the rule is in docs/CAPABILITIES.md

Run: <venv python> -m unittest tests.test_library
"""
import json
import os
import random
import shutil
import subprocess as sp
import sys
import tempfile
import time
import unittest
import wave
from pathlib import Path

HERE = Path(__file__).resolve().parent
STUDIO = HERE.parent
sys.path.insert(0, str(HERE)); sys.path.insert(0, str(STUDIO / 'tools'))
from test_pages import have_browser  # noqa: E402
import library as LB  # noqa: E402
import paths  # noqa: E402
import review_desk as D  # noqa: E402

PY = sys.executable
GLB = STUDIO / 'round3' / 'pilot' / 'models' / 'desk.glb'          # a small real model, standing in for the fox


def tone(path, seconds=0.5):
    with wave.open(str(path), 'wb') as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(8000)
        import math, struct
        w.writeframes(b''.join(struct.pack('<h', int(9000 * math.sin(i / 8))) for i in range(int(8000 * seconds))))


class Lib:
    """a library folder of its own, and the projects folder beside it"""
    def __init__(self):
        self.keep = tempfile.TemporaryDirectory()
        self.root = Path(self.keep.name)
        self.was = {k: os.environ.get(k) for k in ('VIDEO_LAB_LIBRARY', 'VIDEO_LAB_PROJECTS')}
        os.environ['VIDEO_LAB_LIBRARY'] = str(self.root / 'library')
        os.environ['VIDEO_LAB_PROJECTS'] = str(self.root / 'projects')
        LB._CACHE.clear()

    def close(self):
        for k, v in self.was.items():
            os.environ.pop(k, None) if v is None else os.environ.__setitem__(k, v)
        LB._CACHE.clear()
        self.keep.cleanup()


def film(folder):
    """film 1: a fox (a model), a voice line and a thumbnail, made by three small steps"""
    here = Path(folder); here.mkdir(parents=True)
    (here / 'fox.glb').write_bytes(GLB.read_bytes())
    tone(here / 'line.wav')
    from PIL import Image
    Image.new('RGB', (320, 180), (210, 90, 30)).save(here / 'thumb.jpg')
    (here / 'pictures' / 'fox').mkdir(parents=True)
    Image.new('RGB', (200, 300), (220, 100, 40)).save(here / 'pictures' / 'fox' / 'front.png')
    (here / 'script.json').write_text(json.dumps({'format': 'video_script.v1', 'id': 'film_one', 'title': 'Film one', 'characters': [
        {'id': 'fox', 'name': 'Fox', 'kind': 'quadruped', 'look': 'a red fox in a green winter coat'}], 'props': [], 'environments': [],
        'scenes': [{'id': 's01', 'vo': 'The fox runs.'}]}))
    cp = lambda src, dst: ['{py}', '-c', 'import shutil, sys, pathlib; pathlib.Path(sys.argv[2]).parent.mkdir(parents=True, exist_ok=True); shutil.copy(sys.argv[1], sys.argv[2])', src, dst]
    job = {'format': 'pipeline_job.v1', 'name': 'film_one', 'title': 'Film one', 'out': '{here}/out', 'stages': [
        {'id': 'models', 'tool': 'python', 'cmd': cp('{here}/fox.glb', '{out}/models/fox.glb'), 'outputs': ['{out}/models/*.glb'], 'review': False},
        {'id': 'voice', 'tool': 'python', 'cmd': cp('{here}/line.wav', '{out}/voice/s01.wav'), 'outputs': ['{out}/voice/*.wav'], 'review': False},
        {'id': 'thumbnail', 'tool': 'python', 'cmd': cp('{here}/thumb.jpg', '{out}/thumbnail.jpg'), 'outputs': ['{out}/thumbnail.jpg'], 'review': False}]}
    (here / 'job.json').write_text(json.dumps(job, indent=1))
    r = sp.run([PY, '-I', str(STUDIO / 'tools' / 'pipeline.py'), 'run', str(here / 'job.json')], capture_output=True, text=True, cwd=STUDIO)
    assert r.returncode == 0, r.stdout[-1500:]
    return here


# the realistic set for A5: name, title, words, notes
REAL = [
    ('character/fox-winter-coat', 'Fox in a winter coat', 'fox red orange winter coat animal', 'the fox of the snow film'),
    ('character/fox-cub', 'Small fox cub', 'fox cub young baby orange', ''),
    ('character/lion-king-crown', 'Lion with a crown', 'lion king crown mane gold', 'from the Panchatantra story'),
    ('character/rabbit-clever', 'Clever rabbit', 'rabbit hare white ears', ''),
    ('character/ferryman-old', 'Old ferryman Idris', 'ferryman boatman old man beard rower', 'rows the last ferry'),
    ('character/doctor-young', 'Young doctor', 'doctor woman medic bag', ''),
    ('character/girl-blue-dress', 'Girl in a blue dress', 'girl child blue dress', ''),
    ('character/dragon-green', 'Green dragon', 'dragon wings green scales fire', ''),
    ('character/eagle-brown', 'Brown eagle', 'eagle bird wings feathers', ''),
    ('character/horse-white', 'White horse', 'horse stallion white mane', ''),
    ('character/t-rex', 'Tyrannosaurus', 'dinosaur trex tyrannosaurus reptile', ''),
    ('prop/lantern-brass', 'Brass lantern', 'lantern lamp light brass', 'it burns on the jetty'),
    ('prop/boat-wooden', 'Wooden rowing boat', 'boat ferry rowing wood oars', ''),
    ('prop/crown-gold', 'Golden crown', 'crown gold king jewels', ''),
    ('prop/cup-tea', 'Tea cup', 'cup tea mug porcelain', ''),
    ('prop/sword-iron', 'Iron sword', 'sword blade weapon iron', ''),
    ('prop/well-stone', 'Stone well', 'well stone water bucket', ''),
    ('place/meadow-morning', 'Meadow in the morning', 'meadow grass field morning sun', ''),
    ('place/lake-evening', 'Lake at evening', 'lake water shore evening sunset', ''),
    ('place/forest-pine', 'Pine forest', 'forest pine trees woods', ''),
    ('place/desert-dunes', 'Desert dunes', 'desert sand dunes hot', ''),
    ('place/jetty-wooden', 'Wooden jetty', 'jetty pier dock wood lake', ''),
    ('material/bark-oak', 'Oak bark', 'bark oak wood texture tree', ''),
    ('material/stone-wall', 'Stone wall', 'stone wall bricks texture', ''),
    ('picture/map-india-old', 'Old map of India', 'map india old paper', ''),
    ('picture/sketch-lion', 'Sketch of a lion', 'sketch drawing lion pencil', ''),
    ('sound/door-wood-slam', 'Wooden door slam', 'door wood slam bang', ''),
    ('sound/rain-heavy', 'Heavy rain', 'rain storm water drops', ''),
    ('sound/thunder-far', 'Far thunder', 'thunder storm rumble', ''),
    ('sound/splash-water', 'Water splash', 'splash water drop jump', ''),
    ('sound/footsteps-gravel', 'Footsteps on gravel', 'footsteps walk gravel steps', ''),
    ('music/calm-piano', 'Calm piano', 'piano calm soft music gentle', ''),
    ('music/drums-tense', 'Tense drums', 'drums tense battle percussion', ''),
    ('voice/narrator-warm', 'Warm narrator', 'narrator voice warm male', ''),
    ('movement/walk-tired', 'Tired walk', 'walk tired slow shuffle', ''),
    ('movement/jump-high', 'High jump', 'jump leap high', ''),
    ('look/golden-hour', 'Golden hour look', 'golden hour warm grade colour', ''),
    ('web-scene/globe-spin', 'Spinning globe', 'globe earth spin map', ''),
]
SEARCHES = [
    ('red fox', 'character/fox-winter-coat'), ('foks', 'character/fox-winter-coat'), ('fox cub', 'character/fox-cub'),
    ('lion crown', 'character/lion-king-crown'), ('lino', 'character/lion-king-crown'), ('rabit', 'character/rabbit-clever'),
    ('ferryman', 'character/ferryman-old'), ('old boatman', 'character/ferryman-old'), ('doctr', 'character/doctor-young'),
    ('girl blue', 'character/girl-blue-dress'), ('dragn', 'character/dragon-green'), ('eagel', 'character/eagle-brown'),
    ('horse', 'character/horse-white'), ('dinosaur', 'character/t-rex'), ('lantren', 'prop/lantern-brass'),
    ('rowing boat', 'prop/boat-wooden'), ('golden crown', 'prop/crown-gold'), ('teacup', 'prop/cup-tea'),
    ('swrod', 'prop/sword-iron'), ('stone well', 'prop/well-stone'), ('meadow', 'place/meadow-morning'),
    ('lake sunset', 'place/lake-evening'), ('pine forest', 'place/forest-pine'), ('oak bark', 'material/bark-oak'),
    ('map of india', 'picture/map-india-old'), ('door slam', 'sound/door-wood-slam'), ('thundr', 'sound/thunder-far'),
    ('piano', 'music/calm-piano'), ('narator', 'voice/narrator-warm'), ('jetty', 'place/jetty-wooden'),
]


def made_up_card(lib, name, title, words, notes='', version=1, data=None, kind=None):
    """a card as keep() writes one, straight to disk (for 2,000 of them)"""
    f = Path(lib) / name / f'v{version}'; f.mkdir(parents=True)
    data = data or name.encode()
    (f / 'file.bin').write_bytes(data)
    import hashlib
    card = {'format': 'library_asset.v1', 'name': name, 'version': version, 'title': title, 'kind': kind or name.split('/')[0],
            'words': words.split(), 'notes': notes, 'files': [{'file': 'file.bin', 'bytes': len(data), 'sha256': hashlib.sha256(data).hexdigest()}],
            'made_for': 'film_' + str(len(name) % 7), 'used_in': [], 'licence': 'CC0-1.0' if len(name) % 2 else 'unknown',
            'private': not len(name) % 2, 'kept': '2027-01-02 10:00'}
    (f / 'asset.json').write_text(json.dumps(card))


def fillers(lib, n):
    syl = ['ka', 'lo', 'mi', 'ru', 'ze', 'po', 'ti', 'na', 'vu', 'qe', 'bo', 'xi']
    rnd = random.Random(7)
    kinds = ['prop', 'sound', 'picture', 'material', 'music']
    for i in range(n):
        w = [''.join(rnd.choice(syl) for _ in range(3)) + 'q' for _ in range(4)]
        made_up_card(lib, f'{kinds[i % 5]}/{w[0]}-{w[1]}-{i}', f'{w[0]} {w[1]}'.title(), ' '.join(w))


class Folder(unittest.TestCase):
    def setUp(self):
        self.l = Lib()

    def tearDown(self):
        self.l.close()

    def test_a1_one_folder_set_in_paths_outside_the_repo(self):
        self.assertEqual(LB.root(), self.l.root / 'library')
        os.environ.pop('VIDEO_LAB_LIBRARY')
        self.assertEqual(paths.library(), self.l.root / 'video-lab-library', 'beside the projects folder')
        os.environ.pop('VIDEO_LAB_PROJECTS')
        self.assertEqual(paths.library(), Path.home() / 'video-lab-library')
        self.assertNotIn(STUDIO.parent.resolve(), paths.library().resolve().parents)
        os.environ['VIDEO_LAB_PROJECTS'] = str(self.l.root / 'projects')

    def test_a1_an_empty_library_and_one_elsewhere(self):
        self.assertFalse(LB.root().exists())
        self.assertEqual((LB.find('fox'), LB.check(), LB.entries()), ([], [], []))
        r = sp.run([PY, '-I', str(STUDIO / 'tools' / 'library.py'), 'find', 'fox'], capture_output=True, text=True, env=os.environ)
        self.assertEqual(r.returncode, 0); self.assertIn('Nothing in the library fits "fox"', r.stdout)
        other = Path(tempfile.mkdtemp(dir='/dev/shm' if Path('/dev/shm').is_dir() else None))     # another drive
        try:
            os.environ['VIDEO_LAB_LIBRARY'] = str(other / 'lib'); LB._CACHE.clear()
            tone(other / 'rain.wav')
            r = LB.keep([other / 'rain.wav'], 'sound', 'sound/rain-heavy', 'Heavy rain', 'rain storm')
            self.assertTrue(r['kept'])
            self.assertTrue((other / 'lib' / 'sound' / 'rain-heavy' / 'v1' / 'rain.wav').is_file())
            self.assertEqual(LB.find('rain')[0]['name'], 'sound/rain-heavy')
        finally:
            shutil.rmtree(other, ignore_errors=True)


class Keep(unittest.TestCase):
    def setUp(self):
        self.l = Lib()
        self.f = film(self.l.root / 'projects' / 'film_one')

    def tearDown(self):
        self.l.close()

    def test_a2_the_desk_fills_in_the_card_and_keeps_the_fox(self):
        desk = D.Desk(self.f / 'job.json')
        snap = desk.snapshot()
        ids = [a['id'] for s in snap['stages'] for a in s['assets']]
        self.assertIn('models:fox.glb', ids); self.assertIn('voice:s01.wav', ids); self.assertIn('thumbnail:thumbnail.jpg', ids)
        c = desk.library_card('models:fox.glb')['card']
        self.assertEqual((c['kind'], c['name'], c['title'], c['made_for']), ('character', 'character/fox', 'Fox', 'film_one'))
        self.assertIn('winter', c['words']); self.assertNotIn(' a ', f' {c["words"]} ')
        self.assertEqual((c['licence'], c['private']), ('unknown', True))
        self.assertEqual(c['made_by']['step'], 'models'); self.assertEqual(c['made_by']['source_pictures'], ['front.png'])
        c.update(name='character/fox-winter-coat', words='fox red winter coat', title='Fox in a winter coat')
        r = desk.library_keep('models:fox.glb', c)
        self.assertTrue(r['kept'], r); self.assertEqual(r['out'], 'Kept as character/fox-winter-coat v1.')
        card = LB.show('character/fox-winter-coat')
        self.assertEqual(card['words'], ['fox', 'red', 'winter', 'coat'])
        self.assertEqual(card['made_for'], 'film_one'); self.assertEqual(card['licence'], 'unknown'); self.assertTrue(card['private'])
        self.assertGreater(card['3d']['triangles'], 0)
        self.assertEqual(card['files'][0]['file'], 'fox.glb')
        folder = LB.root() / 'character' / 'fox-winter-coat' / 'v1'
        self.assertTrue((folder / 'fox.glb').is_file() and (folder / 'preview.png').is_file())
        self.assertEqual(desk.library_card('voice:s01.wav')['card']['kind'], 'voice')
        self.assertEqual(desk.library_card('thumbnail:thumbnail.jpg')['card']['kind'], 'picture')
        r = desk.library_keep('voice:s01.wav', desk.library_card('voice:s01.wav')['card'])
        self.assertTrue(r['kept']); self.assertEqual(LB.show(r['entry']['name'])['seconds'], 0.5)
        self.assertTrue((Path(r['entry']['folder']) / 'preview.png').is_file(), 'a sound gets a waveform picture')
        with self.assertRaises(ValueError):
            desk.library_card('check:script.json')

    def test_a2_names_follow_the_standard(self):
        f = self.f / 'fox.glb'
        for bad in ('Character/Fox', 'character/fox_coat', 'character/', 'fox', 'prop/fox-2027-01-02 film'):
            with self.assertRaises(ValueError):
                LB.keep([f], 'character', bad, 'Fox')
        with self.assertRaises(ValueError):
            LB.keep([f], 'prop', 'character/fox', 'Fox')
        LB.keep([f], 'character', 'character/fox', 'Fox')
        tone(self.l.root / 'other.wav', 0.2)
        with self.assertRaises(ValueError) as e:
            LB.keep([self.l.root / 'other.wav'], 'character', 'character/fox', 'Another fox')
        self.assertIn('character/fox-2', str(e.exception), 'a name is never given to something else')
        r = LB.keep([self.l.root / 'other.wav'], 'character', 'character/fox', 'Fox, changed', next_version=True)
        self.assertEqual(r['entry']['version'], 2)
        self.assertEqual((LB.find('fox')[0]['version'], LB.find('fox')[0]['versions']), (2, 2))

    def test_a8_the_same_file_is_never_kept_twice(self):
        desk = D.Desk(self.f / 'job.json')
        c = desk.library_card('models:fox.glb')['card']
        self.assertTrue(desk.library_keep('models:fox.glb', c)['kept'])
        again = desk.library_card('models:fox.glb')
        self.assertEqual(again['same']['name'], 'character/fox')
        self.assertEqual(again['out'], 'It is in the library already as character/fox v1 ("Fox").')
        r = desk.library_keep('models:fox.glb', dict(c, name='character/fox-again'))
        self.assertFalse(r['kept']); self.assertEqual(r['same']['name'], 'character/fox')
        r = LB.keep([self.f / 'fox.glb'], 'prop', 'prop/desk', 'A desk')        # the same bytes under another name and kind
        self.assertFalse(r['kept'])
        self.assertEqual(len(list(LB.root().glob('*/*/v*/asset.json'))), 1)


class Search(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.l = Lib()
        lib = LB.root(); lib.mkdir(parents=True)
        for name, title, words, notes in REAL:
            made_up_card(lib, name, title, words, notes)
        fillers(lib, 2000)
        LB.build_index()

    @classmethod
    def tearDownClass(cls):
        cls.l.close()

    def test_a4_two_thousand_cards_answer_in_under_0_3_s(self):
        self.assertGreaterEqual(len(LB.entries()), 2000)
        for q in ('red fox', 'foks', 'lantren', 'golden hour look'):
            LB._CACHE.clear()                                   # cold: the list read from disk and its words gathered
            t0 = time.perf_counter(); got = LB.find(q); took = time.perf_counter() - t0
            self.assertLess(took, 0.3, f'{q}: {took:.3f} s'); self.assertTrue(got)
        t0 = time.perf_counter(); LB.find('stone well'); self.assertLess(time.perf_counter() - t0, 0.3)

    def test_a4_filters_by_kind_licence_and_film(self):
        got = LB.find('fox', kind='character')
        self.assertTrue(got and all(e['kind'] == 'character' for e in got))
        self.assertEqual(LB.find('fox', kind='sound'), [])
        lic = LB.find('', licence='CC0-1.0', n=5000)
        self.assertTrue(lic and all(e['licence'] == 'CC0-1.0' for e in lic))
        self.assertTrue(all(e['private'] for e in LB.find('', licence='unknown', n=5000)), 'unknown counts as private')
        films = LB.find('', film='film_3', n=5000)
        self.assertTrue(films and all('film_3' in e['used_in'] for e in films))
        desk = D.Desk.__new__(D.Desk)
        j = D.Desk.library_find(desk, 'foks', 'character')
        self.assertEqual(j['results'][0]['name'], 'character/fox-winter-coat')
        self.assertIn('CC0-1.0', j['licences']); self.assertIn('character', j['kinds']); self.assertIn('film_3', j['films'])
        self.assertIn('bytes', j['results'][0]); self.assertIn('used_in', j['results'][0])

    def test_a5_thirty_searches_at_least_27_right(self):
        right = [(q, want, (LB.find(q, n=1) or [{}])[0].get('name')) for q, want in SEARCHES]
        wrong = [r for r in right if r[1] != r[2]]
        self.assertEqual(len(SEARCHES), 30)
        self.assertGreaterEqual(30 - len(wrong), 27, f'wrong: {wrong}')
        self.assertEqual(LB.find('foks')[0]['name'], 'character/fox-winter-coat')
        self.assertEqual(LB.find('jetty lantern', n=2)[0]['name'] in ('prop/lantern-brass', 'place/jetty-wooden'), True)
        self.assertEqual(LB.find('the snow film')[0]['name'], 'character/fox-winter-coat', 'notes are searched')

    def test_a12_the_command_gives_the_same_order_as_the_page(self):
        for q in ('red fox', 'foks', 'storm'):
            r = sp.run([PY, '-I', str(STUDIO / 'tools' / 'library.py'), 'find', q, '--json', '-n', '10'], capture_output=True, text=True, env=os.environ)
            self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
            cmd = [e['name'] for e in json.loads(r.stdout)]
            desk = D.Desk.__new__(D.Desk)
            page = [e['name'] for e in D.Desk.library_find(desk, q)['results']][:10]
            self.assertEqual(cmd, page); self.assertTrue(cmd)
        r = sp.run([PY, '-I', str(STUDIO / 'tools' / 'library.py'), 'find', 'red fox'], capture_output=True, text=True, env=os.environ)
        self.assertTrue(r.stdout.startswith('character/fox-winter-coat v1  Fox in a winter coat'))
        caps = (STUDIO.parent / 'docs' / 'CAPABILITIES.md').read_text(encoding='utf-8')
        self.assertIn('library.py find', caps)


class Rebuild(unittest.TestCase):
    def setUp(self):
        self.l = Lib()
        lib = LB.root(); lib.mkdir(parents=True)
        for name, title, words, notes in REAL:
            made_up_card(lib, name, title, words, notes)

    def tearDown(self):
        self.l.close()

    def test_a11_the_list_from_the_cards_alone_and_the_check(self):
        LB.build_index()
        before = {q: [e['name'] for e in LB.find(q)] for q, _ in SEARCHES}
        (LB.root() / LB.INDEX).unlink()
        LB._CACHE.clear()
        self.assertEqual({q: [e['name'] for e in LB.find(q)] for q, _ in SEARCHES}, before)
        self.assertTrue((LB.root() / LB.INDEX).exists(), 'built again when it was missing')
        r = sp.run([PY, '-I', str(STUDIO / 'tools' / 'library.py'), 'index'], capture_output=True, text=True, env=os.environ)
        self.assertIn(f'built from {len(REAL)} cards', r.stdout)
        self.assertEqual(LB.check(), [])
        (LB.root() / 'prop' / 'lantern-brass' / 'v1' / 'file.bin').write_bytes(b'changed by hand')
        (LB.root() / 'sound' / 'rain-heavy' / 'v1' / 'file.bin').unlink()
        made_up_card(LB.root(), 'prop/new-one', 'New one', 'new')
        bad = LB.check()
        self.assertIn('prop/lantern-brass v1: file.bin was changed', bad)
        self.assertIn('sound/rain-heavy v1: file.bin is missing', bad)
        self.assertIn('prop/new-one v1: the list does not know it (library.py index)', bad)
        r = sp.run([PY, '-I', str(STUDIO / 'tools' / 'library.py'), 'check'], capture_output=True, text=True, env=os.environ)
        self.assertEqual(r.returncode, 1); self.assertIn('was changed', r.stdout)


@unittest.skipUnless(have_browser(), 'needs Chrome, node and npm packages')
class Page(unittest.TestCase):
    """A2 and A4 on the real page: Keep in library on the fox, then the Library page finds it by "foks"; A8 on the page"""
    def test_keep_the_fox_and_find_it(self):
        l = Lib()
        try:
            f = film(l.root / 'projects' / 'film_one')
            lib = LB.root(); lib.mkdir(parents=True)
            fillers(lib, 300); LB.build_index()
            env = dict(os.environ, REVIEW_DESK_DRYRUN='1')
            srv = sp.Popen([PY, '-I', str(STUDIO / 'tools' / 'review_desk.py'), str(f / 'job.json'), '--port', '0', '--no-window'],
                           stdout=sp.PIPE, stderr=sp.STDOUT, text=True, env=env)
            try:
                url = srv.stdout.readline().split(': ', 1)[1].strip()
                pics = Path(os.environ.get('DESK_PICTURES') or l.root / 'pics'); pics.mkdir(parents=True, exist_ok=True)
                r = sp.run(['node', str(HERE / 'desk_library_page.mjs'), url, str(pics)], capture_output=True, text=True, cwd=STUDIO, timeout=600)
            finally:
                srv.terminate(); srv.wait(20)
            g = next((json.loads(x[5:]) for x in r.stdout.splitlines() if x.startswith('DESK ')), None)
            self.assertIsNotNone(g, r.stdout[-1500:] + r.stderr[-1500:])
            self.assertEqual(g['errors'], [])
            self.assertLess(g['keep_seconds'], 60, 'kept in under a minute')
            self.assertEqual(g['card_filled']['name'], 'character/fox'); self.assertIn('winter', g['card_filled']['words'])
            self.assertIn('Kept as character/fox-winter-coat v1.', g['kept_toast'])
            card = LB.show('character/fox-winter-coat')
            self.assertEqual(card['words'], ['fox', 'red', 'winter', 'coat', 'animal'])
            self.assertEqual(g['first_found'], 'character/fox-winter-coat')
            self.assertTrue(g['found_picture'])
            self.assertIn('It is in the library already', g['again'])
            self.assertLess(g['took_ms'], 300)
        finally:
            l.close()


if __name__ == '__main__':
    unittest.main()
