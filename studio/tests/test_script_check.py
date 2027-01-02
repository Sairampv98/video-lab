"""Row 23, steps 1 and 2: the script checker tells the truth, and script3d.py new makes a project that runs.

Each mistake below was made on purpose. The checker must name it in a sentence, never pass it and never show a Python error.
Run: <venv python> -m unittest tests.test_script_check
"""
import copy, json, subprocess as sp, sys, tempfile, unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / 'tools'))
import new_project as N  # noqa: E402
import script3d as S  # noqa: E402
import script_check as SC  # noqa: E402

GOOD = N.starter('t', 'T')
GOOD['props'] = [{'id': 'lamp', 'name': 'Lamp', 'look': 'a brass lamp', 'height_m': 0.3}]


def put(d, path, value):
    for k in path[:-1]:
        d = d[k]
    if value is None:
        del d[path[-1]]
    else:
        d[path[-1]] = value


WRONG = [   # where, the wrong value (None = left out), words the sentence must have
    (['environments', 0, 'biome'], 'rainforest', ['environment meadow', 'biome', 'temperate']),
    (['environments', 0, 'sky'], 'cloudyy', ['sky', 'did you mean cloudy?']),
    (['fps'], '24', ['fps', 'whole number', 'write 24']),
    (['fps'], True, ['fps', 'whole number']),
    (['characters', 0, 'height_m'], '170 cm', ['character hero', 'height_m', 'write 1.7']),
    (['characters', 0, 'height_m'], 0, ['height_m must be above 0']),
    (['characters', 0, 'kind'], 'human', ['kind must be one of biped']),
    (['characters', 0, 'kind'], ['biped'], ['kind must be one of biped']),
    (['characters', 0, 'kind'], None, ['"kind" is missing']),
    (['characters', 0, 'wears'], 'lamp', ['wears must be a list']),
    (['characters', 0, 'wears'], ['lmp'], ['"lmp" is not in props', 'did you mean "lamp"']),
    (['characters', 0], 'hero', ['characters, entry 1', 'group']),
    (['characters'], {}, ['characters must be a list']),
    (['scenes'], None, ['"scenes" is missing']),
    (['scenes'], 'one', ['scenes must be a list']),
    (['scenes', 0, 'vo'], '', ['scene s01', 'narration) is empty']),
    (['scenes', 0, 'vo'], 5, ['vo must be']),
    (['scenes', 0, 'camera'], 'medium', ['camera must be a group']),
    (['scenes', 0, 'camera', 'shot'], 'closeup', ['camera.shot must be one of']),
    (['scenes', 0, 'camera', 'on'], ['her'], ['"her" is not in this scene', 'did you mean "hero"']),
    (['scenes', 0, 'cast', 0, 'at'], [1], ['at must be a list of 2 numbers']),
    (['scenes', 0, 'environment'], 'medow', ['"medow" is not in environments', 'did you mean "meadow"']),
    (['scenes', 0, 'kind'], 'poster', ['kind must be one of']),
    (['format'], 'v1', ['format must be "video_script.v1"']),
    (['id'], 'My Video', ['id may only have small letters']),
    (['style'], None, ['"style" is missing']),
    (['scenes', 0, 'transition'], {'type': 'disolve'}, ['transition.type must be one of', 'did you mean dissolve?']),
    (['scenes', 0, 'camera', 'keys'], [{'t': 0, 'position': [0, 1], 'target': [0, 0, 1]}],
     ['scene s01, camera.keys entry 1: position must be a list of 3 numbers']),
]
PAGES = [   # a page's fields, and words the sentence must have
    ({'type': 'words'}, []), ({'type': 'end_card'}, []),
    ({'type': 'words', 'lines': [{'txt': 'Hi'}]}, ['there is no field', 'did you mean', 'text']),
    ({'type': 'words', 'lines': ['Hi']}, ['page.lines, entry 1, must be a group']),
    ({'type': 'map', 'pins': [{'label': 'Here'}]}, ['place" is missing']),
    ({'type': 'map', 'routes': [{'from': 'a'}]}, ['to" is missing']),
    ({'type': 'words', 'title': 5}, ['page.title must be']),
]


def write(td, d, text=None):
    p = Path(td) / 'script.json'
    p.write_text(json.dumps(d) if text is None else text, encoding='utf-8')
    return p


class T(unittest.TestCase):
    def errors(self, d=None, text=None):
        with tempfile.TemporaryDirectory() as td:
            return S.Script(write(td, d, text)).errors

    def test_good_script(self):
        self.assertEqual(self.errors(GOOD), [])

    def test_every_mistake_is_named_once(self):
        for path, value, words in WRONG:
            with self.subTest(path=path, value=value):
                d = copy.deepcopy(GOOD); put(d, path, value)
                e = self.errors(d)
                for w in words:
                    self.assertIn(w, ' | '.join(e))
                self.assertEqual(len(e), 1, e)

    def test_pages(self):
        for page, words in PAGES:
            with self.subTest(page=page):
                d = copy.deepcopy(GOOD); d['scenes'].append({'id': 's02', 'kind': 'page', 'vo': 'The end.', 'page': page})
                e = self.errors(d)
                self.assertEqual(len(e), 1 if words else 0, e)
                for w in words:
                    self.assertIn(w, e[0])

    def test_all_mistakes_at_once(self):
        d = copy.deepcopy(GOOD)
        d['fps'] = '24'; d['environments'][0]['biome'] = 'x'; d['scenes'][0]['environment'] = 'medow'
        self.assertEqual(len(self.errors(d)), 3)

    def test_misspelt_field(self):
        d = copy.deepcopy(GOOD); d['characters'][0]['heigth_m'] = d['characters'][0].pop('height_m')
        self.assertEqual(self.errors(d), ['character hero: there is no field "heigth_m"; did you mean "height_m"?'])

    def test_broken_json(self):
        good = json.dumps(GOOD, indent=1)
        n = next(i for i, x in enumerate(good.split('\n'), 1) if '"title"' in x)
        for text, words in ((good.replace('"title": "T",', '"title": "T"'), f'line {n}: a comma is missing'),
                            (good.replace('"title": "T"', '"title": "T'), f'line {n}: a closing " is missing'),
                            (good.replace('"title"', 'title'), f'line {n}: a field\'s name must stand in double quotes'),
                            (good[:-1] + ',}', 'take away the comma'), (good[:-2], 'ends too early'), ('', 'the file is empty'),
                            ('[]', 'one group'), (good.replace('"title": "T"', '"title": "T", "title": "U"'), 'written twice')):
            with self.subTest(words=words):
                e = self.errors(text=text)
                self.assertEqual(len(e), 1); self.assertIn(words, e[0])

    def test_command_never_shows_a_python_error(self):
        with tempfile.TemporaryDirectory() as td:
            for p in (Path(td) / 'none.json', Path(td), write(td, None, '{"scenes": 3}')):
                r = sp.run([sys.executable, '-I', str(HERE.parent / 'tools' / 'script3d.py'), 'check', str(p)], capture_output=True, text=True)
                self.assertEqual(r.returncode, 2); self.assertNotIn('Traceback', r.stdout + r.stderr); self.assertIn('SCRIPT has problems', r.stdout)

    def test_projects_in_the_repo(self):
        with tempfile.TemporaryDirectory() as td:
            # anim_check is run with the CC0 walker's pictures as Sam's and Mia's (projects/anim_check/run.sh): without them Sam is a
            # stand-in, and the check refuses his cape (fault 19)
            walker = sorted((HERE.parent / 'projects' / 'cc0_sample' / 'sample_pictures' / 'walker').glob('walker_*.png'))
            for who in ('sam', 'mia'):
                (Path(td) / who).mkdir()
                for f in walker:
                    (Path(td) / who / f.name.replace('walker', who)).write_bytes(f.read_bytes())
            for p in sorted((HERE.parent / 'projects').glob('*/script.json')):
                s = S.Script(p, td if p.parent.name == 'anim_check' else None)
                self.assertEqual(s.errors + SC.job_problems(s.d, p), [], p)

    def test_new_project(self):
        with tempfile.TemporaryDirectory() as td:
            f = Path(td) / 'My first'
            self.assertEqual(N.main([str(f)]), 0)
            d = json.loads((f / 'script.json').read_text(encoding='utf-8'))
            self.assertEqual(d['id'], 'my_first')
            self.assertTrue((f / 'look.json').exists())
            text = (f / 'job.json').read_text(encoding='utf-8')
            self.assertNotIn('{ID}', text); self.assertNotIn('{TITLE}', text)
            # a renamed place, effects and a page: the old job.json is named, --job puts it right and keeps the old one
            d['environments'][0]['id'] = d['scenes'][0]['environment'] = 'hill'
            d['scenes'][0]['on_screen_text'] = 'Hello'
            d['scenes'].append({'id': 's02', 'kind': 'page', 'vo': 'The end.', 'page': {'type': 'end_card'}})
            write(f, d)
            bad = ' '.join(SC.job_problems(d, f / 'script.json'))
            for w in ('"meadow"', 'no vfx stage', 'no pages stage'):
                self.assertIn(w, bad)
            self.assertEqual(N.main([str(f), '--job']), 0)
            self.assertEqual((f / 'job.old.json').read_text(encoding='utf-8'), text)
            self.assertEqual(SC.job_problems(d, f / 'script.json'), [])

    def test_job_has_the_files_of_the_projects_in_the_repo(self):
        """what new writes for an existing script names the same places and clips as its hand-made job.json"""
        for pid in ('lion_and_rabbit', 'how_it_travelled'):
            here = HERE.parent / 'projects' / pid
            d = json.loads((here / 'script.json').read_text(encoding='utf-8'))
            hand = {s['id']: s for s in json.loads((here / 'job.json').read_text(encoding='utf-8'))['stages']}
            made = {s['id']: s for s in N.make_job(d, here)['stages']}
            self.assertEqual(set(made), set(hand) - {'sounds'})
            for sid in ('env', 'vo', 'shots', 'pages', 'vfx', 'plan', 'verify'):
                if sid in hand:             # a hand-made job may list only some of the clips
                    self.assertLessEqual(set(hand[sid]['outputs']), set(made[sid]['outputs']), (pid, sid))


REFERENCES = [  # a change, and words its one sentence must have: where, what is wrong, what is allowed
    (lambda d: d['environments'][0].setdefault('set_pieces', []).append(
        {'id': 'room', 'at': [0, 3], 'floor_plan': {'picture': 'plan.png', 'width_m': 6}}),
     ['environment meadow, set piece room', 'floor plan picture "plan.png" is not in pictures/', 'did you mean "plan1.png"']),
    (lambda d: d['characters'][0].update(materials={'body': {'from': 'materialcraft', 'file': 'cloth.mcraft'}}),
     ['character hero, materials.body', 'MaterialCraft file "cloth.mcraft"', 'it has pictures', "named from the script's folder"]),
    (lambda d: d['characters'][0].update(materials={'body': {'from': 'maps', 'folder': 'maps/leather'}}),
     ['character hero, materials.body', 'folder of maps "maps/leather" does not exist']),
    (lambda d: d['scenes'].append({'id': 's02', 'kind': 'page', 'vo': 'The end.', 'page': {'type': 'html', 'src': 'pages/end.html'}}),
     ['scene s02: page.src', 'the page "end.html" is not there: the folder pages/ does not exist']),
    (lambda d: d['scenes'][0].update(cards=[{'text': 'Hi', 'on_word': 'firts'}]),
     ['scene s01, cards entry 1', 'on_word "firts" is not a word of this scene\'s narration', 'did you mean "first"']),
    (lambda d: d['scenes'][0].update(cards=[{'text': 'Hi', 'on_word': 'zebra'}]),
     ['on_word "zebra" is not a word', 'it says: this is the first scene']),
    (lambda d: d['scenes'][0].update(cards=[{'text': 'Hi', 'on_word': 'scene', 'until_word': {'word': 'scene', 'nth': 3}}]),
     ['scene s01, cards entry 1', 'until_word asks for "scene" the 3rd time', 'says it once', 'nth is from 1 to 1']),
    (lambda d: d['scenes'].append({'id': 's02', 'kind': 'page', 'vo': 'A map of the road.',
                                   'page': {'type': 'map', 'pins': [{'place': 'Ujjain', 'on_word': 'road'}, {'place': 'Kashi', 'on_word': 'river'}]}}),
     ['scene s02, page pins entry 2: on_word "river" is not a word']),
    (lambda d: d['scenes'].append({'id': 's02', 'kind': 'layout', 'vo': 'Both at once.', 'layout': {'type': 'split', 'panels': ['s01', 's01'],
                                   'reveal_on_word': [None, 'twice']}}),
     ['scene s02, layout: reveal_on_word entry 2 "twice" is not a word']),
    (lambda d: d['scenes'].append({'id': 's02', 'kind': 'page', 'vo': 'The end.', 'page': {'type': 'words', 'lines': [{'text': 'End', 'sound': 'splsh'}]}}),
     ['scene s02, page lines entry 1: sound "splsh" is not a sound kind', 'did you mean "splash"', 'none or one of whoosh']),
    (lambda d: d['scenes'].append({'id': 's02', 'kind': 'page', 'vo': 'The end.', 'page': {'type': 'words', 'title': {'text': 'End', 'sound': 'gong.wav'}}}),
     ['sound "gong.wav" is not a sound kind', 'sound_edits/']),
    (lambda d: d.update(sounds={'pins': {'prompt': 'a pin'}}),
     ['sounds: "pins" is not a sound kind', 'did you mean "pin"', 'and bed']),
    (lambda d: d['characters'][0].update(head='round'), ['character hero: head must be one of carved, gnm', 'it says "round"']),
]
GOOD_REFS = [   # what the script may name: these pass
    lambda d: d['scenes'][0].update(cards=[{'text': 'Hi', 'on_word': 'First,', 'until_word': {'word': 'scene', 'nth': 1}}]),
    lambda d: d['scenes'][0].update(cards=[{'text': 'Hi', 't': 0.2, 'sound': 'none'}]),
    lambda d: d['environments'][0].setdefault('set_pieces', []).append(
        {'id': 'room', 'at': [0, 3], 'floor_plan': {'picture': 'plan1.png', 'width_m': 6}}),
    lambda d: d['scenes'].append({'id': 's02', 'kind': 'page', 'vo': "Don't stop. Don't.", 'page': {'type': 'words', 'lines': [
        {'text': 'Go', 'on_word': {'word': "don't", 'nth': 2}, 'sound': 'chime'}]}}),
    lambda d: d['characters'][0].update(head='gnm'),
]


class References(unittest.TestCase):
    """script3d.py check notices what the script names that is not there: a picture, a file, a sound kind, a word of the narration"""
    def errors(self, change, pictures=None):
        d = copy.deepcopy(GOOD); change(d)
        with tempfile.TemporaryDirectory() as td:
            (Path(td) / 'pictures').mkdir(); (Path(td) / 'pictures' / 'plan1.png').write_bytes(b'x')
            return S.Script(write(td, d), pictures).errors

    def test_each_missing_thing_gets_one_sentence(self):
        for change, words in REFERENCES:
            with self.subTest(words=words[0]):
                e = self.errors(change)
                self.assertEqual(len(e), 1, e)
                for w in words:
                    self.assertIn(w, e[0])

    def test_what_is_there_passes(self):
        for i, change in enumerate(GOOD_REFS):
            with self.subTest(i=i):
                self.assertEqual(self.errors(change), [])

    def test_pictures_folder_given(self):
        """--pictures moves where the floor plan is looked for"""
        add = GOOD_REFS[2]
        with tempfile.TemporaryDirectory() as other:
            self.assertIn('not in', ' '.join(self.errors(add, other)))
            (Path(other) / 'plan1.png').write_bytes(b'x')
            self.assertEqual(self.errors(add, other), [])

    def test_sound_kinds_are_those_of_sfx_cuts(self):
        import ast
        tree = ast.parse((HERE.parent / 'tools' / 'sfx_cuts.py').read_text(encoding='utf-8'))
        kinds = next(ast.literal_eval(n.value) for n in tree.body if isinstance(n, ast.Assign) and getattr(n.targets[0], 'id', '') == 'KINDS')
        self.assertEqual(set(kinds), set(SC.SOUND_KINDS))

    def test_check_command_names_it(self):
        d = copy.deepcopy(GOOD); REFERENCES[4][0](d)
        with tempfile.TemporaryDirectory() as td:
            r = sp.run([sys.executable, '-I', str(HERE.parent / 'tools' / 'script3d.py'), 'check', str(write(td, d))], capture_output=True, text=True)
        self.assertEqual(r.returncode, 2); self.assertIn('"firts" is not a word', r.stdout); self.assertNotIn('Traceback', r.stdout + r.stderr)


if __name__ == '__main__':
    unittest.main()
