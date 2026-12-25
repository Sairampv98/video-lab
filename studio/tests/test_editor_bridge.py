"""Editor bridge: video-lab composition -> editor timeline (Shotcut .mlt) -> edited back -> recommended pipeline.

Covers: the neutral timeline builder, MLT XML write/read, exact round trip, context survival of Shotcut's own save,
XML surgery the way Shotcut saves edits (trim, lift with a gap, delete, add clip, move a voice line, delete a voice
line, add music, edit a marker), split and reorder, a sample timeline, real Shotcut/melt parsing + a 5-frame render,
and one CLI run end to end through editor_export -> edited .mlt -> editor_import --run (plan, voice, join, sfx, mix,
captions, deliver). The Shotcut window itself is driven by tools/mcp/shotcut_mcp.py (tests/test_shotcut_mcp.py).
"""
import json
import subprocess as sp
import sys
import tempfile
import unittest
import wave
import xml.etree.ElementTree as ET
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
STUDIO = HERE.parent
sys.path.insert(0, str(STUDIO / 'tools'))
sys.path.insert(0, str(HERE))
import synth_clips as synth                    # noqa: E402
import editor_bridge as B       # noqa: E402
import validate_scenes as V     # noqa: E402

PY = sys.executable


def write_wav(path, seconds, freq=220.0, amp=0.25, sr=48000):
    t = np.arange(int(seconds * sr)) / sr
    a = (amp * np.sin(2 * np.pi * freq * t)).astype(np.float32)
    with wave.open(str(path), 'wb') as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(sr)
        w.writeframes((a * 32767).astype('<i2').tobytes())
    return str(path)


def make_fixture(d):
    """4 scenes x 2.0 s @ 30 fps (240 f) with clips, voice lines, overlapping sfx events and a music bed."""
    d = Path(d)
    clips = {k: synth.make_clip(d / f'{k}.mp4', kind, 2.5) for k, kind in (('s01', 'a'), ('s02', 'b'), ('s03', 'c'), ('s04', 'a'))}
    extra = synth.make_clip(d / 'extra.mp4', 'a', 2.0)
    voice = d / 'voice'; voice.mkdir()
    for sid, sec in (('s01', 1.2), ('s02', 1.0), ('s03', 1.1), ('s04', 1.0)):
        write_wav(voice / f'{sid}.wav', sec, 200 + 22 * int(sid[-1]))
        (voice / f'{sid}.timing.json').write_text(json.dumps(
            {'duration': sec, 'sentences': [{'text': f'Line {sid}.', 'start': 0.05, 'end': sec - 0.1, 'words': []}]}), encoding='utf-8')
    sfx = d / 'sfx'; sfx.mkdir()
    write_wav(sfx / 'sfx_whoosh.wav', 2.0, 420)
    (sfx / 'sfx_events.json').write_text(json.dumps({'events': [
        {'kind': 'whoosh', 't_start_s': 1.4, 't_cut_s': 2.0, 'dur_s': 0.6, 'gain_db': -9, 'why': 'fade into s02', 'stem': 'sfx_whoosh.wav'},
        {'kind': 'whoosh', 't_start_s': 1.6, 't_cut_s': 2.0, 'dur_s': 0.6, 'gain_db': -9, 'why': 'overlaps the first', 'stem': 'sfx_whoosh.wav'},
        {'kind': 'whoosh', 't_start_s': 5.6, 't_cut_s': 6.0, 'dur_s': 0.6, 'gain_db': -9, 'why': 'slide into s04', 'stem': 'sfx_whoosh.wav'}]}),
        encoding='utf-8')
    music = write_wav(d / 'music.wav', 8.0, 110)
    doc = {'format': 'scenes.v1', 'episode': 'bridge test', 'fps': 30, 'scenes': [
        {'id': 's01', 'duration_s': 2.0, 'beat': 'Open', 'vo': 'Line one.', 'camera': {'t': 0},
         'transition': {'type': 'fade', 'length_s': 0.5}},
        {'id': 's02', 'duration_s': 2.0, 'beat': 'Middle', 'vo': 'Line two.', 'vo_lead_s': 0.3,
         'transition': {'type': 'whip', 'length_s': 0.4, 'direction': 'right'}},
        {'id': 's03', 'duration_s': 2.0, 'beat': 'Turn', 'vo': 'Line three.',
         'transition': {'type': 'slide-left', 'length_s': 0.5}},
        {'id': 's04', 'duration_s': 2.0, 'beat': 'Close', 'vo': 'Line four.',
         'transition': {'type': 'fadeblack', 'length_s': 0.5}}]}
    cm = {sid: {'path': clips[sid], 'in_s': 0.2, 'dur_s': 2.0, 'media_dur_s': 2.5} for sid in clips}
    return {'dir': d, 'doc': doc, 'clips': cm, 'voice': voice, 'sfx': sfx, 'music': music, 'extra_clip': extra}


def build(fx, **kw):
    return B.build_from_join_finish(name='bridge', scenes_doc=fx['doc'], clips=fx['clips'], voice_dir=str(fx['voice']),
                                    sfx_dir=str(fx['sfx']), music=str(fx['music']), **kw)


def playlist_by_name(root, name):
    for pl in root.findall('playlist'):
        props = {p.attrib.get('name'): (p.text or '') for p in pl.findall('property')}
        if props.get('shotcut:name') == name:
            return pl
    raise KeyError(name)


def add_media(root, cid, resource, media_f, label, in_f, out_f, fps, role='scene'):
    """Insert a <chain> (before the first playlist, where MLT expects definitions) and return the chain id."""
    chain = ET.Element('chain', {'id': cid, 'out': B.time_clock(media_f - 1, fps)})
    audio_only = Path(resource).suffix.lower() == '.wav'
    for k, v in (('length', media_f), ('eof', 'pause'), ('resource', resource), ('mlt_service', 'avformat-novalidate'),
                 ('seekable', 1), ('audio_index', 0 if audio_only else 1), ('video_index', -1 if audio_only else 0),
                 ('shotcut:caption', label), ('shotcut:detail', resource), ('shotcut:skipConvert', 1),
                 ('videolab:clip_id', cid), ('videolab:role', role)):
        el = ET.SubElement(chain, 'property', {'name': k}); el.text = str(v)
    first_pl = next(i for i, c in enumerate(list(root)) if c.tag == 'playlist')
    root.insert(first_pl, chain)
    return cid


def set_marker_text(root, index, text):
    tractor = next(c for c in root if c.tag == 'tractor')
    mp = next(c for c in tractor if c.tag == 'properties' and c.attrib.get('name') == 'shotcut:markers')
    one = mp.findall('properties')[index]
    for p in one.findall('property'):
        if p.attrib.get('name') == 'text':
            p.text = text


def chain_captions(root):
    caps = {}
    for ch in root.findall('chain'):
        props = {p.attrib.get('name'): (p.text or '') for p in ch.findall('property')}
        caps[ch.attrib.get('id')] = props.get('shotcut:caption', '')
    return caps


def shift_voice(root, caption, delta_f, fps):
    """Move one voice entry on A1 by delta_f frames (negative = earlier): adjusts the blanks around it, as Shotcut does."""
    pl = playlist_by_name(root, 'A1')
    caps = chain_captions(root)
    kids = list(pl)
    idx = next(i for i, ch in enumerate(kids) if ch.tag == 'entry' and caps.get(ch.attrib.get('producer')) == caption)
    before = kids[idx - 1] if idx > 0 else None
    after = kids[idx + 1] if idx + 1 < len(kids) else None
    if delta_f < 0:
        assert before is not None and before.tag == 'blank'
        before.attrib['length'] = B.time_clock(B.parse_time(before.attrib['length'], fps) + delta_f, fps)
        if after is not None and after.tag == 'blank':
            after.attrib['length'] = B.time_clock(B.parse_time(after.attrib['length'], fps) - delta_f, fps)
    else:
        if before is None or before.tag != 'blank':
            before = ET.Element('blank', {'length': B.time_clock(delta_f, fps)}); pl.insert(idx, before)
        else:
            before.attrib['length'] = B.time_clock(B.parse_time(before.attrib['length'], fps) + delta_f, fps)
        if after is not None and after.tag == 'blank':
            left = B.parse_time(after.attrib['length'], fps) - delta_f
            if left > 0:
                after.attrib['length'] = B.time_clock(left, fps)
            else:
                pl.remove(after)
    return True


def melt_exe():
    import os
    cands = [os.environ.get('MELT', '')]
    try:
        from paths import P
        sc = P('SHOTCUT', '')
        if sc:
            for name in ('melt.exe', 'melt'):          # Windows portable folder, Linux AppImage usr/bin
                cands.append(str(Path(sc).with_name(name)))
    except Exception:
        pass
    cands += ['C:/Program Files/Shotcut/melt.exe', 'D:/video-studio-out/tools/shotcut-26.11.15/Shotcut/melt.exe']
    import shutil
    cands.append(shutil.which('melt') or '')
    for c in cands:
        if c and Path(c).exists():
            return c
    return None


class Timeline(unittest.TestCase):
    def test_build_from_join_finish(self):
        with tempfile.TemporaryDirectory() as d:
            fx = make_fixture(d)
            ed = build(fx)
            tr = {t['name']: t for t in ed['tracks']}
            self.assertEqual(ed['duration_f'], 240)
            self.assertEqual(len(tr['V1']['clips']), 4)
            self.assertEqual(len(tr['V2']['clips']), 0)
            self.assertEqual(len(tr['A1']['clips']), 4)
            self.assertEqual(len(tr['A2']['clips']), 1)
            self.assertEqual(len(tr['A3']['clips']), 2)
            self.assertEqual(len(tr['A3-2']['clips']), 1)          # two overlapping sfx spilled to a second lane
            clips = {c['id']: c for c in ed['clips']}
            v1 = [clips[i] for i in tr['V1']['clips']]
            self.assertEqual([c['scene_id'] for c in v1], ['s01', 's02', 's03', 's04'])
            self.assertEqual([c['timeline']['start_f'] for c in v1], [0, 60, 120, 180])
            self.assertTrue(all(c['source']['in_f'] == 6 and c['timeline']['dur_f'] == 60 for c in v1))
            self.assertEqual(v1[0]['fields']['beat'], 'Open')
            self.assertEqual(v1[0]['fields']['camera'], {'t': 0})
            self.assertEqual(v1[0]['transition_out'], {'type': 'fade', 'length_s': 0.5})
            texts = [m['text'] for m in ed['markers']]
            self.assertEqual(texts, ['transition fade 0.5s', 'transition whip 0.4s direction=right',
                                     'transition slide-left 0.5s', 'outro fadeblack 0.5s'])
            self.assertEqual((ed['markers'][0]['start_f'], ed['markers'][0]['end_f']), (45, 60))   # the real blend window
            self.assertEqual((ed['markers'][3]['start_f'], ed['markers'][3]['end_f']), (225, 240))
            voices = [clips[i] for i in tr['A1']['clips']]
            self.assertEqual([v['timeline']['start_f'] for v in voices], [0, 51, 120, 180])        # J cut: 2.0 s - 0.3 s

    def test_marker_text_roundtrip_for_every_transition(self):
        for ty in B.T.TYPES:
            tr = {'type': ty, 'length_s': 0.0 if ty in B.T.HARD else 0.45}
            if ty == 'whip':
                tr['direction'] = 'left'
            if ty == 'dip':
                tr['color'] = '#E9E2D4'
            if ty == 'flash':
                tr['push'] = 0.3
            if ty == 'glitch':
                tr['seed'] = 7
            text = B.transition_marker_text('transition', tr)
            p = B.parse_marker_text(text)
            self.assertIsNotNone(p, text)
            self.assertEqual(p['type'], ty)
            self.assertEqual(p['kind'], 'transition')
            if ty not in B.T.HARD:
                self.assertAlmostEqual(p['length_s'], 0.45, places=6)
            for k, v in tr.items():
                if k in ('type', 'length_s'):
                    continue
                self.assertEqual(p['params'][k], v, f'{ty} {k}')
        # the hard joins are written as plain 'cut' / 'match cut' by the boundary builder
        self.assertEqual(B.parse_marker_text('cut')['kind'], 'cut')
        self.assertEqual(B.parse_marker_text('match cut')['type'], 'match')
        self.assertEqual(B.parse_marker_text('match cut')['kind'], 'cut')


class RoundTrip(unittest.TestCase):
    def test_mlt_and_compose_are_identical_when_nothing_is_edited(self):
        with tempfile.TemporaryDirectory() as d:
            fx = make_fixture(d)
            ed = build(fx)
            xml = B.to_mlt(ed)
            parsed = B.from_mlt(xml)
            self.assertEqual(parsed['duration_f'], 240)
            self.assertEqual([(t['name'], t['kind'], t['role'], len(t['clips'])) for t in parsed['tracks']],
                             [(t['name'], t['kind'], t['role'], len(t['clips'])) for t in ed['tracks']])
            self.assertEqual([m['text'] for m in parsed['markers']], [m['text'] for m in ed['markers']])
            self.assertIsNotNone(parsed['context'])
            res = B.compose_from_editor(parsed)
            rep = res['report']
            self.assertEqual(rep['counts'], {'scenes': 4, 'kept': 4, 'trimmed': 0, 'added': 0, 'removed': 0,
                                             'transitions_changed': 0, 'voice_files': 4, 'audio_clips': 4})
            self.assertEqual(rep['voice']['moved'], [])
            self.assertEqual(rep['warnings'], [])
            self.assertEqual(rep['gaps_closed_s'], 0.0)
            self.assertEqual([s['id'] for s in res['scenes_doc']['scenes']], ['s01', 's02', 's03', 's04'])
            for a, b in zip(fx['doc']['scenes'], res['scenes_doc']['scenes']):
                self.assertEqual(a['transition'], b['transition'], a['id'])
                self.assertAlmostEqual(a['duration_s'], b['duration_s'], places=6)
                for k in a:
                    self.assertEqual(a[k], b[k], f'{a["id"]}.{k}')
            for sid, cm in fx['clips'].items():
                self.assertAlmostEqual(res['clips'][sid]['in_s'], cm['in_s'], places=6)
                self.assertAlmostEqual(res['clips'][sid]['dur_s'], cm['dur_s'], places=6)
                self.assertEqual(B._norm_path(res['clips'][sid]['path']), B._norm_path(cm['path']))
            self.assertEqual(V.validate(res['scenes_doc'])[0], [])
            comp = res['composition']
            self.assertEqual(sorted(comp['voice']['files']), ['s01', 's02', 's03', 's04'])
            self.assertEqual(len(comp['music_clips']), 1)
            self.assertEqual(len(comp['sfx_clips']), 3)
            self.assertAlmostEqual(comp['music_clips'][0]['gain_db'], -20.0)

    def test_editor_json_sidecar_works_without_the_embedded_context(self):
        with tempfile.TemporaryDirectory() as d:
            fx = make_fixture(d)
            ed = build(fx)
            sidecar = json.loads(json.dumps(ed))
            ctx = {'format': B.CONTEXT_FORMAT, 'name': sidecar['name'], 'fps': sidecar['fps'], 'profile': sidecar['profile'],
                   'tracks': [{'id': t['id'], 'name': t.get('name'), 'kind': t['kind'], 'role': t.get('role')} for t in sidecar['tracks']],
                   'markers': sidecar['markers'], 'video_lab': sidecar['video_lab']}
            parsed = B.from_mlt(B.to_mlt(ed))
            parsed['context'] = None
            res = B.compose_from_editor(parsed, ctx)
            self.assertEqual([s['id'] for s in res['scenes_doc']['scenes']], ['s01', 's02', 's03', 's04'])

    def test_context_property_is_shotcut_prefixed_so_shotcut_saves_keep_it(self):
        # Shotcut keeps only tractor properties whose name starts with "shotcut" when it saves a project.
        with tempfile.TemporaryDirectory() as d:
            fx = make_fixture(d)
            ed = build(fx)
            xml = B.to_mlt(ed)
            root = ET.fromstring(xml)
            tractor = next(c for c in root if c.tag == 'tractor')
            names = [p.attrib.get('name') for p in tractor.findall('property')]
            self.assertIn('shotcut:videolab_project', names)
            self.assertNotIn('videolab:project', names)
            # simulate Shotcut: keep only shotcut* tractor properties, drop everything else there
            for p in list(tractor.findall('property')):
                if not (p.attrib.get('name') or '').startswith('shotcut'):
                    tractor.remove(p)
            parsed = B.from_mlt(ET.tostring(root, encoding='unicode'))
            self.assertIsNotNone(parsed['context'])
            res = B.compose_from_editor(parsed)
            self.assertEqual([s['id'] for s in res['scenes_doc']['scenes']], ['s01', 's02', 's03', 's04'])
            self.assertEqual(res['report']['counts']['transitions_changed'], 0)


class OtioRoundTrip(unittest.TestCase):
    """FilmCraft opens and saves OpenTimelineIO; on a save it keeps only its own metadata, so the scene ids come back
    from the NAME.editor.json sidecar by media file."""

    def strip_ours(self, doc):
        doc['metadata'] = {}
        for tr in doc['tracks']['children']:
            tr['metadata'] = {}
            for ch in tr['children']:
                ch['metadata'] = {}
        return doc

    def test_otio_is_identical_when_nothing_is_edited(self):
        with tempfile.TemporaryDirectory() as d:
            fx = make_fixture(d)
            ed = build(fx)
            for side in (None, ed):
                text = B.to_otio(ed) if side is None else json.dumps(self.strip_ours(json.loads(B.to_otio(ed))))
                parsed = B.from_otio(text, sidecar=side)
                self.assertEqual(parsed['duration_f'], 240)
                rep = B.compose_from_editor(parsed, parsed['context'])['report']
                self.assertEqual(rep['counts'], {'scenes': 4, 'kept': 4, 'trimmed': 0, 'added': 0, 'removed': 0,
                                                 'transitions_changed': 0, 'voice_files': 4, 'audio_clips': 4})
                self.assertEqual(rep['voice']['moved'], [])
                self.assertEqual(rep['warnings'], [])

    def test_delete_a_scene_and_trim_one_without_our_metadata(self):
        with tempfile.TemporaryDirectory() as d:
            fx = make_fixture(d)
            ed = build(fx)
            doc = self.strip_ours(json.loads(B.to_otio(ed)))
            tracks = {t['name']: t for t in doc['tracks']['children']}
            v1 = tracks['V1']['children']
            gone = next(i for i, ch in enumerate(v1) if ch['OTIO_SCHEMA'].startswith('Clip') and 's03' in ch['name'])
            v1[gone] = {'OTIO_SCHEMA': 'Gap.1', 'source_range': v1[gone]['source_range'], 'metadata': {}}
            first = next(ch for ch in v1 if ch['OTIO_SCHEMA'].startswith('Clip'))
            first['source_range']['duration']['value'] -= 12
            a1 = tracks['A1']['children']
            for i, ch in enumerate(a1):
                if ch['OTIO_SCHEMA'].startswith('Clip') and 's03' in ch['name']:
                    a1[i] = {'OTIO_SCHEMA': 'Gap.1', 'source_range': ch['source_range'], 'metadata': {}}
            parsed = B.from_otio(json.dumps(doc), sidecar=ed)
            res = B.compose_from_editor(parsed, parsed['context'])
            self.assertEqual(res['report']['scenes']['removed'], ['s03'])
            self.assertEqual([t['id'] for t in res['report']['scenes']['trimmed']], ['s01'])
            self.assertEqual([s['id'] for s in res['scenes_doc']['scenes']], ['s01', 's02', 's04'])

    def test_markers_left_behind_still_join_their_scenes(self):
        # an editor leaves markers where they were: trim s01 by 1.3 s and delete s03, touching no marker
        with tempfile.TemporaryDirectory() as d:
            fx = make_fixture(d)
            ed = build(fx)
            doc = self.strip_ours(json.loads(B.to_otio(ed)))
            tracks = {t['name']: t for t in doc['tracks']['children']}
            v1 = tracks['V1']['children']
            gone = next(i for i, ch in enumerate(v1) if ch['OTIO_SCHEMA'].startswith('Clip') and 's03' in ch['name'])
            v1[gone] = {'OTIO_SCHEMA': 'Gap.1', 'source_range': v1[gone]['source_range'], 'metadata': {}}
            next(ch for ch in v1 if ch['OTIO_SCHEMA'].startswith('Clip'))['source_range']['duration']['value'] -= 39
            parsed = B.from_otio(json.dumps(doc), sidecar=ed)
            res = B.compose_from_editor(parsed, parsed['context'])
            sc = {s['id']: s for s in res['scenes_doc']['scenes']}
            self.assertEqual(list(sc), ['s01', 's02', 's04'])
            self.assertEqual(sc['s01']['transition']['type'], 'fade')       # its marker stayed 1.3 s too late: still s01's
            self.assertEqual(sc['s02']['transition']['type'], 'whip')       # s03 is gone: s02 keeps its own way out
            # swapping two scenes: each keeps its own way out
            doc = self.strip_ours(json.loads(B.to_otio(ed)))
            v1 = {t['name']: t for t in doc['tracks']['children']}['V1']['children']
            i0, i1 = [i for i, ch in enumerate(v1) if ch['OTIO_SCHEMA'].startswith('Clip')][:2]
            v1[i0], v1[i1] = v1[i1], v1[i0]
            parsed = B.from_otio(json.dumps(doc), sidecar=ed)
            sc = {s['id']: s for s in B.compose_from_editor(parsed, parsed['context'])['scenes_doc']['scenes']}
            self.assertEqual(list(sc)[:2], ['s02', 's01'])
            self.assertEqual((sc['s02']['transition']['type'], sc['s01']['transition']['type']), ('whip', 'fade'))

    def test_filmcraft_transitions_are_read_back(self):
        # transitions added in FilmCraft itself (Transition.1 with the effect in metadata.filmcraft) win at their cut
        with tempfile.TemporaryDirectory() as d:
            fx = make_fixture(d)
            ed = build(fx)
            fps = ed['fps']
            doc = self.strip_ours(json.loads(B.to_otio(ed)))
            v1 = {t['name']: t for t in doc['tracks']['children']}['V1']['children']

            def rt(n):
                return {'OTIO_SCHEMA': 'RationalTime.1', 'rate': fps, 'value': n}

            def fc(eid, half, params=None, align='CenterAtCut', before=0):
                return {'OTIO_SCHEMA': 'Transition.1', 'name': eid, 'transition_type': 'Custom_Transition',
                        'in_offset': rt(before if before else half), 'out_offset': rt(half),
                        'metadata': {'filmcraft': {'align': align, 'reverse': False,
                                                   'effect': {'effect': eid, 'enabled': True, 'params': params or {}}}}}
            clips = [i for i, ch in enumerate(v1) if ch['OTIO_SCHEMA'].startswith('Clip')]
            # after the last scene: dip to black, 1 s, ending at the cut
            v1.insert(clips[3] + 1, fc('dip_to_black', 0, align='EndAtCut', before=fps))
            # s02 -> s03: a push from the east (moves left); s01 -> s02: dip to red; both about 0.5 s
            v1.insert(clips[2], fc('push', fps // 4, {'direction': {'value': {'Choice': 1}, 'keyframes': []}}))
            v1.insert(clips[1], fc('dip_to_color', fps // 4, {'color': {'value': {'Color': [1.0, 0.0, 0.0, 1.0]}, 'keyframes': []}}))
            v1.insert(clips[0], fc('cross_dissolve', fps // 4, align='StartAtCut'))      # a fade in: left out
            parsed = B.from_otio(json.dumps(doc), sidecar=ed)
            self.assertTrue(any('before the first scene' in w for w in parsed['warnings']))
            res = B.compose_from_editor(parsed, parsed['context'])
            sc = {s['id']: s['transition'] for s in res['scenes_doc']['scenes']}
            half = round(2 * (fps // 4) / fps, 3)
            self.assertEqual(sc['s01'], {'type': 'dip', 'length_s': half, 'color': '#FF0000'})
            self.assertEqual(sc['s02'], {'type': 'slide-left', 'length_s': half})
            self.assertEqual(sc['s04'], {'type': 'fadeblack', 'length_s': 1.0, 'anchor': 'before'})
            self.assertEqual(res['report']['transitions']['unmatched_markers'], [])
            changed = {c['from'] for c in res['report']['transitions']['changed']}
            self.assertEqual(changed, {'s01', 's02', 's04'})

    def test_filmcraft_cli_round_trip(self):
        cli, _ = B.filmcraft_programs()
        if not cli:
            self.skipTest('filmcraft-cli is not set up (FILMCRAFT_CLI in studio.env)')
        with tempfile.TemporaryDirectory() as d:
            fx = make_fixture(d)
            ed = build(fx)
            otio, fc, back = Path(d) / 'e.otio', Path(d) / 'e.fcproj', Path(d) / 'back.otio'
            otio.write_text(B.to_otio(ed), encoding='utf-8')
            self.assertTrue(B.fcproj_from_otio(otio, fc)[0])
            self.assertTrue(B.otio_from_fcproj(fc, back)[0])
            parsed = B.from_otio(back.read_text(encoding='utf-8'), sidecar=ed, base_dir=d)
            rep = B.compose_from_editor(parsed, parsed['context'])['report']
            self.assertEqual((rep['counts']['kept'], rep['counts']['removed'], rep['counts']['trimmed']), (4, 0, 0))
            # a transition added in FilmCraft itself comes back as ours: a push from the east between s01 and s02
            import subprocess
            seq = json.loads(subprocess.run([cli, '--project', str(fc), 'inspect', 'sequence'], capture_output=True,
                                            text=True).stdout)
            first = seq['video'][0]['items'][0]['clip']
            cmd = {'id': 'sequence.applyVideoTransition', 'params': {'clip': first, 'edge': 'out', 'effect': 'push',
                                                                     'frames': 12, 'params': {'direction': 1}}}
            (Path(d) / 'tr.jsonl').write_text(json.dumps(cmd) + '\n', encoding='utf-8')
            fc2 = Path(d) / 'e2.fcproj'
            r = subprocess.run([cli, '--project', str(fc), '--save-as', str(fc2), 'run', str(Path(d) / 'tr.jsonl')],
                               capture_output=True, text=True)
            self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
            self.assertTrue(B.otio_from_fcproj(fc2, back)[0])
            parsed = B.from_otio(back.read_text(encoding='utf-8'), sidecar=ed, base_dir=d)
            sc = {x['id']: x['transition'] for x in B.compose_from_editor(parsed, parsed['context'])['scenes_doc']['scenes']}
            self.assertEqual(sc['s01'], {'type': 'slide-left', 'length_s': 0.4})


class EditSurgery(unittest.TestCase):
    """Edits are made in the MLT XML (ElementTree) the way Shotcut would save them, then translated back."""

    def edited_root(self, fx, fps=30):
        ed = B.build_from_join_finish(name='bridge', scenes_doc=fx['doc'], clips=fx['clips'],
                                      voice_dir=str(fx['voice']), sfx_dir=str(fx['sfx']))
        root = ET.fromstring(B.to_mlt(ed))
        pl_v1 = playlist_by_name(root, 'V1')
        entries = pl_v1.findall('entry')
        self.assertEqual(len(entries), 4)
        # 1. trim s02 by 15 frames (out -= 15)
        out2 = B.parse_time(entries[1].attrib['out'], fps)
        entries[1].set('out', B.time_clock(out2 - 15, fps))
        # 2. lift s03: its entry becomes a 60-frame blank (an interior gap before s04)
        idx3 = list(pl_v1).index(entries[2])
        pl_v1.remove(entries[2])
        pl_v1.insert(idx3, ET.Element('blank', {'length': B.time_clock(60, fps)}))
        # 3. add a new clip at the end of V1 (1.0 s)
        add_media(root, 'chain_new', str(fx['extra_clip']), 60, 'bonus · new clip', 0, 29, fps)
        ET.SubElement(pl_v1, 'entry', {'producer': 'chain_new', 'in': B.time_clock(0, fps), 'out': B.time_clock(29, fps)})
        # 4. edit marker 0: fade 0.5 s -> whip 0.45 s to the left
        set_marker_text(root, 0, 'transition whip 0.45s direction=left')
        # 5. move s02's voice line 3 frames earlier (lead 0.3 s -> 0.4 s)
        shift_voice(root, 's02 · voice', -3, fps)
        # 6. delete s03's voice line (entry becomes a blank of the same length)
        pl_a1 = playlist_by_name(root, 'A1')
        caps = chain_captions(root)
        kids = list(pl_a1)
        i = next(k for k, ch in enumerate(kids) if ch.tag == 'entry' and caps.get(ch.attrib.get('producer')) == 's03 · voice')
        e3 = kids[i]
        n3 = B.parse_time(e3.attrib['out'], fps) - B.parse_time(e3.attrib['in'], fps) + 1
        pl_a1.remove(e3)
        pl_a1.insert(i, ET.Element('blank', {'length': B.time_clock(n3, fps)}))
        # 7. add a music bed on the empty A2 track
        pl_a2 = playlist_by_name(root, 'A2')
        for ch in list(pl_a2):
            if ch.tag == 'blank':
                pl_a2.remove(ch)
        add_media(root, 'chain_music', str(fx['music']), 240, 'music · bed', 0, 239, fps, role='music')
        ET.SubElement(pl_a2, 'entry', {'producer': 'chain_music', 'in': B.time_clock(0, fps), 'out': B.time_clock(239, fps)})
        return root

    def test_trim_lift_delete_add_move_marker_and_music(self):
        with tempfile.TemporaryDirectory() as d:
            fx = make_fixture(d)
            root = self.edited_root(fx)
            parsed = B.from_mlt(ET.tostring(root, encoding='unicode'))
            res = B.compose_from_editor(parsed)
            rep = res['report']
            scenes = res['scenes_doc']['scenes']
            self.assertEqual([s['id'] for s in scenes], ['s01', 's02', 's04', 'bonus'])
            self.assertEqual(rep['scenes']['removed'], ['s03'])
            self.assertEqual(rep['scenes']['added'], ['bonus'])
            self.assertEqual([t['id'] for t in rep['scenes']['trimmed']], ['s02'])
            self.assertAlmostEqual(scenes[1]['duration_s'], 1.5, places=6)
            self.assertAlmostEqual(res['clips']['s02']['dur_s'], 1.5, places=6)
            # transitions: edited marker on s01; s02 keeps its own way out (its untouched marker was made for s02 -> s03,
            # and s03 is gone), not the s03 -> s04 marker that happens to sit near the new cut; cut on s04, outro last
            self.assertEqual(scenes[0]['transition'], {'type': 'whip', 'length_s': 0.45, 'direction': 'left'})
            self.assertEqual(scenes[1]['transition'], {'type': 'whip', 'length_s': 0.4, 'direction': 'right'})
            self.assertEqual(scenes[2]['transition'], {'type': 'cut', 'length_s': 0.0})
            self.assertEqual(scenes[3]['transition'], {'type': 'fadeblack', 'length_s': 0.5})
            self.assertEqual(rep['counts']['transitions_changed'], 3)
            # new scene: id from its label, in point 0, source media length kept
            self.assertAlmostEqual(scenes[3]['duration_s'], 1.0, places=6)
            self.assertEqual(B._norm_path(res['clips']['bonus']['path']), B._norm_path(fx['extra_clip']))
            self.assertEqual(res['clips']['bonus']['in_s'], 0.0)
            self.assertAlmostEqual(res['clips']['bonus']['media_dur_s'], 2.0, places=6)
            # fields of kept scenes survive
            self.assertEqual(scenes[0]['beat'], 'Open'); self.assertEqual(scenes[0]['camera'], {'t': 0})
            self.assertEqual(scenes[1]['vo'], 'Line two.'); self.assertEqual(scenes[2]['beat'], 'Close')
            # the gap before s04 is closed
            self.assertAlmostEqual(rep['gaps_closed_s'], 2.0, places=3)
            self.assertAlmostEqual(rep['total_s'], 6.5, places=3)
            # voice: s02 lead 0.4 s, s03 left out, s04 untouched
            self.assertAlmostEqual(scenes[1]['vo_lead_s'], 0.4, places=3)
            self.assertIn(('s02', 'vo_lead_s'), {(m['id'], m['field']) for m in rep['voice']['moved']})
            self.assertEqual(rep['voice']['removed'], [])       # s03's scene is gone, so its line is simply not included
            self.assertEqual(sorted(res['composition']['voice']['files']), ['s01', 's02', 's04'])
            self.assertEqual(res['composition']['voice']['present'], ['s01', 's02', 's04'])
            # audio: the added music bed (default music_db gain) + the 3 sfx clips
            comp = res['composition']
            self.assertEqual(len(comp['music_clips']), 1)
            self.assertEqual(B._norm_path(comp['music_clips'][0]['path']), B._norm_path(fx['music']))
            self.assertAlmostEqual(comp['music_clips'][0]['dur_s'], 8.0, places=3)
            self.assertAlmostEqual(comp['music_clips'][0]['gain_db'], -20.0)
            self.assertEqual(len(comp['sfx_clips']), 3)
            self.assertEqual(rep['counts']['audio_clips'], 4)
            self.assertEqual(V.validate(res['scenes_doc'])[0], [])
            tl = B.PT.plan(res['scenes_doc'], res['clips'], 30)
            self.assertEqual(tl['boundaries'][0]['type'], 'whip')
            self.assertEqual(tl['boundaries'][0]['params'].get('direction'), 'left')
            self.assertEqual(tl['outro']['type'], 'fadeblack')

    def test_split_and_reorder(self):
        with tempfile.TemporaryDirectory() as d:
            fx = make_fixture(d)
            # --- split s02 at its middle: same producer, two entries
            root = ET.fromstring(B.to_mlt(build(fx)))
            pl_v1 = playlist_by_name(root, 'V1')
            entries = pl_v1.findall('entry')
            e = entries[1]
            in_f, out_f = B.parse_time(e.attrib['in'], 30), B.parse_time(e.attrib['out'], 30)
            mid = in_f + 29
            e.set('out', B.time_clock(mid, 30))
            e2 = ET.Element('entry', {'producer': e.attrib['producer'], 'in': B.time_clock(mid + 1, 30),
                                      'out': B.time_clock(out_f, 30)})
            pl_v1.insert(list(pl_v1).index(e) + 1, e2)
            res = B.compose_from_editor(B.from_mlt(ET.tostring(root, encoding='unicode')))
            ids = [s['id'] for s in res['scenes_doc']['scenes']]
            self.assertEqual(ids, ['s01', 's02', 's02_2', 's03', 's04'])
            self.assertIn('s02_2', res['report']['scenes']['added'])
            self.assertAlmostEqual(res['scenes_doc']['scenes'][1]['duration_s'], 1.0, places=6)
            self.assertAlmostEqual(res['scenes_doc']['scenes'][2]['duration_s'], 1.0, places=6)
            self.assertAlmostEqual(res['clips']['s02']['in_s'], 0.2, places=6)
            self.assertAlmostEqual(res['clips']['s02_2']['in_s'], 1.2, places=6)
            self.assertEqual(V.validate(res['scenes_doc'])[0], [])
            # --- reorder: swap the first two V1 entries
            root = ET.fromstring(B.to_mlt(build(fx)))
            pl_v1 = playlist_by_name(root, 'V1')
            entries = pl_v1.findall('entry')
            p0, p1 = dict(entries[0].attrib), dict(entries[1].attrib)
            entries[0].attrib.update(p1); entries[1].attrib.update(p0)
            res = B.compose_from_editor(B.from_mlt(ET.tostring(root, encoding='unicode')))
            self.assertEqual([s['id'] for s in res['scenes_doc']['scenes']], ['s02', 's01', 's03', 's04'])
            self.assertTrue(res['report']['scenes']['reordered'])
            self.assertEqual(res['report']['scenes']['removed'], [])
            self.assertEqual(V.validate(res['scenes_doc'])[0], [])


class SampleTimeline(unittest.TestCase):
    def test_sample_timeline_roundtrip(self):
        with tempfile.TemporaryDirectory() as d:
            d = Path(d)
            video = synth.make_clip(d / 'video.mp4', 'b', 2.5)
            voice_wav = write_wav(d / 'e09-01.wav', 1.8, 330)
            (d / 'e09-01.timing.json').write_text(json.dumps({'duration': 1.8, 'sentences': [
                {'text': 'Hi.', 'start': 0.05, 'end': 1.6, 'words': []}]}), encoding='utf-8')
            music_dir = d / 'music'; music_dir.mkdir(); write_wav(music_dir / 'C1.wav', 3.0, 110)
            sfx_dir = d / 'sfx'; sfx_dir.mkdir(); write_wav(sfx_dir / 'pop.wav', 0.4, 500)
            tl = {'sid': 'sX', 'slug': 'sx_sample', 'fps': 30, 'duration': 2.0, 'frames': 60,
                  'scenes': [{'id': 'e09-01', 'offset': 0.1, 'end': 1.8, 'src_from': 0.05, 'src_to': 1.7, 'wav': voice_wav}],
                  'music': [{'cue': 'C1', 'from': 0.0, 'to': 2.0}], 'sfx': [{'name': 'pop', 't': 0.5, 'db': -3}],
                  'events': {'title': 0.4}}
            ed = B.build_from_sample_timeline(name='sx', tl=tl, video_path=video, music_dir=str(music_dir),
                                              sfx_dir=str(sfx_dir))
            tr = {t['name']: t for t in ed['tracks']}
            self.assertEqual(len(tr['V1']['clips']), 1)
            self.assertEqual(len(tr['A1']['clips']), 1)
            self.assertEqual(len(tr['A2']['clips']), 1)
            self.assertEqual(len(tr['A3']['clips']), 1)
            self.assertEqual(len(ed['markers']), 2)            # one scene marker + one event marker
            parsed = B.from_mlt(B.to_mlt(ed))
            res = B.compose_from_editor(parsed)
            self.assertEqual([s['id'] for s in res['scenes_doc']['scenes']], ['e09-01'])
            self.assertAlmostEqual(res['scenes_doc']['scenes'][0]['duration_s'], 2.0, places=6)
            self.assertEqual(res['report']['counts']['voice_files'], 1)
            self.assertAlmostEqual(res['composition']['voice']['delays']['e09-01'], 0.1, places=3)
            self.assertEqual(len(res['composition']['music_clips']), 1)
            self.assertAlmostEqual(res['composition']['music_clips'][0]['gain_db'], -17.0)
            self.assertAlmostEqual(res['composition']['sfx_clips'][0]['gain_db'], -13.0)      # -10 base + -3
            self.assertEqual(V.validate(res['scenes_doc'])[0], [])


def probe_duration(path):
    r = sp.run(['ffprobe', '-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', str(path)],
               capture_output=True, text=True)
    return float(r.stdout.strip())


@unittest.skipUnless(melt_exe(), 'Shotcut/melt.exe is not installed (set SHOTCUT in studio.env or MELT)')
class RealMlt(unittest.TestCase):
    def test_melt_parses_the_project_and_renders_frames(self):
        with tempfile.TemporaryDirectory() as d:
            fx = make_fixture(d)
            mlt = Path(d) / 'bridge.mlt'
            mlt.write_text(B.to_mlt(build(fx)), encoding='utf-8')
            out = Path(d) / 'check.mp4'
            cmd = [melt_exe(), str(mlt), '-consumer', f'avformat:{out}', 'vcodec=libx264', 'preset=ultrafast',
                   'crf=30', 'acodec=aac', 'ab=64k', 'in=0', 'out=4']
            r = sp.run(cmd, cwd=str(Path(melt_exe()).parent), capture_output=True, text=True, encoding='utf-8', errors='replace')
            self.assertEqual(r.returncode, 0, r.stderr[-600:])
            self.assertTrue(out.exists())
            self.assertGreater(probe_duration(out), 0.05)

    def test_melt_roundtrip_keeps_the_markers(self):
        with tempfile.TemporaryDirectory() as d:
            fx = make_fixture(d)
            mlt = Path(d) / 'bridge.mlt'; mlt.write_text(B.to_mlt(build(fx)), encoding='utf-8')
            rt = Path(d) / 'rt.mlt'
            r = sp.run([melt_exe(), str(mlt), '-consumer', f'xml:{rt}'], cwd=str(Path(melt_exe()).parent),
                       capture_output=True, text=True, encoding='utf-8', errors='replace')
            self.assertEqual(r.returncode, 0, r.stderr[-600:])
            text = rt.read_text(encoding='utf-8')
            self.assertIn('shotcut:markers', text)
            self.assertIn('transition whip 0.4s direction=right', text)


class EndToEnd(unittest.TestCase):
    def test_export_edit_import_and_render(self):
        with tempfile.TemporaryDirectory() as d:
            d = Path(d)
            fx = make_fixture(d)
            scenes_file, clips_file = d / 'bridge.scenes.v1.json', d / 'clips.json'
            scenes_file.write_text(json.dumps(fx['doc'], indent=1), encoding='utf-8')
            clips_file.write_text(json.dumps(fx['clips'], indent=1), encoding='utf-8')
            editor = d / 'editor'
            r = sp.run([PY, '-I', str(STUDIO / 'tools' / 'editor_export.py'), '--scenes', str(scenes_file),
                        '--clips', str(clips_file), '--voice-dir', str(fx['voice']), '--music', str(fx['music']),
                        '--sfx-dir', str(fx['sfx']), '--out', str(editor), '--name', 'bridge', '--no-open'],
                       capture_output=True, text=True, cwd=str(STUDIO))
            self.assertEqual(r.returncode, 0, r.stdout[-800:] + r.stderr[-800:])
            for name in ('bridge.editor.json', 'bridge.mlt'):
                self.assertTrue((editor / name).exists(), name)
            self.assertFalse((editor / 'bridge.timeline.html').exists())      # the timeline lives in Shotcut, not an HTML page
            # make one edit in the saved project: trim s02 by 15 frames
            root = ET.fromstring((editor / 'bridge.mlt').read_text(encoding='utf-8'))
            entries = playlist_by_name(root, 'V1').findall('entry')
            entries[1].set('out', B.time_clock(B.parse_time(entries[1].attrib['out'], 30) - 15, 30))
            edited = editor / 'bridge_edited.mlt'
            edited.write_text(ET.tostring(root, encoding='unicode'), encoding='utf-8')
            vl_dir, render_dir = d / 'vl', d / 'render'
            r = sp.run([PY, '-I', str(STUDIO / 'tools' / 'editor_import.py'), '--project', str(edited),
                        '--out', str(vl_dir), '--plan', '--validate', '--run', '--render-out', str(render_dir),
                        '--stages', 'plan,voice,join,sfx,mix,captions,deliver', '--size', '320x180', '--no-720', '--crf', '28'],
                       capture_output=True, text=True, cwd=str(STUDIO))
            self.assertEqual(r.returncode, 0, r.stdout[-1500:] + r.stderr[-1500:])
            rep = json.loads((vl_dir / 'import.report.json').read_text(encoding='utf-8'))
            self.assertEqual(rep['scenes']['trimmed'][0]['id'], 's02')
            self.assertAlmostEqual(rep['total_s'], 7.5, places=3)
            self.assertTrue((vl_dir / 'timeline.json').exists())
            self.assertTrue((render_dir / 'joined.mkv').exists())
            self.assertTrue((render_dir / 'mix.wav').exists())
            self.assertTrue((render_dir / 'captions.ass').exists())
            final = render_dir / 'bridge_1080p.mp4'
            self.assertTrue(final.exists())
            self.assertAlmostEqual(probe_duration(final), 7.5, delta=0.2)
            mix = json.loads((render_dir / 'mix.report.json').read_text(encoding='utf-8'))
            self.assertTrue(mix['ok'], mix)
            rr = json.loads((render_dir / 'render.report.json').read_text(encoding='utf-8'))
            self.assertEqual(sorted(rr['stages']), ['captions', 'deliver', 'join', 'mix', 'plan', 'sfx', 'voice'])


if __name__ == '__main__':
    unittest.main(verbosity=2)

