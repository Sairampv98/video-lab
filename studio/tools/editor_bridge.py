"""Editor timeline bridge: translate a video-lab composition to an open-source editor's timeline and back.

The studio's composition for the join-and-finish pipeline is a scene list (`scenes.v1.json`) plus `clips.json`
(see `schemas/scenes.v1.json` and `tools/plan_timeline.py`). This module is the translation layer around it:

    video-lab composition  --build_*()-->  editor_timeline.v1 (JSON, tracks + clips + markers)
    editor_timeline.v1     --to_mlt()-->   Shotcut project (.mlt, MLT XML, opens in Shotcut 26)
    edited .mlt            --from_mlt()--> editor_timeline.v1 (what the editor saved: clips, trims, markers)
    edited timeline        --compose_from_editor()-->  new scenes.v1 + clips.json + composition.json + report

The neutral format `editor_timeline.v1` is a multitrack timeline the way a video editor shows it:

    tracks   V1 picture (one clip per scene), V2 overlay (empty, for assets), A1 voice, A2 music, A3 sfx
    clips    {id, track, role, scene_id, label, source{path,in_f,dur_f,media_f}, timeline{start_f,dur_f}, ...}
    markers  one per boundary: "transition fade 0.6s", "transition whip 0.4s direction=right", "cut", "outro ..."

Markers are Shotcut timeline markers (tractor property `shotcut:markers`), so a transition type or length can be
read and changed by hand in Shotcut's Markers panel. Everything a scene list carries besides id/duration_s/
transition (vo, beat, camera, colour, ...) rides along on the picture clip (`fields`) and is restored on import.

The edited project is self-contained: the original video-lab context (scene list, clips, voice/music/sfx paths)
is stored compressed in the tractor property `shotcut:videolab_project` (Shotcut keeps only `shotcut:*` tractor
properties when it saves a project; `videolab:project` is still read as a legacy fallback), so `editor_import.py`
needs nothing but the saved `.mlt` (pass `--editor name.editor.json` to fall back to the exported sidecar).

Frames are whole numbers at the project fps. MLT times are written as clock strings (HH:MM:SS.mmm), like Shotcut.
"""
from __future__ import annotations

import base64
import copy
import json
import re
import subprocess
import sys
import wave
import zlib
from pathlib import Path
import xml.etree.ElementTree as ET

TOOLS = Path(__file__).resolve().parent
if str(TOOLS) not in sys.path:
    sys.path.insert(0, str(TOOLS))
import transitions as T          # noqa: E402  the closed list of transition types
import plan_timeline as PT       # noqa: E402  the timeline planner (overlap belongs to the incoming scene)

FORMAT = 'editor_timeline.v1'
CONTEXT_FORMAT = 'vl_context.v1'
COMPOSITION_FORMAT = 'vl_composition.v1'
SHOTCUT_TITLE = 'Shotcut version 26.11.15'
MLT_VERSION = '7.43.0'

# The canonical track layout (bottom-up for video, then audio). Display order in an editor is video reversed.
TRACK_LAYOUT = [('V1', 'video', 'picture'), ('V2', 'video', 'overlay'),
                ('A1', 'audio', 'voice'), ('A2', 'audio', 'music'), ('A3', 'audio', 'sfx')]

# Marker colours (Shotcut marker colour, "#RRGGBB").
COLORS = {'cut': '#6B7280', 'transition': '#F59E0B', 'outro': '#EF4444', 'note': '#38BDF8', 'scene': '#10B981'}


# ---------------------------------------------------------------------------------------------- small helpers
def posix(path):
    """Forward-slash string for a path (Shotcut's rule for paths in MLT XML), or None."""
    if path is None or str(path) == '':
        return None
    return str(Path(path).resolve()).replace('\\', '/') if Path(path).exists() else str(path).replace('\\', '/')


def slug(text, limit=32):
    s = re.sub(r'[^A-Za-z0-9]+', '_', str(text)).strip('_').lower()
    return s[:limit] or 'clip'


def sec(frames, fps):
    return round(int(frames) / float(fps), 6)


def fr(seconds, fps):
    return int(round(float(seconds) * fps))


def time_clock(frames, fps):
    """Frame count -> Shotcut/MLT clock string HH:MM:SS.mmm (ms rounded to nearest)."""
    ms = int(round(max(0, int(frames)) * 1000.0 / float(fps)))
    h, ms = divmod(ms, 3600000)
    m, ms = divmod(ms, 60000)
    s, ms = divmod(ms, 1000)
    return f'{h:02d}:{m:02d}:{s:02d}.{ms:03d}'


def parse_time(value, fps):
    """MLT time -> frames. Accepts frame ints, seconds floats, clock strings (HH:MM:SS.mmm) and SMPTE (HH:MM:SS:FF)."""
    if value is None:
        return None
    s = str(value).strip()
    if s == '':
        return None
    if re.fullmatch(r'-?\d+', s):
        return int(s)
    if re.fullmatch(r'-?\d*\.\d+', s):
        return int(round(float(s) * fps))
    m = re.fullmatch(r'(\d+):(\d+):(\d+(?:\.\d+)?)', s)                 # HH:MM:SS.mmm or MM:SS.mmm
    if m:
        a, b, c = m.groups()
        return int(round((int(a) * 3600 + int(b) * 60 + float(c)) * fps))
    m = re.fullmatch(r'(\d+):(\d+):(\d+)[:;](\d+)', s)                  # HH:MM:SS:FF (non-drop)
    if m:
        h, mn, sc, ff = (int(x) for x in m.groups())
        return (h * 3600 + mn * 60 + sc) * int(fps) + ff
    return None


def probe_media(path, fps):
    """Media facts through ffprobe: {'media_f', 'audio_index', 'video_index', 'width', 'height', 'duration_s'}; None on failure."""
    try:
        r = subprocess.run(['ffprobe', '-v', 'error', '-show_entries',
                            'format=duration:stream=index,codec_type,duration,nb_frames,width,height',
                            '-of', 'json', str(path)], capture_output=True, text=True, timeout=30)
        j = json.loads(r.stdout or '{}')
    except Exception:
        return None
    streams = j.get('streams') or []
    v = next((s for s in streams if s.get('codec_type') == 'video'), None)
    a = next((s for s in streams if s.get('codec_type') == 'audio'), None)
    dur = None
    for s in (v, a, j.get('format') or {}):
        if s and s.get('duration') not in (None, 'N/A'):
            try:
                dur = float(s['duration'])
                break
            except (TypeError, ValueError):
                pass
    if dur is None:
        return None
    n = None
    if v and str(v.get('nb_frames', '')).isdigit() and int(v['nb_frames']) > 0:
        n = int(v['nb_frames'])
    frames = n or max(1, int(round(dur * fps)))
    return {'media_f': int(frames), 'duration_s': round(dur, 6),
            'video_index': int(v['index']) if v else -1, 'audio_index': int(a['index']) if a else -1,
            'width': int(v.get('width', 0)) if v else 0, 'height': int(v.get('height', 0)) if v else 0,
            'has_video': bool(v), 'has_audio': bool(a)}


def wav_duration(path):
    """Duration in seconds of a PCM WAV (stdlib wave), else None."""
    try:
        with wave.open(str(path), 'rb') as w:
            return w.getnframes() / float(w.getframerate())
    except Exception:
        return None


def media_frames(path, fps, fallback_s=None):
    d = wav_duration(path) if str(path).lower().endswith('.wav') else None
    if d is None and Path(path).exists():
        info = probe_media(path, fps)
        d = info['duration_s'] if info else None
    if d is None:
        d = fallback_s
    return max(1, int(round(float(d) * fps))) if d else None


# ---------------------------------------------------------------------------------------------- markers
PARAM_RE = re.compile(r'(\w+)=("[^"]*"|\S+)')
MARKER_HEAD_RE = re.compile(r'^(transition|outro)\s+([A-Za-z][A-Za-z0-9-]*)\s*(.*)$', re.I)
MARKER_CUT_RE = re.compile(r'^(cut|match(?:\s+cut)?)$', re.I)


def transition_marker_text(prefix, tr):
    """A marker label both a person and parse_marker_text can read: 'transition whip 0.4s direction=right'."""
    ty = str(tr.get('type', 'cut'))
    parts = [prefix, ty]
    if ty not in T.HARD:
        ln = float(tr.get('length_s') or 0)
        if ln > 0:
            parts.append(f'{ln:g}s')
    for k in sorted(tr):
        if k in ('type', 'length_s', 'note'):
            continue
        v = tr[k]
        if v in (None, ''):
            continue
        if isinstance(v, bool):
            parts.append(f'{k}={"true" if v else "false"}')
        elif isinstance(v, (int, float)):
            parts.append(f'{k}={v:g}')
        else:
            sv = str(v)
            parts.append(f'{k}="{sv}"' if ' ' in sv else f'{k}={sv}')
    return ' '.join(parts)


def parse_marker_text(text):
    """Marker label -> dict or None. Recognises 'transition <type> [<n>s] [k=v ...]', 'outro ...', 'cut', 'match cut'."""
    s = str(text or '').strip()
    if not s:
        return None
    m = MARKER_CUT_RE.match(s)
    if m:
        ty = 'match' if s.lower().startswith('match') else 'cut'
        return {'kind': 'cut', 'type': ty, 'length_s': 0.0, 'params': {}}
    m = MARKER_HEAD_RE.match(s)
    if not m:
        return None
    prefix, ty, rest = m.group(1).lower(), m.group(2).lower(), (m.group(3) or '').strip()
    parsed = {'kind': 'transition' if prefix == 'transition' else 'outro', 'type': ty, 'length_s': None, 'params': {}}
    tm = re.match(r'^([0-9]*\.?[0-9]+)\s*s(?:\s+|$)', rest, re.I)
    if tm:
        parsed['length_s'] = float(tm.group(1))
        rest = rest[tm.end():]
    for k, v in PARAM_RE.findall(rest):
        sv = v.strip('"')
        if sv.lower() in ('true', 'false'):
            parsed['params'][k] = sv.lower() == 'true'
            continue
        try:
            parsed['params'][k] = float(sv) if ('.' in sv or 'e' in sv.lower()) else int(sv)
        except ValueError:
            parsed['params'][k] = sv
    return parsed


def add_marker(ed, kind, start_f, end_f, text, color=None, **extra):
    m = {'id': f'm{len(ed["markers"]):03d}', 'kind': kind, 'start_f': int(start_f), 'end_f': int(max(start_f, end_f)),
         'text': str(text), 'color': color or COLORS.get(kind, '#F59E0B')}
    m.update({k: v for k, v in extra.items() if v is not None})
    ed['markers'].append(m)
    return m


# ---------------------------------------------------------------------------------------------- neutral timeline
def aspect_of(width, height):
    import math
    g = math.gcd(int(width), int(height)) or 1
    return int(width) // g, int(height) // g


def new_editor_timeline(name, fps, width=1920, height=1080, duration_f=0):
    fps = int(fps)
    dn, dd = aspect_of(width, height)
    return {
        'format': FORMAT, 'name': name, 'fps': fps,
        'profile': {'width': int(width), 'height': int(height), 'progressive': 1,
                    'sample_aspect_num': 1, 'sample_aspect_den': 1, 'display_aspect_num': dn, 'display_aspect_den': dd},
        'duration_f': int(duration_f), 'duration_s': sec(duration_f, fps),
        'tracks': [{'id': tid, 'name': tid, 'kind': kind, 'role': role, 'clips': []} for tid, kind, role in TRACK_LAYOUT],
        'clips': [], 'markers': [], 'video_lab': None,
    }


def get_track(ed, track_id):
    return next((t for t in ed['tracks'] if t['id'] == track_id), None)


def add_clip(ed, *, track, role, path, in_f, dur_f, start_f=None, media_f=None, label='', scene_id=None,
             transition_out=None, fields=None, params=None):
    """Append a clip to a track of a neutral editor timeline and return it."""
    track_obj = get_track(ed, track)
    if track_obj is None:
        raise KeyError(f'no track {track!r} in the editor timeline')
    dur_f = int(dur_f)
    if start_f is None:
        ends = [c['timeline']['start_f'] + c['timeline']['dur_f'] for c in ed['clips'] if c['track'] == track]
        start_f = max(ends) if ends else 0
    cid = f'c{len(ed["clips"]):04d}'
    src_path = posix(path) if path else None
    media_f = int(media_f) if media_f is not None else int(in_f) + dur_f
    default_label = Path(src_path).name if src_path else role
    clip = {'id': cid, 'track': track, 'role': role, 'scene_id': scene_id,
            'label': label or default_label,
            'source': {'path': src_path, 'in_f': int(in_f), 'dur_f': dur_f, 'media_f': max(media_f, int(in_f) + dur_f)},
            'timeline': {'start_f': int(start_f), 'dur_f': dur_f}}
    if transition_out is not None:
        clip['transition_out'] = transition_out
    if fields:
        clip['fields'] = fields
    if params:
        clip['params'] = params
    ed['clips'].append(clip)
    track_obj['clips'].append(cid)
    return clip


def context_of(ed):
    """The self-contained context embedded in the .mlt and the .editor.json (what compose_from_editor needs)."""
    return {'format': CONTEXT_FORMAT, 'name': ed['name'], 'fps': ed['fps'], 'profile': ed['profile'],
            'tracks': [{'id': t['id'], 'name': t.get('name', t['id']), 'kind': t['kind'], 'role': t.get('role')} for t in ed['tracks']],
            'markers': copy.deepcopy(ed['markers']), 'video_lab': ed.get('video_lab')}


def resolve_overlaps(ed):
    """Audio clips may overlap in time (a whoosh and an impact, a J cut under the previous line). One playlist cannot,
    so the later clip spills onto an extra lane of the same role (A3 -> A3-2 -> ...)."""
    i = 0
    while i < len(ed['tracks']):
        tr = ed['tracks'][i]
        if tr.get('kind') != 'audio':
            i += 1
            continue
        clips = sorted((c for c in ed['clips'] if c['track'] == tr['id']),
                       key=lambda c: (c['timeline']['start_f'], c['timeline']['dur_f']))
        lanes = [[tr['id'], -1]]
        lane_no, inserted = 2, 0
        for c in clips:
            st, df = int(c['timeline']['start_f']), int(c['timeline']['dur_f'])
            for lane in lanes:
                if st >= lane[1]:
                    lane[1] = st + df
                    c['track'] = lane[0]
                    break
            else:
                new_id, new_name = f"{tr['id']}-{lane_no}", f"{tr['name'] or tr['id']}-{lane_no}"
                ed['tracks'].insert(i + 1 + inserted, {'id': new_id, 'name': new_name, 'kind': 'audio',
                                                        'role': tr.get('role'), 'clips': []})
                inserted += 1
                lane_no += 1
                lanes.append([new_id, st + df])
                c['track'] = new_id
        i += 1 + inserted
    by_id = {c['id']: c for c in ed['clips']}
    for t in ed['tracks']:
        t['clips'] = []
    for c in ed['clips']:
        get_track(ed, c['track'])['clips'].append(c['id'])
    for t in ed['tracks']:
        t['clips'].sort(key=lambda cid: (by_id[cid]['timeline']['start_f'], by_id[cid]['timeline']['dur_f']))
    return ed


def _clip_label(scene_id, orig):
    beat = (orig or {}).get('beat')
    return f'{scene_id} · {beat}' if beat else str(scene_id)


# ---------------------------------------------------------------------------------------------- build: join-and-finish
def build_from_join_finish(*, name, scenes_doc, clips, timeline=None, fps=None, anchor='before', bar_lock=None,
                           voice_dir=None, music=None, sfx_dir=None, look=None, captions=None,
                           scenes_file=None, clips_file=None, timeline_file=None,
                           width=1920, height=1080, music_db=-20.0, sfx_db=-9.0):
    """Video-lab composition (scenes.v1 + clips.json [+ timeline.json]) -> editor timeline."""
    fps = int(fps or (timeline or {}).get('fps') or scenes_doc.get('fps') or 30)
    if timeline is None:
        timeline = PT.plan(scenes_doc, clips, fps, anchor, bar_lock)
    fps = int(timeline.get('fps') or fps)
    total_f = int(timeline['total_f'])
    ed = new_editor_timeline(name, fps, width, height, total_f)
    orig_scenes = scenes_doc['scenes']
    orig_by_id = {s['id']: s for s in orig_scenes}

    # V1 picture: one clip per scene at its nominal start (scene k is on screen for [c[k], c[k+1]))
    for s in timeline['scenes']:
        orig = orig_by_id.get(s['id'])
        if orig is None:
            continue
        cm = s['clip']
        path = cm.get('path') or ((clips or {}).get(s['id']) or {}).get('path')
        in_f, dur_f = int(cm['in_f']), int(s['dur_f'])
        media_f = int(cm.get('media_f') or (in_f + dur_f))
        fields = {k2: copy.deepcopy(v) for k2, v in orig.items() if k2 not in ('id', 'duration_s', 'transition')}
        add_clip(ed, track='V1', role='scene', path=path, in_f=in_f, dur_f=dur_f, start_f=int(s['start_f']),
                 media_f=media_f, label=_clip_label(s['id'], orig), scene_id=s['id'],
                 transition_out=copy.deepcopy(orig.get('transition')), fields=fields)

    # Markers: one per boundary, spanning the real blend window (incoming-scene overlap from plan_timeline)
    for b in timeline['boundaries']:
        orig = orig_by_id.get(b['from'], {})
        tr = copy.deepcopy(orig.get('transition') or {'type': b['type'], 'length_s': 0.0})
        if b['hard']:
            ty = b['type'] if b['type'] in T.HARD else 'cut'
            add_marker(ed, 'cut', b['cut_f'], b['cut_f'], 'match cut' if ty == 'match' else 'cut', COLORS['cut'],
                       boundary=b['index'], from_scene=b['from'], to_scene=b['to'], transition={'type': ty, 'length_s': 0.0})
            continue
        tr['type'] = b['type']
        add_marker(ed, 'transition', b['win_start_f'], b['win_end_f'], transition_marker_text('transition', tr),
                   COLORS['transition'], boundary=b['index'], from_scene=b['from'], to_scene=b['to'], transition=tr)
    last = orig_scenes[-1]
    if timeline.get('outro'):
        o = timeline['outro']
        tr = copy.deepcopy(last.get('transition') or {'type': o['type'], 'length_s': o['length_s']})
        add_marker(ed, 'outro', o['start_f'], total_f, transition_marker_text('outro', tr), COLORS['outro'],
                   from_scene=last['id'], transition=tr)
    # A1 voice: one clip per scene that has a voice wav, at the planner's voice start (J and L cuts included)
    voice_ids = []
    if voice_dir and Path(voice_dir).is_dir():
        for s in timeline['scenes']:
            f = Path(voice_dir) / f"{s['id']}.wav"
            if not f.exists():
                continue
            d = wav_duration(f)
            df = max(1, int(round(d * fps))) if d else int(s['dur_f'])
            sf = int(round(float(s['voice']['start_s']) * fps))
            add_clip(ed, track='A1', role='voice', path=str(f), in_f=0, dur_f=df, start_f=sf, media_f=df,
                     label=f"{s['id']} · voice", scene_id=s['id'],
                     params={'lead_s': s['voice']['lead_s'], 'trail_s': s['voice']['trail_s']})
            voice_ids.append(s['id'])

    # A2 music: one bed across the timeline (mix.py loops a shorter file)
    if music and Path(music).exists():
        mf = media_frames(music, fps) or total_f
        add_clip(ed, track='A2', role='music', path=str(music), in_f=0, dur_f=total_f, start_f=0, media_f=mf,
                 label=f"music · {Path(music).stem}", params={'gain_db': float(music_db), 'loop': True})

    # A3 sfx: procedural stems from sfx_cuts.py (sfx_events.json sits next to the stems)
    events_file = Path(sfx_dir) / 'sfx_events.json' if sfx_dir else None
    if events_file and events_file.exists():
        ev = json.loads(events_file.read_text(encoding='utf-8'))
        for e in ev.get('events', []):
            stem = Path(sfx_dir) / e.get('stem', f"sfx_{e.get('kind')}.wav")
            if not stem.exists():
                continue
            sf = max(0, int(round(float(e.get('t_start_s', 0)) * fps)))
            df = min(max(1, int(round(float(e.get('dur_s', 0.5)) * fps))), max(1, total_f - sf))
            mf = media_frames(stem, fps, fallback_s=float(e.get('dur_s', 0.5))) or (sf + df)
            label = f"{e.get('kind', 'sfx')} · {e.get('why', '')}".strip(' ·')
            add_clip(ed, track='A3', role='sfx', path=str(stem), in_f=sf, dur_f=df, start_f=sf, media_f=mf, label=label,
                     params={'kind': e.get('kind'), 'gain_db': float(e.get('gain_db', sfx_db)),
                             'why': e.get('why', ''), 't_cut_s': e.get('t_cut_s')})

    ed['video_lab'] = {
        'kind': 'join-and-finish', 'name': name,
        'scenes_file': posix(scenes_file), 'clips_file': posix(clips_file), 'timeline_file': posix(timeline_file),
        'voice_dir': posix(voice_dir) if voice_dir else None, 'music': posix(music) if music else None,
        'look': posix(look) if look else None, 'sfx_dir': posix(sfx_dir) if sfx_dir else None, 'captions': captions,
        'music_db': float(music_db), 'sfx_db': float(sfx_db), 'voice_ids': voice_ids,
        'scenes_doc': copy.deepcopy(scenes_doc), 'clips': copy.deepcopy(clips or {}),
    }
    resolve_overlaps(ed)
    return ed


# ---------------------------------------------------------------------------------------------- build: sample timeline
def build_from_sample_timeline(*, name, tl, video_path=None, voice_over_dir=None, music_dir=None, sfx_dir=None,
                               look=None, width=1920, height=1080, music_db=-17.0, sfx_db=-10.0,
                               timeline_file=None, sample_spec=None):
    """Phase-2 sample timeline.json (samples/run.py) -> editor timeline: the rendered sample as one V1 clip,
    its voice lines, music cues and sfx hits on the audio tracks, events as note markers."""
    fps = int(tl.get('fps') or 30)
    total_f = int(tl.get('frames') or round(float(tl.get('duration', 0)) * fps))
    ed = new_editor_timeline(name, fps, width, height, total_f)
    slugname = tl.get('slug') or name
    scenes = tl.get('scenes') or []
    first_scene_id = (scenes[0].get('id') if scenes else None) or tl.get('sid') or name

    if video_path and Path(video_path).exists():
        info = probe_media(video_path, fps)
        mf = (info['media_f'] if info else None) or total_f
        add_clip(ed, track='V1', role='scene', path=str(video_path), in_f=0, dur_f=min(total_f, mf), start_f=0,
                 media_f=mf, label=slugname, scene_id=first_scene_id,
                 transition_out={'type': 'cut', 'length_s': 0.0})

    voice_ids = []
    for sc in scenes:
        wav = sc.get('wav')
        if not wav and voice_over_dir:
            wav = str(Path(voice_over_dir) / f"{sc['id']}.wav")
        if not wav or not Path(wav).exists():
            continue
        in_f = max(0, int(round(float(sc.get('src_from', 0)) * fps)))
        dur_f = max(1, int(round((float(sc.get('src_to', tl.get('duration', 0))) - float(sc.get('src_from', 0))) * fps)))
        start_f = max(0, int(round(float(sc.get('offset', 0)) * fps)))
        mf = media_frames(wav, fps) or (in_f + dur_f)
        add_clip(ed, track='A1', role='voice', path=str(wav), in_f=in_f, dur_f=dur_f, start_f=start_f, media_f=mf,
                 label=f"{sc['id']} · voice", scene_id=sc['id'],
                 params={'lead_s': 0.0, 'trail_s': 0.0, 'src_from': sc.get('src_from'), 'src_to': sc.get('src_to')})
        voice_ids.append(sc['id'])

    for mu in tl.get('music', []):
        cue = mu.get('cue', 'music')
        p = Path(music_dir) / f'{cue}.wav' if music_dir else None
        if not p or not p.exists():
            continue
        start_f = max(0, int(round(float(mu.get('from', 0)) * fps)))
        end_f = max(start_f + 1, int(round(float(mu.get('to', tl.get('duration', 0))) * fps)))
        in_f = int(round(0.6 * fps))            # samples/run.py skips the generator's own 0.6 s fade-in
        mf = media_frames(p, fps) or (in_f + end_f - start_f)
        add_clip(ed, track='A2', role='music', path=str(p), in_f=in_f, dur_f=end_f - start_f, start_f=start_f,
                 media_f=mf, label=f"music · {cue}", params={'cue': cue, 'gain_db': float(music_db)})

    for x in tl.get('sfx', []):
        p = Path(sfx_dir) / f"{x['name']}.wav" if sfx_dir else None
        if not p or not p.exists():
            continue
        start_f = max(0, int(round(float(x.get('t', 0)) * fps)))
        mf = media_frames(p, fps) or 1
        dur_f = min(mf, max(1, total_f - start_f))
        add_clip(ed, track='A3', role='sfx', path=str(p), in_f=0, dur_f=dur_f, start_f=start_f, media_f=mf,
                 label=f"{x['name']} · sfx",
                 params={'kind': x['name'], 'gain_db': float(sfx_db) + float(x.get('db', 0) or 0)})

    for sc in scenes:
        f = max(0, int(round(float(sc.get('offset', 0)) * fps)))
        add_marker(ed, 'scene', f, f, f"scene {sc['id']}", COLORS['scene'], scene_id=sc['id'])
    for k, t in (tl.get('events') or {}).items():
        f = max(0, int(round(float(t) * fps)))
        add_marker(ed, 'note', f, f, f'event {k}', COLORS['note'], event=k)

    ed['video_lab'] = {
        'kind': 'sample', 'name': name, 'timeline_file': posix(timeline_file), 'video': posix(video_path),
        'voice_dir': posix(voice_over_dir) if voice_over_dir else None,
        'music_dir': posix(music_dir) if music_dir else None, 'sfx_dir': posix(sfx_dir) if sfx_dir else None,
        'look': posix(look) if look else None, 'music_db': float(music_db), 'sfx_db': float(sfx_db),
        'voice_ids': voice_ids,
        'sample': {'timeline': copy.deepcopy(tl), 'spec': copy.deepcopy(sample_spec) if sample_spec else None},
    }
    resolve_overlaps(ed)
    return ed


# ---------------------------------------------------------------------------------------------- Shotcut / MLT XML writer
def _sub(parent, tag, text=None, **attrs):
    el = ET.SubElement(parent, tag, {k: str(v) for k, v in attrs.items() if v is not None})
    if text is not None:
        el.text = str(text)
    return el


def _prop(parent, name, value):
    if value is None:
        return None
    return _sub(parent, 'property', value, name=name)


def encode_context(context):
    raw = json.dumps(context, separators=(',', ':'), ensure_ascii=True).encode('utf-8')
    return base64.b64encode(zlib.compress(raw, 9)).decode('ascii')


def decode_context(text):
    raw = zlib.decompress(base64.b64decode(str(text).strip()))
    return json.loads(raw.decode('utf-8'))


def _stream_indexes(path):
    """(video_index, audio_index) for a media file: ffprobe when the file exists, else by extension."""
    if path and Path(path).exists():
        info = probe_media(path, 30)
        if info:
            return info['video_index'], info['audio_index']
    ext = Path(path or '').suffix.lower()
    if ext in ('.wav', '.mp3', '.flac', '.ogg', '.m4a', '.aac'):
        return -1, 0
    return 0, 1


def project_note(ed):
    return ('Video-lab editor timeline (' + str(ed.get('name', '')) + '). '
            'Tracks: V1 picture (one clip per scene), V2 overlay (add new scenes/assets here or on V1), '
            'A1 voice, A2 music, A3 sfx. Markers on the timeline carry the transitions: edit a marker text such as '
            '"transition whip 0.4s direction=right", "transition fade 0.6s", "cut" or "outro fadeblack 1.0s". '
            'Save the project, then translate it back with: python -I tools/editor_import.py --project <this file> --out <dir>.')


def to_mlt(ed):
    """editor_timeline.v1 -> Shotcut project XML (MLT XML, chain-based, with shotcut: markers and tractor transitions)."""
    fps = int(ed['fps'])
    prof = ed.get('profile') or {}
    w, h = int(prof.get('width', 1920)), int(prof.get('height', 1080))
    dur_f = max(1, int(ed.get('duration_f') or 0))
    root = ET.Element('mlt', {'LC_NUMERIC': 'en_US.UTF-8', 'version': MLT_VERSION, 'title': SHOTCUT_TITLE,
                              'producer': 'main_bin'})
    _sub(root, 'profile', None, description=f'{w}x{h} {fps} fps', width=w, height=h, progressive=int(prof.get('progressive', 1)),
         sample_aspect_num=int(prof.get('sample_aspect_num', 1)), sample_aspect_den=int(prof.get('sample_aspect_den', 1)),
         display_aspect_num=int(prof.get('display_aspect_num', 16)), display_aspect_den=int(prof.get('display_aspect_den', 9)),
         frame_rate_num=fps, frame_rate_den=1, colorspace='709')

    clips = list(ed.get('clips', []))
    chain_of = {}
    for i, c in enumerate(clips):
        cid = f'chain{i}'
        src = c['source']
        media_f = max(1, int(src.get('media_f') or (int(src['in_f']) + int(src['dur_f']))))
        ch = _sub(root, 'chain', None, id=cid, out=time_clock(media_f - 1, fps))
        vi, ai = _stream_indexes(src.get('path'))
        _prop(ch, 'length', media_f)
        _prop(ch, 'eof', 'pause')
        _prop(ch, 'resource', src.get('path'))
        _prop(ch, 'mlt_service', 'avformat-novalidate')
        _prop(ch, 'seekable', 1)
        _prop(ch, 'audio_index', ai)
        _prop(ch, 'video_index', vi)
        _prop(ch, 'mute_on_pause', 0)
        _prop(ch, 'shotcut:caption', c.get('label') or Path(src.get('path') or '').name or c.get('role'))
        _prop(ch, 'shotcut:detail', src.get('path'))
        _prop(ch, 'shotcut:skipConvert', 1)
        _prop(ch, 'videolab:clip_id', c.get('id'))
        _prop(ch, 'videolab:role', c.get('role'))
        _prop(ch, 'videolab:scene_id', c.get('scene_id'))
        if (c.get('params') or {}).get('gain_db') is not None:
            _prop(ch, 'videolab:gain_db', c['params']['gain_db'])
        chain_of[c['id']] = (cid, media_f)

    # main_bin (Playlist panel): one entry per distinct media file
    bin_pl = _sub(root, 'playlist', None, id='main_bin')
    _prop(bin_pl, 'xml_retain', 1)
    seen_paths = set()
    for c in clips:
        p = c['source'].get('path')
        if p in seen_paths:
            continue
        seen_paths.add(p)
        cid, media_f = chain_of[c['id']]
        _sub(bin_pl, 'entry', None, producer=cid, **{'in': time_clock(0, fps), 'out': time_clock(media_f - 1, fps)})

    # background: black of the full project length
    black = _sub(root, 'producer', None, id='black', **{'in': time_clock(0, fps), 'out': time_clock(dur_f - 1, fps)})
    _prop(black, 'length', dur_f)
    _prop(black, 'eof', 'pause')
    _prop(black, 'resource', 'black')
    _prop(black, 'aspect_ratio', 1)
    _prop(black, 'mlt_service', 'color')
    _prop(black, 'mlt_image_format', 'rgba')
    _prop(black, 'set.test_audio', 0)
    bg = _sub(root, 'playlist', None, id='background')
    _sub(bg, 'entry', None, producer='black', **{'in': time_clock(0, fps), 'out': time_clock(dur_f - 1, fps)})

    tracks = list(ed.get('tracks', []))
    for ti, tr in enumerate(tracks):
        pl = _sub(root, 'playlist', None, id=f'playlist{ti}')
        if tr['kind'] == 'audio':
            _prop(pl, 'shotcut:audio', 1)
            _prop(pl, 'hide', 1)
        else:
            _prop(pl, 'shotcut:video', 1)
            _prop(pl, 'hide', 2)
        _prop(pl, 'shotcut:name', tr.get('name') or tr['id'])
        items = sorted((c for c in clips if c['track'] == tr['id']), key=lambda c: c['timeline']['start_f'])
        cursor = 0
        for c in items:
            st, df = int(c['timeline']['start_f']), max(1, int(c['timeline']['dur_f']))
            if st > cursor:
                _sub(pl, 'blank', None, length=time_clock(st - cursor, fps))
            cid, _ = chain_of[c['id']]
            in_f = int(c['source']['in_f'])
            _sub(pl, 'entry', None, producer=cid, **{'in': time_clock(in_f, fps), 'out': time_clock(in_f + df - 1, fps)})
            cursor = st + df
        if not items:
            _sub(pl, 'blank', None, length=time_clock(dur_f, fps))
    # tractor: tracks, mix + qtblend transitions, markers and the embedded video-lab context
    tractor = _sub(root, 'tractor', None, id='tractor0', title=SHOTCUT_TITLE, global_feed='1',
                   **{'in': time_clock(0, fps), 'out': time_clock(dur_f - 1, fps)})
    _prop(tractor, 'shotcut', 1)
    _prop(tractor, 'shotcut:projectAudioChannels', 2)
    _prop(tractor, 'shotcut:scaleFactor', 2)
    _prop(tractor, 'shotcut:trackHeight', 56)
    _prop(tractor, 'shotcut:projectNote', project_note(ed))
    _prop(tractor, 'videolab:format', FORMAT)
    # Shotcut keeps only properties whose name starts with "shotcut" on the tractor when it saves a project,
    # so the embedded video-lab context lives in a shotcut:* property (from_mlt also reads the legacy name).
    _prop(tractor, 'shotcut:videolab_project', encode_context(context_of(ed)))
    _sub(tractor, 'track', None, producer='background')
    for ti, tr in enumerate(tracks):
        _sub(tractor, 'track', None, producer=f'playlist{ti}', hide='video' if tr['kind'] == 'audio' else 'audio')
    tn = 0
    for ti, tr in enumerate(tracks):
        mlt_track = ti + 1
        t = _sub(tractor, 'transition', None, id=f'transition{tn}'); tn += 1
        _prop(t, 'a_track', 0); _prop(t, 'b_track', mlt_track); _prop(t, 'mlt_service', 'mix')
        _prop(t, 'always_active', 1); _prop(t, 'sum', 1)
    video_indexes = [ti + 1 for ti, tr in enumerate(tracks) if tr['kind'] == 'video']
    bottom = video_indexes[0] if video_indexes else 1
    for mlt_track in video_indexes:
        if mlt_track == bottom:
            continue
        t = _sub(tractor, 'transition', None, id=f'transition{tn}'); tn += 1
        _prop(t, 'a_track', bottom); _prop(t, 'b_track', mlt_track); _prop(t, 'mlt_service', 'qtblend')
        _prop(t, 'threads', 0)
    markers = ed.get('markers') or []
    if markers:
        mp = _sub(tractor, 'properties', None, name='shotcut:markers')
        for i, m in enumerate(markers):
            one = _sub(mp, 'properties', None, name=str(i))
            _prop(one, 'text', m.get('text', ''))
            _prop(one, 'start', time_clock(int(m.get('start_f', 0)), fps))
            end_f = int(m.get('end_f', m.get('start_f', 0)))
            _prop(one, 'end', time_clock(end_f - 1 if end_f > int(m.get('start_f', 0)) else end_f, fps))
            _prop(one, 'color', m.get('color') or COLORS.get(m.get('kind'), '#F59E0B'))
    ET.indent(root, space='  ')
    body = ET.tostring(root, encoding='unicode')
    return '<?xml version="1.0" standalone="no"?>\n' + body + '\n'


# ---------------------------------------------------------------------------------------------- MLT XML reader (what the editor saved)
def from_mlt(xml_text, base_dir=None):
    """Shotcut / MLT XML -> editor_timeline.v1 holding what the editor saved: tracks, clips (in/out), markers, context."""
    root = ET.fromstring(xml_text)
    prof = root.find('profile')
    fps, width, height = 30, 1920, 1080
    if prof is not None:
        a = prof.attrib
        try:
            fps = max(1, int(round(float(a.get('frame_rate_num', 30)) / (float(a.get('frame_rate_den', 1)) or 1.0))))
        except ValueError:
            fps = 30
        width, height = int(a.get('width', width)), int(a.get('height', height))

    services, playlists, tractors = {}, {}, []
    for child in root:
        tag = child.tag
        if tag in ('chain', 'producer'):
            sid = child.attrib.get('id')
            props = {p.attrib.get('name'): (p.text or '') for p in child.findall('property')}
            services[sid] = {'tag': tag, 'id': sid, 'props': props, 'out_f': parse_time(child.attrib.get('out'), fps)}
        elif tag == 'playlist':
            props, items = {}, []
            for sub in child:
                if sub.tag == 'property':
                    props[sub.attrib.get('name')] = sub.text or ''
                elif sub.tag == 'entry':
                    items.append(['entry', sub.attrib.get('producer'), parse_time(sub.attrib.get('in'), fps),
                                  parse_time(sub.attrib.get('out'), fps)])
                elif sub.tag == 'blank':
                    items.append(['blank', max(1, parse_time(sub.attrib.get('length'), fps) or 1)])
            playlists[child.attrib.get('id')] = {'id': child.attrib.get('id'), 'props': props, 'items': items}
        elif tag == 'tractor':
            tractors.append(child)

    warnings = []
    if not tractors:
        raise ValueError('not a Shotcut timeline: no <tractor> element in the MLT XML')
    tractor = tractors[-1]
    tprops = {p.attrib.get('name'): (p.text or '') for p in tractor.findall('property')}
    context = None
    ctx_raw = tprops.get('shotcut:videolab_project') or tprops.get('videolab:project')
    if ctx_raw:
        try:
            context = decode_context(ctx_raw)
        except Exception as exc:                                    # corrupt or edited by hand
            warnings.append(f'shotcut:videolab_project could not be decoded: {exc}')
    ctx_tracks = {t.get('name'): t for t in ((context or {}).get('tracks') or [])}

    ed = {'format': FORMAT, 'name': (context or {}).get('name', 'project'), 'fps': fps,
          'profile': {'width': width, 'height': height, 'progressive': 1, 'sample_aspect_num': 1, 'sample_aspect_den': 1,
                      'display_aspect_num': aspect_of(width, height)[0], 'display_aspect_den': aspect_of(width, height)[1]},
          'tracks': [], 'clips': [], 'markers': [], 'context': context, 'warnings': warnings}

    track_refs = []
    for tr in tractor.findall('track'):
        pid = tr.attrib.get('producer')
        if pid in ('background', 'main_bin', 'main bin'):
            continue
        pl = playlists.get(pid)
        if pl is None:
            continue
        p = pl['props']
        name = p.get('shotcut:name') or pid
        hide = tr.attrib.get('hide')
        if p.get('shotcut:audio') == '1':
            kind = 'audio'
        elif p.get('shotcut:video') == '1':
            kind = 'video'
        elif hide == 'video':
            kind = 'audio'
        else:
            kind = 'video'
        track_refs.append((pid, name, kind, pl))
    used_ids = set()
    for pid, name, kind, pl in track_refs:
        tid = name if name not in used_ids else f'{name}_{pid}'
        used_ids.add(tid)
        ct = ctx_tracks.get(name) or ctx_tracks.get(tid) or {}
        role = ct.get('role')
        if role is None and kind == 'video':
            role = 'picture' if not any(t['kind'] == 'video' for t in ed['tracks']) else 'overlay'
        ed['tracks'].append({'id': tid, 'name': name, 'mlt_id': pid, 'kind': kind, 'role': role, 'clips': []})
        track = ed['tracks'][-1]
        cursor = 0
        for it in pl['items']:
            if it[0] == 'blank':
                cursor += int(it[1])
                continue
            _, prod_id, in_f, out_f = it
            svc = services.get(prod_id)
            if svc is None:
                warnings.append(f'track {tid}: entry producer {prod_id} is not defined')
                cursor += 1
                continue
            props = svc['props']
            resource = props.get('resource') or ''
            if props.get('mlt_service') == 'timewarp' and re.match(r'^[0-9.]+:', resource):
                sp, resource = resource.split(':', 1)
                warnings.append(f'track {tid}: {Path(resource).name} has speed {sp}; speed changes are not translated')
            if resource and not re.match(r'^([A-Za-z]:[\\/]|/|\\\\|[A-Za-z]+:)', resource) and base_dir:
                resource = str(Path(base_dir) / resource)
            media_f = parse_time(props.get('length'), fps)
            if media_f is None and svc.get('out_f') is not None:
                media_f = int(svc['out_f']) + 1
            if in_f is None:
                in_f = 0
            if out_f is None:
                out_f = int(in_f) + int(media_f or 1) - 1
            dur_f = max(1, int(out_f) - int(in_f) + 1)
            media_f = max(int(media_f or 0), int(in_f) + dur_f)
            cid = f'c{len(ed["clips"]):04d}'
            clip = {'id': cid, 'track': tid, 'role': props.get('videolab:role') or role or 'audio',
                    'scene_id': props.get('videolab:scene_id') or None,
                    'label': props.get('shotcut:caption') or Path(resource).name or prod_id,
                    'source': {'path': resource, 'in_f': int(in_f), 'dur_f': dur_f, 'media_f': media_f},
                    'timeline': {'start_f': cursor, 'dur_f': dur_f},
                    'producer_id': prod_id, 'props': {}}
            if props.get('videolab:gain_db') not in (None, ''):
                try:
                    clip['props']['gain_db'] = float(props['videolab:gain_db'])
                except ValueError:
                    pass
            if props.get('videolab:clip_id'):
                clip['props']['clip_id'] = props['videolab:clip_id']
            ed['clips'].append(clip)
            track['clips'].append(cid)
            cursor += dur_f

    mp = next((c for c in tractor if c.tag == 'properties' and c.attrib.get('name') == 'shotcut:markers'), None)
    if mp is not None:
        for one in mp.findall('properties'):
            d = {p.attrib.get('name'): (p.text or '') for p in one.findall('property')}
            st = int(parse_time(d.get('start'), fps) or 0)
            en = parse_time(d.get('end'), fps)
            end_f = int(en) + 1 if (en is not None and int(en) > st) else st
            text = d.get('text', '')
            parsed = parse_marker_text(text)
            m = {'id': f'm{len(ed["markers"]):03d}', 'kind': parsed['kind'] if parsed else 'note',
                 'start_f': st, 'end_f': end_f, 'text': text, 'color': d.get('color') or '#F59E0B'}
            if parsed:
                m['parsed'] = parsed
            ed['markers'].append(m)

    tf = parse_time(tractor.attrib.get('out'), fps)
    dur_f = (int(tf) + 1) if tf is not None else 0
    ends = [c['timeline']['start_f'] + c['timeline']['dur_f'] for c in ed['clips']]
    dur_f = max(1, dur_f, max(ends) if ends else 0)
    ed['duration_f'] = dur_f
    ed['duration_s'] = sec(dur_f, fps)
    return ed


# ---------------------------------------------------------------------------------------------- compose: editor -> video-lab
def transition_from_marker(marker, fps):
    """Marker (type/cut/outro) -> a scenes.v1 transition dict. Text wins; a range marker's width is the fallback length."""
    p = marker.get('parsed') or parse_marker_text(marker.get('text'))
    if not p or p.get('kind') not in ('transition', 'cut', 'outro'):
        return None
    ty = p.get('type')
    if ty not in T.TYPES:
        return None
    if ty in T.HARD:
        return {'type': ty, 'length_s': 0.0}
    ln = p.get('length_s')
    if ln is None:
        span = int(marker.get('end_f', 0)) - int(marker.get('start_f', 0))
        ln = span / float(fps) if span > 0 else T.TYPES[ty]['default_length_s']
    tr = {'type': ty, 'length_s': round(min(3.0, max(0.0, float(ln))), 3)}
    for k, v in (p.get('params') or {}).items():
        if k == 'anchor':
            if v in ('before', 'center', 'after'):
                tr[k] = v
        elif k == 'direction':
            if v in ('left', 'right', 'up', 'down'):
                tr[k] = v
        elif k == 'color':
            if re.fullmatch(r'#[0-9A-Fa-f]{6}', str(v)):
                tr[k] = str(v)
        elif k in ('push', 'amount', 'seed'):
            try:
                tr[k] = float(v)
            except (TypeError, ValueError):
                pass
        elif k == 'note':
            tr[k] = str(v)
    return tr


def _audio_entry(clip, role, fps, default_gain=0.0, scene_id=None):
    props = clip.get('props') or {}
    gain = props.get('gain_db')
    return {'track': clip.get('track'), 'role': role, 'scene_id': scene_id, 'path': clip['source'].get('path'),
            'start_s': round(int(clip['timeline']['start_f']) / fps, 6),
            'in_s': round(int(clip['source']['in_f']) / fps, 6),
            'dur_s': round(int(clip['timeline']['dur_f']) / fps, 6),
            'gain_db': float(gain if gain is not None else default_gain), 'label': clip.get('label') or ''}


def _norm_path(p):
    return str(p or '').replace('\\', '/').lower()


def _mmss(seconds):
    m, s = divmod(float(seconds), 60.0)
    return f'{int(m)}:{s:04.1f}'


def compose_from_editor(parsed, context=None):
    """Edited editor timeline (from_mlt) + video-lab context -> {scenes_doc, clips, composition, report}."""
    context = context or parsed.get('context')
    if not context or not context.get('video_lab'):
        raise ValueError('no video-lab context in the project: use an .mlt written by editor_export.py, or pass --editor name.editor.json')
    vl = context['video_lab'] or {}
    fps = int(parsed.get('fps') or context.get('fps') or 30)
    name = context.get('name') or parsed.get('name') or 'project'
    orig_doc = copy.deepcopy(vl.get('scenes_doc') or {})
    orig_scenes = orig_doc.get('scenes') or []
    orig_by_id = {s['id']: s for s in orig_scenes}
    orig_clips = copy.deepcopy(vl.get('clips') or {})
    warnings = list(parsed.get('warnings') or [])
    report = {'name': name, 'fps': fps,
              'scenes': {'kept': [], 'trimmed': [], 'reordered': False, 'removed': [], 'added': []},
              'transitions': {'changed': [], 'unmatched_markers': []},
              'voice': {'moved': [], 'changed': [], 'removed': [], 'files': 0},
              'audio_clips': [], 'gaps_closed_s': 0.0, 'overlays_ignored': [], 'warnings': warnings}

    ctx_tracks = {t.get('name'): t for t in (context.get('tracks') or [])}
    tracks_by_role = {}
    for t in parsed.get('tracks') or []:
        if not t.get('role'):
            t['role'] = (ctx_tracks.get(t.get('name')) or {}).get('role')
        if t.get('role'):
            tracks_by_role.setdefault(t['role'], []).append(t)

    def clips_of(track):
        ids = set(track.get('clips') or [])
        rows = [c for c in parsed.get('clips', []) if c['id'] in ids]
        return sorted(rows, key=lambda c: (c['timeline']['start_f'], c['timeline']['dur_f']))

    picture_tracks = tracks_by_role.get('picture') or [t for t in parsed.get('tracks', []) if t['kind'] == 'video'][:1]
    pic_entries = []
    for t in picture_tracks:
        pic_entries += clips_of(t)
    pic_entries.sort(key=lambda c: (c['timeline']['start_f'], c['timeline']['dur_f']))
    if not pic_entries:
        raise ValueError('the picture track (V1) is empty: nothing to translate back')

    used_ids, scenes, clips_out, meta = set(), [], {}, []
    cursor = 0
    for e in pic_entries:
        st, df = int(e['timeline']['start_f']), max(1, int(e['timeline']['dur_f']))
        path = e['source'].get('path')
        hint = e.get('scene_id')
        sid = None
        if hint and hint not in used_ids:
            sid = hint
        else:
            for cand in orig_scenes:                       # same source file, first unused original scene
                if cand['id'] in used_ids:
                    continue
                cm = orig_clips.get(cand['id'])
                cand_path = cm.get('path') if isinstance(cm, dict) else None
                if cand_path and path and _norm_path(cand_path) == _norm_path(path):
                    sid = cand['id']
                    break
        if sid is None:
            lab = (e.get('label') or Path(path or '').stem or 'clip').strip()
            first = re.split(r'[ ·]', lab)[0] if lab else 'clip'
            base = slug(first or lab or 'clip')
            sid = base
            n = 2
            while sid in used_ids or sid in orig_by_id:
                sid = f'{base}_{n}'
                n += 1
            report['scenes']['added'].append(sid)
        elif sid not in orig_by_id:
            report['scenes']['added'].append(sid)
        used_ids.add(sid)
        orig = orig_by_id.get(sid)
        scene = {'id': sid}
        if orig:
            for k2, v in orig.items():
                if k2 not in ('id', 'duration_s', 'transition'):
                    scene[k2] = copy.deepcopy(v)
            old_dur = float(orig.get('duration_s') or 0)
            new_dur = round(df / fps, 6)
            if abs(old_dur - new_dur) > 0.5 / fps:
                report['scenes']['trimmed'].append({'id': sid, 'old_s': old_dur, 'new_s': new_dur})
        else:
            beat = e.get('label') or ''
            if beat and beat != 'clip':
                scene['beat'] = beat
        scene['duration_s'] = round(df / fps, 6)
        scene['transition'] = {'type': 'cut', 'length_s': 0.0}
        scenes.append(scene)
        media_f = max(int(e['source'].get('media_f') or 0), int(e['source']['in_f']) + df)
        clips_out[sid] = {'path': path, 'in_s': round(int(e['source']['in_f']) / fps, 6),
                          'dur_s': round(df / fps, 6), 'media_dur_s': round(media_f / fps, 6)}
        meta.append({'entry': e, 'sid': sid, 'start_actual_f': st})
        gap = st - cursor
        if gap > 0:
            report['gaps_closed_s'] = round(report['gaps_closed_s'] + gap / fps, 3)
            warnings.append(f'gap of {gap} frame(s) before {sid} closed: a scene list is contiguous')
        cursor = max(cursor, st) + df
    closed_starts, cur = {}, 0
    for sc in scenes:
        closed_starts[sc['id']] = cur
        cur += int(round(float(sc['duration_s']) * fps))
    new_total_f = cur
    for sc in scenes:
        st_s = round(closed_starts[sc['id']] / fps, 3)
        if 'start_s' in sc:
            sc['start_s'] = st_s
        if 'start' in sc:
            sc['start'] = _mmss(st_s)

    orig_order = [s['id'] for s in orig_scenes]
    new_order = [s['id'] for s in scenes]
    common = [x for x in new_order if x in orig_order]
    report['scenes']['reordered'] = common != [x for x in orig_order if x in common]
    report['scenes']['removed'] = [x for x in orig_order if x not in used_ids]
    report['scenes']['kept'] = [x for x in new_order if x in orig_by_id]

    # --- transitions come from the markers nearest to each boundary (text first, range width as fallback length)
    cands = []
    for m in parsed.get('markers') or []:
        p = m.get('parsed') or parse_marker_text(m.get('text'))
        if p and p.get('kind') in ('transition', 'cut'):
            cands.append(m)
    # An editor leaves markers where they were when clips move. A marker the export wrote and nobody touched (same
    # text, same frames) still belongs to the two scenes it was made for, wherever those scenes went: it is pinned to
    # that pair. Only moved, edited or new markers are matched by time.
    exported = {}
    for m in (context.get('markers') or []):
        if m.get('from_scene') and m.get('kind') in ('transition', 'cut'):
            exported[(m.get('text'), int(m.get('start_f', 0)), int(m.get('end_f', 0)))] = m
    pinned = {}
    for m in cands:
        e = exported.get((m.get('text'), int(m['start_f']), int(m['end_f'])))
        if e:
            pinned[m['id']] = (e['from_scene'], e.get('to_scene'))
    used_markers = set()
    for k in range(len(scenes) - 1):
        a, b = scenes[k], scenes[k + 1]
        actual_cut = meta[k + 1]['start_actual_f']
        tol = max(fps, int(0.5 * min(int(round(a['duration_s'] * fps)), int(round(b['duration_s'] * fps)))))
        best, best_d = None, None
        for m in cands:                                   # 0. the editor's own transition at this cut (FilmCraft)
            if m['id'] in used_markers or not m.get('from_editor'):
                continue
            d = abs((int(m['start_f']) + int(m['end_f'])) / 2.0 - actual_cut)
            if d <= tol and (best_d is None or d < best_d):
                best, best_d = m, d
        if best is not None:
            for m in cands:                               # the exported marker it replaces is used up, not unmatched
                if m['id'] not in used_markers and pinned.get(m['id']) == (a['id'], b['id']):
                    used_markers.add(m['id'])
        for m in cands if best is None else []:          # 1. the untouched marker made for this very pair
            if m['id'] not in used_markers and pinned.get(m['id']) == (a['id'], b['id']):
                best = m
                break
        for m in cands if best is None else []:          # 2. a moved, edited or new marker near the cut
            if m['id'] in used_markers or m['id'] in pinned:
                continue
            center = (int(m['start_f']) + int(m['end_f'])) / 2.0
            d = abs(center - actual_cut)
            if d <= tol and (best_d is None or d < best_d):
                best, best_d = m, d
        for m in cands if best is None else []:          # 3. a's own way out, if the scene after it changed
            pr = pinned.get(m['id'])
            if m['id'] not in used_markers and pr and pr[0] == a['id']:
                best = m
                break
        new_tr = transition_from_marker(best, fps) if best else None
        if best:
            used_markers.add(best['id'])
            if new_tr is None:
                warnings.append(f"marker {best.get('text')!r} at {best['start_f'] / fps:.2f}s is not a known transition; "
                                f"{a['id']} -> {b['id']} stays a cut")
        if new_tr is None:
            new_tr = {'type': 'cut', 'length_s': 0.0}
        if new_tr['type'] not in T.HARD and float(new_tr.get('length_s') or 0) <= 0:
            new_tr['length_s'] = T.TYPES[new_tr['type']]['default_length_s']
            warnings.append(f"{a['id']}: {new_tr['type']} had no length; using {new_tr['length_s']}s")
        old_tr = copy.deepcopy(orig_by_id.get(a['id'], {}).get('transition') or {'type': 'cut', 'length_s': 0.0})
        if (old_tr.get('type') != new_tr.get('type')
                or abs(float(old_tr.get('length_s', 0) or 0) - float(new_tr.get('length_s', 0) or 0)) > 1e-6
                or {k2: v for k2, v in old_tr.items() if k2 not in ('type', 'length_s')}
                != {k2: v for k2, v in new_tr.items() if k2 not in ('type', 'length_s')}):
            report['transitions']['changed'].append({'from': a['id'], 'to': b['id'], 'old': old_tr, 'new': new_tr})
        a['transition'] = new_tr
        if a.get('continues_into_next'):
            if new_tr['type'] not in T.HARD:
                a.pop('continues_into_next', None)
                warnings.append(f"{a['id']}: continues_into_next removed: the join is now {new_tr['type']!r}, not a hard join")
            else:
                a['continues_into_next'] = True

    last = scenes[-1]
    outro_markers = [m for m in (parsed.get('markers') or [])
                     if ((m.get('parsed') or parse_marker_text(m.get('text')) or {}).get('kind') == 'outro')]
    outro_tr = None
    if outro_markers:
        own = [m for m in outro_markers if m.get('from_editor')]     # the editor's own transition after the last scene wins
        for m in outro_markers if own else []:
            if not m.get('from_editor'):
                used_markers.add(m['id'])
        pick = min(own or outro_markers, key=lambda m: abs(int(m['start_f']) - (new_total_f - int(round(last['duration_s'] * fps)))))
        outro_tr = transition_from_marker(pick, fps)
        used_markers.add(pick['id'])
    if outro_tr is None and last['id'] in orig_by_id:
        old_last = orig_by_id[last['id']].get('transition') or {'type': 'cut', 'length_s': 0.0}
        if old_last.get('type') not in T.HARD and float(old_last.get('length_s') or 0) > 0:
            outro_tr = copy.deepcopy(old_last)
    if outro_tr is None:
        outro_tr = {'type': 'cut', 'length_s': 0.0}
    old_last_tr = copy.deepcopy(orig_by_id.get(last['id'], {}).get('transition') or {'type': 'cut', 'length_s': 0.0})
    if (old_last_tr.get('type') != outro_tr.get('type')
            or abs(float(old_last_tr.get('length_s', 0) or 0) - float(outro_tr.get('length_s', 0) or 0)) > 1e-6):
        report['transitions']['changed'].append({'from': last['id'], 'to': None, 'old': old_last_tr, 'new': outro_tr})
    last['transition'] = outro_tr
    last.pop('continues_into_next', None)          # schema: continues_into_next on the last scene is an error
    for m in parsed.get('markers') or []:
        if m['id'] not in used_markers:
            p = m.get('parsed') or parse_marker_text(m.get('text'))
            if p and p.get('kind') in ('transition', 'cut', 'outro'):
                report['transitions']['unmatched_markers'].append({'text': m.get('text'), 'at_s': round(int(m['start_f']) / fps, 3)})
    # --- A1 voice clips: lead (J cut), trail (L cut), trims, replaced or removed lines
    scene_by_id = {s['id']: s for s in scenes}
    scene_ends_f = {sid: closed_starts[sid] + int(round(float(scene_by_id[sid]['duration_s']) * fps)) for sid in scene_by_id}
    voice_entries = []
    for t in tracks_by_role.get('voice') or []:
        voice_entries += clips_of(t)
    voice_entries.sort(key=lambda c: c['timeline']['start_f'])
    voice_files, voice_trims, voice_present, sfx_clips = {}, {}, set(), []
    voice_delays = {}
    for e in voice_entries:
        path = e['source'].get('path')
        sid = e.get('scene_id') if e.get('scene_id') in scene_by_id else None
        if sid is None and path:
            stem = Path(path).stem
            for cand in scenes:
                if cand['id'] not in voice_present and (stem == cand['id'] or stem.startswith(cand['id'] + '_')):
                    sid = cand['id']
                    break
        if sid is None or sid in voice_present:
            sfx_clips.append(_audio_entry(e, 'voice', fps, default_gain=0.0, scene_id=sid))
            continue
        voice_present.add(sid)
        voice_files[sid] = path
        sc = scene_by_id[sid]
        v_start, v_dur = int(e['timeline']['start_f']), int(e['timeline']['dur_f'])
        v_end = v_start + v_dur
        old_lead = float(sc.get('vo_lead_s', 0) or 0)
        old_trail = float(sc.get('vo_trail_s', 0) or 0)
        old_lead_f, old_trail_f = int(round(old_lead * fps)), int(round(old_trail * fps))
        raw_lead_f = closed_starts[sid] - v_start
        if raw_lead_f < -1:
            delay_s = round(-raw_lead_f / fps, 6)
            voice_delays[sid] = delay_s
            warnings.append(f'voice for {sid} starts {delay_s:.2f}s after its scene: vo_lead_s cannot be negative, '
                            f'so {delay_s:.2f}s of silence is prepended (composition.json voice.delays)')
            lead_f = 0
        else:
            lead_f = min(5 * fps, max(0, raw_lead_f))
        trail_f = min(5 * fps, max(old_trail_f, v_end - scene_ends_f[sid]))
        lead_s = old_lead if lead_f == old_lead_f else round(lead_f / fps, 6)   # keep exact value when only frame-rounded
        trail_s = old_trail if trail_f == old_trail_f else round(trail_f / fps, 6)
        if lead_f > 0 or old_lead > 0:
            sc['vo_lead_s'] = lead_s
        if lead_f != old_lead_f and (lead_f > 0 or old_lead_f > 0):
            report['voice']['moved'].append({'id': sid, 'field': 'vo_lead_s', 'old': old_lead, 'new': lead_s})
        if trail_f > 0 or old_trail > 0:
            sc['vo_trail_s'] = trail_s
        if trail_f != old_trail_f and (trail_f > 0 or old_trail_f > 0):
            report['voice']['moved'].append({'id': sid, 'field': 'vo_trail_s', 'old': old_trail, 'new': trail_s})
        in_f = int(e['source']['in_f'])
        media_f = int(e['source'].get('media_f') or (in_f + v_dur))
        if in_f > 0 or v_dur < media_f:
            voice_trims[sid] = {'in_s': round(in_f / fps, 6), 'dur_s': round(v_dur / fps, 6)}
    orig_voice_ids = vl.get('voice_ids') or []
    report['voice']['removed'] = [sid for sid in orig_voice_ids if sid not in voice_present and sid in scene_by_id]
    report['voice']['files'] = len(voice_files)
    # --- A2 music and A3 sfx (other audio tracks); clips the user added are kept as timed audio clips
    music_clips, overlays = [], []
    for tr in parsed.get('tracks') or []:
        if tr['kind'] != 'audio' or tr.get('role') == 'voice':
            continue
        role = tr.get('role') if tr.get('role') in ('music', 'sfx') else 'sfx'
        default_gain = float(vl.get('music_db', -20.0)) if role == 'music' else float(vl.get('sfx_db', -9.0))
        for e in clips_of(tr):
            entry = _audio_entry(e, role, fps, default_gain=default_gain)
            (music_clips if role == 'music' else sfx_clips).append(entry)
    seen_extra = set()
    uniq_sfx = []
    for a in sfx_clips:
        key = (a['path'], a['start_s'], a['in_s'], a['dur_s'], a['role'])
        if key in seen_extra:
            continue
        seen_extra.add(key)
        uniq_sfx.append(a)
    sfx_clips = uniq_sfx
    report['audio_clips'] = [{'role': a['role'], 'path': a['path'], 'start_s': a['start_s'], 'in_s': a['in_s'],
                              'dur_s': a['dur_s'], 'gain_db': a['gain_db']} for a in music_clips + sfx_clips]

    for t in parsed.get('tracks') or []:
        if t['kind'] == 'video' and t.get('role') != 'picture':
            for e in clips_of(t):
                overlays.append({'track': t.get('name'), 'path': e['source'].get('path'),
                                 'start_s': round(int(e['timeline']['start_f']) / fps, 6),
                                 'in_s': round(int(e['source']['in_f']) / fps, 6),
                                 'dur_s': round(int(e['timeline']['dur_f']) / fps, 6), 'label': e.get('label')})
                report['overlays_ignored'].append(overlays[-1])
    if overlays:
        warnings.append(f'{len(overlays)} clip(s) on overlay video tracks are kept in composition.json but the scene '
                        f'pipeline does not composite them; put new scenes on V1 to render them')

    scenes_doc = copy.deepcopy(orig_doc) if orig_doc else {}
    scenes_doc['format'] = 'scenes.v1'
    if 'fps' not in scenes_doc:
        scenes_doc['fps'] = fps
    scenes_doc['scenes'] = scenes
    report['total_f'] = new_total_f
    report['total_s'] = round(new_total_f / fps, 3)
    report['counts'] = {'scenes': len(scenes), 'kept': len(report['scenes']['kept']),
                        'trimmed': len(report['scenes']['trimmed']), 'added': len(report['scenes']['added']),
                        'removed': len(report['scenes']['removed']),
                        'transitions_changed': len(report['transitions']['changed']),
                        'voice_files': len(voice_files), 'audio_clips': len(music_clips) + len(sfx_clips)}
    composition = {
        'format': COMPOSITION_FORMAT, 'name': name, 'fps': fps, 'profile': parsed.get('profile'),
        'duration_f': new_total_f, 'duration_s': round(new_total_f / fps, 6),
        'scenes_file': f'{name}.scenes.v1.json', 'clips_file': 'clips.json',
        'voice': {'files': voice_files, 'trims': voice_trims, 'delays': voice_delays, 'present': sorted(voice_present)},
        'music_clips': music_clips, 'sfx_clips': sfx_clips, 'overlays': overlays,
        'music_db': float(vl.get('music_db', -20.0)), 'sfx_db': float(vl.get('sfx_db', -9.0)),
        'look': vl.get('look'), 'captions': vl.get('captions'),
        'original': {k: vl.get(k) for k in ('kind', 'scenes_file', 'clips_file', 'timeline_file', 'voice_dir',
                                            'music', 'sfx_dir', 'music_dir', 'video')},
        'report': {'counts': report['counts'], 'total_s': report['total_s']},
    }
    return {'scenes_doc': scenes_doc, 'clips': clips_out, 'composition': composition, 'report': report}






# ---------------------------------------------------------------------------------------------- OpenTimelineIO (FilmCraft)
# FilmCraft (storytold/filmcraft, MIT/Apache) opens and writes OpenTimelineIO. The same editor timeline goes there as
# an .otio file: one OTIO track per editor track, a clip per clip (with its video-lab ids in metadata.video_lab), gaps
# between, markers on the stack, and the video-lab context in the timeline's metadata.video_lab.
def _rt(value, fps):
    return {'OTIO_SCHEMA': 'RationalTime.1', 'rate': float(fps), 'value': float(value)}


def _tr(start, dur, fps):
    return {'OTIO_SCHEMA': 'TimeRange.1', 'start_time': _rt(start, fps), 'duration': _rt(dur, fps)}


OTIO_COLORS = {'transition': 'ORANGE', 'cut': 'RED', 'outro': 'PURPLE', 'note': 'YELLOW'}


def file_url(path):
    if not path:
        return ''
    p = posix(path)
    return 'file://' + (p if p.startswith('/') else '/' + p)


def url_path(url):
    from urllib.parse import unquote, urlparse
    if not url:
        return ''
    if not url.startswith('file:'):
        return url
    p = unquote(urlparse(url).path)
    return p[1:] if re.match(r'^/[A-Za-z]:/', p) else p           # file:///C:/x -> C:/x


def to_otio(ed):
    """editor_timeline.v1 -> OpenTimelineIO JSON text (Timeline.1) for FilmCraft and other OTIO editors."""
    fps = int(ed['fps'])
    clips = list(ed.get('clips', []))
    tracks = []
    for tr in ed.get('tracks', []):
        children, cursor = [], 0
        for c in sorted((c for c in clips if c['track'] == tr['id']), key=lambda c: c['timeline']['start_f']):
            st, df = int(c['timeline']['start_f']), max(1, int(c['timeline']['dur_f']))
            if st > cursor:
                children.append({'OTIO_SCHEMA': 'Gap.1', 'name': '', 'source_range': _tr(0, st - cursor, fps),
                                 'effects': [], 'markers': [], 'enabled': True, 'metadata': {}})
            src = c['source']
            media_f = max(1, int(src.get('media_f') or (int(src['in_f']) + df)))
            meta = {'clip_id': c.get('id'), 'role': c.get('role'), 'scene_id': c.get('scene_id')}
            if (c.get('params') or {}).get('gain_db') is not None:
                meta['gain_db'] = c['params']['gain_db']
            children.append({'OTIO_SCHEMA': 'Clip.2', 'name': c.get('label') or Path(src.get('path') or '').name,
                             'source_range': _tr(int(src['in_f']), df, fps), 'effects': [], 'markers': [], 'enabled': True,
                             'metadata': {'video_lab': meta},
                             'media_references': {'DEFAULT_MEDIA': {
                                 'OTIO_SCHEMA': 'ExternalReference.1', 'name': Path(src.get('path') or '').name,
                                 'target_url': file_url(src.get('path')), 'available_range': _tr(0, media_f, fps),
                                 'available_image_bounds': None, 'metadata': {}}},
                             'active_media_reference_key': 'DEFAULT_MEDIA'})
            cursor = st + df
        tracks.append({'OTIO_SCHEMA': 'Track.1', 'name': tr.get('name') or tr['id'],
                       'kind': 'Audio' if tr['kind'] == 'audio' else 'Video', 'children': children,
                       'source_range': None, 'effects': [], 'markers': [], 'enabled': True,
                       'metadata': {'video_lab': {'id': tr['id'], 'role': tr.get('role')}}})
    markers = [{'OTIO_SCHEMA': 'Marker.2', 'name': m.get('text', ''), 'comment': m.get('text', ''),
                'color': OTIO_COLORS.get(m.get('kind'), 'YELLOW'),
                'marked_range': _tr(int(m.get('start_f', 0)), max(0, int(m.get('end_f', m.get('start_f', 0))) - int(m.get('start_f', 0))), fps),
                'metadata': {'video_lab': {'kind': m.get('kind')}}} for m in ed.get('markers') or []]
    prof = ed.get('profile') or {}
    doc = {'OTIO_SCHEMA': 'Timeline.1', 'name': ed.get('name', 'project'), 'global_start_time': None,
           'metadata': {'video_lab': {'format': FORMAT, 'context': encode_context(context_of(ed)),
                                      'width': int(prof.get('width', 1920)), 'height': int(prof.get('height', 1080))}},
           'tracks': {'OTIO_SCHEMA': 'Stack.1', 'name': 'tracks', 'children': tracks, 'source_range': None,
                      'effects': [], 'markers': markers, 'enabled': True, 'metadata': {}}}
    return json.dumps(doc, indent=1, ensure_ascii=False)


def _rt_frames(rt, fps):
    if not rt:
        return 0
    rate = float(rt.get('rate') or fps) or fps
    return int(round(float(rt.get('value', 0)) * fps / rate))


# FilmCraft's own transitions (its Effects > Video Transitions, saved in the OTIO as Transition.1 with the effect in
# metadata.filmcraft) -> the nearest video-lab transition type. Plain OTIO transitions (SMPTE_Dissolve) read as fade.
FILMCRAFT_TRANSITIONS = {
    'cross_dissolve': 'fade', 'cross_dissolve_legacy': 'fade', 'additive_dissolve': 'fade', 'additive_dissolve_legacy': 'fade',
    'non_additive_dissolve': 'fade', 'film_dissolve': 'fade', 'film_dissolve_legacy': 'fade', 'morph_cut': 'fade',
    'constant_power': 'fade', 'constant_gain': 'fade', 'blur_dissolve': 'hblur', 'directional_blur_transition': 'hblur',
    'dip_to_black': 'fadeblack', 'dip_to_black_legacy': 'fadeblack', 'dip_to_white': 'fadewhite',
    'dip_to_white_legacy': 'fadewhite', 'dip_to_color': 'dip',
    'push': 'slide', 'push_legacy': 'slide', 'slide': 'slide', 'slide_legacy': 'slide', 'band_slide': 'slide',
    'whip': 'whip', 'whip_legacy': 'whip',
    'wipe': 'wipe', 'linear_wipe': 'wipe', 'soft_wipe': 'wipe', 'panel_wipe': 'wipe', 'clock_wipe': 'wipe',
    'cross_zoom': 'zoomblur', 'cross_zoom_legacy': 'zoomblur', 'zoom_blur': 'zoomblur', 'radial_blur': 'zoomblur',
    'flash': 'flash', 'glow': 'flash', 'flare': 'flash', 'light_leak': 'flash',
    'chaos': 'glitch', 'vhs_damage': 'glitch', 'tv_power': 'glitch', 'glass': 'glitch',
}
# FilmCraft's Direction menu ("From North", "From East", "From South", "From West") -> where the picture moves to
FILMCRAFT_DIRECTIONS = ['down', 'left', 'up', 'right']
FILMCRAFT_ALIGN = {'EndAtCut': 'before', 'CenterAtCut': 'center', 'StartAtCut': 'after'}


def _param_value(p):
    v = (p or {}).get('value') if isinstance(p, dict) else p
    if isinstance(v, dict) and len(v) == 1:
        v = next(iter(v.values()))
    return v


def editor_transition(ed, children, index, ch, cut_f, fps, tid):
    """An editor's own transition on the picture track -> a marker at the cut, like one typed in by hand, marked as the
    editor's so it wins over the exported marker for that cut. A transition before the first clip (a fade in) has no
    video-lab meaning and is reported; one after the last clip is the outro."""
    warnings = ed['warnings']
    before = any(c.get('OTIO_SCHEMA', '').startswith('Clip') for c in children[:index])
    after = any(c.get('OTIO_SCHEMA', '').startswith('Clip') for c in children[index + 1:])
    in_f = max(0, _rt_frames(ch.get('in_offset'), fps))
    out_f = max(0, _rt_frames(ch.get('out_offset'), fps))
    fc = (ch.get('metadata') or {}).get('filmcraft') or {}
    eff = fc.get('effect') or {}
    eid = eff.get('effect') if isinstance(eff, dict) else None
    label = ch.get('name') or eid or ch.get('transition_type') or 'transition'
    if not before:
        warnings.append(f'track {tid}: {label} before the first scene is left out (a video starts on its first frame)')
        return None
    if eid:
        ty = FILMCRAFT_TRANSITIONS.get(eid)
        if ty is None:
            ty = 'fade'
            warnings.append(f'track {tid}: FilmCraft\'s {label} has no match here; read back as a fade')
    else:
        ty = 'fade'                                        # a plain OTIO transition: SMPTE_Dissolve or custom
    params = {}
    ps = (eff.get('params') if isinstance(eff, dict) else None) or {}
    direction = _param_value(ps.get('direction'))
    if ty in ('slide', 'wipe'):
        d = FILMCRAFT_DIRECTIONS[int(direction)] if isinstance(direction, (int, float)) and 0 <= int(direction) < 4 else 'right'
        ty = f'{ty}-{d}'
    elif ty == 'whip' and isinstance(direction, (int, float)) and 0 <= int(direction) < 4:
        params['direction'] = FILMCRAFT_DIRECTIONS[int(direction)]
    colour = _param_value(ps.get('color'))
    if ty in ('dip', 'flash') and isinstance(colour, (list, tuple)) and len(colour) >= 3:
        params['color'] = '#' + ''.join(f'{max(0, min(255, round(float(x) * 255))):02X}' for x in colour[:3])
    align = FILMCRAFT_ALIGN.get(fc.get('align'))
    if align and align != 'center':
        params['anchor'] = align
    length_s = round((in_f + out_f) / float(fps), 3)
    tr = {'type': ty, 'length_s': length_s, **params}
    prefix = 'transition' if after else 'outro'
    text = transition_marker_text(prefix, tr)
    parsed = parse_marker_text(text)
    return add_marker(ed, prefix if after else 'outro', cut_f - in_f, cut_f + out_f, text, parsed=parsed,
                      from_editor=label)


def from_otio(text, context=None, fps=None, sidecar=None, base_dir=None):
    """OpenTimelineIO JSON (as FilmCraft or another editor saved it) -> the same editor_timeline.v1 that from_mlt
    gives. The video-lab context comes from the timeline's metadata.video_lab, else from `context`, else from the
    exported NAME.editor.json (`sidecar`). FilmCraft keeps only its own metadata on a save, so a clip's scene id and
    role come back from the sidecar by its media file (in timeline order when one file is used twice)."""
    doc = json.loads(text)
    warnings = []
    if context is None and sidecar:
        context = context_of(sidecar)
    by_path = {}
    for c in sorted((sidecar or {}).get('clips', []), key=lambda c: (c['track'], c['timeline']['start_f'])):
        by_path.setdefault((c['track'], _norm_path(c['source'].get('path') or '')), []).append(c)
    seen = {}
    meta = (doc.get('metadata') or {}).get('video_lab') or {}
    if meta.get('context'):
        try:
            context = decode_context(meta['context'])
        except Exception as exc:                                    # noqa: BLE001
            warnings.append(f'metadata.video_lab.context could not be decoded: {exc}')
    stack = doc.get('tracks') or {}
    # the frame rate: the context's, else the first clip's rate
    if fps is None:
        fps = (context or {}).get('fps')
    if fps is None:
        for tr in stack.get('children', []):
            for ch in tr.get('children', []):
                if (ch.get('source_range') or {}).get('duration'):
                    fps = int(round(float(ch['source_range']['duration'].get('rate', 30))))
                    break
            if fps:
                break
    fps = int(fps or 30)
    prof = (context or {}).get('profile') or {'width': meta.get('width', 1920), 'height': meta.get('height', 1080)}
    ctx_tracks = {t.get('name'): t for t in ((context or {}).get('tracks') or [])}
    ed = {'format': FORMAT, 'name': (context or {}).get('name', doc.get('name') or 'project'), 'fps': fps,
          'profile': prof, 'tracks': [], 'clips': [], 'markers': [], 'context': context, 'warnings': warnings}
    used = set()
    for ti, tr in enumerate(stack.get('children', [])):
        if tr.get('OTIO_SCHEMA', '').split('.')[0] != 'Track':
            continue
        name = tr.get('name') or f'T{ti}'
        tid = name if name not in used else f'{name}_{ti}'
        used.add(tid)
        kind = 'audio' if str(tr.get('kind', 'Video')).lower() == 'audio' else 'video'
        tmeta = (tr.get('metadata') or {}).get('video_lab') or {}
        ct = ctx_tracks.get(name) or {}
        role = tmeta.get('role') or ct.get('role')
        if role is None and kind == 'video':
            role = 'picture' if not any(t['kind'] == 'video' for t in ed['tracks']) else 'overlay'
        ed['tracks'].append({'id': tid, 'name': name, 'kind': kind, 'role': role, 'clips': []})
        track = ed['tracks'][-1]
        cursor = 0
        for ci, ch in enumerate(tr.get('children', [])):
            schema = ch.get('OTIO_SCHEMA', '').split('.')[0]
            sr = ch.get('source_range') or {}
            dur_f = max(0, _rt_frames(sr.get('duration'), fps))
            if schema in ('Gap', 'Transition'):
                if schema == 'Gap':
                    cursor += dur_f
                elif kind == 'video' and role == 'picture':
                    editor_transition(ed, tr.get('children', []), ci, ch, cursor, fps, tid)
                else:
                    warnings.append(f'track {tid}: a transition on a {role or kind} track is not translated '
                                    f'(transitions between scenes go on the picture track)')
                continue
            if schema != 'Clip':
                warnings.append(f'track {tid}: {schema} is not translated')
                cursor += dur_f
                continue
            refs = ch.get('media_references') or {}
            ref = refs.get(ch.get('active_media_reference_key') or 'DEFAULT_MEDIA') or ch.get('media_reference') or {}
            path = url_path(ref.get('target_url') or '')
            if path and base_dir and not re.match(r'^([A-Za-z]:[\\/]|/|\\\\|[A-Za-z]+:)', path):
                path = posix(Path(base_dir) / path)              # FilmCraft writes paths next to the project relative
            av = ref.get('available_range') or {}
            in_f = _rt_frames(sr.get('start_time'), fps)
            dur_f = max(1, dur_f)
            media_f = max(_rt_frames(av.get('duration'), fps) + _rt_frames(av.get('start_time'), fps), in_f + dur_f)
            cm = (ch.get('metadata') or {}).get('video_lab') or {}
            if not cm and by_path:                                  # metadata dropped by the editor: use the sidecar
                key = (tid, _norm_path(path))
                cands = by_path.get(key) or next((v for k, v in by_path.items() if k[1] == key[1]), [])
                n = seen.get(key, 0)
                seen[key] = n + 1
                if cands:
                    o = cands[min(n, len(cands) - 1)]
                    cm = {'clip_id': o.get('id'), 'role': o.get('role'), 'scene_id': o.get('scene_id'),
                          'gain_db': (o.get('params') or {}).get('gain_db')}
            if ch.get('enabled') is False:
                warnings.append(f'track {tid}: {ch.get("name")} is turned off in the editor and left out')
                cursor += dur_f
                continue
            cid = f'c{len(ed["clips"]):04d}'
            clip = {'id': cid, 'track': tid, 'role': cm.get('role') or role or 'audio', 'scene_id': cm.get('scene_id') or None,
                    'label': ch.get('name') or Path(path).name, 'source': {'path': path, 'in_f': in_f, 'dur_f': dur_f, 'media_f': media_f},
                    'timeline': {'start_f': cursor, 'dur_f': dur_f}, 'producer_id': cm.get('clip_id') or cid, 'props': {}}
            if cm.get('gain_db') is not None:
                clip['props']['gain_db'] = float(cm['gain_db'])
            if cm.get('clip_id'):
                clip['props']['clip_id'] = cm['clip_id']
            ed['clips'].append(clip)
            track['clips'].append(cid)
            cursor += dur_f
    for m in stack.get('markers', []) or []:
        r = m.get('marked_range') or {}
        st = _rt_frames(r.get('start_time'), fps)
        en = st + _rt_frames(r.get('duration'), fps)
        text = m.get('name') or m.get('comment') or ''
        parsed = parse_marker_text(text)
        mm = {'id': f'm{len(ed["markers"]):03d}', 'kind': parsed['kind'] if parsed else 'note', 'start_f': st, 'end_f': en,
              'text': text, 'color': '#F59E0B'}
        if parsed:
            mm['parsed'] = parsed
        ed['markers'].append(mm)
    ends = [c['timeline']['start_f'] + c['timeline']['dur_f'] for c in ed['clips']]
    ed['duration_f'] = max(1, max(ends) if ends else 0)
    ed['duration_s'] = sec(ed['duration_f'], fps)
    return ed


def filmcraft_programs():
    """(filmcraft-cli, FilmCraft app) from studio.env FILMCRAFT_CLI / FILMCRAFT; the CLI next to the app also counts"""
    try:
        from paths import P
        cli, gui = P('FILMCRAFT_CLI', '') or '', P('FILMCRAFT', '') or ''
    except (Exception, SystemExit):  # noqa: BLE001
        cli, gui = '', ''
    win = sys.platform.startswith('win')
    if not cli and gui:
        cand = Path(gui).with_name('filmcraft-cli.exe' if win else 'filmcraft-cli')
        cli = str(cand) if cand.exists() else ''
    if not gui and cli:
        cand = Path(cli).with_name('FilmCraft.exe' if win else 'filmcraft')
        gui = str(cand) if cand.exists() else ''
    return (cli if cli and Path(cli).exists() else None), (gui if gui and Path(gui).exists() else None)


def fcproj_from_otio(otio_path, fcproj_path):
    """Make a FilmCraft project from an .otio with filmcraft-cli (no window). Returns (ok, message)."""
    cli, _ = filmcraft_programs()
    if not cli:
        return False, 'filmcraft-cli is not set up (FILMCRAFT_CLI in studio.env); open the .otio in FilmCraft with File > Import'
    r = subprocess.run([cli, '--compact', 'import', str(otio_path), '--save-as', str(fcproj_path)], capture_output=True, text=True)
    return r.returncode == 0, (r.stdout + r.stderr)[-600:]


def otio_from_fcproj(fcproj_path, otio_path):
    """Write the FilmCraft project's active sequence as .otio with filmcraft-cli. Returns (ok, message)."""
    cli, _ = filmcraft_programs()
    if not cli:
        return False, 'filmcraft-cli is not set up (FILMCRAFT_CLI in studio.env); in FilmCraft use File > Export > OpenTimelineIO'
    r = subprocess.run([cli, '--project', str(fcproj_path), '--compact', 'exec', 'file.exportOtio', f'path={otio_path}'],
                       capture_output=True, text=True)
    return r.returncode == 0, (r.stdout + r.stderr)[-600:]


def read_edited(project, sidecar=None):
    """The editor timeline of a saved project: Shotcut .mlt, OpenTimelineIO .otio, or FilmCraft .fcproj (read
    through filmcraft-cli). The NAME.editor.json written next to it by editor_export.py is used when found."""
    project = Path(project)
    side = Path(sidecar) if sidecar else project.with_name(project.stem + '.editor.json')
    side_doc = json.loads(side.read_text(encoding='utf-8')) if side.exists() else None
    ext = project.suffix.lower()
    if ext == '.mlt':
        return from_mlt(project.read_text(encoding='utf-8'), base_dir=str(project.parent))
    if ext == '.fcproj':
        otio = project.with_name(project.stem + '.from_filmcraft.otio')
        ok, msg = otio_from_fcproj(project, otio)
        if not ok:
            raise SystemExit(f'could not read the FilmCraft project: {msg}')
        project = otio
    if project.suffix.lower() == '.otio':
        return from_otio(project.read_text(encoding='utf-8'), sidecar=side_doc, base_dir=str(project.parent))
    raise SystemExit(f'not an editor project this can read: {project.name} (.mlt, .otio or .fcproj)')
