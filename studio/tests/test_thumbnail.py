"""Offline tests for the thumbnail designs (tools/thumb_designs.py): the design file check, the plain first designs,
and the way back from an edited SVG into the design file. No browser or editor needed.

Run: <venv python> -I tests/test_thumbnail.py
"""
import json
import sys
import tempfile
import unittest
from pathlib import Path

STUDIO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(STUDIO / 'tools'))
import thumb_designs as TD  # noqa: E402

SVG = '''<?xml version="1.0" encoding="UTF-8"?>
<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" width="1280" height="720">
<g id="bg" data-layer="paper"><rect x="0" y="0" width="1280" height="720" fill="#1b2131"/></g>
<g id="lion" data-layer="character"><image x="800.0" y="20.0" width="400.0" height="700.0" href="data:image/png;base64,AAAA"/></g>
<g id="sketch" data-layer="doodle"><path d="M10.123,20.456 L30.1,40.2" stroke="#2b2118"/></g>
<g id="title" data-layer="text"><text x="48" y="190" font-size="128" fill="#ffffff" stroke="#111111"><tspan>A</tspan><tspan fill="#ffd24a"> HARE</tspan></text></g>
<g id="arrow" data-layer="shape"><path d="M1,1 L2,2" stroke="#ffd24a"/></g>
</svg>
'''


def design():
    return {'id': 'd1', 'layers': [
        {'id': 'bg', 'type': 'paper', 'style': 'night'},
        {'id': 'lion', 'type': 'character', 'cast': 'bhasuraka', 'box': [800, 20, 400, 700]},
        {'id': 'sketch', 'type': 'doodle', 'name': 'jackals', 'box': [0, 0, 100]},
        {'id': 'title', 'type': 'text', 'text': 'A HARE', 'x': 48, 'y': 190, 'size': 128, 'highlight': ['HARE']},
        {'id': 'arrow', 'type': 'shape', 'shape': 'arrow', 'from': [0, 0], 'to': [1, 1]}]}


class T(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        self.base = self.tmp / 'base.svg'
        self.base.write_text(SVG, encoding='utf-8')

    def sync(self, edited_text):
        p = self.tmp / 'art.svg'
        p.write_text(edited_text, encoding='utf-8')
        d = design()
        said = TD.edits(d, TD.layers_of(self.base), TD.layers_of(p), p)
        return d, said

    def test_layers_in_order(self):
        ids = [i for i, _ in TD.layers_of(self.base)]
        self.assertEqual(ids, ['bg', 'lion', 'sketch', 'title', 'arrow'])
        info = dict(TD.layers_of(self.base))['title']
        self.assertEqual(info['text'], 'A HARE')
        self.assertEqual(info['highlight'], ['HARE'])

    def test_no_change_when_only_digits_differ(self):
        d, said = self.sync(SVG.replace('10.123,20.456', '10.1234,20.4561').replace('800.0', '800'))
        self.assertEqual(said, [])
        self.assertEqual(d, design())

    def test_move_hide_add_words(self):
        s = SVG.replace('<g id="lion" data-layer="character">', '<g id="lion" data-layer="character" transform="translate(-40,10) scale(1.1)">')
        s = s.replace('<g id="arrow" data-layer="shape"><path d="M1,1 L2,2" stroke="#ffd24a"/></g>\n', '')
        s = s.replace('> HARE</tspan>', '> RABBIT</tspan>')
        s = s.replace('</svg>', '<g id="star"><circle cx="1200" cy="80" r="30" fill="#ff0"/></g>\n</svg>')
        d, said = self.sync(s)
        L = {l['id']: l for l in d['layers']}
        self.assertEqual(L['lion']['transform'], 'translate(-40 10) scale(1.1)')
        self.assertTrue(L['arrow']['hidden'])
        self.assertEqual(L['title']['text'], 'A RABBIT')
        self.assertEqual(L['title']['highlight'], ['RABBIT'])
        self.assertEqual(L['star']['type'], 'svg')
        self.assertIn('circle', L['star']['svg'])
        # the hidden arrow keeps its place above the title; the new drawing goes on top
        self.assertEqual([l['id'] for l in d['layers']], ['bg', 'lion', 'sketch', 'title', 'arrow', 'star'])
        self.assertNotIn('frozen_svg', L['lion'])

    def test_redrawn_sketch_is_frozen(self):
        d, said = self.sync(SVG.replace('stroke="#2b2118"', 'stroke="#ff0000"'))
        L = {l['id']: l for l in d['layers']}
        self.assertIn('#ff0000', L['sketch']['frozen_svg'])
        self.assertTrue(any('frozen' in x for x in said))

    def test_text_colour_and_size(self):
        d, _ = self.sync(SVG.replace('font-size="128" fill="#ffffff"', 'font-size="140" fill="#ffeeaa"'))
        L = {l['id']: l for l in d['layers']}
        self.assertEqual(L['title']['size'], 140)
        self.assertEqual(L['title']['fill'], '#ffeeaa')
        self.assertNotIn('frozen_svg', L['title'])

    def test_reorder(self):
        s = SVG.replace('<g id="bg" data-layer="paper"><rect x="0" y="0" width="1280" height="720" fill="#1b2131"/></g>\n', '')
        s = s.replace('</svg>', '<g id="bg" data-layer="paper"><rect x="0" y="0" width="1280" height="720" fill="#1b2131"/></g>\n</svg>')
        d, said = self.sync(s)
        self.assertEqual(d['layers'][-1]['id'], 'bg')
        self.assertIn('layer order changed', said)

    def test_editor_style_move_and_words(self):
        """VectorCraft writes a move into the element's own matrix, and a text's outline as a path beside it"""
        vc = (SVG.replace('<image x="800.0" y="20.0" width="400.0" height="700.0"',
                          '<image width="400" height="700" transform="matrix(1 0 0 1 800 20)"')
                 .replace('<g id="title" data-layer="text"><text x="48" y="190"',
                          '<g id="title" data-layer="text"><g><path d="M50 190 L80 190 L84 172 Z" fill="none" stroke="#111111"/>'
                          '<text transform="matrix(1 0 0 1 48 190)" x="0" y="0"')
                 .replace('</text></g>', '</text></g></g>'))
        self.base.write_text(vc, encoding='utf-8')
        moved = (vc.replace('matrix(1 0 0 1 800 20)', 'matrix(0.5 0 0 0.5 700 300)')
                   .replace('matrix(1 0 0 1 48 190)', 'matrix(1 0 0 1 60 210)')
                   .replace('M50 190 L80 190 L84 172 Z', 'M62 210 L92 210 L96 192 L120 200 Z')
                   .replace('> HARE</tspan>', '> RABBIT</tspan>'))
        d, said = self.sync(moved)
        L = {l['id']: l for l in d['layers']}
        self.assertEqual(L['lion']['transform'], 'translate(300 290) scale(0.5)')
        self.assertNotIn('frozen_svg', L['lion'])
        self.assertEqual(L['title']['text'], 'A RABBIT')
        self.assertEqual(L['title']['transform'], 'translate(12 20)')
        self.assertNotIn('frozen_svg', L['title'])

    def test_check(self):
        good = {'format': TD.FORMAT, 'pick': 'd1', 'designs': [design()]}
        self.assertEqual(TD.check(good), [])
        bad = json.loads(json.dumps(good))
        bad['designs'][0]['layers'][2]['name'] = 'dragon'
        bad['designs'][0]['layers'][1].pop('box')
        bad['designs'][0]['layers'].append({'id': '1x', 'type': 'text'})
        bad['pick'] = 'nope'
        probs = ' | '.join(TD.check(bad))
        for want in ('dragon', 'needs a box', 'must start with a letter', 'pick nope'):
            self.assertIn(want, probs)

    def test_seed_from_script(self):
        s = json.loads((STUDIO / 'projects' / 'how_it_travelled' / 'script.json').read_text(encoding='utf-8'))
        doc = TD.seed(s)
        self.assertEqual(TD.check(doc), [])
        self.assertTrue(3 <= len(doc['designs']) <= 4)
        kinds = {l['type'] for d in doc['designs'] for l in d['layers']}
        for k in ('frame', 'character', 'map', 'doodle', 'text'):
            self.assertIn(k, kinds)

    def test_project_designs_are_valid(self):
        for p in sorted((STUDIO / 'projects').glob('*/thumbnails.json')):
            doc = json.loads(p.read_text(encoding='utf-8'))
            self.assertEqual(TD.check(doc), [], p)

    def test_hand_edited_flag(self):
        f = self.tmp / 'd1'
        f.mkdir()
        (f / 'art.svg').write_text(SVG, encoding='utf-8')
        self.assertFalse(TD.hand_edited(f))            # never built: nothing to protect
        TD.snapshot(f, 'svg')
        self.assertFalse(TD.hand_edited(f))
        (f / 'art.svg').write_text(SVG.replace('#1b2131', '#000000'), encoding='utf-8')
        self.assertTrue(TD.hand_edited(f))

    def test_front_yaw(self):
        self.assertEqual(TD.glb_front_yaw(self.tmp / 'missing.glb'), 0.0)


if __name__ == '__main__':
    unittest.main(verbosity=1)
