"""Plan the timeline of a scene list: where each scene starts, where the blends sit, and the cut times.

Input : scenes.v1.json (see schemas/scenes.v1.json) and the clip lengths; output timeline.json for join.py, sfx_cuts.py,
        mix.py, captions.py and deliver.py. Everything is counted in whole frames (the seconds are derived).

Model (this is the fix of the old bug at D:/Generate_Videos/scripts/studio/project.py:243):
  * Scene k has a nominal start c[k]: the running sum of the clip lengths. The picture time of scene k at timeline frame T is
    T - c[k] (its "local time"). This does not change with the blend, so voice and animation stay in step.
  * The overlap of a boundary belongs to the INCOMING scene: its length is exactly the incoming transition's own length
    (the old code added scene k's own overlap to scene k, so the window between k-1 and k was k-1's overlap, which was 0 or
    shorter than asked). The window is [w0, w1) and both scenes are on screen in it:
        anchor 'before' (default): w = [c[k]-ov, c[k])   the incoming scene starts early, over its head handle (or a held first frame)
        anchor 'center'          : w = [c[k]-ov/2, c[k]+ov/2)
        anchor 'after'           : w = [c[k], c[k]+ov)   the outgoing scene runs on, over its tail handle (or a held last frame)
    The total length is the sum of the clip lengths whatever the blends are.
  * ov is clamped to 80 percent of the shorter of the two clips (and so the scene between two windows never goes negative).
  * continues_into_next, and the types cut and match, are hard joins (ov = 0).
  * The last scene's transition is the outro (a fade at the very end); it is not a join.
  * Optional bar lock: the cut times are snapped to a BPM grid (a bar or a beat); the clips are trimmed or their last frame held.

Usage:
  python -I plan_timeline.py scenes.v1.json --out timeline.json [--clips clips.json] [--fps 30] [--anchor before]
         [--bpm 120 --beats-per-bar 4 --snap bar|beat] [--probe]
clips.json: {"<scene id>": {"path": "a.mp4", "in_s": 0, "dur_s": 4.0, "media_dur_s": 9.0}}  or  {"<scene id>": 4.0}
  dur_s = the seconds of that clip the scene uses; in_s = where they start in the file (media before it are the head handle);
  media_dur_s = the file's length (media after in_s+dur_s are the tail handle). Without a clips file the scenes' duration_s
  and handles_s are used.
"""
import argparse, json, math, subprocess, sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from transitions import TYPES, HARD  # noqa: E402

MAX_FRAC = 0.8


def probe_duration(path):
    r = subprocess.run(['ffprobe', '-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', str(path)],
                       capture_output=True, text=True)
    return float(r.stdout.strip())


def _clip_info(scene, clips, fps, probe):
    """-> dict(path, in_f, dur_f, media_f)"""
    h = scene.get('handles_s') or {}
    c = (clips or {}).get(scene['id'])
    if isinstance(c, (int, float)):
        c = {'dur_s': float(c)}
    c = dict(c or {})
    in_s = float(c.get('in_s', h.get('head_s', 0.0)))
    dur_s = float(c.get('dur_s') or 0.0)
    media_s = c.get('media_dur_s')
    if media_s is None and probe and c.get('path') and Path(c['path']).exists():
        media_s = probe_duration(c['path'])
    if not dur_s:     # no explicit use length: the whole file minus its declared handles, else the scene's own duration_s
        dur_s = (float(media_s) - in_s - float(h.get('tail_s', 0.0))) if media_s is not None else float(scene['duration_s'])
    if media_s is None:
        media_s = in_s + dur_s + float(h.get('tail_s', 0.0))
    return {'path': c.get('path'), 'in_s': round(in_s, 6), 'dur_s': round(dur_s, 6), 'media_dur_s': round(float(media_s), 6),
            'in_f': round(in_s * fps), 'dur_f': max(1, round(dur_s * fps)), 'media_f': max(1, round(float(media_s) * fps))}


def plan(doc, clips=None, fps=None, anchor='before', bar_lock=None, probe=False):
    sc = doc['scenes']
    fps = int(fps or doc.get('fps') or 30)
    warns = []
    infos = [_clip_info(s, clips, fps, probe) for s in sc]
    dur = [i['dur_f'] for i in infos]

    # --- optional bar lock: snap the cut times to the grid, keep every scene at least one grid unit
    lock = None
    if bar_lock and bar_lock.get('bpm'):
        beat = 60.0 / float(bar_lock['bpm'])
        unit_s = beat * (int(bar_lock.get('beats_per_bar', 4)) if bar_lock.get('snap', 'bar') == 'bar' else 1)
        unit_f = unit_s * fps
        cum, snapped, last = 0, [], 0
        for d in dur:
            cum += d
            f = max(last + max(1, round(unit_f)), round(round(cum / unit_f) * unit_f))
            snapped.append(f); last = f
        new_dur = [snapped[0]] + [snapped[i] - snapped[i - 1] for i in range(1, len(snapped))]
        lock = {'bpm': float(bar_lock['bpm']), 'beats_per_bar': int(bar_lock.get('beats_per_bar', 4)), 'snap': bar_lock.get('snap', 'bar'),
                'unit_s': round(unit_s, 6), 'moved_f': [n - o for n, o in zip(new_dur, dur)]}
        dur = new_dur

    c = [0]
    for d in dur:
        c.append(c[-1] + d)                     # c[k] = nominal start of scene k, c[n] = total
    n = len(sc)

    # --- boundaries
    bounds, ov_in = [], [0] * n
    for k in range(n - 1):
        t = sc[k]['transition']
        ty = t['type']
        req_f = round(float(t.get('length_s', 0)) * fps)
        forced = None
        if sc[k].get('continues_into_next') and ty not in HARD:
            forced = 'continues_into_next'
            warns.append(f'{sc[k]["id"]}: continues_into_next overrides {ty!r}: joined as a match cut')
            ty = 'match'
        hard = ty in HARD or req_f <= 0
        lim = int(math.floor(MAX_FRAC * min(dur[k], dur[k + 1])))
        ov = 0 if hard else min(req_f, lim)
        clamped = (not hard) and ov < req_f
        if not hard and ov < 2:
            warns.append(f'{sc[k]["id"]}: {ty} shrank to {ov} frame(s) (clips too short): joined as a hard cut')
            ov, hard = 0, True
        anc = t.get('anchor') or anchor
        if hard: w0 = w1 = c[k + 1]
        elif anc == 'before': w0, w1 = c[k + 1] - ov, c[k + 1]
        elif anc == 'after': w0, w1 = c[k + 1], c[k + 1] + ov
        else: w0 = c[k + 1] - ov // 2; w1 = w0 + ov
        ov_in[k + 1] = ov
        b = {'index': k, 'from': sc[k]['id'], 'to': sc[k + 1]['id'], 'type': 'match' if forced else ty,
             'requested_type': t['type'], 'forced_by': forced, 'hard': hard, 'anchor': None if hard else anc,
             'length_s_requested': float(t.get('length_s', 0)), 'overlap_f': ov, 'overlap_s': round(ov / fps, 6),
             'clamped': clamped, 'win_start_f': w0, 'win_end_f': w1, 'cut_f': c[k + 1], 'cut_s': round(c[k + 1] / fps, 6),
             'params': {k2: v for k2, v in t.items() if k2 in ('color', 'direction', 'seed', 'amount', 'push')}}
        if clamped:
            warns.append(f'{sc[k]["id"]}: {ty} {t["length_s"]}s clamped to {ov / fps:.3f}s (80% of the shorter clip)')
        bounds.append(b)

    # --- solo ranges (frames where one scene is alone on screen), checked for sanity
    scenes = []
    for k, s in enumerate(sc):
        s0 = bounds[k - 1]['win_end_f'] if k > 0 and not bounds[k - 1]['hard'] else c[k]
        e0 = bounds[k]['win_start_f'] if k < n - 1 and not bounds[k]['hard'] else c[k + 1]
        if e0 < s0:
            # only possible with 'center' or 'after' anchors: shrink the incoming window so the scene keeps one frame
            warns.append(f'{s["id"]}: two blends meet inside this scene ({s0}..{e0}); shorten them')
            e0 = s0
        lead, trail = float(s.get('vo_lead_s', 0) or 0), float(s.get('vo_trail_s', 0) or 0)
        vstart = c[k] / fps - lead
        if vstart < 0:
            warns.append(f'{s["id"]}: vo_lead_s {lead}s starts the voice before 0; clamped to 0')
            vstart = 0.0
        scenes.append({
            'id': s['id'], 'index': k, 'beat': s.get('beat'), 'clip': infos[k], 'start_f': c[k], 'dur_f': dur[k],
            'start_s': round(c[k] / fps, 6), 'end_s': round(c[k + 1] / fps, 6),
            'solo_f': [s0, e0], 'overlap_in_f': ov_in[k],
            'present_f': [bounds[k - 1]['win_start_f'] if k > 0 and not bounds[k - 1]['hard'] else c[k],
                          bounds[k]['win_end_f'] if k < n - 1 and not bounds[k]['hard'] else c[k + 1]],
            'head_avail_f': infos[k]['in_f'], 'tail_avail_f': max(0, infos[k]['media_f'] - infos[k]['in_f'] - infos[k]['dur_f']),
            'voice': {'start_s': round(vstart, 6), 'lead_s': lead, 'trail_s': trail, 'limit_end_s': round(c[k + 1] / fps + trail, 6)},
            'sfx_on_cut': s.get('sfx_on_cut', 'auto')})
    # head/tail handle check against what the blends need
    for b in bounds:
        if b['hard']: continue
        tgt, src = scenes[b['index'] + 1], scenes[b['index']]
        need_head = max(0, tgt['start_f'] - b['win_start_f'])
        need_tail = max(0, b['win_end_f'] - src['start_f'] - src['dur_f'])
        b['hold_head_f'] = max(0, need_head - tgt['head_avail_f']); b['hold_tail_f'] = max(0, need_tail - src['tail_avail_f'])

    outro = None
    last = sc[-1]['transition']
    if last['type'] not in ('cut', 'match') and float(last.get('length_s', 0)) > 0:
        lf = min(round(float(last['length_s']) * fps), dur[-1])
        outro = {'type': last['type'], 'color': last.get('color'), 'length_f': lf, 'start_f': c[n] - lf, 'length_s': round(lf / fps, 6)}
    return {
        'format': 'timeline.v1', 'fps': fps, 'anchor': anchor, 'max_overlap_fraction': MAX_FRAC, 'bar_lock': lock,
        'total_f': c[n], 'total_s': round(c[n] / fps, 6), 'scenes': scenes, 'boundaries': bounds,
        'cut_times_s': [b['cut_s'] for b in bounds], 'outro': outro, 'warnings': warns}


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('scenes'); ap.add_argument('--out', required=True); ap.add_argument('--clips'); ap.add_argument('--fps', type=int)
    ap.add_argument('--anchor', default='before', choices=['before', 'center', 'after'])
    ap.add_argument('--bpm', type=float); ap.add_argument('--beats-per-bar', type=int, default=4)
    ap.add_argument('--snap', default='bar', choices=['bar', 'beat']); ap.add_argument('--probe', action='store_true')
    a = ap.parse_args()
    doc = json.loads(Path(a.scenes).read_text(encoding='utf-8'))
    clips = json.loads(Path(a.clips).read_text(encoding='utf-8')) if a.clips else None
    lock = {'bpm': a.bpm, 'beats_per_bar': a.beats_per_bar, 'snap': a.snap} if a.bpm else None
    tl = plan(doc, clips, a.fps, a.anchor, lock, a.probe)
    Path(a.out).parent.mkdir(parents=True, exist_ok=True)
    Path(a.out).write_text(json.dumps(tl, indent=1), encoding='utf-8')
    print(f'{a.out}: {len(tl["scenes"])} scenes, {sum(1 for b in tl["boundaries"] if not b["hard"])} blends, {tl["total_s"]:.2f} s @ {tl["fps"]} fps')
    for w in tl['warnings']: print('  warn', w)


if __name__ == '__main__':
    main()
