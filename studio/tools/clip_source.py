"""Where a character's movements come from, for script3d.py: our own presets, Mesh2Motion's clips, motion scripts or UniMate.

    preset        tools/rig_clips.py: idle, walks, turn, talk, point. The default; nothing in this file runs for it.
    mesh2motion   tools/retarget_clips.py: a ready-made clip by name ("roar", "sneak", "sitting_idle"). CC0.
    script        tools/motion_script.py: a movement of a person kept as text ("walk_brisk", "idle_nod"). Those in
                  studio/motions/human are CC0 and need no download; "mixamo/walking" is one of your own Mixamo scripts.
                  Any of them may have a style: "walk+tired", "mixamo/jab_cross+old" (tools/motion_script.py styles).
    unimate       tools/unimate_cpu.py: a clip made from words. Its weights are CC BY-NC 4.0: not for commercial use.

In the script, a cast entry picks a clip for part of a scene:
    "actions": [{"do": "roar", "from": "mesh2motion", "during": [0.3, 0.6]}]
and a character may take its standing, walking and talking clips from Mesh2Motion (or, a person, from scripts) too:
    "animation": {"from": "mesh2motion", "body": "dragon"}
    "animation": {"from": "script", "style": "tired"}
When running, `script3d.py models SCRIPT --animation SOURCE` sets the source of everything that names none itself.
Order: the action's own "from", then --animation, then the character's "animation", then preset.

Mesh2Motion's clips are read from MESH2MOTION_CLIPS (default: dl/anim/cc0_clips in this repo), one folder per body.
"""
import hashlib
import json
import re
import subprocess as sp
import sys
from pathlib import Path

import handling as HD
from paths import P, STUDIO

HERE = Path(__file__).resolve().parent
SOURCES = ('preset', 'mesh2motion', 'script', 'unimate')
MARK = {'mesh2motion': 'm2m_', 'unimate': 'uni_', 'mixamo': 'mix_'}      # how a clip's name in the GLB starts
PRESETS = ('idle', 'walk_slow', 'walk', 'walk_fast', 'turn', 'talk', 'point', 'blink')
NOT_COMMERCIAL = 'made with UniMate weights, CC BY-NC 4.0: not for commercial use'
# Mesh2Motion's clips for standing, talking and walking; the walk is picked by the speed of the move
STAND = {'human': {'idle': 'idle_subtle', 'talk': 'idle_talking',
                   'walks': ('walk', 'walk_relaxed', 'walk_happy', 'jog_slow', 'jog', 'sprint'),
                   'paces': {'jog_slow': ('jog', 0.75)}, 'ours': ('walk_fast',)},     # to fill the gap between a walk and a jog
         'fox': {'idle': 'idle', 'walks': ('walk', 'trot', 'run')},
         'horse': {'idle': 'idle', 'walks': ('walk', 'trot', 'run')},
         'bird': {'idle': 'idle', 'walks': ('walk',)},
         'dragon': {'idle': 'idle', 'walks': ('walk',)},
         'kaiju': {'idle': 'idle', 'walks': ('walk',)}}


# the same from the motion scripts
SCRIPTED = {'idle': 'idle_subtle', 'talk': 'idle_talking', 'walks': ('walk', 'walk_relaxed', 'walk_happy', 'jog', 'sprint')}


def clips_dir():
    return Path(P('MESH2MOTION_CLIPS', str(STUDIO.parent / 'dl' / 'anim' / 'cc0_clips')))


def plain(name):
    return re.sub(r'[^a-z0-9]+', '_', str(name).lower()).strip('_')


def available(body):
    folder = clips_dir() / body
    return sorted(plain(p.stem) for p in folder.glob('*.glb') if p.stem != 'rest-pose') if folder.is_dir() else []


def scripts():
    """{name: description} of the motion scripts that are here"""
    import motion_script
    return motion_script.available()


def styles():
    """{name: description} of what can be put on a motion script"""
    import motion_script
    return {k: v['about'] for k, v in motion_script.styles().items()}


def no_script(name):
    """what is wrong with a motion script's name, or None"""
    import difflib
    import motion_script
    base, wanted = motion_script.split(name)
    try:
        motion_script.path_of(base)
        wrong = motion_script.problem(name) if wanted else None
        return f'"{name}": {wrong}' if wrong else None
    except ValueError:
        near = difflib.get_close_matches(plain(base), scripts(), 5, 0.5)
        return f'there is no motion script "{base}"' + (f'; near it: {", ".join(near)}' if near else '') + ' (tools/motion_script.py find WORDS)'


def key_of(act):
    """what makes two actions the same clip"""
    return '|'.join([act.get('from') or '', str(act.get('do', '')).strip(), '' if act.get('loops') is None else f'loops={bool(act["loops"])}'])


def body_of(nodes):
    """which of Mesh2Motion's bodies a sheet3d skeleton is built like, from its bone names"""
    from rig_clips import tail_hangs
    names = {n.get('name') or '' for n in nodes}
    has = lambda what: any(re.match(what, n) for n in names)
    if has(r'fleg_1_'):
        return 'dragon' if has(r'wing_1_') else 'fox'
    if has(r'leg_1_'):
        return 'bird' if has(r'wing_1_') else 'kaiju' if has(r'tail_1') and not tail_hangs(nodes) else 'human'
    return None


def problems(d):
    """mistakes in the script's animation and actions, in the words script3d.py check prints"""
    e = []
    people = {c.get('id'): c for c in d.get('characters', [])}
    for cid, c in people.items():
        an = c.get('animation')
        if an is None:
            continue
        if not isinstance(an, dict):
            e.append(f'character {cid}: animation must be like {{"from": "mesh2motion"}}'); continue
        if an.get('from', 'preset') not in SOURCES:
            e.append(f'character {cid}: animation.from must be one of {", ".join(SOURCES)}')
        if an.get('body') is not None and an['body'] not in STAND:
            e.append(f'character {cid}: animation.body must be one of {", ".join(sorted(STAND))}')
        if an.get('style') and no_script(f'{SCRIPTED["idle"]}+{an["style"]}'):
            e.append(f'character {cid}: animation.style: {no_script(SCRIPTED["idle"] + "+" + str(an["style"]))}')
    for s in d.get('scenes', []):
        for c in s.get('cast', []):
            acts = c.get('actions')
            if acts is None:
                continue
            who = f'scene {s.get("id", "")}: {c.get("id")}'
            if c.get('id') not in people:
                e.append(f'{who} is not a character, so it has no actions'); continue
            if not isinstance(acts, list) or not all(isinstance(x, dict) and str(x.get('do') or '').strip() for x in acts):
                e.append(f'{who}: actions must be a list like [{{"do": "roar", "during": [0.3, 0.6]}}]'); continue
            spans = []
            for x in acts:
                if x.get('from') is not None and x['from'] not in SOURCES:
                    e.append(f'{who}: action "{x["do"]}": from must be one of {", ".join(SOURCES)}')
                w = x.get('during', [0.2, 0.8])
                if not (isinstance(w, list) and len(w) == 2 and all(isinstance(v, (int, float)) for v in w) and 0 <= w[0] < w[1] <= 1):
                    e.append(f'{who}: action "{x["do"]}": during must be [start, end], fractions of the scene from 0 to 1')
                elif not HD.handles(x):                    # what is done to a prop takes its own time, one after the other
                    spans.append((w[0], w[1], x['do']))
                body, x = (people[c['id']].get('animation') or {}).get('body'), played(x)
                if x is None:
                    continue
                if x.get('from') == 'script' and no_script(x['do']):
                    e.append(f'{who}: {no_script(x["do"])}')
                if x.get('from') == 'mesh2motion' and body in STAND and available(body) and plain(x['do']) not in available(body):
                    e.append(f'{who}: Mesh2Motion has no {body} clip "{x["do"]}"; it has {", ".join(available(body))}')
            spans.sort()
            for p, q in zip(spans, spans[1:]):
                if q[0] < p[1]:
                    e.append(f'{who}: actions "{p[2]}" and "{q[2]}" overlap')
    return e


def played(x):
    """the action whose clip this one needs: itself, for a throw the movement it throws with, and None for the other things
    done to a prop, whose clips are made afterwards (tools/handling.py)"""
    if not HD.handles(x):
        return x
    return HD.throws_with(x) if x['do'] == 'throw' else None


def wanted(script, cid):
    """the different actions a character does in the whole script"""
    got = {}
    for s in script.get('scenes', []):
        for c in s.get('cast', []):
            if c.get('id') == cid:
                for x in filter(None, map(played, c.get('actions') or [])):
                    got.setdefault(key_of(x), x)
    return list(got.values())


def caption(words):
    """the words as UniMate was taught them: every caption it learned from starts with "An object" and tells one movement"""
    w = ' '.join(str(words).split()).rstrip('.')
    if not re.match(r'an object\b', w, re.I):
        who = re.match(r'(?:an?|the)\s+\w+\s+(?=\w+s\b)', w, re.I)        # "a person walks": who it is does not matter to it
        w = 'An object ' + (w[who.end():] if who else w[:1].lower() + w[1:])
    return w[:1].upper() + w[1:] + '.'


def unimate_name(act):
    words = caption(act['do'])
    return f'uni_{plain(words[10:])[:24].strip("_")}_{hashlib.sha1((words + str(bool(act.get("loops")))).encode()).hexdigest()[:6]}'


def drop_old(glb, keep=()):
    """take out clips an earlier run added and this one does not use; the file is left alone when there are none"""
    import rig_clips as rc
    doc, binc = rc.read_glb(glb)
    old = [a.get('name') for a in doc.get('animations', []) if str(a.get('name')).startswith(tuple(MARK.values())) and a.get('name') not in keep]
    if old:
        doc['animations'] = [a for a in doc['animations'] if a.get('name') not in old]
        for n in old:
            doc.get('extras', {}).get('unimate', {}).pop(n, None)
        rc.write_glb(glb, doc, rc.compact(doc, binc))
    return old


def add(glb, char, script, info, option=None, say=print, edits=None):
    """Add to the GLB the clips the script asks for that are not presets, and to `info` (the character's "clips" in
    models.json) what the shots need: `actions` {key: clip, loops, from}, `names` {idle | talk | a walk: clip in the GLB}
    and `walk_speeds_mps`. Changes neither when everything comes from the presets. `edits`: the character's clip changes
    from its edit file ({motion script: [changes]}, tools/char_edit.py), made on those scripts when they are played."""
    import rig_clips as rc
    cid, an = char['id'], char.get('animation') or {}
    usual = option or an.get('from') or 'preset'
    acts = wanted(script, cid)
    by = {k: [x for x in acts if (x.get('from') or usual) == k] for k in SOURCES}
    made = {}
    # presets: the clips rig_clips.py made
    for x in by['preset']:
        n = plain(x['do'])
        if n in (info.get('clips') or {}):
            made[key_of(x)] = {'clip': n, 'loops': bool(x.get('loops', n not in ('point', 'blink'))), 'from': 'preset'}
        else:
            say(f'ACTION {cid} "{x["do"]}": WARN no preset has this name ({", ".join(info.get("clips") or {})}); left out')
    # UniMate: slow, so a clip made from the same words is kept
    names = {unimate_name(x): x for x in by['unimate']}
    drop_old(glb, names)
    if names:
        kept = rc.read_glb(glb)[0]
        there = {a.get('name') for a in kept.get('animations', [])} & set(names)
        new = [n for n in names if n not in there]
        if new:
            tmp = Path(glb).with_name(Path(glb).stem + '__uni.glb')
            cmd = [sys.executable, '-I', str(HERE / 'unimate_cpu.py'), 'make', str(glb), '--out', str(tmp)]
            for n in new:
                cmd += ['--clip', f'{n}={caption(names[n]["do"])}']
            loop = [n for n in new if names[n].get('loops')]
            r = sp.run(cmd + (['--loop', ','.join(loop)] if loop else []), capture_output=True, text=True, encoding='utf-8', errors='replace')
            if r.returncode == 0 and tmp.exists():
                tmp.replace(glb)
                there |= set(new)
            else:
                tmp.unlink(missing_ok=True)
                say(f'ACTION {cid}: WARN UniMate made nothing ({((r.stdout + r.stderr).strip().splitlines() or ["?"])[-1]}); left out')
        for n in sorted(there):
            made[key_of(names[n])] = {'clip': n, 'loops': bool(names[n].get('loops')), 'from': 'unimate', 'licence': NOT_COMMERCIAL}
        if there:
            say(f'ACTION {cid}: {len(there)} UniMate clip{"s" if len(there) > 1 else ""} ({NOT_COMMERCIAL})')
    # Mesh2Motion
    stand = usual == 'mesh2motion'
    if stand or by['mesh2motion']:
        try:
            got = ready_made(glb, cid, an.get('body'), stand, by['mesh2motion'], info, say)
        except Exception as err:                          # a stand-in without a skeleton, a missing folder: the presets do
            say(f'ACTION {cid}: WARN no Mesh2Motion clips, the presets are used ({err})')
            got = {}
        made.update(got)
    # motion scripts
    stand = usual == 'script'
    if an.get('style') and not stand:
        say(f'ACTION {cid}: WARN animation.style "{an["style"]}" is only for clips from scripts; not used')
    if stand or by['script']:
        try:
            made.update(scripted(glb, cid, an.get('body'), stand, by['script'], info, say, an.get('style'), edits))
        except Exception as err:
            say(f'ACTION {cid}: WARN no motion scripts, the presets are used ({err})')
    elif edits:
        say(f'ACTION {cid}: WARN its edit file changes the clips {", ".join(sorted(edits))}, but it plays no motion scripts; '
            'only clips from scripts take changes (an action with "from": "script", or "animation": {"from": "script"})')
    if made:
        info['actions'] = made
    return info


def native(glb):
    """the Mesh2Motion body whose own skeleton this model has (a ready character from the shelf, or a model made in
    Mesh2Motion), or None: such a model takes that body's clips as they are and has no presets"""
    import rig_clips as rc
    import retarget_clips as R
    return R.native_body(rc.read_glb(glb)[0], clips_dir())


def ready_made(glb, cid, body, stand, acts, info, say):
    import rig_clips as rc
    import retarget_clips as R
    own = native(glb)
    if own and body and body != own:
        say(f'ACTION {cid}: WARN animation.body is "{body}", but its skeleton is Mesh2Motion\'s {own}: the {own} clips are used')
    body = own or body or body_of(rc.read_glb(glb)[0]['nodes'])
    if body is None:
        raise ValueError('no legs to tell its body from: set animation.body')
    have = available(body)
    if not have:
        raise ValueError(f'no clips in {clips_dir() / body}: set MESH2MOTION_CLIPS')
    usual = STAND[body]
    need = [n for n in ([usual['idle']] + ([usual['talk']] if 'talk' in usual else []) + list(usual['walks']) if stand else []) if n in have]
    paces = {n: v for n, v in usual.get('paces', {}).items() if stand and v[0] in have and not own}    # a native skeleton plays the clips as they are
    good = []
    for x in acts:
        if plain(x['do']) in have:
            good.append(x)
        else:
            say(f'ACTION {cid} "{x["do"]}": WARN Mesh2Motion has no such {body} clip ({", ".join(have)}); left out')
    need = list(dict.fromkeys(need + [plain(x['do']) for x in good]))
    if not need and not paces:
        return {}
    tmp = Path(glb).with_name(Path(glb).stem + '__m2m.glb')
    try:
        if own:
            rep = R.copy_clips(glb, clips_dir() / body, body, tmp, need, prefix=MARK['mesh2motion'])
        else:
            rep = R.retarget(glb, clips_dir() / body, body, tmp, need, prefix=MARK['mesh2motion'], paces=paces,
                             stands=[usual[k] for k in ('idle', 'talk') if k in usual] if stand and body == 'human' else ())
        tmp.replace(glb)
    finally:
        tmp.unlink(missing_ok=True)
    if stand:
        names = {k: 'm2m_' + usual[k] for k in ('idle', 'talk') if usual.get(k) in rep}
        walks = {n: rep[n]['speed_mps'] for n in usual['walks'] if n in rep and rep[n]['speed_mps'] > 0}
        if walks:
            names.update({n: 'm2m_' + n for n in walks})
            walks.update({n: v for n, v in (info.get('walk_speeds_mps') or {}).items() if n in usual.get('ours', ())})
            info['walk_speeds_mps'] = walks
        if 'talk' not in names and 'talk' not in (info.get('clips') or {}) and 'idle' in names:
            names['talk'] = names['idle']                  # a body with no clip for talking stands while it talks
        info['names'] = names
    say(f'ACTION {cid}: Mesh2Motion {body} clips {", ".join(need + list(paces))}' + (' (its own skeleton: played as they are)' if own else ''))
    return {key_of(x): {'clip': 'm2m_' + plain(x['do']), 'loops': bool(rep[plain(x['do'])]['loops'] if x.get('loops') is None else x['loops']),
                        'from': 'mesh2motion'} for x in good}


def scripted(glb, cid, body, stand, acts, info, say, style=None, edits=None):
    import motion_script as M
    import rig_clips as rc
    body = body or body_of(rc.read_glb(glb)[0]['nodes'])
    if body != 'human':
        raise ValueError(f'motion scripts are for people, and this one is built like {body or "nothing known"}')
    good = []
    for x in acts:
        if no_script(x['do']):
            say(f'ACTION {cid} "{x["do"]}": WARN {no_script(x["do"])}; left out')
        else:
            good.append(x)
    own = {n: f'{n}+{style}' if style else n for n in (SCRIPTED['idle'], SCRIPTED['talk'], *SCRIPTED['walks'])} if stand else {}
    own = {n: v for n, v in own.items() if not no_script(v)}
    need = list(dict.fromkeys(list(own.values()) + [x['do'] for x in good]))
    if not need:
        return {}
    tmp = Path(glb).with_name(Path(glb).stem + '__scr.glb')
    try:
        rep = M.play_on(glb, tmp, need, [own[n] for n in (SCRIPTED['idle'], SCRIPTED['talk']) if n in own], extra=edits)
        tmp.replace(glb)
    finally:
        tmp.unlink(missing_ok=True)
    if stand:
        walks = {n: rep[own[n]]['speed_mps'] for n in SCRIPTED['walks'] if n in own and rep[own[n]]['speed_mps'] > 0}
        names = {k: rep[own[SCRIPTED[k]]]['clip'] for k in ('idle', 'talk') if SCRIPTED[k] in own}
        if walks:
            names.update({n: rep[own[n]]['clip'] for n in walks})
            info['walk_speeds_mps'] = walks
            info.pop('walk_pick_mps', None)
            if style:                                      # which walk it takes is decided as without the style: a tired walk is slow,
                info['walk_pick_mps'] = M.speeds(glb, walks)               # and going by that it would jog to be there in time
        info['names'] = names
    played = set(need) | {M.split(n)[0] for n in need}
    for n in sorted(set(edits or {}) - played):
        say(f'ACTION {cid}: WARN its edit file changes the clip {n}, which it does not play; left as it is')
    for n in need:
        if rep[n].get('edited'):
            say(f'ACTION {cid}: {n} changed by its edit file: ' + ', '.join(json.dumps(c) for c in rep[n]['edited']))
    limits = sorted({rep[x['do']]['licence'] for x in good if rep[x['do']]['rig'] != 'mesh2motion'})
    say(f'ACTION {cid}: motion scripts {", ".join(need)}' + (f' ({"; ".join(limits)})' if limits else ''))
    return {key_of(x): {'clip': rep[x['do']]['clip'], 'loops': bool(rep[x['do']]['loops'] if x.get('loops') is None else x['loops']), 'from': 'script',
                        **({'needs_s': rep[x['do']]['length_s']} if M.is_gesture(x['do']) else {}),
                        **({'licence': rep[x['do']]['licence']} if rep[x['do']]['rig'] != 'mesh2motion' else {})} for x in good}


def place(keys, c, info, dur, head, total, say=print):
    """put a cast entry's actions over its clip track; after each one it goes on with what the track had there"""
    known = (info.get('clips') or {}).get('actions', {})
    for x in sorted(c.get('actions') or [], key=lambda x: x.get('during', [0.2, 0.8])[0]):
        got = known.get(key_of(x))
        if not got:
            say(f'ACTION {c["id"]} "{x["do"]}": WARN it has no clip; run the models step again')
            continue
        a, b = (round(min(max(head + f * dur, 0.0), total), 3) for f in x.get('during', [0.2, 0.8]))
        if b >= round(head + dur, 3):
            b = round(total, 3)                           # to the end of the scene: also through the cut to the next one
        if b - a < 0.9 * got.get('needs_s', 0):
            say(f'ACTION {c["id"]} "{x["do"]}": WARN it takes {got["needs_s"]:.1f} s and has {b - a:.1f} s here, so it is cut off; give it a longer `during`')
        after = [n for t, n in keys if t <= b][-1]
        keys = [k for k in keys if k[0] < a] + [[a, got['clip']]] + ([[b, after]] if b < total else []) + [k for k in keys if k[0] > b]
    out = []
    for t, n in keys:
        if not out or out[-1][1] != n:
            out.append([t, n])
    return out


def tracks(info, names, keys):
    """(clips, loop_clips) of a shot's character: what each name on its track plays, and which of them repeat"""
    cl = info['clips']
    real = cl.get('names', {})
    clips = {n: real.get(n, n) for n in names}
    loops = list(names)
    for act in cl.get('actions', {}).values():
        if act['clip'] not in clips and any(n == act['clip'] for _, n in keys):
            clips[act['clip']] = act['clip']
            if act['loops']:
                loops.append(act['clip'])
    return clips, loops


def used(clips, keys):
    """which sources besides the presets a clip track plays, for the credits"""
    plays = {clips.get(n, n) for _, n in keys}
    return sorted(k for k, m in MARK.items() if any(p.startswith(m) for p in plays))
