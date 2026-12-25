"""Props that change hands in a video script: who picks what up, puts it down, gives it to somebody or throws it, and when.

script3d.py calls this in two places. In the models step `add` makes each character's clips for its props (tools/hold.py).
In the shots step `plan` works out one scene: where everybody has to stand to reach, when each prop is in whose hands, and
which clips play. The prop is one object of the scene the whole time: it stands on the ground, follows the bone hold_<prop>
of whoever holds it, or flies.

In the script:
    a prop       "grip": {}                       it can be held; {} finds the hands from its size (tools/hold.py)
    a character  "holds": ["lantern"]             it has it from the start of every scene; ["sword", "shield"]: one in each hand
    in a cast    "holds": ["lantern"]             it has it from the start of this scene ([] for not)
    actions      {"do": "pick_up", "prop": "box", "during": [0.1, 0.3]}         the prop stands in the cast, with its `at`
                 {"do": "put_down", "prop": "box", "during": [0.8, 1.0]}        "at": [x, y] for a given place
                 {"do": "give", "prop": "box", "to": "mia", "during": [0.4, 0.6]}
                 {"do": "throw", "prop": "ball", "during": [0.4, 0.6]}          "to": [x, y] or somebody; "with": a movement
                 {"do": "sword_attack", "from": "script", "prop": "sword"}      any other action done with the prop in hand
up_m on pick_up and put_down: how high the prop stands (a table). An action begins at the start of `during` and takes the
time it needs. One that begins before the character's walk holds the walk back until it is done; any other comes after it.

Somebody can have two props at a time, one in each hand. The first goes in the right hand and the other in the left, or as
"side" in their grips says.

A script may be a little off: the character is moved so that the prop is within reach, and the step says so when it is far.
"""
import math, sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import hold as HO

DO = ('pick_up', 'put_down', 'give', 'throw')
THROW = HO.THROW
G = 9.81


def grips(d):
    return {p['id']: p for p in d.get('props', []) if p.get('id') and 'grip' in p}


def handles(x):
    """is this action one of ours"""
    return isinstance(x, dict) and x.get('prop') is not None and x.get('do') in DO


def held_first(d, c):
    """the props in a cast entry's hands when its scene starts"""
    own = next((p.get('holds') for p in d.get('characters', []) if p.get('id') == c.get('id')), None)
    return [p for p in c.get('holds', own) or [] if p in grips(d)][:2]


def both_hands(grip):
    """does the script itself say that this takes two hands (its size may say so too: tools/hold.py)"""
    return isinstance(grip, dict) and (grip.get('hands') == 2 or grip.get('at') == 'sides' or grip.get('carry') == 'front')


def sides(d, cid):
    """{prop: r or l} for what a character ever has in its hands together with something else, or None where that cannot be"""
    can, pairs, out = grips(d), look_through(d)[1].get(cid, []), {}
    for pid in [p for pair in pairs for p in pair]:
        if can[pid]['grip'].get('side'):
            out[pid] = can[pid]['grip']['side']
    left = list(pairs)
    while left:
        a, b = next((p for p in left if p[0] in out or p[1] in out), left[0])
        left.remove((a, b))
        if a not in out and b not in out:
            out[a] = 'r'
        for x, y in ((a, b), (b, a)):
            if x in out and y not in out:
                out[y] = 'l' if out[x] == 'r' else 'r'
        if out[a] == out[b]:
            return None
    return out


def throws_with(x):
    """the action whose clip a throw plays"""
    return {'do': x.get('with', THROW), 'from': x.get('from', 'script')}


def problems(d):
    """mistakes, in the words script3d.py check prints"""
    e, pairs = look_through(d)
    for cid, two in pairs.items():
        if not any(HO.problem(grips(d)[p]['grip']) for pair in two for p in pair) and sides(d, cid) is None:
            e.append(f'character {cid}: {" and ".join(sorted({p for pair in two for p in pair}))} cannot be told apart into a right and a left hand; '
                     'set "side" in their grips')
    return e


def look_through(d):
    """(mistakes, {character: [(prop, prop) it has in its hands at the same time]})"""
    e, can, people, pairs = [], grips(d), {c.get('id') for c in d.get('characters', [])}, {}
    for pid, p in can.items():
        if HO.problem(p['grip']):
            e.append(f'prop {pid}: {HO.problem(p["grip"])}')
    for c in d.get('characters', []):
        if len([p for p in c.get('holds', []) if p in can]) > 2:
            e.append(f'character {c.get("id")}: it has two hands, so it can hold two props with a grip')

    def takes(w, who, pid, has):
        """one more prop in its hands"""
        mine = has.setdefault(who, [])
        full = next((p for p in [*mine, pid] if both_hands(can[p]['grip'])), None) if mine else None
        if len(mine) > 1:
            e.append(f'{w}: {who} already holds {" and ".join(mine)}')
        elif full:
            e.append(f'{w}: {who} already holds {mine[0]}, and {full} takes both hands')
        elif mine and (mine[0], pid) not in pairs.setdefault(who, []) and (pid, mine[0]) not in pairs[who]:
            pairs[who].append((mine[0], pid))
        mine.append(pid)
    for sc in d.get('scenes', []):
        cast = [c for c in sc.get('cast') or [] if isinstance(c, dict)]
        ids = {c.get('id') for c in cast}
        has, todo = {}, []
        for c in cast:
            for p in held_first(d, c):
                takes(f'scene {sc.get("id")}', c.get('id'), p, has)
        stands = ids & set(can)
        for c in cast:
            for p in c.get('holds', []):
                if p not in can:
                    e.append(f'scene {sc.get("id")}: {c.get("id")} holds "{p}", which is no prop with a grip')
            for x in c.get('actions') or []:
                if isinstance(x, dict) and x.get('prop') is not None:
                    todo.append((start(x), c.get('id'), x))
        for _, who, x in sorted(todo, key=lambda k: k[0]):
            w, pid, do = f'scene {sc.get("id")}: {who}: {x.get("do")}', x['prop'], x.get('do')
            if pid not in can:
                e.append(f'{w}: "{pid}" is no prop with a grip (add "grip": {{}} to it)'); continue
            if who not in people:
                continue
            if do == 'pick_up':
                if pid not in stands:
                    e.append(f'{w}: {pid} does not stand in this scene; put it in the cast with its `at`')
                takes(w, who, pid, has); stands -= {pid}
                continue
            if pid not in has.get(who, []):
                e.append(f'{w}: it does not hold {pid} then'); continue
            if do == 'give':
                to = x.get('to')
                if to not in list(ids & people) or to == who:       # a list: `to` can be a place [x, y]
                    e.append(f'{w}: `to` must be another character of the scene'); continue
                has[who].remove(pid)
                takes(w, to, pid, has)
            elif do in ('put_down', 'throw'):
                has[who].remove(pid); stands |= {pid}
                to = x.get('to') if do == 'throw' else x.get('at')
                if to is not None and to not in list(ids) and not (isinstance(to, list) and len(to) == 2):
                    e.append(f'{w}: "{"to" if do == "throw" else "at"}" must be a place [x, y]' + (' or somebody in the scene' if do == 'throw' else ''))
    return e, pairs


def start(x):
    w = x.get('during')
    return float(w[0]) if isinstance(w, list) and w and isinstance(w[0], (int, float)) else 0.2


# ---------------------------------------------------------------- places on the ground
def heading(dx, dy):
    return math.degrees(math.atan2(dx, -dy))


def near(deg):
    return (deg + 180) % 360 - 180


def world(p, face, q):
    """the place q ([forward, left, up] of somebody at p who faces `face`) on the stage"""
    a = math.radians(face)
    return [p[0] + q[0] * math.sin(a) + q[1] * math.cos(a), p[1] - q[0] * math.cos(a) + q[1] * math.sin(a)]


class Mover:
    """one character's way through a scene: where it stands before and after its walk"""

    def __init__(self, c, head, dur):
        self.c, self.head, self.dur = dict(c), head, dur
        self.walks = 'move_to' in c
        m = c.get('move', [0.2, 0.8])
        self.t0, self.t1 = (head + m[0] * dur, head + m[1] * dur) if self.walks else (None, None)
        self.first = (self.t0, self.t1)
        self.fixed = {False: False, True: False}            # its place before and after the walk is settled
        self.clock = 0.0

    def after(self, t):
        return self.walks and t > (self.first[0] + self.first[1]) / 2

    def face(self, late):
        c = self.c
        if late or (not self.walks and 'turn_to_deg' in c and self.clock > self.head + 0.3 * self.dur):
            if 'turn_to_deg' in c:
                return float(c['turn_to_deg'])
        return heading(c['move_to'][0] - c['at'][0], c['move_to'][1] - c['at'][1]) if late else float(c.get('face_deg', 0))

    def look(self, late, f):
        """face that way there"""
        late = late or (not self.walks and 'turn_to_deg' in self.c and self.clock > self.head + 0.3 * self.dur)
        self.c['turn_to_deg' if late else 'face_deg'] = round(f, 2)

    def spot(self, late):
        return self.c['move_to' if late else 'at']

    def stand(self, late, target, q):
        """stand so that q, seen from here, is at `target`; returns how far that moved it"""
        key, old = 'move_to' if late else 'at', self.spot(late)
        if self.fixed[late]:
            return 0.0
        for _ in range(4):                                  # the way there changes a little as its end moves
            off = world([0, 0], self.face(late), q)
            self.c[key] = [round(target[0] - off[0], 4), round(target[1] - off[1], 4)]
        self.fixed[late] = True
        return math.dist(old, self.c[key])

    def book(self, t, length, late):
        """the time an action really starts: after what came before it, and not during the walk"""
        t = max(t, self.clock)
        if late:
            t = max(t, self.t1 + (0.45 if 'turn_to_deg' in self.c else 0.1))
        self.clock = t + length
        if self.walks and not late and self.t0 < self.clock:
            self.t0 = self.clock
            self.t1 = max(self.t1, self.t0 + 0.3)
        return t


def given_at(a, b):
    """how high two people of these heights have their hands when one gives the other something. The smaller one's elbows, so
    that nobody has to bend; but an arm that points down reaches nowhere, and they would stand inside each other, so for a
    much taller one it is higher: as low as an arm still reaches out, and not in the smaller one's face"""
    small, big = sorted((a, b))
    return round(max(0.65 * small, min(0.6 * big, 0.85 * small)), 3)


WALK_KEYS = ('move_to', 'move', 'turn_to_deg')


def contact_walk(sc, c):
    """a cast entry with a bounce on a soft piece (tools/contacts.py) as a walk to where it lands: what it does with a prop
    before the bounce comes first and holds the bounce back, and what comes after it is done where it lands, facing as it
    stood. Unchanged for anybody else"""
    x = next((x for x in sc.get('contacts') or [] if x.get('who') == c.get('id') and x.get('do') == 'bounce'
              and isinstance(x.get('at'), list) and len(x['at']) == 2), None)
    if x is None or 'move_to' in c:
        return c
    return dict(c, move_to=list(x['at']), move=list(x.get('during', [0.2, 0.6])), turn_to_deg=float(c.get('face_deg', 0)), contact=True)


def plan(d, sc, models, head, dur, total, say=print):
    """Works out one scene. Returns None when no prop with a grip is held in it, else {cast: the entries with their places
    and walks as they have to be, people: {id: {moves, spans}}, props: {id: {owners, rests, flights}}}.
    models None: only what clips it needs, as {(character, prop): [move, ...]}; a move made with something else in the other
    hand says so in `beside`"""
    dry, can = models is None, grips(d)
    cast = [contact_walk(sc, c) for c in sc.get('cast') or []]
    tall = {c['id']: float(c.get('height_m', 1)) for c in d.get('characters', [])}
    who = {c['id']: Mover(c, head, dur) for c in cast if c['id'] in tall}
    where = {c['id']: {'at': list(c['at']), 'face': float(c.get('face_deg', 0)), 'up': float(c.get('up_m', 0))} for c in cast if c['id'] in can}
    has = {cid: held_first(d, m.c) for cid, m in who.items()}
    for cid, mine in has.items():
        for p in [p for p in mine if not dry and p not in (models[cid].get('held') or {})]:
            say(f'scene {sc["id"]}: WARN {cid} has no clips to hold {p} with (see the models step); {p} is left out')
            mine.remove(p)
    todo = sorted(((head + start(x) * dur, cid, x) for cid, m in who.items() for x in m.c.get('actions') or [] if handles(x)), key=lambda k: k[0])
    people = {cid: {'moves': [], 'spans': [[0.0, None, p] for p in mine]} for cid, mine in has.items()}
    props = {}
    need = {(cid, p): [] for cid, mine in has.items() for p in mine}
    use = lambda pid: props.setdefault(pid, {'owners': [], 'rests': [], 'flights': []})
    for cid, mine in has.items():
        for p in mine:
            use(p)['owners'].append([0.0, cid])

    def ends(cid, pid, t):
        """it is no longer simply held from here on"""
        next(s for s in people[cid]['spans'][::-1] if s[2] == pid)[1] = t
        has[cid].remove(pid)

    def clip(cid, pid, do, up=0.0, yaw=0.0, name=None):
        """the finished clip for this moment, the one with the nearest turn; in a dry run a note that it is needed"""
        yaw = 5.0 * round(near(yaw) / 5)
        if dry:
            m = {'do': do, **({'up_m': round(up, 3)} if up else {}), **({'yaw': yaw} if yaw else {}), **({'with': name} if name else {}),
                 **({'beside': other} if (other := next((p for p in has[cid] if p != pid), None)) else {})}
            if m not in need.setdefault((cid, pid), []):
                need[cid, pid].append(m)
            return {'length_s': 2.0, 'switch_s': 1.0, 'middle': [0.3 * tall[cid], 0.0, up], 'rest': [0.3 * tall[cid], 0.0, up], 'rest_yaw': 0.0, 'yaw': yaw, 'speed': [3, 0, 2]}
        there = [m for m in (models[cid].get('held') or {}).get(pid, {}).get('moves', []) if m['do'] == do
                 and abs(m.get('up_m', 0) - round(up, 3)) < 0.002 and m.get('with') == name]
        best = min(there, key=lambda m: abs(near(m.get('yaw', 0) - yaw)), default=None)
        return best and {**best, 'prop': pid}

    def rest(pid, t, m, p, face, up):
        """where the prop stands after or before a move, from the one who makes it"""
        at, mid = world(p, face, m['rest']), world(p, face, m['middle'])
        turned = face + m['rest_yaw']
        use(pid)['rests'].append([t, [*at, m['rest'][2]], turned, p])
        where[pid] = {'at': mid, 'face': turned, 'up': up}

    for t, cid, x in todo:
        m, pid, do = who[cid], x['prop'], x['do']
        late = m.after(t)
        label = f'scene {sc["id"]}: {cid} {do} {pid}'
        if do == 'pick_up' and pid in where:
            w = where[pid]
            up = float(x.get('up_m', w['up']))
            guess = m.face(late) if m.fixed[late] or not late or 'turn_to_deg' in m.c else heading(w['at'][0] - m.c['at'][0], w['at'][1] - m.c['at'][1])
            k = clip(cid, pid, do, up, w['face'] - guess)
            if not k:
                say(f'{label}: WARN it has no clip for this; run the models step again'); continue
            off = near(w['face'] - guess - 90 * round((w['face'] - guess) / 90))
            if off and not m.fixed[late] and (dry or models[cid]['held'][pid]['grip']['carry'] == 'front'):
                k = clip(cid, pid, do, up, w['face'] - guess - off)     # with a hand on each side it is taken square on
                m.look(late, guess + off)
            far = m.stand(late, w['at'], k['middle'])
            if far > 0.6 * tall[cid] and not dry:
                say(f'{label}: it was {far:.2f} m too far from {pid}, so it stands closer')
            miss = math.dist(world(m.spot(late), m.face(late), k['middle']), w['at'])
            if miss > 0.08 * tall[cid] and not dry:
                say(f'{label}: WARN {pid} is {miss:.2f} m from where it can reach without walking')
            a = m.book(t, k['length_s'], late)
            on = a + k['switch_s']
            first = not use(pid)['owners'] and not props[pid]['rests']
            if first:                                       # it has stood here since the scene began
                rest(pid, 0.0, k, m.spot(late), m.face(late), up)
            props[pid]['owners'].append([on, cid])
            people[cid]['spans'].append([a + k['length_s'], None, pid])
            has[cid].append(pid)
        elif pid not in has[cid]:
            say(f'{label}: WARN it does not hold it then; left out'); continue
        elif do == 'put_down':
            up = float(x.get('up_m', 0))
            k = clip(cid, pid, do, up)
            if not k:
                say(f'{label}: WARN it has no clip for this; run the models step again'); continue
            if x.get('at'):
                m.stand(late, x['at'], k['middle'])
            a = m.book(t, k['length_s'], late)
            on = a + k['switch_s']
            ends(cid, pid, a)
            use(pid)['owners'].append([on, None])
            rest(pid, on, k, m.spot(late), m.face(late), up)
        elif do == 'give':
            to = x['to']
            other = who[to]
            up = given_at(tall[cid], tall[to])
            k, r = clip(cid, pid, 'give', up), clip(to, pid, 'take', up)
            if not k or not r:
                say(f'{label}: WARN there is no clip for this; run the models step again'); continue
            late2 = other.after(t)
            meet = world(m.spot(late), m.face(late), k['middle'])
            if not other.fixed[late2] and not late2:
                other.c['face_deg'] = m.face(late) + 180
            elif late2:
                other.c['turn_to_deg'] = m.face(late) + 180
            other.stand(late2, meet, r['middle'])
            lead = k['switch_s'] - r['switch_s']
            a = max(m.book(max(t, other.clock - lead, (other.t1 + 0.45 - lead) if late2 else 0), k['length_s'], late), 0)
            b = other.book(a + lead, r['length_s'], late2)
            ends(cid, pid, a)
            use(pid)['owners'].append([a + k['switch_s'], to])
            people[to]['moves'].append([b, b + r['length_s'], r])
            people[to]['spans'].append([b + r['length_s'], None, pid])
            has[to].append(pid)
        else:                                               # throw
            k = clip(cid, pid, do, name=throws_with(x)['do'])
            if not k:
                say(f'{label}: WARN there is no clip for this; left out'); continue
            to = x.get('to')
            if isinstance(to, str) and to in who:
                to = [*who[to].spot(who[to].after(t)), 0.68 * tall[to]]        # at the chest; it bounces off (tools/flinch.py)
            if to:
                f = heading(to[0] - m.spot(late)[0], to[1] - m.spot(late)[1])
                if late:
                    m.c['turn_to_deg'] = f
                elif not m.fixed[False]:
                    m.c['face_deg'] = f
            a = m.book(t, k['length_s'], late)
            on = a + k['switch_s']
            ends(cid, pid, a)
            use(pid)['owners'].append([on, None])
            props[pid]['flights'].append([on, k, m.spot(late), m.face(late), to])
        people[cid]['moves'].append([a, a + k['length_s'], k])
        if a + k['length_s'] > head + dur + 0.05 and not dry:
            say(f'{label}: WARN it ends {a + k["length_s"] - head - dur:.1f} s after the scene; give the scene more `hold_s` or start earlier')
    if dry:
        return need
    if not props:
        return None
    for cid, m in who.items():
        if m.c.pop('contact', None):                        # the bounce itself is contacts.py's: it gets back its place and when it starts
            for k in WALK_KEYS:
                m.c.pop(k, None)
            people[cid]['contact_from'] = m.t0
            continue
        if m.walks and (m.t0, m.t1) != m.first:
            if m.t1 - m.t0 < 0.6 * (m.first[1] - m.first[0]):
                say(f'scene {sc["id"]}: {m.c["id"]}: WARN its walk has only {m.t1 - m.t0:.1f} s left after what it does first; give the scene more time')
            m.c['move'] = [(m.t0 - head) / dur, min(1.0, (m.t1 - head) / dur)]
        m.c['actions'] = [x for x in m.c.get('actions') or [] if not handles(x)]
        if not m.c['actions']:
            m.c.pop('actions')
    return {'cast': [who[c['id']].c if c['id'] in who else c for c in cast if c['id'] not in props], 'people': people, 'props': props}


# ---------------------------------------------------------------- the models step
def add(c, d, info, glb, prop_glb, say=print):
    """the clips one character needs for every prop it ever has in its hands; info['held'][prop] says what was made"""
    cid = c['id']
    info.pop('held', None)
    need = {}
    for sc in d.get('scenes', []):
        for (who, pid), moves in (plan(d, sc, None, 0.0, 10.0, 10.0) or {}).items():
            if who == cid:
                mine = need.setdefault(pid, [])
                mine += [m for m in moves if m not in mine]
    if not need:
        return
    cl = info.get('clips') or {}
    real = cl.get('names', {})
    usual = [real.get(n, n) for n in ('idle', 'talk', 'turn', *(cl.get('walk_speeds_mps') or {}))]
    acts = cl.get('actions') or {}
    import clip_source as CS
    tmp = Path(glb).with_name(Path(glb).stem + '__held.glb')
    hand, held, swung = sides(d, cid) or {}, {}, {}
    beside = {pid: [m for m in moves if m.get('beside')] for pid, moves in need.items()}
    for pid, moves in need.items():
        moves = [dict(t) for t in dict.fromkeys(tuple((k, v) for k, v in m.items() if k != 'beside') for m in moves)]
        grip = dict(grips(d)[pid]['grip'])
        if pid in hand and HO.settle(grip, HO.Prop(prop_glb(pid)).size, float(info.get('height_m', 1)))['hands'] == 1:
            grip['side'] = hand[pid]
        with_it = {CS.key_of(x) for sc in d.get('scenes', []) for p in sc.get('cast') or [] if p.get('id') == cid
                   for x in p.get('actions') or [] if x.get('prop') == pid and not handles(x)}
        swings = swung[pid] = [acts[k]['clip'] for k in with_it if k in acts]
        thrown = {CS.key_of(throws_with(x)) for sc in d.get('scenes', []) for p in sc.get('cast') or [] for x in p.get('actions') or [] if handles(x) and x['do'] == 'throw'}
        clips = usual + [a['clip'] for k, a in acts.items() if k not in thrown]
        for m in moves:
            if m['do'] == 'throw':
                m['clip'] = next((a['clip'] for k, a in acts.items() if k in thrown and k.split('|')[1] == m['with']), None)
        try:
            rep = HO.add(glb, tmp, prop_glb(pid), pid, grip, clips, real.get('idle', 'idle'), moves, swings)
        except ValueError as err:
            tmp.unlink(missing_ok=True)
            say(f'HOLD {cid} {pid}: WARN {err}; it is not in its hands'); continue
        tmp.replace(glb)
        held = info.setdefault('held', {})
        held[pid] = rep
        g = rep['grip']
        say(f'HOLD {cid} {pid}: {g["hands"]} hand{"s" if g["hands"] == 2 else ""} at {g["at"] if isinstance(g["at"], str) else "its own point"}, '
            f'carried {g["carry"]}, {len(rep["clips"])} clips' + ''.join(f', {m["do"]}' for m in rep['moves']))
        for w in rep['warn']:
            say(f'HOLD {cid} {pid}: WARN {w}')
    # two at a time: the clips with the one in its hand once more, with the other one in the other hand
    for a, b in look_through(d)[1].get(cid, []):
        if a not in held or b not in held:
            continue
        full = next((p for p in (a, b) if held[p]['grip']['hands'] == 2), None)
        if full:
            say(f'HOLD {cid} {a} and {b}: WARN {full} takes both hands, so the other one hangs in the air; give one of them to somebody else or set "hands": 1')
            continue
        for one, two in ((a, b), (b, a)):
            # where the arm of `two` makes the movement itself, it comes first and `one` is put in the other hand
            mine = {x: n for x, n in held[two]['clips'].items() if two == (b if x in swung[b] else a)}
            moves = [m for m in held[two]['moves'] if any(n['beside'] == one and n['do'] == m['do'] and all(n.get(k) == m.get(k) for k in ('up_m', 'yaw', 'with'))
                                                          for n in beside[two])]
            if not mine and not moves:
                continue
            made = HO.also(glb, tmp, prop_glb(one), one, held[one]['grip'], [*mine.values(), *(m['hold_clip'] for m in moves)])
            tmp.replace(glb)
            for x, n in mine.items():
                for p, q in ((a, b), (b, a)):
                    held[p].setdefault('beside', {}).setdefault(q, {})[x] = made[n]
            for m in moves:
                m.setdefault('beside', {})[one] = made[m['hold_clip']]
        say(f'HOLD {cid} {a} and {b}: one in each hand, {len(held[a].get("beside", {}).get(b, {}))} clips')


# ---------------------------------------------------------------- the shots step
def clip_track(info, mine, keys, clips, loops, total):
    """the character's clip keys with its handling clips put in, and every clip that plays while it holds something
    exchanged for the one with the arms round the prop. clips and loops are added to"""
    held = info.get('held') or {}
    cut = sorted({k[0] for k in keys} | {round(v, 3) for a, b, _ in mine['moves'] for v in (a, b)}
                 | {round(v, 3) for a, b, _ in mine['spans'] for v in (a, b) if v is not None})
    out = []
    for t in cut:
        if t >= total:
            continue
        move = next((k for a, b, k in mine['moves'] if a - 1e-3 <= t < b - 1e-3), None)
        has = [p for a, b, p in mine['spans'] if a - 1e-3 <= t and (b is None or t < b - 1e-3)]
        if move:
            other = next((p for p in has if p != move.get('prop')), None)
            name = move.get('beside', {}).get(other) or move['hold_clip']
            clips[name] = name
        else:
            name = [n for at, n in keys if at <= t + 1e-6][-1]
            own = clips.get(name, name)
            one = held.get(has[0], {}) if has else {}
            got = (one.get('beside', {}).get(has[1], {}).get(own) if len(has) > 1 else None) or one.get('clips', {}).get(own)
            if got:
                new = '__'.join([name, *has])
                clips[new] = got
                if name in loops and new not in loops:
                    loops.append(new)
                name = new
        if not out or out[-1][1] != name:
            out.append([t, name])
    return out


def used(mine):
    """which sources besides the presets its thrown clips come from, for the credits"""
    import clip_source as CS
    return sorted(k for k, m in CS.MARK.items() if any(str(x[2].get('clip')).startswith(m) for x in mine['moves']))


def attach(cid, p):
    """what the shot needs on a character for the props it holds: a point on each one's bone"""
    return [{'bone': f'hold_{pid}', 'name': f'{cid}__{pid}', 'offset': [0, 0, 0]} for pid, v in p['props'].items()
            if any(who == cid for _, who in v['owners'])]


def euler(R):
    """degrees (x, y, z) of R = Rz Ry Rx"""
    y = math.asin(max(-1.0, min(1.0, -R[2][0])))
    if abs(R[2][0]) > 0.99999:
        return [math.degrees(math.atan2(-R[1][2], R[1][1])), math.degrees(y), 0.0]
    return [math.degrees(v) for v in (math.atan2(R[2][1], R[2][2]), y, math.atan2(R[1][0], R[0][0]))]


def flight(t0, k, p, face, to, ground, fps, total, size, touch=None, start=None):
    """(place keys, turn keys, where it ends) of a thrown prop: a throw's arc, two small bounces, then it lies still. It touches the
    ground with the lowest corner of its box, never deeper, and is turned in the air so that it lands nearly upright.
    to: [x, y] on the ground, or [x, y, how high over it]. touch(t, x, v, r): the way out of a body that a ball at x with radius r
    runs into, or None (flinch.py). start: [x, y, z] where it leaves the hand, when that is known better than from the clip
    (a contact's baked clip: contacts.py `releases`)"""
    a = math.radians(face)
    F, L = np.array([math.sin(a), -math.cos(a), 0]), np.array([math.cos(a), math.sin(a), 0])
    U = np.array([0, 0, 1.0])
    z0 = ground(*p)
    q = k['rest']
    x = np.array([p[0], p[1], z0]) + q[0] * F + q[1] * L + q[2] * U
    if start is not None:
        x = np.array(start, float)
    v = k['speed'][0] * F + k['speed'][1] * L + k['speed'][2] * U
    if to:
        d = np.array([to[0], to[1], ground(*to[:2]) + (to[2] if len(to) > 2 else 0)]) - x
        up = max(v[2], 0.6 * math.hypot(d[0], d[1]), 1.1 * math.sqrt(2 * G * max(d[2], 0)))
        T = (up + math.sqrt(max(up * up - 2 * G * d[2], 0.01))) / G
        v = np.array([d[0] / T, d[1] / T, up])
    M = np.array([[1, 0, 0], [0, 0, -1], [0, 1, 0.0]])      # a model's axes (Y up) to the script's (Z up)
    base = HO.turn(U, face - 90) @ (M @ np.array(k['turn']) @ M.T)
    side = np.cross(U, v / max(np.linalg.norm(v[:2]), 1e-6))
    lo, hi = k.get('box') or ([0, 0, 0], [0, 0, 0])
    C = np.array([[a, b, c] for a in (lo[0], hi[0]) for b in (lo[1], hi[1]) for c in (lo[2], hi[2])], float) @ M.T
    deep = lambda R: -float((C @ R.T)[:, 2].min())          # how far its lowest corner is under its own origin
    fall = (v[2] + math.sqrt(max(v[2] ** 2 + 2 * G * (x[2] - ground(*(to or p)[:2])), 0.01))) / G
    stands = max(range(-180, 180, 5), key=lambda a: (HO.turn(side, a) @ base)[2, 2])        # the turn after which it is upright
    full = stands + 335 if stands + 335 <= 520 * fall else stands + 25      # once round and 25 degrees short, or only tipped
    pos, rot, t, bounces, spin, ang = [], [], t0, 0, full / fall, 0.0
    dt = 1 / fps
    R, last, landed, w = base, None, None, 0.0
    middle, r = C.mean(0), 0.5 * float(np.median(np.array(hi, float) - lo))
    while t < total + dt:
        e = euler(R)
        if last:
            e = [b + near(c - b) for b, c in zip(last, e)]
        last = e
        pos.append([round(t, 4), [round(float(c), 4) for c in x], 'linear'])
        rot.append([round(t, 4), [round(c, 2) for c in e], 'linear'])
        if bounces > 2 and w >= 1:
            break
        out = None
        for s in dt * np.arange(1, 9) / 8 if touch and bounces < 3 else ():       # in small steps, or it is through him in one frame
            out = touch(t + s, x + v * s - 0.5 * G * s * s * U + R @ middle, v - G * s * U, r)
            if out is not None:
                break
        step = dt if out is None else float(s)
        x, v, t = x + v * step - 0.5 * G * step * step * U, v - G * step * U, t + step
        if out is not None:
            v = 0.8 * (v - 1.35 * (v @ out) * out)
        if landed is None:
            ang += spin * step
            R = HO.turn(side, ang) @ base
        else:                                               # it comes to stand while it bounces, by the shortest way
            t1, Ra, Rb, long = landed
            w = float(HO.ease(t, t1, t1 + long))
            R = HO.mix(Ra[None], Rb[None], np.array([w]))[0]
        low = ground(float(x[0]), float(x[1])) + deep(R)
        if x[2] < low or bounces > 2:
            x[2] = low
            if landed is None:
                u = R[:, 2]
                tip = math.degrees(math.acos(max(-1.0, min(1.0, u[2]))))
                axis = np.cross(u, U)
                Rb = (HO.turn(axis, tip) if np.linalg.norm(axis) > 1e-6 else np.eye(3)) @ R
                landed = (t, R, Rb, max(0.3, tip / 200))
            if bounces > 2:
                v = np.zeros(3) + G * dt * U                # it only settles
            elif v[2] < 0:
                bounces += 1
                v = np.array([0.45 * v[0], 0.45 * v[1], -0.32 * v[2]])
    return pos, rot, [float(x[0]), float(x[1])]


def objects(p, models, ground, fps, total, hits=None):
    """(objects, tracks, subjects) of the scene's handled props. hits: flinch.Hits, the bodies that a thrown one bounces off"""
    objs, tracks, subjects = [], [], []
    for pid, v in p['props'].items():
        info = models[pid]
        holders = list(dict.fromkeys(w for _, w in v['owners'] if w))
        for cid in holders:
            h = models[cid]['height_m']
            objs.append({'name': f'{cid}__{pid}', 'parent': cid, 'pos': [round(0.2 * h, 3), 0, round(0.5 * h, 3)], 'rot': [0, 0, 0], 'group': 'lead', 'shapes': []})
        pos, rot, seen = [], [], []
        for t, at, face, foot in v['rests']:
            z = ground(*foot)
            pos.append([round(t, 4), [round(at[0], 4), round(at[1], 4), round(z + at[2], 4)], 'step'])
            rot.append([round(t, 4), [0, 0, round(face - 90, 2)], 'step'])
        for t, k, foot, face, to, *start in v['flights']:
            thrower = next((w for on, w in reversed(v['owners']) if w and on < t), None)
            a, b, _ = flight(t, k, foot, face, to, ground, fps, total, 0,
                             hits and (lambda t_, x, v_, r: hits.touch(t_, x, v_, r, pid, thrower)), start=start[0] if start else None)
            pos += a; rot += b
        pos.sort(key=lambda k: k[0]); rot.sort(key=lambda k: k[0])
        if not pos:                                         # in somebody's hands the whole scene
            pos, rot = [[0.0, [0, 0, 0], 'step']], [[0.0, [0, 0, 0], 'step']]
        size = float(info['height_m'])
        ob = {'name': pid, 'parent': None, 'pos': pos[0][1], 'rot': rot[0][1], 'group': 'lead',
              'shapes': [{'prim': 'cyl', 'size': [0.8 * size, 0.8 * size, size], 'at': [0, 0, size / 2], 'rot': [0, 0, 0], 'color': '#8A6A3B'}],
              'model': {'glb': f'assets/{info["glb"]}'}}
        if holders:
            ob['follow'] = {'anchors': [f'{cid}__{pid}' for cid in holders]}
            now = [[0.0, None]] + [o for o in v['owners']]
            ob['props'] = {f'w_{cid}__{pid}': 1.0 if v['owners'][0] == [0.0, cid] else 0.0 for cid in holders}
            for cid in holders:
                w = [[round(t, 4), 1.0 if o == cid else 0.0, 'step'] for t, o in now]
                w = [k for i, k in enumerate(w) if i + 1 == len(w) or w[i + 1][0] > k[0]]
                tracks.append({'object': pid, 'prop': f'set:w_{cid}__{pid}', 'keys': w})
        objs.append(ob)
        for name, keys in (('pos', pos), ('rot', rot)):
            if len(keys) > 1:
                tracks.append({'object': pid, 'prop': name, 'keys': keys})
        if v['rests'] or v['flights']:
            subjects.append({'id': pid, 'height': size, 'keys': [k[:2] for k in pos]})
    return objs, tracks, subjects
