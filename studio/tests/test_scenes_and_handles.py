"""Scene format v1: schema vs the transition list, the migrated episodes, the validator rules, and the hold helper."""
import json, sys, tempfile, unittest, subprocess as sp
from pathlib import Path

HERE = Path(__file__).resolve().parent
STUDIO = HERE.parent
sys.path.insert(0, str(STUDIO / 'tools')); sys.path.insert(0, str(HERE))
import transitions as T, validate_scenes as V, migrate_scenes as M, handles as H, synth_clips as synth   # noqa: E402


class Schema(unittest.TestCase):
    def test_schema_enum_is_the_transition_list(self):
        sch = json.loads((STUDIO / 'schemas' / 'scenes.v1.json').read_text(encoding='utf-8'))
        self.assertEqual(set(sch['$defs']['transition']['properties']['type']['enum']), set(T.TYPES))

    def test_transitions_json_matches(self):
        p = STUDIO / 'transitions.json'
        if p.exists():
            self.assertEqual({t['id'] for t in json.loads(p.read_text(encoding='utf-8'))['transitions']}, set(T.TYPES))

    def test_every_owner_type_is_present(self):
        want = 'cut fade dissolve slide-left slide-right slide-up slide-down wipe-left wipe-right wipe-up wipe-down fadeblack fadewhite hblur whip zoomblur glitch luma flash dip match'.split()
        self.assertEqual(sorted(want), sorted(T.TYPES))

    def test_xfade_names_exist_in_this_ffmpeg(self):
        out = sp.run(['ffmpeg', '-hide_banner', '-h', 'filter=xfade'], capture_output=True, text=True).stdout
        for k, v in T.TYPES.items():
            if v['xfade']:
                self.assertIn(v['xfade'], out, f'{k}: xfade has no {v["xfade"]}')


class Migrated(unittest.TestCase):
    def test_episodes_migrate_and_validate(self):
        for ep in ('ep01', 'ep02', 'ep03'):
            doc = json.loads((STUDIO / 'scripts' / f'{ep}.scenes.json').read_text(encoding='utf-8'))
            new, rows = M.migrate(doc)
            E, _ = V.validate(new)
            self.assertEqual(E, [], ep)
            self.assertEqual(len(rows), len(doc['scenes']))
            for s in new['scenes']:        # every scene keeps its original words
                self.assertIn('x_orig_transition', s)

    def test_originals_are_untouched_and_fail_the_schema(self):
        doc = json.loads((STUDIO / 'scripts' / 'ep01.scenes.json').read_text(encoding='utf-8'))
        E, _ = V.validate(doc)
        self.assertTrue(E)
        self.assertNotIn('format', doc)


class ValidatorRules(unittest.TestCase):
    def ok(self, **kw):
        s = {'id': 'a', 'duration_s': 3, 'transition': {'type': 'cut', 'length_s': 0}}; s.update(kw)
        return {'scenes': [s, {'id': 'b', 'duration_s': 3, 'transition': {'type': 'cut', 'length_s': 0}}]}

    def test_rules(self):
        self.assertEqual(V.validate(self.ok())[0], [])
        self.assertTrue(V.validate(self.ok(transition={'type': 'match', 'length_s': 0.4}))[0])      # a hard join has no length
        self.assertTrue(V.validate(self.ok(transition={'type': 'fade', 'length_s': 0}))[0])         # a blend needs a length
        self.assertTrue(V.validate(self.ok(transition={'type': 'fade', 'length_s': 0.5}, continues_into_next=True))[0])
        self.assertTrue(V.validate(self.ok(transition={'type': 'spin', 'length_s': 0.5}))[0])       # not on the list
        self.assertTrue(V.validate(self.ok(vo_lead_s=-1))[0])
        self.assertTrue(V.validate(self.ok(transition={'type': 'dip', 'length_s': 0.5, 'color': 'red'}))[0])
        d = self.ok(); d['scenes'][1]['id'] = 'a'
        self.assertTrue(V.validate(d)[0])


class Hold(unittest.TestCase):
    def test_source_range(self):
        # inside the file
        self.assertEqual(H.source_range(0, 10, 0, 100), {'first': 0, 'count': 10, 'pre_hold': 0, 'post_hold': 0, 'all_held': False})
        # 4 frames before the file starts, 6 real
        r = H.source_range(-4, 10, 0, 100)
        self.assertEqual((r['first'], r['count'], r['pre_hold'], r['post_hold']), (0, 6, 4, 0))
        # a head handle of 5 frames in the file covers it
        r = H.source_range(-4, 10, 5, 100)
        self.assertEqual((r['first'], r['count'], r['pre_hold']), (1, 10, 0))
        # past the end
        r = H.source_range(95, 10, 0, 100)
        self.assertEqual((r['first'], r['count'], r['post_hold']), (95, 5, 5))
        for lo in (-30, -3, 0, 50, 95, 130):
            r = H.source_range(lo, 10, 0, 100)
            self.assertEqual(r['count'] + r['pre_hold'] + r['post_hold'], 10 if not r['all_held'] else 10)

    def test_extend_makes_a_longer_clip(self):
        with tempfile.TemporaryDirectory() as d:
            src = synth.make_clip(Path(d) / 'a.mp4', 'a', 1.0)
            out = Path(d) / 'long.mp4'
            H.extend(src, out, 0.5, 0.5, fps=30, crf=18)
            n = sp.run(['ffprobe', '-v', 'error', '-count_frames', '-select_streams', 'v:0', '-show_entries', 'stream=nb_read_frames', '-of', 'csv=p=0', str(out)],
                       capture_output=True, text=True).stdout.strip().strip(',')
            self.assertEqual(int(n), 60)


if __name__ == '__main__':
    unittest.main(verbosity=2)
