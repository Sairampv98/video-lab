"""From one video script (schemas/video_script.v1.json) to rendered 3D shots: pictures list, models, places, shots.

    python -I tools/script3d.py new      FOLDER [--title T] [--job]              a project that runs: script.json, look.json, job.json
    python -I tools/script3d.py check    SCRIPT.json                             every mistake, in plain sentences
    python -I tools/script3d.py pictures SCRIPT.json --out OUT [--pictures DIR]   picture prompts + what is still missing
    python -I tools/script3d.py models   SCRIPT.json --out OUT [--pictures DIR]   sheet3d builds (stand-ins where pictures are missing)
    python -I tools/script3d.py env      SCRIPT.json --out OUT [--only ID]       rootcause land, trees, rocks; sculta set pieces
    python -I tools/script3d.py vo       SCRIPT.json --out OUT                   OUT/<id>.vo.json for tools/voice.py
    python -I tools/script3d.py shots    SCRIPT.json --out OUT                   one shot spec per scene, scenes.v1, clips.json
    python -I tools/script3d.py godot    SCRIPT.json --out OUT [--only S01]      Godot project, import, previz2godot per shot
    python -I tools/script3d.py render   SCRIPT.json --out OUT [--only S01] [--look outdoor|anime] [--frames N] [--paint]
    python -I tools/script3d.py pages    SCRIPT.json --out OUT [--only S02]      page scenes (maps, words, sketches) and cards (tools/pages.py)
    python -I tools/script3d.py vfx      SCRIPT.json --out OUT [--only S08]      effects, cards, layouts, on-screen text (tools/vfx.py)
    python -I tools/script3d.py mix      SCRIPT.json --out OUT                   voice + cut sounds -> OUT/mix.wav (tools/mix.py)
    python -I tools/script3d.py verify   SCRIPT.json --out OUT                   checks the delivered video -> OUT/verify.json

Everything is deterministic: the same script, pictures and seeds give the same files. Every step writes plain files a person
can open and change (the shot specs, the Godot scenes, env.json); later steps read those files, not this script's memory.

Coordinates. A stage is metres, Z up, centred on the flattest spot of the generated land: +X is the default camera's right,
+Y away from it. Characters face +X in their GLBs (sheet3d's convention), so a character turned face_deg degrees gets
rot z = face_deg - 90 (face_deg 0 looks at the camera, -Y).

Where the pictures go: PICTURES/<id>/<id>_<view>.png (or .jpg/.jpeg/.webp; plain <view>.png works too). Views: front, back,
left, right, top, a45, a-45, a135, a-135 (also front_left, front_right, back_left, back_right), hand_back, hand_side.
Environments take one optional picture, PICTURES/<env id>/<env id>_wide.png, whose colours set the sky, ground and fog.

Programs (studio.env or the environment): SHEET3D, SCULTA (default: the repo's sheet3d/bin/<os>/), ROOTCAUSE, GODOT, FFMPEG,
EFFECTCRAFT_CLI (the vfx step).
"""
import argparse, hashlib, json, math, os, random, re, shutil, struct, subprocess as sp, sys, time
from pathlib import Path

HERE = Path(__file__).resolve().parent
STUDIO = HERE.parent
REPO = STUDIO.parent
sys.path.insert(0, str(HERE))
from paths import P  # noqa: E402
import model_edit as ME  # noqa: E402
import mesh_quality as MQ  # noqa: E402
import script_check as SC  # noqa: E402
import clip_source as CS  # noqa: E402
import handling as HD  # noqa: E402
import face_cues as FC  # noqa: E402  (lips and face cues in the shots, batch 82)
import bends as BE         # noqa: E402
import meadow as MD        # noqa: E402
import mist as MI          # noqa: E402
import rain as RN          # noqa: E402
import contacts as CT      # noqa: E402
import flinch as FL        # noqa: E402
import char_edit as CE     # noqa: E402
import shelf as SH         # noqa: E402

WIN = sys.platform == 'win32'
EXE = '.exe' if WIN else ''
BIN = REPO / 'sheet3d' / 'bin' / ('windows' if WIN else 'linux')
IMG_EXT = ('.png', '.jpg', '.jpeg', '.webp')

VIEWS = [  # (file names accepted, sheet3d flag, angle)
    (('front',), '--front', None), (('back',), '--back', None), (('left',), '--left', None), (('right',), '--right', None),
    (('top',), '--top', None), (('a45', 'front_left'), '--angled', 45), (('a-45', 'front_right'), '--angled', -45),
    (('a135', 'back_left'), '--angled', 135), (('a-135', 'back_right'), '--angled', -135),
    (('hand_back',), '--hand-back', None), (('hand_side',), '--hand-side', None)]
SHOTS = ('establishing', 'wide', 'two_shot', 'medium', 'close', 'over_shoulder', 'orbit', 'keys')
TERRAIN = {'gentle': 40.0, 'hilly': 90.0, 'mountain': 200.0}
SUN_ELEV = {'morning': 20.0, 'noon': 58.0, 'golden_hour': 10.0, 'dusk': 4.0, 'night': 25.0}
CLOUDS = {'clear': 0.1, 'fair': 0.35, 'cloudy': 0.65, 'overcast': 0.9}
# rootcause has no Indian species yet; some of its species are too heavy to plant 70 times (live oak 364k triangles,
# American elm 578k, southern magnolia 99k, against 8k for the beech), so those are swapped for the beech
# A place under water (biome "under_water"): rootcause's temperate land as the sea bed, its plants' places for water
# plants made with sculta, and a blue fog that hides the distance with the light coming from straight above.
UNDER_WATER = {'land_biome': 'temperate', 'plants': 'kelp', 'light_from_above': True, 'sun_dir': [0.08, -0.99, 0.1], 'sun_color': [0.75, 0.92, 1.0], 'sun_energy': 1.3,
               'sky_top': [0.32, 0.62, 0.78], 'sky_horizon': [0.06, 0.27, 0.42], 'ground': [0.58, 0.53, 0.38],
               'ambient_energy': 0.7, 'fog_color': [0.05, 0.25, 0.38], 'fog_density': 0.045, 'exposure': 1.0, 'saturation': 1.1,
               'shadow_distance': 40.0}
KELP = '''units("m")
_s0 = tube([(0.12 * sin(i * 0.7), 0.05 * cos(i * 0.9), i * {step}) for i in range(13)], r=0.035)
_s1 = tube([(0.12 * sin(i * 0.7 + 2.1), 0.05 * cos(i * 0.9 + 2.1), i * {step}) for i in range(13)], r=0.03) | move(0.25, 0.1, 0)
_s2 = tube([(0.12 * sin(i * 0.7 + 4.2), 0.05 * cos(i * 0.9 + 4.2), i * {step} * 0.8) for i in range(13)], r=0.03) | move(-0.15, 0.22, 0)
plant = union([_s0, _s1, _s2]) | mat("kelp", color=(0.28,0.42,0.16), roughness=0.6)
'''
# A volcano (biome "volcano"): rootcause's temperate land, bare of trees, with a dark cone far behind the stage whose
# crater and streams of lava glow, the streams on the side that faces the stage (sculta's -Y is the stage's -Y), under a
# sky the colour of smoke.
VOLCANO_CONE = '''units("m")
volcano = cone(45, 9, 38, segs=48) | cut(cone(6, 9.6, 7, segs=32, z0=32)) | align_z0(0) | mat("basalt", color=(0.09,0.08,0.08), roughness=0.95)
_pool = cyl(6.6, 1.2, segs=32, z0=31.6)
_s1 = tube([((9 + (38 - z) * 0.947) * 0.97, 0, z + 0.25) for z in [37.5, 30, 22, 14, 7]], r=1.0) | rot(0, 0, -100)
_s2 = tube([((9 + (38 - z) * 0.947) * 0.97, 0, z + 0.25) for z in [37.5, 31, 25, 19]], r=0.8) | rot(0, 0, -60)
lava = union([_pool, _s1, _s2]) | mat("lava", color=(1.0,0.35,0.05), emissive=(1.0,0.32,0.04), roughness=0.4)
'''
VOLCANO = {'land_biome': 'temperate', 'plants': None, 'light_from_above': False, 'backdrop': VOLCANO_CONE, 'backdrop_at': [0.0, 150.0],
           'sun_color': [1.0, 0.62, 0.4], 'sun_energy': 1.1, 'sky_top': [0.33, 0.3, 0.3], 'sky_horizon': [0.62, 0.42, 0.3],
           'ground': [0.16, 0.14, 0.13], 'ambient_energy': 0.5, 'fog_color': [0.45, 0.36, 0.31], 'fog_density': 0.006,
           'exposure': 1.0, 'saturation': 1.05}


def street_sculta(houses=7, seed=7):
    """A city street in sculta (metres, Z up): a road 7 m wide running away from the camera along +Y, a raised pavement
    on each side and a row of plain houses behind each pavement, with roofs, doors and windows of their own colours.
    The road's top is 2 cm above the stage's ground, the pavements' 17 cm; the houses go 3 m into the ground, so a
    gently rolling land does not show under them."""
    import random
    rnd = random.Random(seed)
    walls = [(0.82, 0.74, 0.62), (0.7, 0.42, 0.33), (0.86, 0.82, 0.72), (0.55, 0.6, 0.66), (0.78, 0.62, 0.45), (0.62, 0.66, 0.55)]
    lines = ['units("m")',
             'road = box(7, 104, 0.6, z0=-0.58) | move(0, 22, 0) | mat("asphalt", color=(0.17,0.17,0.18), roughness=0.9)',
             'lines = [box(0.15, 3, 0.02, z0=0.02) | move(0, -28 + i * 6, 0) for i in range(17)] | mat("paint", color=(0.92,0.9,0.82), roughness=0.6)',
             'pavement_l = box(2.6, 104, 0.75, z0=-0.58) | move(-4.8, 22, 0) | mat("paving", color=(0.6,0.6,0.58), roughness=0.85)',
             'pavement_r = box(2.6, 104, 0.75, z0=-0.58) | move(4.8, 22, 0) | mat("paving", color=(0.6,0.6,0.58), roughness=0.85)']
    for side, sx in (('l', -1), ('r', 1)):
        y = -26.0
        for k in range(1, houses + 1):
            w, h, d = rnd.uniform(6.5, 9.0), rnd.uniform(6.0, 10.5), rnd.uniform(7.0, 9.0)
            x, yc, c = sx * (6.3 + d / 2), y + w / 2, walls[rnd.randrange(len(walls))]
            roof = f'cone({max(w, d) * 0.7072:.3f}, 0.01, {rnd.uniform(2.0, 3.2):.2f}, segs=4, z0={h:.2f}) | rot(0, 0, 45) | scale({d / max(w, d):.3f}, {w / max(w, d):.3f}, 1)'
            door = f'box(0.12, 1.1, 2.1, z0=0.17) | move({-sx * d / 2:.3f}, 0, 0)'
            win = ' | '.join(f'add(box(0.12, 1.2, 1.3, z0={z}) | move({-sx * d / 2:.3f}, {dy}, 0))' for z in (3.2, 6.0) if z + 1.6 < h for dy in (-w / 4, w / 4))
            lines.append(f'house_{side}_{k} = box({d:.2f}, {w:.2f}, {h + 3:.2f}, z0=-3) | add({roof}) | move({x:.3f}, {yc:.3f}, 0) '
                         f'| mat("wall_{side}{k}", color=({c[0]}, {c[1]}, {c[2]}), roughness=0.8)')
            lines.append(f'front_{side}_{k} = {door}' + (f' | {win}' if win else '') + f' | move({x:.3f}, {yc:.3f}, 0) | mat("frames", color=(0.2,0.24,0.3), roughness=0.5)')
            y += w + rnd.uniform(0.0, 0.6)
    return '\n'.join(lines) + '\n'


CITY_STREET = {'land_biome': 'temperate', 'plants': None, 'rocks': False, 'light_from_above': False, 'backdrop': street_sculta(),
               'backdrop_at': [0.0, 0.0], 'backdrop_sink': 0.0, 'ground': [0.36, 0.36, 0.37], 'fog_density': 0.004, 'saturation': 1.1}
PLACES = {'under_water': UNDER_WATER, 'volcano': VOLCANO, 'city_street': CITY_STREET}     # settings that are not a rootcause biome
PLACE_META = ('land_biome', 'plants', 'rocks', 'light_from_above', 'backdrop', 'backdrop_at', 'backdrop_sink')    # the rest is its palette
HEAVY_TREES = {'live_oak': 'european_beech', 'american_elm': 'european_beech', 'southern_magnolia': 'european_beech'}
COLOURS = {  # colour words in the script -> sRGB 0..1, longest match first
    'golden-tan': (0.78, 0.58, 0.32), 'golden': (0.85, 0.64, 0.25), 'gold': (0.9, 0.7, 0.2), 'tan': (0.76, 0.6, 0.42),
    'light-grey': (0.76, 0.76, 0.78), 'light grey': (0.76, 0.76, 0.78), 'grey': (0.55, 0.55, 0.58), 'gray': (0.55, 0.55, 0.58),
    'reddish-brown': (0.6, 0.32, 0.18), 'dark-brown': (0.3, 0.2, 0.12), 'dark brown': (0.3, 0.2, 0.12), 'brown': (0.45, 0.3, 0.18),
    'deep red': (0.62, 0.1, 0.1), 'red': (0.78, 0.15, 0.12), 'leaf-green': (0.32, 0.62, 0.25), 'green': (0.25, 0.55, 0.25),
    'mustard-yellow': (0.85, 0.66, 0.16), 'mustard': (0.85, 0.66, 0.16), 'yellow': (0.95, 0.82, 0.2), 'cream': (0.95, 0.9, 0.78),
    'white': (0.95, 0.95, 0.95), 'black': (0.08, 0.08, 0.08), 'pink': (0.95, 0.6, 0.68), 'blue': (0.2, 0.4, 0.8),
    'orange': (0.92, 0.5, 0.15), 'purple': (0.5, 0.25, 0.6)}


# ---------------------------------------------------------------- small helpers

KINDS = ('3d', 'page', 'layout')
PAGE_TYPES = ('map', 'words', 'strip', 'end_card', 'html')
LAYOUTS = ('split', 'columns', 'triptych')


def kind_of(sc):
    """3d (Godot), page (a drawn page: tools/pages.py) or layout (other scenes' clips side by side: tools/vfx.py)"""
    return sc.get('kind', '3d')


def vo_text(sc):
    """the narration as one string, whether vo is a string or a list of lines for several voices"""
    v = sc.get('vo') or ''
    return ' '.join(x.get('text', '') for x in v) if isinstance(v, list) else v

def prog(name, default):
    return P(name, str(default))


def run(cmd, cwd=None, timeout=3600):
    t = time.time()
    r = sp.run([str(c) for c in cmd], cwd=cwd, capture_output=True, text=True, encoding='utf-8', errors='replace', timeout=timeout)
    return r.returncode, r.stdout + r.stderr, time.time() - t


def jload(p):
    return json.loads(Path(p).read_text(encoding='utf-8'))


def jsave(p, d, indent=1):
    p = Path(p)
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(d, indent=indent), encoding='utf-8')


def sha(paths, extra=''):
    h = hashlib.sha256(extra.encode())
    for p in paths:
        h.update(Path(p).name.encode())
        h.update(Path(p).read_bytes())
    return h.hexdigest()[:16]


def colour_of(text, fallback):
    t = (text or '').lower()
    best = None
    for k in sorted(COLOURS, key=len, reverse=True):
        i = t.find(k)
        if i >= 0 and (best is None or i < best[0]):
            best = (i, COLOURS[k])
    return best[1] if best else fallback


def hexc(rgb):
    return '#%02X%02X%02X' % tuple(max(0, min(255, round(c * 255))) for c in rgb)


# ---------------------------------------------------------------- the script

class Script:
    def __init__(self, path, pictures=None):
        self.path = Path(path).resolve()
        self.pictures = pictures                    # --pictures: where the floor plans are, if not beside the script
        self.d, bad = SC.read(path)
        self.errors, self.notes = [bad] if bad else [], []
        if bad:
            self.d = {'scenes': []}
            return
        self.errors, self.notes, clean, told = SC.schema_problems(self.d)
        self._check(clean, told)

    def _check(self, d, told):
        """The names one part of the script gives another. `d` is the script without the values the schema check
        (tools/script_check.py) refused; `told` holds the fields it reported, so nothing is said twice."""
        e = self.errors

        def new(x, k):
            return (id(x), k) not in told and (id(x), '*') not in told

        def missing(name, options, where):
            near = SC.close_to(name, options)
            return f'"{name}" is not {where}' + (f'; did you mean "{near}"?' if near else f' ({", ".join(options)})' if options else ' (there are none)')
        if any(kind_of(x) == '3d' for x in d.get('scenes', [])):
            for k in ('style', 'characters', 'environments'):
                if k not in d and new(d, k):
                    e.append(f'"{k}" is missing (3d scenes need it)')

        def whole(k):       # a list with a refused entry, or one without its id, can't tell which names are wrong
            return new(d, k) and all(x.get('id') for x in d.get(k, []))
        ids = {}
        for kind in ('characters', 'props', 'environments'):
            for x in d.get(kind, []):
                i = x.get('id', '')
                if i and i in ids:
                    e.append(f'id "{i}" is used twice ({ids[i]} and {kind})')
                ids[i] = kind
        props = [x['id'] for x in d.get('props', []) if x.get('id')]
        actors = [x['id'] for x in d.get('characters', []) if x.get('id')] + props
        for c in d.get('characters', []):
            for f in ('wears', 'holds'):
                for p in c.get(f, []):
                    if p is not None and p not in props and whole('props'):
                        e.append(f'character {c.get("id")}: {f} {missing(p, props, "in props")}')
        envs = {x['id']: x for x in d.get('environments', []) if x.get('id')}
        for env in envs.values():
            for sp_ in env.get('set_pieces', []):
                where = f'environment {env["id"]}, set piece {sp_.get("id")}'
                if not any(k in sp_ or not new(sp_, k) for k in ('sculta', 'prop', 'rock', 'loverocks', 'floor_plan', 'room', 'water', *BE.PIECES)):
                    e.append(f'{where}: it needs one of sculta, prop, rock, loverocks, floor_plan, room, water, flag, sheet or soft_ball')
                if 'room' in sp_:                          # cloud batch 34: a room from measurements, every impossible number named
                    import room as RM
                    e += RM.problems(sp_['room'], where, props if whole('props') else ())
                if 'floor_plan' in sp_ and not (isinstance(sp_['floor_plan'], dict) and sp_['floor_plan'].get('picture')
                                                and float(sp_['floor_plan'].get('width_m', 0) or 0) > 0):
                    e.append(f'{where}: floor_plan needs a picture and width_m')
                if 'prop' in sp_ and sp_['prop'] not in props and whole('props'):
                    e.append(f'{where}: prop {missing(sp_["prop"], props, "in props")}')
        seen = set()
        for s in d.get('scenes', []):
            sid = s.get('id', '')
            if sid and sid in seen:
                e.append(f'scene id "{sid}" is used twice')
            seen.add(sid)
            kind = kind_of(s)
            if kind not in KINDS or not new(s, 'kind'):
                continue
            if isinstance(s.get('vo'), (str, list)) and not vo_text(s).strip() and all(new(x, 'text') for x in s['vo'] if isinstance(x, dict)):
                e.append(f'scene {sid}: vo (the narration) is empty')
            for n, ln in enumerate(s['vo'] if isinstance(s.get('vo'), list) else [], 1):
                if isinstance(ln, dict) and ln.get('who') not in (None, '', 'Narrator') and not ln.get('voice') and ln['who'] not in d.get('voices', {}):
                    # the narrator speaks with the script's voice, as vo_lines gives it
                    e.append(f'scene {sid}, vo line {n}: there is no voice for "{ln["who"]}"; add it to "voices"')
            if kind == 'page':
                if 'page' not in s and new(s, 'page'):
                    e.append(f'scene {sid}: a page scene needs "page"; page.type is one of {", ".join(PAGE_TYPES)}')
                continue
            if kind == 'layout':
                if 'layout' not in s and new(s, 'layout'):
                    e.append(f'scene {sid}: a layout scene needs "layout"; layout.type is one of {", ".join(LAYOUTS)}')
                others = [x['id'] for x in d.get('scenes', []) if x.get('id') and x['id'] != sid]
                for pnl in (s.get('layout') or {}).get('panels', []):
                    pnl = pnl.get('scene') if isinstance(pnl, dict) else pnl
                    if pnl is not None and pnl not in others and whole('scenes'):
                        e.append(f'scene {sid}: layout panel {missing(pnl, others, "another scene")}')
                continue
            if 'environment' in s and s['environment'] not in envs:
                if whole('environments'):
                    e.append(f'scene {sid}: environment {missing(s["environment"], list(envs), "in environments")}')
            elif 'environment' not in s and new(s, 'environment'):
                e.append(f'scene {sid}: "environment" is missing (a 3d scene needs a place)')
            pieces = [p['id'] for p in envs.get(s.get('environment'), {}).get('set_pieces', []) if p.get('id')]
            cast = [c['id'] for c in s.get('cast', []) if c.get('id')]
            for c in cast:
                if c not in actors and whole('characters') and whole('props'):
                    e.append(f'scene {sid}: cast {missing(c, actors, "a character or prop")}')
            if 'camera' not in s and new(s, 'camera'):
                e.append(f'scene {sid}: "camera" is missing; camera.shot is one of {", ".join(SHOTS)}')
            cam = s.get('camera', {})
            if 'camera' in s and 'shot' not in cam and new(cam, 'shot'):
                e.append(f'scene {sid}: "camera.shot" is missing; it is one of {", ".join(SHOTS)}')
            for i in [x for x in cam.get('on', []) if x is not None] + ([cam['from']] if cam.get('from') else []):
                if i not in cast + pieces and new(s, 'cast') and all(c.get('id') for c in s.get('cast', [])) and s.get('environment') in envs:
                    e.append(f'scene {sid}: camera {missing(i, cast + pieces, "in this scene (its cast or the set pieces of its place)")}')
        e += CS.problems(d) + HD.problems(d) + CT.problems(d) + BE.problems(d) + CE.problems(d, self.path.parent) + SH.problems(d) + MD.problems(d) + MI.problems(d) + RN.problems(d)
        e += SC.reference_problems(d, self.path, self.pictures)
        e += SC.later_problems(d, self.stand_in)          # what a later step would refuse, said now (spec desk-script S11)
        self.notes += SC.later_notes(d)                   # warnings that never stop a run (spec direction D1, D3)

    def stand_in(self, cid):
        """True when "models" would make a plain stand-in for this character: no model of yours, no ready character
        that is here, no generator, and not the pictures sheet3d needs"""
        c = self.characters.get(cid) or {}
        if ME.edited_model(self.path, cid) or c.get('model_from') not in (None, 'pictures'):
            return False
        if c.get('shelf'):
            try:
                if SH.path(c['shelf']):
                    return False
            except ValueError:
                pass
        pdir = Path(self.pictures).absolute() if self.pictures else self.path.parent / 'pictures'
        return not can_build('character', find_views(pdir, cid))

    def ok(self):
        return not self.errors

    @property
    def characters(self):
        return {c['id']: c for c in self.d.get('characters', [])}

    @property
    def props(self):
        return {c['id']: c for c in self.d.get('props', [])}

    @property
    def envs(self):
        return {c['id']: c for c in self.d.get('environments', [])}

    @property
    def scenes(self):
        return self.d['scenes']

    @property
    def scenes3d(self):
        return [x for x in self.d['scenes'] if kind_of(x) == '3d']

    def pictures_dir(self, a):
        return Path(a.pictures).absolute() if getattr(a, 'pictures', None) else self.path.parent / 'pictures'


def find_views(pdir, aid, prefix=''):
    """{flag-key: path} for the pictures present; keys are view names (front, a45, ...). prefix 'base_' finds the
    base body set (base_front, base_left, ...: CHARACTER_SHEET_PROMPT section 8)."""
    found = {}
    for names, flag, ang in VIEWS:
        for folder in (pdir / aid, pdir):
            for n in (prefix + x for x in names):
                for stem in (f'{aid}_{n}', n) if folder != pdir else (f'{aid}_{n}',):
                    for ext in IMG_EXT:
                        f = folder / (stem + ext)
                        if f.exists() and names[0] not in found:
                            found[names[0]] = f
    return found


def env_picture(pdir, eid):
    for folder in (pdir / eid, pdir):
        for stem in (f'{eid}_wide', 'wide', eid):
            for ext in IMG_EXT:
                f = folder / (stem + ext)
                if f.exists():
                    return f
    return None


def grey_subject(picture):
    """True when the subject is grey or white with no colour, like a clay render. sheet3d then treats only near-white as
    background (--shadow 4): its default takes light grey for a shadow on the floor and cuts it away."""
    try:
        from PIL import Image
        import numpy as np
        a = np.asarray(Image.open(picture).convert('RGB').resize((256, 256))).astype(float)
    except Exception:  # noqa: BLE001
        return False
    edge = np.concatenate([a[:6].reshape(-1, 3), a[-6:].reshape(-1, 3), a[:, :6].reshape(-1, 3), a[:, -6:].reshape(-1, 3)])
    bg = np.median(edge, axis=0)
    luma = a.mean(axis=2)
    subj = a[luma < bg.mean() - 12]
    if len(subj) < 500:
        return False
    sat = (subj.max(axis=1) - subj.min(axis=1)) / np.maximum(subj.max(axis=1), 1)
    return bool(np.median(sat) < 0.05 and np.median(subj.mean(axis=1)) > 150)


def can_build(kind, views):
    if kind == 'prop':
        return 'front' in views and ('left' in views or 'right' in views)
    # a character needs its back too, or both sides (sheet3d then builds the back from the two profiles)
    return 'front' in views and ('left' in views or 'right' in views) and ('back' in views or ('left' in views and 'right' in views))


# ---------------------------------------------------------------- pictures

ENV_PROMPT = """# {name}: the place picture (optional)

One wide picture sets the colours of the sky, the ground and the haze. The land, trees and rocks themselves are built by
rootcause, so the picture only needs the right light and colours, not the exact layout.

Save it as `{eid}/{eid}_wide.png` in the pictures folder.

```
Draw a wide landscape picture, 16:9, of this place, with no people, no animals and no writing: {look}
Time of day: {tod}. Sky: {sky}. Style: {style}.
The camera stands at eye height and looks across the open middle of the place; the sky fills about the top third of the
picture, the ground the bottom third. Even, natural light. No logos, brands or text anywhere.
```

Set pieces (built from the script, no picture needed): {pieces}
"""


def cmd_pictures(s, a):
    out = Path(a.out)
    pdir = s.pictures_dir(a)
    d = s.d
    cast = {'scenario': d['title'], 'style': d['style'], 'characters': d.get('characters', []), 'props': d.get('props', []),
            'set_pieces': [{'name': p.get('name', p['id']), 'notes': f'built from the script ({"sculta" if "sculta" in p else "rock" if "rock" in p else "prop"})'}
                           for e in d['environments'] for p in e.get('set_pieces', [])],
            'warnings': d.get('warnings', [])}
    jsave(out / 'cast.json', cast)
    prompts = out / 'pictures'
    rc, log, _ = run([prog('SHEET3D', BIN / f'sheet3d{EXE}'), 'prompts', out / 'cast.json', '--out', prompts])
    if rc != 0:
        print(log[-1500:])
        return rc
    for e in d['environments']:
        pieces = ', '.join(p.get('name', p['id']) for p in e.get('set_pieces', [])) or 'none'
        (prompts / f'{e["id"]}.md').write_text(ENV_PROMPT.format(name=e['name'], eid=e['id'], look=e['look'], tod=e.get('time_of_day', 'noon').replace('_', ' '),
                                                                  sky=e.get('sky', 'fair'), style=d['style'], pieces=pieces), encoding='utf-8')
    rows, status = [], {}
    for kind, items in (('character', d.get('characters', [])), ('prop', d.get('props', []))):
        for c in items:
            v = find_views(pdir, c['id'])
            ok = can_build(kind if kind == 'prop' else 'character', v)
            status[c['id']] = {'kind': kind, 'found': sorted(v), 'buildable': ok}
            rows.append(f'| {c["name"]} | `{c["id"]}.md` | {", ".join(sorted(v)) or "none"} | '
                        + ('ready to build' if ok else 'stand-in until the pictures come') + ' |')
    for e in d['environments']:
        f = env_picture(pdir, e['id'])
        status[e['id']] = {'kind': 'environment', 'found': [f.name] if f else [], 'buildable': True}
        rows.append(f'| {e["name"]} | `{e["id"]}.md` | {f.name if f else "none"} | '
                    + ('colours from the picture' if f else 'builds without it (default colours)') + ' |')
    md = [f'# Pictures for "{d["title"]}"', '',
          f'Save each picture in `{pdir.as_posix()}/<id>/` with the name its prompt file gives. Then run the models step again.',
          'Anything without pictures is built as a plain stand-in, so the video can be checked before the pictures exist.', '',
          '| What | Prompt file | Pictures found | State |', '|---|---|---|---|', *rows, '']
    (out / 'PICTURES.md').write_text('\n'.join(md), encoding='utf-8')
    jsave(out / 'pictures.json', status)
    print(f'PICTURES {sum(1 for v in status.values() if v["kind"] != "environment" and v["buildable"])} of '
          f'{sum(1 for v in status.values() if v["kind"] != "environment")} assets have their pictures -> {out / "PICTURES.md"}')
    return 0


# ---------------------------------------------------------------- models

def standin_sculta(c, kind):
    """A plain, coloured stand-in in sculta (Z up, facing +X, feet on z=0), sized like the script says. Its legs, arms
    and head are separate parts with their pivots at the hip, shoulder and neck, so rig_clips.py can make them walk."""
    h = float(c['height_m'])
    fur = colour_of(c.get('hair_or_fur', '') + ' ' + c.get('look', ''), (0.7, 0.62, 0.5))
    cloth = colour_of(c.get('clothes', ''), fur)
    L = ['units("m")']

    def m(name, rgb):
        return f'mat("{name}", color=({rgb[0]:.3f},{rgb[1]:.3f},{rgb[2]:.3f}), roughness=0.8)'

    def piv(x, y, z):
        return f'pivot(({x*h:.3f},{y*h:.3f},{z*h:.3f}))'
    if kind == 'legless':
        L += [f'body = sphere({0.5*h:.3f}) | scale(2.2,0.6,1) | move(0,0,{0.5*h:.3f}) | {m("fur", fur)}']
    elif kind == 'many-legs':
        L += [f'body = sphere({0.5*h:.3f}) | scale(1.8,1.8,1) | move(0,0,{0.5*h:.3f}) | {m("fur", fur)}']
    elif kind == 'quadruped':
        neck = piv(0.40, 0, 0.74)
        L += [f'body = box({0.9*h:.3f}, {0.32*h:.3f}, {0.32*h:.3f}, z0={0.48*h:.3f}) | bevel(all, {0.06*h:.3f}) | {m("fur", fur)}',
              f'head_neck = cyl({0.07*h:.3f}, {0.34*h:.3f}, rot=(0,35,0)) | move({0.47*h:.3f},0,{0.84*h:.3f}) | {m("fur", fur)} | {neck}',
              f'head = sphere({0.11*h:.3f}) | scale(1.5,1,1) | move({0.55*h:.3f},0,{0.95*h:.3f}) | {m("fur", fur)} | {neck}']
        for name, (x, y) in (('leg_fl', (0.36, 0.11)), ('leg_fr', (0.36, -0.11)), ('leg_bl', (-0.36, 0.11)), ('leg_br', (-0.36, -0.11))):
            L.append(f'{name} = cyl({0.035*h:.3f}, {0.52*h:.3f}, z0=0, at=({x*h:.3f},{y*h:.3f},0)) | {m("fur", fur)} | {piv(x, y, 0.52)}')
        if 'antler' in c.get('look', ''):
            L.append(f'head_antlers = cyl({0.012*h:.3f}, {0.18*h:.3f}, z0={1.02*h:.3f}, at=({0.52*h:.3f},0,0)) | array(2, (0,{0.1*h:.3f},0)) '
                     f'| move(0,{-0.05*h:.3f},0) | {m("antler", (0.85, 0.8, 0.7))} | {neck}')
    else:
        neck = piv(0, 0, 0.76)
        L += [f'leg_l = cyl({0.055*h:.3f}, {0.42*h:.3f}, z0=0, at=(0,{0.08*h:.3f},0)) | {m("legs", fur)} | {piv(0, 0.08, 0.42)}',
              f'leg_r = cyl({0.055*h:.3f}, {0.42*h:.3f}, z0=0, at=(0,{-0.08*h:.3f},0)) | {m("legs", fur)} | {piv(0, -0.08, 0.42)}',
              f'torso = cyl({0.17*h:.3f}, {0.36*h:.3f}, z0={0.4*h:.3f}) | scale(0.8,1,1) | {m("clothes", cloth)}',
              f'arm_l = cyl({0.04*h:.3f}, {0.34*h:.3f}, at=(0,{0.2*h:.3f},{0.6*h:.3f}), rot=(25,0,0)) | {m("fur", fur)} | {piv(0, 0.15, 0.75)}',
              f'arm_r = cyl({0.04*h:.3f}, {0.34*h:.3f}, at=(0,{-0.2*h:.3f},{0.6*h:.3f}), rot=(-25,0,0)) | {m("fur", fur)} | {piv(0, -0.15, 0.75)}',
              f'head = sphere({0.12*h:.3f}, at=(0,0,{0.86*h:.3f})) | {m("fur", fur)} | {neck}',
              f'head_nose = sphere({0.025*h:.3f}, at=({0.12*h:.3f},0,{0.86*h:.3f})) | {m("nose", (0.1, 0.08, 0.08))} | {neck}']
        look = c.get('look', '').lower()
        if 'ears' in look and any(w in look for w in ('large', 'long', 'tall')):
            L.append(f'head_ears = box({0.04*h:.3f}, {0.06*h:.3f}, {0.26*h:.3f}, z0={0.94*h:.3f}, at=(0,{0.05*h:.3f},0)) | bevel(all,{0.015*h:.3f}) '
                     f'| mirror(y) | {m("fur", fur)} | {neck}')
    return '\n'.join(L) + '\n'


def standin_prop(c):
    h = float(c['height_m'])
    rgb = colour_of(c.get('look', ''), (0.6, 0.6, 0.6))
    look = c.get('look', '').lower()
    if 'crown' in look or 'band' in look or 'ring' in look:
        return (f'units("m")\nband = pipe({0.55*h:.3f}, {0.48*h:.3f}, {0.5*h:.3f}, z0=0) | mat("metal", color=({rgb[0]:.3f},{rgb[1]:.3f},{rgb[2]:.3f}), metallic=0.8, roughness=0.3)\n'
                f'points = cone({0.1*h:.3f}, 0, {0.5*h:.3f}, z0={0.5*h:.3f}) | radial(5, r={0.51*h:.3f}) | mat("metal", color=({rgb[0]:.3f},{rgb[1]:.3f},{rgb[2]:.3f}), metallic=0.8, roughness=0.3)\n')
    return (f'units("m")\nbody = cyl({0.3*h:.3f}, {h:.3f}, z0=0) | bevel(top_rim, {0.05*h:.3f}) '
            f'| mat("prop", color=({rgb[0]:.3f},{rgb[1]:.3f},{rgb[2]:.3f}), roughness=0.6)\n')


def sculta_glb(src, out_glb, work):
    work.mkdir(parents=True, exist_ok=True)
    f = work / (out_glb.stem + '.sculta')
    f.write_text(src, encoding='utf-8')
    rc, log, _ = run([prog('SCULTA', BIN / f'sculta{EXE}'), 'eval', '--scene', '-o', out_glb, f])
    if rc != 0 or not out_glb.exists():
        raise SystemExit(f'sculta failed for {f}:\n{log[-1200:]}')


def face_of(glb):
    """the face joints in a model: from their "face" extras, else from their names (jaw, eye, eye_l, eye_r), since a
    model saved by Blender may come back without the extras"""
    doc, _ = glb_parts(glb)
    names = {n.get('name'): (n.get('extras') or {}).get('face') or {} for n in doc.get('nodes', [])}
    face = {'jaw': None, 'eyes': []}
    for nm, f in names.items():
        kind = f.get('kind') or ('jaw' if nm == 'jaw' else 'eye' if nm in ('eye', 'eye_l', 'eye_r') else None)
        if kind == 'jaw':
            face['jaw'] = {'bone': nm, 'open_deg': float(f.get('open_deg', 9))}
        elif kind == 'eye' and f.get('lids') != 'shapes':
            face['eyes'].append({'bone': nm, 'closed_scale': float(f.get('closed_scale', 0.12))})
    # a real face (tools/gnm_head.py, tools/makehuman.py) shuts its lids by shapes, and its mouth too when it has no jaw joint
    has = {x for m in doc.get('meshes', []) for x in (m.get('extras') or {}).get('targetNames') or []}
    shapes = {'blink': [x for x in ('eyeBlinkLeft', 'eyeBlinkRight') if x in has], 'jaw': 'jawOpen' if 'jawOpen' in has and not face['jaw'] else ''}
    if shapes['blink'] or shapes['jaw']:
        face.update(shapes=shapes, eyes=[] if shapes['blink'] else face['eyes'])
    return face if face['jaw'] or face['eyes'] or face.get('shapes') else None


def real_head(c, glb, bdir):
    """"head": "gnm" in the script: Google's GNM head, fitted to the pictures, in place of the carved one (tools/gnm_head.py). True when it is in"""
    if c.get('head') in (None, '', 'carved'):
        return False
    if c['head'] != 'gnm':
        print(f'MODEL {c["id"]} WARN: "head" is "gnm" or "carved", not "{c["head"]}"; kept the carved one')
        return False
    import gnm_head as GH
    new = bdir / 'with_head.glb'
    try:
        GH.put_head(bdir, new, glb, log=lambda m: print(f'MODEL {c["id"]}: {m}'), keep=bdir)
    except (GH.Refused, SystemExit) as e:
        print(f'MODEL {c["id"]} WARN: {e}; kept the carved head')
        return False
    shutil.copyfile(new, glb)
    return True


def head_and_layers(c, glb, bdir, bspec, work, pdir, project, sheet3d, detail=None):
    """what a built character gets on top: a real head when the script asks for one, its bones, and clothes and hair as pieces of their own. The face joints for the shots"""
    own = real_head(c, glb, bdir)
    face = CE.face(bone_edits(c, glb, bspec, work, project, own), project, c['id'])        # with its edit file (tools/char_edit.py)
    if not own or layer_choice(c, pdir)[0] != 'base':
        layer_split(c, glb, bdir, pdir, sheet3d, detail)          # tools/layers.py
        return face
    # the bare body under the clothes brings a carved head of its own: it is split first, and gets the real head then
    whole = bdir / 'whole.glb'
    shutil.copyfile(glb, whole)
    shutil.copyfile(bdir / 'model.glb', glb)
    bone_edits(c, glb, bspec, work, project, own)
    layer_split(c, glb, bdir, pdir, sheet3d, detail)
    if real_head(c, glb, bdir):
        return CE.face(face_of(glb), project, c['id'])
    print(f'MODEL {c["id"]} WARN: the real head does not fit the bare body; kept in one piece')
    shutil.copyfile(whole, glb)
    return face


def real_hands(c, glb, bdir, project):
    """the "hands" section of the character's edit file (tools/char_edit.py): astra-hand's mesh in place of the built hands, made
    again from the untouched kit and those numbers after every build (tools/hand_mesh.py). Without the section nothing changes.
    The model before the hands is kept as before_hands.glb, for `hand_mesh.py sculpt`"""
    h = (CE.read(project, c['id']) or {}).get('hands')
    if not h:
        return False
    import hand_mesh as HM
    shutil.copyfile(glb, bdir / 'before_hands.glb')
    new = bdir / 'with_hands.glb'
    t0 = time.time()
    try:
        done = HM.apply(bdir / 'before_hands.glb', new, h, project, log=lambda m: print(f'MODEL {c["id"]} hands {m}'))
    except ValueError as e:
        print(f'MODEL {c["id"]} WARN: hands: {e}; kept the built hands')
        return False
    if not done:
        print(f'MODEL {c["id"]} WARN: hands: no five-fingered hand with a mesh of its own; kept the built hands')
        return False
    shutil.copyfile(new, glb)
    print(f'MODEL {c["id"]}: real hands (astra-hand kit, {HM.mesh_size(h)}) in {time.time() - t0:.1f} s')
    return True


def script_errors(log, most=3):
    """Godot goes on after an error in a script and still gives pictures, only wrong ones: the first of them, each once"""
    return list(dict.fromkeys(x.strip() for x in log.splitlines() if x.strip().startswith('SCRIPT ERROR')))[:most]


def without_face(spec, work, cid):
    """the character's bone edits without those for a painted face (jaw, mouth, eyes, the head's joint): a real head brings its own"""
    if not spec.exists():
        return spec
    x = jload(spec)
    x['ops'] = [o for o in x.get('ops', []) if o.get('op') != 'mouth' and not o.get('face') and o.get('name') not in ('head', 'neck', 'jaw', 'mouth', 'eye', 'eye_l', 'eye_r')]
    p = work / cid / 'bones_no_face.json'
    p.parent.mkdir(parents=True, exist_ok=True)
    jsave(p, x)
    return p


def bone_edits(c, glb, spec, work, project=None, own_face=False):
    """Apply the character's bone edits (projects/<id>/bones/<char>.json) to a fresh sheet3d model. The first build
    writes that file from what bones.py finds in the face (a jaw and eyes that blink); edit it, by hand or with an LLM,
    and every later build applies the edited file, and after it the bones of the character's edit file
    (projects/<id>/edits/<char>.json, tools/char_edit.py). A picture of the face goes to work/bones/ for the review stop.
    Returns the face joints for the shots, or None. own_face: the model has a real head, so no face is looked for."""
    tool = HERE / 'bones.py'
    if own_face:
        spec = without_face(spec, work, c['id'])
        if not spec.exists() and CE.bone_spec(project, c['id'], spec, work) == spec:
            return face_of(glb)
    pic = work.parent / 'bones' / f'{c["id"]}_face.png'
    pic.parent.mkdir(parents=True, exist_ok=True)
    if not spec.exists() and not own_face:
        spec.parent.mkdir(parents=True, exist_ok=True)
        look = ' '.join(str(c.get(k, '')) for k in ('look', 'notes')).lower()
        eyes = c.get('eyes') or (1 if ('one eye' in look or 'cyclops' in look or 'single eye' in look) else None)
        rc, log, _ = run([sys.executable, '-I', tool, 'face', glb, '--spec', spec] + (['--eyes', str(eyes)] if eyes is not None else []))
        for ln in log.strip().splitlines():
            if ln.startswith('FACE'):
                print(ln)
        if rc not in (0, 3) or not spec.exists():          # 3: written, but the face search missed something
            return None
    tmp = glb.with_name(glb.stem + '__bones.glb')
    rep = work.parent / 'bones' / f'{c["id"]}.json'
    use = CE.bone_spec(project, c['id'], spec, work) if project else spec
    rc, log, _ = run([sys.executable, '-I', tool, 'apply', glb, use, '--out', tmp, '--report', rep, '--picture', pic])
    for ln in log.splitlines():
        if 'WARN' in ln:
            print(ln.replace('BONES WARN:', f'BONES {c["id"]} WARN:'))
    if rc not in (0, 3) or not tmp.exists():
        print(f'BONES {c["id"]}: not applied\n{log[-600:]}')
        return None
    os.replace(tmp, glb)
    if own_face:
        return face_of(glb)
    face = {'jaw': None, 'eyes': []}
    for b in jload(rep)['bones']:
        f = b.get('face') or {}
        if f.get('kind') == 'jaw':
            face['jaw'] = {'bone': b['name'], 'open_deg': float(f.get('open_deg', 10))}
        elif f.get('kind') == 'eye':
            face['eyes'].append({'bone': b['name'], 'closed_scale': float(f.get('closed_scale', 0.12))})
    print(f'BONES {c["id"]}: {len(jload(rep)["ops"])} edits from {spec.name}{" and its edit file" if use != spec else ""}; jaw {"yes" if face["jaw"] else "no"}, {len(face["eyes"])} eye(s)')
    return face if face['jaw'] or face['eyes'] else None


# The most triangles a model built from pictures may have. sheet3d's mesh follows the pictures' pixels, so big pictures
# made models of 470k (the hare) to 817k (the lion) triangles, which slows every frame of the render for no visible gain.
# A model over its limit is built again at a lower detail. A script asset may set its own "max_triangles".
MAX_TRIS = {'character': 300_000, 'prop': 80_000}
AUTO_DETAIL = {'biped': 2.0}                  # sheet3d's own default detail: 2.0 for a biped, 1.0 for anything else


def glb_triangles(path):
    """triangles in a GLB (every primitive, indexed or not) and its height (glTF Y) from the accessors' bounds"""
    doc, _ = glb_parts(path)
    tris, lo, hi = 0, None, None
    for m in doc.get('meshes', []):
        for pr in m.get('primitives', []):
            if pr.get('mode', 4) != 4:
                continue
            acc = doc['accessors'][pr['indices']] if 'indices' in pr else doc['accessors'][pr['attributes']['POSITION']]
            tris += acc['count'] // 3
            pa = doc['accessors'][pr['attributes']['POSITION']]
            if 'min' in pa and 'max' in pa:
                lo = pa['min'][1] if lo is None else min(lo, pa['min'][1])
                hi = pa['max'][1] if hi is None else max(hi, pa['max'][1])
    return tris, (hi - lo) if lo is not None else None


def mats_key(c, s):
    """the files the asset's materials read (a MaterialCraft file you edited), so a change builds it again"""
    if not c.get('materials'):
        return ''
    import materials as MT
    return ''.join(MT.setting_key(v, s.path.parent) for v in c['materials'].values())


def dress_materials(c, glb, s, out):
    """the asset's `materials` (tools/materials.py: MaterialCraft, ComfyUI or a folder of maps) on its model's pieces;
    a material that can't be made is left off with a WARN"""
    want = c.get('materials') or {}
    if not want:
        return None
    import materials as MT
    reps = []
    for piece, src in want.items():
        try:
            reps += MT.dress(glb, {piece: src}, s.path.parent, out / 'work' / 'materials', log=print)
        except SystemExit as e:
            print(f'MATERIAL {c["id"]} {piece} WARN: {e}; left as painted')
    return [{k: r[k] for k in ('piece', 'source', 'maps', 'tile_m')} for r in reps]


def base_views(pdir, kind, cid):
    """the base body pictures of a character, so a change to them builds it again"""
    return sorted(find_views(pdir, cid, prefix='base_').values()) if kind == 'character' else []


def layer_choice(c, pdir):
    """what the character's 'layers' asks for, as ('none' | 'base' | 'regions', base views, regions dict)"""
    want = c.get('layers', 'auto')
    bviews = find_views(pdir, c['id'], prefix='base_')
    if isinstance(want, dict):
        return 'regions', bviews, want
    if want == 'base' or (want == 'auto' and can_build('character', bviews)):
        return 'base', bviews, None
    return 'none', bviews, None


def layer_split(c, glb, bdir, pdir, sheet3d, detail=None):
    """Split a built character into body, clothes and hair on its skeleton: from the base body pictures (built here
    with sheet3d), or from the colour parts the script names. Leaves the model as it is when it can't."""
    how, bviews, parts = layer_choice(c, pdir)
    cid = c['id']
    if how == 'none':
        return
    import layers as LY
    try:
        if how == 'base':
            if not can_build('character', bviews):
                print(f'MODEL {cid} WARN: layers "base" needs base_front and base_back or base_left + base_right pictures '
                      f'(CHARACTER_SHEET_PROMPT section 8); kept in one piece')
                return
            bb = bdir.parent / f'{cid}_base'
            if bb.exists():
                shutil.rmtree(bb)
            cmd = [sheet3d, 'build', '--character', '--kind', c['kind'], '--height', f'{float(c["height_m"]):.3f}']
            for names, flag, ang in VIEWS:
                if names[0] in bviews and flag != '--top':
                    cmd += [flag, f'{bviews[names[0]]}:{ang}' if ang is not None else bviews[names[0]]]
            if grey_subject(bviews.get('front') or next(iter(bviews.values()))):
                cmd += ['--shadow', '4']
            if detail:
                cmd += ['--detail', f'{detail:.2f}']
            rc, log, _ = run(cmd + ['--out', bb], timeout=3600)
            if rc != 0 or not (bb / 'model.glb').exists():
                print(f'MODEL {cid} WARN: the base body build failed, kept in one piece\n{log[-600:]}')
                return
            rep = LY.split(glb, bdir / 'layered.glb', base=bb / 'model.glb')
        else:
            reg = bdir / 'model_regions.glb'
            if not reg.exists():
                print(f'MODEL {cid} WARN: no colour parts (model_regions.glb) to split by; kept in one piece')
                return
            rep = LY.split(glb, bdir / 'layered.glb', regions=reg, clothes=parts.get('clothes', []), hair=parts.get('hair', []))
    except SystemExit as e:
        print(f'MODEL {cid} WARN: layers: {e}; kept in one piece')
        return
    shutil.copyfile(bdir / 'layered.glb', glb)
    jsave(bdir / 'layers.json', rep)
    print(f'MODEL {cid}: ' + ', '.join(f'{p["name"]} {p["triangles"]:,}' for p in rep['pieces']) + f' triangles ({rep["mode"]})')


def glb_skinned(path):
    """True when a GLB has a skeleton (a skin), so it can walk and talk as it is."""
    try:
        with open(path, 'rb') as f:
            head = f.read(20)
            n = struct.unpack('<I', head[12:16])[0]
            return bool(json.loads(f.read(n)).get('skins'))
    except Exception:
        return False


def spec_key(c):
    """an asset's settings that change how it is built (its quality only changes the copy Godot loads, its animation and a
    prop's grip only the clips)"""
    head = ''
    if c.get('head') == 'gnm':          # built again once GNM is there, or when the tool makes another head
        import gnm_head as GH
        head = f'H{GH.VERSION}' if GH.ready() else 'H0'
    return json.dumps({k: v for k, v in c.items() if k not in ('quality', 'animation', 'grip', 'light')}, sort_keys=True) + head


def cmd_models(s, a):
    out = Path(a.out)
    mdir, work = out / 'models', out / 'work' / 'models'
    mdir.mkdir(parents=True, exist_ok=True)
    pdir = s.pictures_dir(a)
    old = jload(out / 'models.json') if (out / 'models.json').exists() else {}
    res = {}
    sheet3d = prog('SHEET3D', BIN / f'sheet3d{EXE}')
    todo = [('prop', p) for p in s.props.values()] + [('character', c) for c in s.characters.values()]
    for kind, c in todo:
        cid, glb = c['id'], mdir / f'{c["id"]}.glb'
        views = find_views(pdir, cid)
        build = can_build(kind, views)
        edited = ME.edited_model(s.path, cid)     # a hand edit in Blender, or a model uploaded in the review desk, wins
        if not edited and kind == 'character' and c.get('shelf'):      # then a ready character from the shelf (tools/shelf.py)
            import shelf as SH
            try:
                ready = SH.path(c['shelf'])
            except ValueError as err:
                print(f'MODEL {cid}: WARN {err}; built as if it had no shelf')
                ready = None
            if ready:
                key = sha([ready], spec_key(c) + 'S')
                if old.get(cid, {}).get('key') == key and glb.exists() and not a.force:
                    res[cid] = old[cid]
                    print(f'MODEL {cid}: unchanged (shelf {c["shelf"]})')
                    continue
                t0 = time.time()
                import rig_clips as RC
                import retarget_clips as RT
                doc_, bin_ = RC.read_glb(ready)
                RT.turn_to_x(doc_)
                k_ = float(c['height_m']) / max(RC.Rig(doc_).height, 1e-6)
                RC.scale(doc_, bin_, k_)
                RC.write_glb(glb, doc_, bin_)
                res[cid] = {'kind': kind, 'glb': f'models/{cid}.glb', 'height_m': float(c['height_m']), 'source': 'shelf', 'shelf': c['shelf'],
                            'credit': SH.credit(c['shelf']), 'views': sorted(views), 'key': key, 'seconds': round(time.time() - t0, 1),
                            'char_kind': c.get('kind'), 'attached': []}
                print(f'MODEL {cid}: from the shelf, {SH.credit(c["shelf"])}; scaled by {k_:.3f} to {float(c["height_m"]):.2f} m')
                continue
        if edited and not (kind == 'character' and glb_skinned(edited)):
            key = sha([edited], spec_key(c) + mats_key(c, s) + 'U')
            if old.get(cid, {}).get('key') == key and glb.exists() and not a.force:
                res[cid] = old[cid]
                print(f'MODEL {cid}: unchanged (your model)')
                continue
            t0 = time.time()
            import gen3d as G
            G.fit_height(edited, glb, float(c['height_m']))
            mats = dress_materials(c, glb, s, out)
            res[cid] = {**({'materials': mats} if mats else {}), 'kind': kind, 'glb': f'models/{cid}.glb', 'height_m': float(c['height_m']), 'source': 'uploaded',
                        'hand_edit': edited.relative_to(s.path.parent).as_posix(), 'views': sorted(views), 'key': key,
                        'seconds': round(time.time() - t0, 1), 'char_kind': c.get('kind'), 'attached': []}
            print(f'MODEL {cid}: your model {edited.name}, scaled to {float(c["height_m"]):.2f} m'
                  + (' WARN: it has no bones, so it does not walk or talk' if kind == 'character' else ''))
            continue
        if edited:
            key = sha([edited], spec_key(c) + ('E' if build else 'E2'))
            if old.get(cid, {}).get('key') == key and glb.exists() and not a.force:
                res[cid] = old[cid]
                print(f'MODEL {cid}: unchanged (hand edit)')
                continue
            t0 = time.time()
            shutil.copyfile(edited, glb)
            if not build:                                 # a model with bones of your own, not an edit of a build: as tall as the script says
                import rig_clips as RC
                doc_, bin_ = RC.read_glb(glb)
                k_ = float(c['height_m']) / max(RC.Rig(doc_).height, 1e-6)
                if abs(k_ - 1) > 0.01:
                    RC.scale(doc_, bin_, k_); RC.write_glb(glb, doc_, bin_)
                    print(f'MODEL {cid}: scaled to {float(c["height_m"]):.2f} m')
            (work / cid).mkdir(parents=True, exist_ok=True)
            shutil.copyfile(edited, work / cid / 'rigged.glb')
            res[cid] = {'kind': kind, 'glb': f'models/{cid}.glb', 'height_m': float(c['height_m']), 'source': 'pictures',
                        'hand_edit': edited.relative_to(s.path.parent).as_posix(), **({'face': face_of(glb)} if face_of(glb) else {}),
                        'views': sorted(views), 'key': key, 'seconds': round(time.time() - t0, 1), 'char_kind': c.get('kind'), 'attached': []}
            print(f'MODEL {cid}: hand edit {edited.name} (the bone spec is already in it)')
            continue
        bspec = s.path.parent / 'bones' / f'{cid}.json'          # the character's bone edits (tools/bones.py), kept with the project
        limit = int(c.get('max_triangles', MAX_TRIS[kind]))
        painted = sorted((s.path.parent / 'models_paint' / cid / 'textures').glob('*.png'))    # TextureCraft paint
        key = sha(sorted(views.values()) + base_views(pdir, kind, cid) + painted, spec_key(c) + mats_key(c, s) + ('B' if build else 'S') + f'T{limit}'
                  + (bspec.read_text(encoding='utf-8') if kind == 'character' and bspec.exists() else '')
                  + (CE.key(s.path.parent, cid) if kind == 'character' else ''))
        if old.get(cid, {}).get('key') == key and glb.exists() and not a.force:
            res[cid] = old[cid]
            print(f'MODEL {cid}: unchanged ({res[cid]["source"]})')
            continue
        t0 = time.time()
        gen = c.get('model_from') if c.get('model_from') not in (None, 'pictures') else None
        if gen:                         # a generator (tools/gen3d.py): picture to 3D from the front picture, or text to 3D
            import gen3d as G
            (work / cid).mkdir(parents=True, exist_ok=True)
            try:
                G.run(gen, image=str(views['front']) if 'front' in views else None, prompt=c.get('model_prompt'),
                      out=work / cid / 'generated.glb', log=print)
                if kind == 'character' and glb_skinned(work / cid / 'generated.glb'):        # it came with bones (tools/makehuman.py)
                    import rig_clips as RC
                    doc_, bin_ = RC.read_glb(work / cid / 'generated.glb')
                    RC.scale(doc_, bin_, float(c['height_m']) / max(RC.Rig(doc_).height, 1e-6)); RC.write_glb(glb, doc_, bin_)
                    shutil.copyfile(glb, work / cid / 'rigged.glb')
                else:
                    G.fit_height(work / cid / 'generated.glb', glb, float(c['height_m']))
                if kind == 'character' and not glb_skinned(glb):
                    print(f'MODEL {cid} WARN: a generated character has no bones yet, so it does not walk or talk; '
                          f'rig it in Blender (tools/model_edit.py) or build it from pictures')
            except SystemExit as e:
                print(f'MODEL {cid} WARN: {e}; using {"its pictures" if build else "a stand-in"} instead')
                gen = None
        det = None                      # the detail a too-fine build was made again at (the base body uses it too)
        if build and not gen:
            bdir = work / cid
            if bdir.exists():
                shutil.rmtree(bdir)
            cmd = [sheet3d, 'build', '--prop' if kind == 'prop' else '--character']
            if kind == 'character':
                cmd += ['--kind', c['kind']]
            cmd += ['--height', f'{float(c["height_m"]):.3f}']
            for names, flag, ang in VIEWS:
                if names[0] in views:
                    cmd += [flag, f'{views[names[0]]}:{ang}' if ang is not None else views[names[0]]]
            if kind == 'prop' and c.get('holes'):
                cmd += ['--keep-holes']                 # the gaps it surrounds (a well's frame) show the background
            if kind == 'character' and grey_subject(views['front']):
                cmd += ['--shadow', '4']
                print(f'MODEL {cid}: the pictures are grey (a clay render), so only near-white counts as background')
            if kind == 'character' and c.get('finger_spread') is not None:
                cmd += ['--finger-spread', f'{float(c["finger_spread"]):g}']     # how far the built fingers fan, 1 = usual
            if kind == 'character' and c.get('hair') == 'painted':
                cmd += ['--one-piece-hair']             # cropped hair: a thin shell of its own tears and stands off the skull
            cmd += ['--out', bdir]
            rc, log, dt = run(cmd, timeout=3600)
            if rc == 0 and (bdir / 'model.glb').exists():
                tris, tall = glb_triangles(bdir / 'model.glb')
                if tris > limit:                        # too fine: build again at a detail that lands under the limit
                    d0 = float(c.get('detail') or AUTO_DETAIL.get(c.get('kind'), 1.0))
                    d1 = max(0.3, d0 * math.sqrt(limit / tris) * 0.86)   # triangles fall a little slower than detail squared
                    shutil.copyfile(bdir / 'model.glb', work / f'{cid}_fine.glb')
                    rc2, log2, _ = run(cmd + ['--detail', f'{d1:.2f}'], timeout=3600)
                    if rc2 == 0 and (bdir / 'model.glb').exists():
                        t2, tall = glb_triangles(bdir / 'model.glb')
                        print(f'MODEL {cid}: {tris:,} triangles is over the limit of {limit:,}; built again at detail '
                              f'{d1:.2f} (was {d0:.1f}): {t2:,} triangles')
                        tris = t2
                        det = d1
                    else:
                        shutil.copyfile(work / f'{cid}_fine.glb', bdir / 'model.glb')
                        print(f'MODEL {cid} WARN: {tris:,} triangles, over the limit of {limit:,}; the coarser build failed, kept the fine one')
                    (work / f'{cid}_fine.glb').unlink(missing_ok=True)
                if tall and abs(tall / float(c['height_m']) - 1) > 0.25:
                    print(f'MODEL {cid} WARN: the model is {tall:.2f} m tall, the script says {float(c["height_m"]):.2f} m: '
                          f'check the pictures (a cut-off view, a shadow counted as the subject)')
            if rc != 0 or not (bdir / 'model.glb').exists():
                print(f'MODEL {cid}: sheet3d build failed, using a stand-in\n{log[-800:]}')
                build = False
            else:
                shutil.copyfile(bdir / 'model.glb', glb)
                if kind == 'character':
                    face = head_and_layers(c, glb, bdir, bspec, work, pdir, s.path.parent, sheet3d, det)
                    real_hands(c, glb, bdir, s.path.parent)       # the edit file's "hands": astra's hand (tools/hand_mesh.py)
                    shutil.copyfile(glb, bdir / 'rigged.glb')      # what model_edit.py opens in Blender
                    key = sha(sorted(views.values()) + base_views(pdir, kind, cid) + painted, spec_key(c) + mats_key(c, s) + 'B' + f'T{limit}'
                              + (bspec.read_text(encoding='utf-8') if bspec.exists() else '') + CE.key(s.path.parent, cid))
        if not build and not gen:
            src = standin_prop(c) if kind == 'prop' else standin_sculta(c, c['kind'])
            sculta_glb(src, glb, work)
        if not (build and kind == 'character') or gen:
            face = face_of(glb) if gen and kind == 'character' and glb_skinned(glb) else None      # a generated person can have a face
        edit = c.get('model_edit')
        if edit:                        # a model changed with words (tools/gen3d.py), after it is built
            import gen3d as G
            try:
                G.run(edit['with'], mesh=str(glb), prompt=edit['prompt'], out=work / cid / 'edited.glb', log=print)
                G.fit_height(work / cid / 'edited.glb', glb, float(c['height_m']))
                if kind == 'character' and build and not gen:
                    print(f'MODEL {cid} WARN: the changed model has no bones: it does not walk or talk')
                    build = False
            except SystemExit as e:
                print(f'MODEL {cid} WARN: {e}; kept the model unchanged')
                edit = None
        if build and not gen and painted:     # colours painted in TextureCraft (tools/texture_paint.py), on the same UVs
            import texture_paint as TP
            got = TP.apply(glb, s.path.parent / 'models_paint' / cid / 'textures')
            if got:
                shutil.copyfile(glb, work / cid / 'rigged.glb')
                print(f'MODEL {cid}: painted in TextureCraft: {", ".join(got)}')
        mats = dress_materials(c, glb, s, out)
        source = f'generated:{gen}' if gen else 'pictures' if build else 'stand-in'
        res[cid] = {**({'materials': mats} if mats else {}), 'kind': kind, 'glb': f'models/{cid}.glb', 'height_m': float(c['height_m']), 'source': source + ('+edited' if edit else ''),
                    **({'face': face} if face else {}),
                    'views': sorted(views), 'key': key, 'seconds': round(time.time() - t0, 1),
                    'char_kind': c.get('kind'), 'attached': []}
        print(f'MODEL {cid}: {res[cid]["source"]} in {res[cid]["seconds"]} s')
    # props a character wears or holds: fixed to its bone when the character has a skeleton (a sheet3d build). A prop with a
    # `grip` is not fixed: it can change hands, and the arms go to it (tools/handling.py, after the clips)
    fixed = {c['id']: [p for p in c.get('holds', []) if 'grip' not in s.props[p]] for c in s.characters.values()}
    for c in s.characters.values():
        r = res[c['id']]
        for pid, bone in [(p, 'head') for p in c.get('wears', [])] + [(p, 'grip_r') for p in fixed[c['id']]]:
            goes = s.props[pid].get('goes_on', '')
            if ',' in goes:
                bone = goes.split(',', 1)[1].strip() or bone
            if r['source'] != 'pictures' and not (r['source'].startswith('generated') and glb_skinned(mdir / f'{c["id"]}.glb')):
                r.setdefault('loose', []).append({'prop': pid, 'bone': bone})
                continue
            if any(x['prop'] == pid for x in r.get('attached', [])) and r.get('key') == old.get(c['id'], {}).get('key') \
                    and res[pid].get('key') == old.get(pid, {}).get('key'):
                continue
            tmp = mdir / f'{c["id"]}__with_{pid}.glb'
            rc, log, _ = run([sheet3d, 'attach', mdir / f'{c["id"]}.glb', mdir / f'{pid}.glb', '--bone', bone, '--out', tmp])
            if rc != 0 or not tmp.exists():
                print(f'ATTACH {pid} -> {c["id"]}: failed, shown loose\n{log[-600:]}')
                r.setdefault('loose', []).append({'prop': pid, 'bone': bone})
                continue
            os.replace(tmp, mdir / f'{c["id"]}.glb')
            r['attached'].append({'prop': pid, 'bone': bone})
            print(f'ATTACH {pid} -> {c["id"]} ({bone})')
    # idle, walk and talk clips on every character, from its skeleton (sheet3d) or its jointed parts (stand-in)
    for c in s.characters.values():
        glb = mdir / f'{c["id"]}.glb'
        tmp = mdir / f'{c["id"]}__clips.glb'
        rep = work / f'{c["id"]}_clips.json'
        rep.parent.mkdir(parents=True, exist_ok=True)
        grip = ['--grip', 'r'] if fixed[c['id']] and (res[c['id']]['source'] == 'pictures' or res[c['id']].get('attached')) else []
        bspec = s.path.parent / 'bones' / f'{c["id"]}.json'
        if res[c['id']]['source'] == 'pictures':
            bspec = CE.bone_spec(s.path.parent, c['id'], bspec, work)    # with the edit file's moves (tools/char_edit.py)
        if res[c['id']]['source'] == 'pictures' and bspec.exists() and jload(bspec).get('moves'):
            grip += ['--moves', bspec]
        own = CS.native(glb) if glb.exists() else None              # Mesh2Motion's own skeleton (a ready character): its own clips, no presets
        if own:
            rc, log, option = 0, f'CLIPS {glb.name}: Mesh2Motion\'s {own} skeleton, so its own {own} clips and no presets', getattr(a, 'animation', None)
            if (option or (c.get('animation') or {}).get('from') or 'preset') == 'preset':
                option = 'mesh2motion'
            jsave(rep, {'clips': {}, 'native': own})
        else:
            rc, log, _ = run([sys.executable, '-I', HERE / 'rig_clips.py', glb, '--out', tmp, '--report', rep] + grip)
            option = getattr(a, 'animation', None)
        if rc == 0 and (own or tmp.exists()):
            if not own:
                os.replace(tmp, glb)
            res[c['id']]['clips'] = jload(rep)
            print(log.strip().splitlines()[-1])
            CS.add(glb, c, s.d, res[c['id']]['clips'], option,                     # clips from Mesh2Motion or UniMate, when asked for
                   edits=CE.clips(s.path.parent, c['id']))                        # and the edit file's clip changes
            FL.add(c, s.d, res[c['id']], glb)                                      # flinching, for who a ball can hit
            HD.add(c, CE.script_for(s.d, s.path.parent, c['id']), res[c['id']], glb, lambda pid: mdir / f'{pid}.glb')     # and the ones with a prop in its hands
            if FC.wants(s.d.get('scenes', []), c['id'], lambda w, ch=c: speaks(s, ch, w)):
                res[c['id']]['face_shapes'] = len(FC.face_shapes(glb))      # lips and face cues need them (tools/face_cues.py)
                FC.note(c['id'], glb, True)
        else:
            res[c['id']].pop('clips', None)
            print(f'CLIPS {c["id"]}: none ({(log.strip().splitlines() or ["?"])[-1]})')
    jsave(out / 'models.json', res)
    built = sum(1 for v in res.values() if v['source'].startswith('pictures'))
    made = sum(1 for v in res.values() if v['source'].startswith('generated'))
    yours = sum(1 for v in res.values() if v['source'] == 'uploaded')
    ready = sum(1 for v in res.values() if v['source'] == 'shelf')
    print(f'MODELS {built} built from pictures, {made} generated, {yours} uploaded, {ready} from the shelf, '
          f'{len(res) - built - made - yours - ready} stand-ins -> {out / "models.json"}')
    return 0


# ---------------------------------------------------------------- GLB reading (positions only) and a static copy of a tree

def glb_parts(path):
    b = Path(path).read_bytes()
    off, doc, binc = 12, None, b''
    while off < len(b):
        clen, ctype = struct.unpack_from('<I4s', b, off)
        if ctype == b'JSON':
            doc = json.loads(b[off + 8:off + 8 + clen].decode('utf-8'))
        elif ctype == b'BIN\x00':
            binc = b[off + 8:off + 8 + clen]
        off += 8 + clen
    return doc, binc


def glb_positions(path):
    doc, binc = glb_parts(path)
    pts = []
    for mesh in doc['meshes']:
        for prim in mesh['primitives']:
            acc = doc['accessors'][prim['attributes']['POSITION']]
            bv = doc['bufferViews'][acc['bufferView']]
            start = bv.get('byteOffset', 0) + acc.get('byteOffset', 0)
            stride = bv.get('byteStride', 12)
            for i in range(acc['count']):
                pts.append(struct.unpack_from('<3f', binc, start + i * stride))
    return pts


def glb_write(path, doc, binc):
    j = json.dumps(doc, separators=(',', ':')).encode('utf-8')
    j += b' ' * ((4 - len(j) % 4) % 4)
    binc += b'\x00' * ((4 - len(binc) % 4) % 4)
    total = 12 + 8 + len(j) + 8 + len(binc)
    with open(path, 'wb') as f:
        f.write(struct.pack('<4sII', b'glTF', 2, total))
        f.write(struct.pack('<I4s', len(j), b'JSON')); f.write(j)
        f.write(struct.pack('<I4s', len(binc), b'BIN\x00')); f.write(binc)


def glb_static(src, dst):
    """rootcause trees come skinned (128 joints, for wind); a still shot needs none: keep the mesh node alone, no skin."""
    doc, binc = glb_parts(src)
    mesh_nodes = [i for i, n in enumerate(doc['nodes']) if 'mesh' in n]
    for i in mesh_nodes:
        n = doc['nodes'][i]
        n.pop('skin', None); n.pop('children', None)
    doc.pop('skins', None)
    for sc in doc.get('scenes', []):
        sc['nodes'] = mesh_nodes
    for mesh in doc['meshes']:
        for prim in mesh['primitives']:
            prim['attributes'].pop('JOINTS_0', None); prim['attributes'].pop('WEIGHTS_0', None)
    glb_write(dst, doc, binc)


# ---------------------------------------------------------------- environments

class Ground:
    """Heights of the land in stage coordinates (metres, Z up, stage centre at 0, 0, 0), bilinear between grid points."""

    def __init__(self, x0, y0, cell, nx, ny, z):
        self.x0, self.y0, self.cell, self.nx, self.ny, self.z = x0, y0, cell, nx, ny, z
        self.floors = []           # rooms' floors (room.floors): inside a room the height is its floor's (cloud batch 37)

    @classmethod
    def from_json(cls, d):
        return cls(d['x0'], d['y0'], d['cell'], d['nx'], d['ny'], d['z'])

    def at(self, x, y):
        if self.floors:
            import room as RM
            f = RM.floor_at(self.floors, x, y)
            if f is not None:
                return f
        fx = min(max((x - self.x0) / self.cell, 0), self.nx - 1.001)
        fy = min(max((y - self.y0) / self.cell, 0), self.ny - 1.001)
        ix, iy = int(fx), int(fy)
        u, v = fx - ix, fy - iy
        z = self.z
        a = z[iy][ix] * (1 - u) + z[iy][ix + 1] * u
        b = z[iy + 1][ix] * (1 - u) + z[iy + 1][ix + 1] * u
        return a * (1 - v) + b * v


def land_grid(pts):
    """Godot-axes vertices of a regular rootcause tile -> {(x, z): y}, sorted unique xs and zs."""
    xs = sorted({round(p[0], 3) for p in pts})
    zs = sorted({round(p[2], 3) for p in pts})
    h = {}
    for p in pts:
        h[(round(p[0], 3), round(p[2], 3))] = p[1]
    return xs, zs, h


def under_water(xs, zs, h, water):
    """the ground points that lie under the lake or river: {(x, z)}. water: the points of the water's surface (x, y up, z)"""
    from bisect import bisect_left
    step, near = 2 * (xs[1] - xs[0]), {}
    for x, y, z in water:
        near.setdefault((math.floor(x / step), math.floor(z / step)), []).append((x, y, z))
    wet = set()
    for x in xs:
        for z in zs:
            i, k = math.floor(x / step), math.floor(z / step)
            c = [w for a in (-1, 0, 1) for b in (-1, 0, 1) for w in near.get((i + a, k + b), [])]
            if c and min(c, key=lambda w: (w[0] - x) ** 2 + (w[2] - z) ** 2)[1] > h[(x, z)] - 0.15:
                wet.add((x, z))
    return wet


def flattest(xs, zs, h, half_cells, margin_cells, wet=()):
    """the flattest place for the stage, near the middle of the land. With water it is on dry ground (the flattest ground of all is
    the bottom of the lake: the full run of 31 December 2026 filmed there), if possible with the water behind the stage"""
    best = None
    cell = xs[1] - xs[0]
    nx, nz = len(xs), len(zs)
    mid = ((nx - 1) / 2, (nz - 1) / 2)
    for i in range(margin_cells, nx - margin_cells):
        for k in range(margin_cells, nz - margin_cells):
            vals = [h[(xs[a], zs[b])] for a in range(i - half_cells, i + half_cells + 1) for b in range(k - half_cells, k + half_cells + 1)]
            m = sum(vals) / len(vals)
            var = sum((v - m) ** 2 for v in vals) / len(vals)
            score = var + 0.002 * ((i - mid[0]) ** 2 + (k - mid[1]) ** 2)
            if wet:
                if any((xs[a], zs[b]) in wet for a in range(i - half_cells, i + half_cells + 1) for b in range(k - half_cells, k + half_cells + 1)):
                    continue
                # behind the stage is -Z; how far the first water is there, up to 60 m
                far = next((n for n in range(half_cells, int(60 / cell) + 1) if k - n >= 0 and (xs[i], zs[k - n]) in wet), None)
                score = var + (0.02 * (far - half_cells) * cell if far is not None else 5.0)
            if best is None or score < best[0]:
                best = (score, i, k, var)
    if best is None:
        raise SystemExit('ENV: no dry, flat ground is left for the stage; take another seed, or "water": false')
    _, i, k, var = best
    return xs[i], h[(xs[i], zs[k])], zs[k], var


SUN_ENERGY = {'morning': 1.4, 'noon': 1.7, 'golden_hour': 1.5, 'dusk': 0.9, 'night': 0.8}
# where the sun stands, in degrees to the left of the default camera as it looks at the stage: the camera's side lights the
# faces, `back` puts them in shade with a bright rim
SUN_FROM = {'front': 15.0, 'front_left': 42.0, 'front_right': -42.0, 'left': 85.0, 'right': -85.0, 'back': 140.0}
# a scene at another time of day than its place was made for: sun, top of the sky, horizon
TIMES = {'morning': ([1.0, 0.9, 0.76], [0.42, 0.55, 0.78], [0.86, 0.84, 0.8]), 'noon': ([0.95, 0.92, 0.86], [0.4, 0.53, 0.73], [0.76, 0.81, 0.85]),
         'golden_hour': ([1.0, 0.78, 0.52], [0.4, 0.5, 0.7], [0.95, 0.78, 0.6]), 'dusk': ([1.0, 0.6, 0.4], [0.25, 0.28, 0.5], [0.85, 0.55, 0.45]),
         'night': ([0.55, 0.65, 1.0], [0.05, 0.08, 0.19], [0.17, 0.23, 0.38])}     # moonlight, bright enough to follow the scene
NIGHT_AMBIENT = 0.8


def scene_light(e, pal, sc):
    """a place's light as one scene has it. The sun stands where `sun_from` says, the same for every camera in that place, so
    shadows do not jump at a cut; `fill` is a soft light without shadows that goes with the camera. `"sun_from": "original"`
    gives the light scenes had before sun_from was made: the sun where the place's own sky puts it, and no fill"""
    pal, own = dict(pal), e.get('time_of_day', 'noon')
    if MI.of(e, sc):
        pal['mist'] = MI.of(e, sc)           # volumetric fog with shafts of sun (tools/mist.py)
    tod = sc.get('time_of_day', own)
    if tod != own:
        pal['sun_color'], pal['sky_top'], pal['sky_horizon'] = TIMES[tod]
        pal['fog_color'], pal['sun_energy'], pal['ambient_energy'] = pal['sky_horizon'], SUN_ENERGY[tod], NIGHT_AMBIENT if tod == 'night' else 0.55
    where = sc.get('sun_from', e.get('sun_from', 'front_left'))
    if PLACES.get(e.get('biome'), {}).get('light_from_above'):     # the light comes down through the water, the same in every scene
        pal['sun_dir'], pal['fill'] = list(PLACES[e['biome']]['sun_dir']), 0.3
        return pal
    if where == 'original':
        pal.pop('fill', None)
        return pal
    el, az = math.radians(SUN_ELEV[tod]), math.radians(SUN_FROM[where])
    pal['sun_dir'] = [round(v, 4) for v in (math.cos(el) * math.sin(az), -math.sin(el), -math.cos(el) * math.cos(az))]      # Godot's axes
    pal['fill'] = {'night': 0.25, 'dusk': 0.3}.get(tod, 0.4)
    return pal


def env_palette(e, sky, pic):
    tod = e.get('time_of_day', 'noon')
    sun = sky.get('sun', {})
    pal = {'sun_dir': sun.get('light_direction_target', [0.37, -0.82, 0.44]),
           'sun_color': sun.get('color_srgb', [1, 0.95, 0.88]),
           'sun_energy': SUN_ENERGY.get(tod, 1.6),
           'sky_top': sun.get('sky_zenith_srgb', [0.25, 0.42, 0.7]), 'sky_horizon': sun.get('sky_horizon_srgb', [0.68, 0.75, 0.82]),
           'ground': [0.34, 0.44, 0.2], 'ambient_energy': 0.55, 'fog_density': 0.0025, 'exposure': 0.95, 'saturation': 1.25, 'shadow_distance': 70.0}
    # rootcause's sky is dim at its own exposure; lift it into a sky that reads as day in an AgX render
    def lift(c, k):
        return [min(1.0, v * k) for v in c]
    pal['sky_top'] = lift(pal['sky_top'], 2.0)
    pal['sky_horizon'] = lift(pal['sky_horizon'], 1.45)
    if tod == 'golden_hour':
        pal['sun_color'] = [1.0, 0.78, 0.52]; pal['sky_horizon'] = [0.95, 0.78, 0.6]
    elif tod == 'dusk':
        pal['sun_color'] = [1.0, 0.6, 0.4]; pal['sky_horizon'] = [0.85, 0.55, 0.45]; pal['sky_top'] = [0.25, 0.28, 0.5]
    elif tod == 'night':
        pal['sun_color'], pal['sky_top'], pal['sky_horizon'] = TIMES[tod]; pal['ambient_energy'] = NIGHT_AMBIENT
    if pic:
        try:
            from PIL import Image
            im = Image.open(pic).convert('RGB').resize((64, 36))
            px = im.load()

            def band(y0, y1):
                cs = [px[x, y] for x in range(64) for y in range(int(y0 * 36), int(y1 * 36))]
                return [round(sum(c[i] for c in cs) / len(cs) / 255, 3) for i in range(3)]
            pal['sky_top'], pal['sky_horizon'], pal['ground'] = band(0, 0.08), band(0.28, 0.36), band(0.85, 1.0)
            pal['from_picture'] = Path(pic).name
        except Exception as ex:  # noqa: BLE001
            pal['picture_error'] = str(ex)
    pal['fog_color'] = pal['sky_horizon']
    if e.get('biome') in PLACES:                   # the setting's own colours and light (under water, a volcano), whatever the sky
        pal.update({k: v for k, v in PLACES[e['biome']].items() if k not in PLACE_META})
    rooms = [p['room'] for p in e.get('set_pieces', []) if isinstance(p.get('room'), dict) and p['room'].get('ceiling', True)]
    if rooms:
        # cloud batch 36: the light from below is the sky's ground colour, and a ceiling sees nothing else: under the green of
        # the grass outside it came out dark green. In a closed room what a ceiling sees below is its own floor and the walls
        # round it, so the light from below takes their colour (pictures without a room keep the ground's)
        import room as RM
        pal['ground'] = [round((RM.COLOURS['floor'][i] + RM.COLOURS['walls'][i]) / 2, 3) for i in range(3)]
        pal['ground_from'] = 'room'
    return pal


RCP = """units("m")
seed({seed})
target("godot4")
land = world_tile(tx=0, ty=0, size=65, cell_m=5.0, peak_m={peak}, azimuth=28.0, erode_stages=8, seed={seed}) | stamp_pad(x=0.0, y=0.0, width_m=30.0, length_m=24.0, yaw_deg=0.0, cut_slope=20.0, age_years=120.0)
forest = ecosystem(terrain="land", biome="{biome}", years=60, density={density})
{water}sky = neural_clouds(coverage={cover}, sun_elev={elev}, sun_az={az})
"""


def cmd_env(s, a):
    out = Path(a.out)
    rootcause = prog('ROOTCAUSE', BIN / f'rootcause{EXE}')
    for e in s.envs.values():
        if a.only and e['id'] != a.only:
            continue
        t0 = time.time()
        edir = out / 'env' / e['id']
        if edir.exists():
            shutil.rmtree(edir)
        edir.mkdir(parents=True)
        seed = int(e.get('seed', 7))
        tod = e.get('time_of_day', 'noon')
        place = PLACES.get(e['biome'])
        sea = bool(place)                              # a setting that is not a rootcause biome: no rivers, its own plants
        rcp = RCP.format(seed=seed, peak=TERRAIN[e.get('terrain', 'gentle')], biome=place['land_biome'] if place else e['biome'],
                         density=float(e.get('tree_density', 1.0)),
                         water='water = water_network(terrain="land", river_thresh=0.035, lake_height_m=6.0, waterfall_deg=24.0)\n' if e.get('water') and not sea else '',
                         cover=CLOUDS[e.get('sky', 'fair')], elev=SUN_ELEV[tod], az=130.0 if tod != 'golden_hour' else 250.0)
        (edir / 'world.rcp').write_text(rcp, encoding='utf-8')
        rc, log, _ = run([rootcause, 'eval', edir / 'world.rcp', '--out', 'glb,instances_json,sky_json,manifest', '--out-dir', edir / 'rc'])
        if rc != 0:
            print(log[-1500:]); return rc
        sky = jload(edir / 'rc' / 'sky_sky.json')
        xs, zs, h = land_grid(glb_positions(edir / 'rc' / 'land.glb'))
        cell = xs[1] - xs[0]
        wet = under_water(xs, zs, h, glb_positions(edir / 'rc' / 'water.glb')) if e.get('water') and (edir / 'rc' / 'water.glb').exists() else ()
        cx, cy, cz, var = flattest(xs, zs, h, half_cells=max(2, round((8 if wet else 14) / cell)), margin_cells=max(4, round(70 / cell)), wet=wet)

        def to_stage(px, py, pz):
            return [round(px - cx, 3), round(-(pz - cz), 3), round(py - cy, 3)]
        # ground heights in stage coordinates: rows along +Y (from -Z in Godot), columns along +X
        sx = [round(x - cx, 3) for x in xs]
        sy = [round(-(z - cz), 3) for z in reversed(zs)]
        zrows = [[round(h[(x, z)] - cy, 3) for x in xs] for z in reversed(zs)]
        ground = {'x0': sx[0], 'y0': sy[0], 'cell': cell, 'nx': len(sx), 'ny': len(sy), 'z': zrows}
        g = Ground.from_json(ground)
        objects = [{'name': 'Land', 'glb': f'env/{e["id"]}/land.glb', 'pos': [round(-cx, 3), round(cz, 3), round(-cy, 3)], 'rot': [0, 0, 0], 'kind': 'land'}]
        shutil.copyfile(edir / 'rc' / 'land.glb', edir / 'land.glb')
        if e.get('water') and (edir / 'rc' / 'water.glb').exists():
            shutil.copyfile(edir / 'rc' / 'water.glb', edir / 'water.glb')
            objects.append({'name': 'Water', 'glb': f'env/{e["id"]}/water.glb', 'pos': objects[0]['pos'], 'rot': [0, 0, 0], 'kind': 'water'})
        # set pieces first, so trees keep away from them
        pieces = []
        rocks = []
        for p in e.get('set_pieces', []):
            x, y = p['at']
            entry = {'name': f'Set_{p["id"]}', 'id': p['id'], 'pos': [x, y, round(g.at(x, y), 3)], 'rot': [0, 0, p.get('face_deg', 0)], 'kind': 'set_piece'}
            built = jload(out / 'models.json') if (out / 'models.json').exists() else {}
            from_pictures = 'prop' in p and built.get('models', built).get(p['prop'], {}).get('source') == 'pictures'
            if from_pictures:                              # a prop built from your pictures wins over the script's shape
                entry['glb'] = f'models/{p["prop"]}.glb'
            elif 'sculta' in p:
                sculta_glb(p['sculta'], edir / f'{p["id"]}.glb', edir / 'work')
                if p.get('soft'):
                    try:
                        CT.quilt(edir / f'{p["id"]}.glb')
                    except ValueError as err:
                        print(f'ENV set piece {p["id"]} WARN: no bed found on it ({err})')
                entry['glb'] = f'env/{e["id"]}/{p["id"]}.glb'
            elif 'loverocks' in p and loverocks_rock(p, edir / f'{p["id"]}.glb', edir / 'work'):
                entry['glb'] = f'env/{e["id"]}/{p["id"]}.glb'
            elif 'floor_plan' in p and floor_plan_room(p, s.pictures_dir(a), edir / f'{p["id"]}.glb'):
                entry['glb'] = f'env/{e["id"]}/{p["id"]}.glb'
            elif 'room' in p:                              # cloud batch 34: walls, openings and furniture from the numbers
                import room as RM
                rep = RM.build(p['room'], edir / f'{p["id"]}.glb')
                print(f'ENV set piece {p["id"]}: a room {rep["size_m"][0]:g} x {rep["size_m"][1]:g} x {rep["size_m"][2]:g} m, '
                      f'{rep["openings"]} openings, furniture {", ".join(rep["furniture"]) or "none"}')
                entry['glb'] = f'env/{e["id"]}/{p["id"]}.glb'
                for name, prop, pos, turn in RM.props_of(p['room'], p['at'], p.get('face_deg', 0), entry['pos'][2]):
                    pieces.append({'name': f'Set_{p["id"]}_{name}', 'id': f'{p["id"]}_{name}', 'pos': pos, 'rot': [0, 0, turn],
                                   'kind': 'set_piece', 'glb': f'models/{prop}.glb', 'radius': 0.5})
            elif 'rock' in p or 'loverocks' in p:
                rocks.append(dict(p, rock=p.get('rock', 'granite')))
                entry['glb'] = f'env/{e["id"]}/{p["id"]}.glb'
            elif 'prop' in p:
                entry['glb'] = f'models/{p["prop"]}.glb'
            elif 'water' in p:
                CT.write_pond(edir / f'{p["id"]}.glb', p, 11)
                entry['glb'] = f'env/{e["id"]}/{p["id"]}.glb'
            entry['radius'] = float(max(p['water']['size_m']) if 'water' in p else p.get('size_m', 2.0)) / 2 + 0.5
            if 'room' in p:                                # trees keep clear of the whole room
                entry['radius'] = math.hypot(float(p['room']['width_m']), float(p['room']['length_m'])) / 2 + 0.8
            pieces.append(entry)
        # trees: the ecosystem's own positions, kept out of the clearing, nearest first, capped; its boulders become rocks
        inst = jload(edir / 'rc' / 'forest_instances.json')['instances']
        clearing = float(e.get('clearing_m', 14))
        cap = int(round(70 * min(1.5, max(0.2, float(e.get('tree_density', 1.0))))))
        swap = HEAVY_TREES
        trees, boulders = forest_parts(inst, to_stage, clearing, pieces, cap)
        species = sorted({swap.get(t[2]['species'], t[2]['species']) for t in trees}) if not sea else []
        if sea and not place['plants']:                # bare land: no trees, only the ecosystem's boulders
            trees = []
        if sea and place.get('rocks') is False:        # and in a town not even those
            boulders = []
        if sea and place['plants'] == 'kelp':          # water plants where the land's trees would stand
            for v, step in ((1, 0.25), (2, 0.18)):
                sculta_glb(KELP.format(step=step), edir / f'tree_kelp_{v}.glb', edir / 'work')
        if sea and place.get('backdrop'):              # far behind the stage, sunk a little into the land
            sculta_glb(place['backdrop'], edir / 'backdrop.glb', edir / 'work')
            bx, by = place['backdrop_at']
            objects.append({'name': 'Backdrop', 'glb': f'env/{e["id"]}/backdrop.glb', 'pos': [bx, by, round(g.at(bx, by) - place.get('backdrop_sink', 2.0), 3)],
                            'rot': [0, 0, 0], 'kind': 'backdrop'})
        lines = ['units("m")', 'target("godot4")']
        for sp_name in species:
            tall = sp_name not in ('banana', 'fern', 'alpine_shrub', 'tussock_grass')
            hgt = 14.0 if tall else 5.0
            leaf = 'tropical' if sp_name == 'banana' else 'oak'
            for v in (1, 2):
                lines.append(f'tree_{sp_name}_{v} = tree("{sp_name}", age=0.85, height={hgt + v - 1.5:.1f}, season="summer", stratum="{"tall" if tall else "mid"}", seed={seed * 10 + v}) '
                             f'| leaves(mode="spray_card", season="summer")')
        for p in rocks:
            lines.append(f'rock_{p["id"]} = rock(preset="{p["rock"]}", size_m={float(p.get("size_m", 2.0)):.2f}, joints=3, moss=0.45, burial=0.24, res=32, seed={seed + len(p["id"])})')
        stones = sorted({boulder_preset(it['species']) for _, _, it in boulders})
        for st in stones:
            for v in (1, 2):
                lines.append(f'stone_{st}_{v} = rock(preset="{st}", size_m=1.00, joints=3, moss=0.45, burial=0.24, res=32, seed={seed * 10 + v})')
        (edir / 'pieces.rcp').write_text('\n'.join(lines) + '\n', encoding='utf-8')
        rc, log, _ = run([rootcause, 'eval', edir / 'pieces.rcp', '--out', 'glb', '--out-dir', edir / 'rc_pieces'])
        if rc != 0:
            print(log[-1500:]); return rc
        for sp_name in species:
            for v in (1, 2):
                glb_static(edir / 'rc_pieces' / f'tree_{sp_name}_{v}.glb', edir / f'tree_{sp_name}_{v}.glb')
        for p in rocks:
            shutil.copyfile(edir / 'rc_pieces' / f'rock_{p["id"]}.glb', edir / f'{p["id"]}.glb')
        for st in stones:
            for v in (1, 2):
                shutil.copyfile(edir / 'rc_pieces' / f'stone_{st}_{v}.glb', edir / f'stone_{st}_{v}.glb')
        for n, (d, p, it) in enumerate(boulders):
            sc = round(float(it.get('height_m', 1.0)) * float(it.get('scale', 1.0)), 3)
            objects.append({'name': f'Rock_{n:03d}', 'glb': f'env/{e["id"]}/stone_{boulder_preset(it["species"])}_{1 + n % 2}.glb', 'pos': p,
                            'rot': [0, 0, round(float(it.get('yaw_deg', 0)), 2)], 'scale': [sc, sc, sc], 'kind': 'rock', 'radius': 0.5 * sc})
        for n, (d, p, it) in enumerate(trees):
            spn = place['plants'] if sea else swap.get(it['species'], it['species'])
            v = 1 + n % 2
            sc = float(it.get('scale', 1.0))
            objects.append({'name': f'Tree_{n:03d}', 'glb': f'env/{e["id"]}/tree_{spn}_{v}.glb', 'pos': p, 'rot': [0, 0, round(float(it.get('yaw_deg', 0)), 2)],
                            'scale': [sc, sc, sc], 'kind': 'tree', 'radius': (1.0 if sea else 3.0) * sc})
        objects += pieces
        pic = env_picture(s.pictures_dir(a), e['id'])
        envj = {'id': e['id'], 'centre_godot': [cx, cy, cz], 'flatness_var': round(var, 4), 'ground': ground, 'objects': objects,
                'outdoor': env_palette(e, sky, pic), 'trees': len(trees), 'species': [place['plants']] if sea and place['plants'] else species, 'seconds': round(time.time() - t0, 2)}
        jsave(edir / 'env.json', envj)
        shutil.rmtree(edir / 'rc_pieces', ignore_errors=True)
        print(f'ENV {e["id"]}: stage at ({cx:.1f}, {cy:.1f}, {cz:.1f}) flatness {var:.3f} m², {len(trees)} trees ({", ".join(envj["species"])}), '
              f'{len(pieces)} set pieces, {envj["seconds"]} s')
    return 0


def boulder_preset(species):
    """the rock preset of an ecosystem's boulder ('granite_boulder' -> 'granite'), or None for a plant"""
    return species[:-len('_boulder')] if species.endswith('_boulder') else None


def forest_parts(inst, to_stage, clearing, pieces, cap):
    """the ecosystem's instances kept for the place: (trees, boulders), each [(distance, stage position, instance)], nearest
    first, out of the clearing and away from the set pieces. An ecosystem also scatters boulders on the ground ('granite_boulder');
    rootcause builds those with rock(), not tree(), so they never go in with the trees (a temperate place failed with "unknown
    species granite_boulder" whenever one of them was among the nearest)."""
    trees, boulders = [], []
    for it in inst:
        p = to_stage(*it['position'])
        d = math.hypot(p[0], p[1])
        if d < clearing or d > 110 or any(math.hypot(p[0] - q['pos'][0], p[1] - q['pos'][1]) < q['radius'] + 3 for q in pieces):
            continue
        (boulders if boulder_preset(it['species']) else trees).append((d, p, it))
    trees.sort(key=lambda t: t[0]); boulders.sort(key=lambda t: t[0])
    return trees[:cap], boulders[:max(4, cap // 4)]


def floor_plan_room(p, pdir, dst):
    """A room's walls from a floor plan picture in the pictures folder (tools/floorplan.py); False when the picture is
    missing"""
    fp = p['floor_plan']
    pic = Path(pdir) / fp['picture']
    if not pic.exists():
        print(f'ENV set piece {p["id"]} WARN: no floor plan picture {pic}; left out')
        return False
    import floorplan as FP
    rep = FP.build(pic, dst, float(fp['width_m']), float(fp.get('wall_height_m', 2.8)), fp.get('wall_thickness_m'),
                   floor=fp.get('floor', True))
    print(f'ENV set piece {p["id"]}: walls from {pic.name}, {rep["size_m"][0]} x {rep["size_m"][1]} m, {rep["wall_boxes"]} walls, '
          f'{rep["window_boxes"]} windows')
    return True


def loverocks_rock(p, dst, work):
    """A hero rock from loverocks (tools/loverocks_export.mjs), sized to the set piece's size_m; False when loverocks is
    not set up or fails (the caller then builds a rootcause rock)"""
    lr = p['loverocks'] if isinstance(p['loverocks'], dict) else {}
    site = P('LOVEROCKS_SITE', '')
    if not site or not (Path(site) / 'index.html').exists():
        print(f'ENV set piece {p["id"]} WARN: loverocks is not set up (LOVEROCKS_SITE in studio.env); a rootcause rock instead')
        return False
    key = hashlib.sha1(json.dumps(lr, sort_keys=True).encode()).hexdigest()[:10]
    work.mkdir(parents=True, exist_ok=True)
    raw = work / f'loverocks_{key}.glb'
    if not raw.exists():
        node = P('NODE', '') or shutil.which('node') or 'node'
        cmd = [node, HERE / 'loverocks_export.mjs', '--site', site, '--out', raw, '--form', str(int(lr.get('form', 1))),
               '--seed', str(lr.get('seed', p['id']))] + (['--weather', lr['weather']] if lr.get('weather') else [])
        rc, log, dt = run(cmd, timeout=1800)
        print(log.strip().splitlines()[-1] if log.strip() else f'LOVEROCKS exit {rc}')
        if rc != 0 or not raw.exists():
            print(f'ENV set piece {p["id"]} WARN: loverocks failed; a rootcause rock instead')
            return False
    import gen3d as G
    lo, hi = glb_bounds(raw)
    size = float(p.get('size_m', 2.0))
    G.fit_height(raw, dst, size * (hi[1] - lo[1]) / max(hi[0] - lo[0], hi[2] - lo[2], hi[1] - lo[1], 1e-6))
    return True


def glb_bounds(path):
    """(min, max) of every POSITION accessor in a GLB, by their min and max"""
    with open(path, 'rb') as f:
        f.read(12)
        n = struct.unpack('<I', f.read(8)[:4])[0]
        doc = json.loads(f.read(n))
    lo, hi = [1e9] * 3, [-1e9] * 3
    for m in doc.get('meshes', []):
        for pr in m['primitives']:
            a = doc['accessors'][pr['attributes']['POSITION']]
            lo = [min(x, y) for x, y in zip(lo, a.get('min', lo))]
            hi = [max(x, y) for x, y in zip(hi, a.get('max', hi))]
    return lo, hi


# ---------------------------------------------------------------- narration list

def join_of(sc):
    """a scene's way into the next one, as the join reads it: the usual 0.5 s dissolve when it names none, and a cut or
    match with no length joins with length 0 (a blend without a length is refused by "check": script_check.later_problems)"""
    t = sc.get('transition') or {'type': 'dissolve', 'length_s': 0.5}
    return dict(t, length_s=0) if t.get('type') in SC.HARD and 'length_s' not in t else t


def vo_lines(s, sc):
    """vo for tools/voice.py: a string, or lines with each speaker's voice filled in from the script's voices"""
    v = sc['vo']
    if not isinstance(v, list):
        return v
    voices = s.d.get('voices', {})
    return [dict(x, voice=x.get('voice') or voices.get(x.get('who', ''), s.d.get('voice', 'am_michael'))) for x in v]


def cmd_vo(s, a):
    out = Path(a.out)
    narrator = s.d.get('voices', {}).get('Narrator') or s.d.get('voice', 'am_michael')
    doc = {'format': 'scenes.v1', 'episode': s.d['title'], 'fps': s.d.get('fps', 24),
           'scenes': [dict({'id': sc['id'], 'duration_s': 1.0, 'transition': join_of(sc),
                            'vo': vo_lines(s, sc)}, **({} if isinstance(sc['vo'], list) else {'voice': narrator}))
                      for sc in s.scenes]}
    jsave(out / f'{s.d["id"]}.vo.json', doc)
    print(f'VO {len(doc["scenes"])} scenes -> {out / (s.d["id"] + ".vo.json")}')
    return 0


# ---------------------------------------------------------------- shots

def wav_seconds(p):
    import wave
    with wave.open(str(p), 'rb') as w:
        return w.getnframes() / w.getframerate()


def ease_in_out(u):
    return 0.5 - 0.5 * math.cos(math.pi * max(0.0, min(1.0, u)))


def heading(dx, dy):
    """face_deg of a direction: 0 = toward the camera (-Y), 90 = +X."""
    return math.degrees(math.atan2(dx, -dy))


def unwrap(prev, ang):
    while ang - prev > 180:
        ang -= 360
    while ang - prev < -180:
        ang += 360
    return ang


def char_track(c, info, g, dur, head):
    """Keys for one placed character: stand, turn, walk, turn. Times include the head handle. Without walk clips the
    walk gets a small step bob instead."""
    h = info['height_m']
    x0, y0 = c['at']
    f0 = float(c.get('face_deg', 0))
    pos_k, rot_k = [], []
    pos_k.append([0.0, [x0, y0, round(g.at(x0, y0), 3)], 'linear'])
    rot_k.append([0.0, [0, 0, f0 - 90], 'linear'])
    if 'move_to' in c:
        x1, y1 = c['move_to']
        m0, m1 = c.get('move', [0.2, 0.8])
        t0, t1 = head + m0 * dur, head + m1 * dur
        walk = heading(x1 - x0, y1 - y0)
        walk = unwrap(f0, walk)
        dist = math.hypot(x1 - x0, y1 - y0)
        step = max(0.25, 0.42 * h)                      # one step per this many metres
        n = max(2, int(dist / step))
        turn = min(0.35, (t1 - t0) * 0.2)
        pos_k.append([round(t0, 3), [x0, y0, round(g.at(x0, y0), 3)], 'linear'])
        rot_k.append([round(t0, 3), [0, 0, f0 - 90], 'in_out_sine'])
        rot_k.append([round(t0 + turn, 3), [0, 0, walk - 90], 'linear'])
        for i in range(1, 2 * n + 1):                 # half steps: up, down
            u = i / (2 * n)
            e = ease_in_out(u)
            x, y = x0 + (x1 - x0) * e, y0 + (y1 - y0) * e
            bob = 0.025 * h if i % 2 == 1 and i < 2 * n and not info.get('clips') else 0.0
            pos_k.append([round(t0 + (t1 - t0) * u, 3), [round(x, 3), round(y, 3), round(g.at(x, y) + bob, 3)], 'in_out_sine'])
        rot_k.append([round(t1, 3), [0, 0, walk - 90], 'in_out_sine'])
        if 'turn_to_deg' in c:
            rot_k.append([round(min(t1 + 0.4, head + dur), 3), [0, 0, unwrap(walk, float(c['turn_to_deg'])) - 90], 'linear'])
    elif 'turn_to_deg' in c:
        rot_k.append([round(head + 0.3 * dur, 3), [0, 0, f0 - 90], 'in_out_sine'])
        rot_k.append([round(head + 0.3 * dur + 0.5, 3), [0, 0, unwrap(f0, float(c['turn_to_deg'])) - 90], 'linear'])
    return pos_k, rot_k


UNEVEN = 0.35            # a clip whose speed over its loop varies more than this (spread over mean) moves the body by its own travel


def clip_gait(out, info, clip, cache):
    """(length_s, speeds) over one loop of a clip of this character: how fast its body has to go at each frame so that what lies
    on the floor stays (clip_check.gait), or None for a clip that goes at an even speed or touches no floor. Kept beside the
    model (models/<id>.gait.json) until the model changes"""
    glb = out / info['glb']
    key = (str(glb), clip)
    if key in cache:
        return cache[key]
    side = glb.with_suffix('.gait.json')
    stamp = f'{glb.stat().st_size}:{int(glb.stat().st_mtime)}' if glb.exists() else ''
    data = jload(side) if side.exists() else {}
    if data.get('model') != stamp:
        data = {'model': stamp, 'clips': {}}
    if clip not in data['clips']:
        import clip_check as CC
        try:
            body = CC.Body(glb)
            an = next((a for a in body.doc.get('animations', []) if a.get('name') == clip), None)
            g = CC.gait(body, an) if an else None
        except (OSError, ValueError, KeyError, StopIteration):
            g = None
        data['clips'][clip] = None if g is None else {'length_s': round(float(g[0]), 4), 'speeds': [round(float(v), 4) for v in g[1]]}
        if glb.exists():
            jsave(side, data)
    g = data['clips'][clip]
    got = None
    if g and g['speeds']:
        v = g['speeds']
        mean = sum(v) / len(v)
        spread = (sum((x - mean) ** 2 for x in v) / len(v)) ** 0.5
        if mean > 0.02 and spread / mean > UNEVEN:
            got = (g['length_s'], v)
    cache[key] = got
    return got


def by_clips(pos_k, c, ck, clips, gait, g, dur, head, fps=24, say=None):
    """the place keys of a walk (char_track) again, where a clip that goes in pushes and pauses plays during it (a crawl): the
    body goes forward as fast as that clip's own travel at each moment, so what rests on the floor stays, instead of at one even
    speed under which a resting hand slides. The walk keeps its start, end and length, and gets going and stops in half a second
    (an even walk eases over its whole length, which would change the clip's pace all the way). ck: its clip keys
    [[t, name]], clips: {name: clip in the model}, gait(clip): clip_gait for this character"""
    if 'move_to' not in c or not ck:
        return pos_k
    m0, m1 = c.get('move', [0.2, 0.8])
    t0, t1 = head + m0 * dur, head + m1 * dur
    if t1 - t0 < 0.1:
        return pos_k
    n = max(2, int(math.ceil((t1 - t0) * fps)))
    ts = [t0 + (t1 - t0) * i / n for i in range(n + 1)]
    w, uneven, own = [], False, 0.0
    for t in [(a + b) / 2 for a, b in zip(ts, ts[1:])]:             # the middle of each frame: a clip's pace is from one frame to the next
        on = [k for k in ck if k[0] <= t + 1e-6]
        start, name = (on[-1][0], on[-1][1]) if on else (0.0, ck[0][1])
        p = 1.0
        got = gait(clips.get(name, name))
        if got:
            L, v = got
            p = v[int(((t - start) % L) / L * len(v)) % len(v)] / (sum(v) / len(v))     # the pace from that frame of it to the next
            uneven, own = True, sum(v) / len(v)
        ramp = min(0.5, 0.2 * (t1 - t0))                             # it gets going and stops in half a second, at its clip's pace between
        w.append(ease_in_out(min(t - t0, t1 - t) / ramp) * p if ramp > 0 else p)
    if not uneven:
        return pos_k
    C = [0.0]
    for a in w:
        C.append(C[-1] + a)
    if C[-1] <= 0:
        return pos_k
    (x0, y0), (x1, y1) = c['at'], c['move_to']
    goes = own * C[-1] * (t1 - t0) / n                              # how far its clip itself goes in that time
    if say and goes > 0 and not 0.75 < math.hypot(x1 - x0, y1 - y0) / goes < 1.33:
        say(f'{c["id"]}: WARN its clip goes {goes:.2f} m in its move and the script asks {math.hypot(x1 - x0, y1 - y0):.2f} m, so what rests '
            'on the floor still slides; make move_to about that far, or the move that much longer or shorter')
    out = [k for k in pos_k if k[0] <= t0 + 1e-6]
    for t, cum in list(zip(ts, C))[1:]:
        e = cum / C[-1]
        x, y = x0 + (x1 - x0) * e, y0 + (y1 - y0) * e
        out.append([round(t, 3), [round(x, 4), round(y, 4), round(g.at(x, y), 3)], 'linear'])
    return out + [k for k in pos_k if k[0] > t1 + 1e-6]


def speaks(s, ch, who):
    """does the voice line's `who` belong to this character? its own "who", its id, or a word of its name"""
    if not who:
        return False
    w = who.strip().lower()
    if ch.get('who'):
        return w == str(ch['who']).strip().lower()
    return w == ch['id'].lower() or w in re.findall(r'[a-z]+', ch.get('name', '').lower())


def voice_windows(s, sc, c, out, head, lead, gap=0.45):
    """[(start, end)] in shot time while this character's lines are spoken, from the voice's word times; lines less
    than `gap` apart run together. Every character with a talk clip uses them, with or without face joints."""
    ch = s.characters.get(c['id'])
    if ch is None:                                   # a prop standing in the cast says nothing
        return []
    tj = out / 'voice' / f'{sc["id"]}.timing.json'
    if not (tj.exists() and isinstance(sc.get('vo'), list)):
        return []
    t0, wins = head - lead, []
    for sen in jload(tj).get('sentences', []):
        if not speaks(s, ch, sen.get('who')):
            continue
        ws = sen.get('words') or []
        a, b = (t0 + float(ws[0]['start']), t0 + float(ws[-1]['end'])) if ws else (t0 + sen['start'], t0 + sen['end'])
        if wins and a - wins[-1][1] < gap:
            wins[-1][1] = b
        else:
            wins.append([a, b])
    return [tuple(w) for w in wins]


def face_track(s, sc, c, out, head, lead, total):
    """the jaw's opening (0..1) at the voice's word times, in shot time, and when the eyes blink"""
    ch = s.characters[c['id']]
    tj = out / 'voice' / f'{sc["id"]}.timing.json'
    keys = [[0.0, 0.0]]
    if tj.exists() and isinstance(sc.get('vo'), list):
        t0 = head - lead                             # the voice starts lead seconds before the scene (mix.py's J cut)
        for sen in jload(tj).get('sentences', []):
            if not speaks(s, ch, sen.get('who')):
                continue
            for w in sen.get('words', []):
                a, b = t0 + float(w['start']), t0 + float(w['end'])
                n = max(1, len(re.findall(r'[aeiouy]+', w['w'].lower())))
                amp = 0.6 + 0.4 * (int(hashlib.sha1(w['w'].encode()).hexdigest()[:4], 16) / 65535)
                if keys[-1][0] < a - 0.01:
                    keys.append([round(a, 3), 0.0])
                for k in range(n):
                    u0, u1 = a + (b - a) * k / n, a + (b - a) * (k + 1) / n
                    keys.append([round(u0 + 0.4 * (u1 - u0), 3), round(amp * (0.85 if k % 2 else 1.0), 3)])
                    keys.append([round(u1, 3), 0.15 if k < n - 1 else 0.0])
    keys.append([round(total, 3), 0.0])
    keys = [k for i, k in enumerate(keys) if i == 0 or k[0] > keys[i - 1][0]]
    # blinks every 2.5 to 5 s, the same on every run (seeded by the scene and the character)
    rnd = random.Random(f'{sc["id"]}:{c["id"]}')
    blinks, t = [], rnd.uniform(0.4, 2.0)
    while t < total:
        blinks.append(round(t, 3))
        t += rnd.uniform(2.5, 5.0)
    said = [k[0] for k in keys[1:-1]]
    return {'mouth': keys, 'blinks': blinks, 'spoken': [min(said), max(said)] if said else None}


def released(hands, met):
    """put where each throw of somebody with a contact leaves its hand (contacts.py `releases`, from its baked clip) on the
    prop's flight, so that the prop flies on from the hand and does not jump to where a standing body would have it"""
    if not hands or not met:
        return
    for m in met['who'].values():
        for r in m.get('releases') or []:
            for fl in (hands['props'].get(r['prop']) or {}).get('flights', []):
                if abs(fl[0] - r['t']) < 0.06:
                    del fl[5:]
                    fl.append(r['at'])


def contact_object(s, sc, c, info, m, out, head, lead, total):
    """The shot object of a character whose whole scene is one clip made with what it touches (tools/contacts.py, `m` its entry).
    Its face moves as anybody's: the jaw with its lines and the eyes blinking (face_player.gd poses them after the clip), when
    the model has the face joints and the clip's model kept them."""
    obj = {'name': c['id'], 'parent': None, 'pos': m['pos'], 'rot': [0, 0, m['deg'] - 90], 'group': 'lead', 'shapes': [],
           'model': {'glb': f'assets/{m["glb"]}'}, 'clips': {CT.CLIP: CT.CLIP}, 'loop_clips': [], 'xfade': 0.0}
    face = info.get('face')
    if face:
        try:
            doc, _ = CT.rc.read_glb(out / m["glb"])
            names = {n.get('name') for n in doc.get('nodes', [])}
        except (OSError, ValueError, KeyError):
            names = set()
        want = [face['jaw']['bone']] if face.get('jaw') else []
        if (want or face.get('shapes')) and all(b in names for b in want):
            ft = face_track(s, sc, c, out, head, lead, total)
            obj['face'] = dict(face, eyes=[e for e in face.get('eyes', []) if e['bone'] in names], mouth=ft['mouth'], blinks=ft['blinks'])
    return obj


def clip_keys(c, info, dur, head, total):
    """The clip track of a character with clips: idle, the walk whose speed is nearest the move's, idle; 'talk' while
    the cast entry's `talks` [start, end] (fractions of the scene) lasts; its `actions` over all of that."""
    cl = info.get('clips')
    if not cl:
        return None
    ev = [(0.0, 'idle')]
    turns = []                                       # (start, end) of the turns char_track keys, to step through them
    f0 = float(c.get('face_deg', 0))
    can_turn = 'turn' in (cl.get('clips') or ['turn'])
    if 'move_to' in c:
        m0, m1 = c.get('move', [0.2, 0.8])
        t0, t1 = head + m0 * dur, head + m1 * dur
        dist = math.hypot(c['move_to'][0] - c['at'][0], c['move_to'][1] - c['at'][1])
        speed = dist / max(0.1, t1 - t0) * 1.15          # the eased move runs a little faster than its average in the middle
        speeds = cl.get('walk_speeds_mps', {'walk': 1.0})
        pick = cl.get('walk_pick_mps') or speeds         # a character with a style (tools/clip_source.py)
        walk = min(pick, key=lambda w: abs(math.log(max(1e-3, speed) / pick[w])))
        if pick is not speeds and speed > 1.5 * speeds[walk]:
            print(f'ACTION {c["id"]}: WARN it has to go {speed:.2f} m/s here and walks {speeds[walk]:.2f} m/s in its style, so its feet slide; '
                  'give `move` more time or `move_to` less distance')
        ev += [(t0, walk), (t1, 'idle')]
        wdir = unwrap(f0, heading(c['move_to'][0] - c['at'][0], c['move_to'][1] - c['at'][1]))
        if 'turn_to_deg' in c and abs(unwrap(wdir, float(c['turn_to_deg'])) - wdir) > 20:
            turns.append((t1, min(t1 + 0.4, head + dur)))
    elif 'turn_to_deg' in c and abs(unwrap(f0, float(c['turn_to_deg'])) - f0) > 20:
        turns.append((head + 0.3 * dur, head + 0.3 * dur + 0.5))
    if can_turn:
        for a_, b_ in turns:                         # step on the spot through the turn, then stand
            ev += [(a_, 'turn'), (b_ + 0.15, 'idle')]
    if c.get('talks'):
        tk = c['talks'] if isinstance(c['talks'], list) else (0.1, 0.9)
        for a, b in (tk if tk and isinstance(tk[0], (list, tuple)) else [tk]):    # one [start, end] or several
            ev += [(head + a * dur, 'talk'), (head + b * dur, 'idle')]
    ev.sort(key=lambda e: e[0])
    keys = []
    for t, name in ev:
        t = round(min(max(t, 0.0), total), 3)
        if keys and abs(keys[-1][0] - t) < 1e-6:
            keys[-1] = [t, name]
        elif not keys or keys[-1][1] != name:
            keys.append([t, name])
    return CS.place(keys, c, info, dur, head, total) if c.get('actions') else keys


def key_at(keys, t):
    if t <= keys[0][0]:
        return keys[0][1]
    for a_, b_ in zip(keys, keys[1:]):
        if a_[0] <= t <= b_[0]:
            u = (t - a_[0]) / max(1e-6, b_[0] - a_[0])
            return [p + (q - p) * u for p, q in zip(a_[1], b_[1])]
    return keys[-1][1]


def hfov(lens):
    return 2 * math.atan(18.0 / lens)


def lens_of(k, cam, subjects):
    """the focus of one camera key in the shot spec's words (previz2godot/shotspec.py Spec.focus): focus_on with focus_up
    (its eyes, nine tenths of its height, unless the key says), or focus_m; f_stop. The camera's own focus_on and f_stop
    count for every key that names none."""
    out, on = {}, k.get('focus_on') or (None if 'focus_m' in k else cam.get('focus_on'))
    if on:
        tall = next((float(x['height']) for x in subjects if x['id'] == on), 1.0)
        out.update(focus_on=on, focus_up=round(float(k.get('focus_up_m', cam.get('focus_up_m', 0.9 * tall))), 4))
    elif 'focus_m' in k:
        out['focus_m'] = float(k['focus_m'])
    if 'f_stop' in k or 'f_stop' in cam:
        out['f_stop'] = float(k.get('f_stop', cam.get('f_stop')))
    return out


def camera_keys(sc, subjects, g, total, head, dur, aspect=16 / 9):
    """Camera keys for a scene from its shot type and the subjects' tracks. subjects: [{id, height, pos_keys or pos}]"""
    cam = sc['camera']
    shot = cam['shot']
    if shot == 'keys':
        return [{'t': round(k['t'] + head, 3), 'position': k['position'], 'target': k['target'], 'lens': k.get('lens', 35),
                 'easing': k.get('easing', 'in_out_sine'), **lens_of(k, cam, subjects)} for k in cam['keys']]
    lens = cam.get('lens') or SC.LENS_USUAL[shot]       # the usual lens of each shot, written beside the form's field too
    side = math.radians(float(cam.get('side_deg', 0)))
    away = (math.sin(side), -math.cos(side))          # from the subject toward the camera
    follow = shot in ('medium', 'close', 'over_shoulder', 'two_shot')
    # who the shot frames: the 'on' list, else the cast (an establishing shot also takes in the set pieces)
    if cam.get('on'):
        on = [x for x in subjects if x['id'] in cam['on']]
    else:
        on = [x for x in subjects if shot == 'establishing' or not x.get('piece')]
    on = on or subjects

    def centre(t):
        ps = [key_at(x['keys'], t) for x in on]
        return [sum(p[0] for p in ps) / len(ps), sum(p[1] for p in ps) / len(ps), sum(p[2] for p in ps) / len(ps)]
    times = [head + dur * i / 8 for i in range(9)]
    allp = [key_at(x['keys'], t) for x in on for t in times]
    hmax = max(x['height'] for x in on)
    hmin = min(x['height'] for x in on)
    vf = 2 * math.atan(math.tan(hfov(lens) / 2) / aspect)
    if shot in ('medium', 'close'):
        frame_h = {'medium': 1.05, 'close': 0.55}[shot] * hmax
        aim_z = {'medium': 0.62, 'close': 0.86}[shot] * hmax
        dist = (frame_h / 2) / math.tan(vf / 2)
        cam_z = aim_z + 0.05 * hmax
    else:
        if follow:   # how far apart the subjects get from each other at any moment
            spread = max([math.hypot(key_at(x['keys'], t)[0] - key_at(y['keys'], t)[0], key_at(x['keys'], t)[1] - key_at(y['keys'], t)[1])
                          for t in times for x in on for y in on] + [0.0])
        else:
            cx_ = sum(p[0] for p in allp) / len(allp); cy_ = sum(p[1] for p in allp) / len(allp)
            spread = 2 * max(math.hypot(p[0] - cx_, p[1] - cy_) for p in allp)
        width = spread + (0.9 if follow else 1.6) * hmax + 0.6
        width *= {'establishing': 1.5, 'wide': 1.35, 'two_shot': 1.1, 'orbit': 1.5, 'over_shoulder': 1.0}.get(shot, 1.2)
        dist = (width / 2) / math.tan(hfov(lens) / 2)
        dist = max(dist, (1.25 * hmax / 2) / math.tan(vf / 2), 12.0 if shot == 'establishing' else 0.0)
        aim_z = 0.55 * hmax if shot != 'establishing' else 0.6 * hmax
        cam_z = {'establishing': 0.14 * dist + 1.2, 'wide': 0.12 * dist + 1.2, 'two_shot': 0.85 * hmax, 'orbit': 0.2 * dist + 1.0}.get(shot, 0.9 * hmax)
    if not follow:
        c0 = [sum(p[0] for p in allp) / len(allp), sum(p[1] for p in allp) / len(allp), 0.0]
    push = float(cam.get('push', 0.1))
    keys = []
    n = 9 if (follow or shot == 'orbit') else 2
    for i in range(n):
        u = i / (n - 1)
        t = head + dur * u if n > 2 else (0.0 if i == 0 else total)
        uu = (t - head) / dur
        c = centre(min(max(t, head), head + dur)) if follow else c0
        tz = (c[2] if follow else sum(key_at(x['keys'], head)[2] for x in on) / len(on)) + aim_z
        d = dist * (1 - push * max(0.0, min(1.0, uu)))
        ax, ay = away
        if shot == 'orbit':
            a_ = side + math.radians(-35 + 70 * max(0.0, min(1.0, uu)))
            ax, ay = math.sin(a_), -math.cos(a_)
        if shot == 'over_shoulder' and cam.get('from'):
            fsub = next(x for x in subjects if x['id'] == cam['from'])
            fp = key_at(fsub['keys'], t)
            hf = fsub['height']
            vx, vy = fp[0] - c[0], fp[1] - c[1]
            L = math.hypot(vx, vy) or 1.0
            vx, vy = vx / L, vy / L                    # from the subject toward the shoulder's owner
            back = (1.6 + 0.5 * push * (1 - uu)) * hf
            px, py = fp[0] + vx * back + vy * 0.9 * hf, fp[1] + vy * back - vx * 0.9 * hf
            pz = fp[2] + 0.8 * hf
            tgt = [c[0], c[1], c[2] + max(0.62 * hmin, 0.42 * hf)]
        else:
            px, py = c[0] + ax * d, c[1] + ay * d
            pz = (c[2] if follow else 0.0) + cam_z
            tgt = [c[0], c[1], tz]
        pz = max(pz, g.at(px, py) + 0.5)
        keys.append({'t': round(t, 3), 'position': [round(px, 3), round(py, 3), round(pz, 3)],
                     'target': [round(v, 3) for v in tgt], 'lens': lens, 'easing': 'in_out_sine' if n == 2 else 'linear', **lens_of({}, cam, subjects)})
    keys[0]['t'] = 0.0
    keys[-1]['t'] = round(total, 3)
    return keys


def seg_dist(p, a_, b_):
    ax, ay = b_[0] - a_[0], b_[1] - a_[1]
    L2 = ax * ax + ay * ay or 1e-9
    u = max(0.0, min(1.0, ((p[0] - a_[0]) * ax + (p[1] - a_[1]) * ay) / L2))
    return math.hypot(p[0] - a_[0] - u * ax, p[1] - a_[1] - u * ay), u


def apply_edits(spec, path):
    """Put the edits a person made in Godot (godot2spec.py wrote them to projects/<id>/edits/<scene>.json) back on top of a
    shot regenerated from the script. Key times scale with the shot if the narration changed its length."""
    if not path.exists():
        return 0
    e = jload(path)
    total = float(spec['duration_s'])
    k = total / float(e.get('duration_s', total) or total)

    def scaled(t):
        return round(min(total, max(0.0, float(t) * k)), 4)
    n = 0
    if e.get('camera', {}).get('keys'):
        keys = [dict(x, t=scaled(x['t'])) for x in e['camera']['keys']]
        spec['camera']['keys'] = keys
        n += 1
    by = {o['name']: o for o in spec['objects']}
    for name, rec in e.get('objects', {}).items():
        if name in by:
            by[name].update(rec)
            n += 1
    tracks = {(t['object'], t['prop']): t for t in spec['tracks']}
    for key, keys in e.get('tracks', {}).items():
        name, prop = key.rsplit('.', 1)
        if name not in by:
            continue
        ks = [[scaled(x[0])] + x[1:] for x in keys]
        if (name, prop) in tracks:
            tracks[(name, prop)]['keys'] = ks
        else:
            spec['tracks'].append({'object': name, 'prop': prop, 'keys': ks})
        n += 1
    spec['source']['edits'] = path.name
    return n


def cmd_shots(s, a):
    out = Path(a.out)
    models = jload(out / 'models.json') if (out / 'models.json').exists() else {}
    fps = int(s.d.get('fps', 24))
    shots_dir = out / 'shots'
    shots_dir.mkdir(parents=True, exist_ok=True)
    scenes, clips = [], {}
    sc_list = s.scenes
    total_s = 0.0
    for i, sc in enumerate(sc_list):
        wav = out / 'voice' / f'{sc["id"]}.wav'
        vo_s = wav_seconds(wav) if wav.exists() else len(vo_text(sc).split()) / (s.d.get('wpm', 150) / 60)
        lead = 0.0 if i == 0 else 0.35
        trans = join_of(sc)
        prev_t = join_of(sc_list[i - 1]) if i else {'length_s': 0}
        dur = round(vo_s - lead + 0.45 + float(sc.get('hold_s', s.d.get('hold_s', 1.0))), 2)   # pacing: the script's hold_s, or the scene's own
        head = round(float(prev_t.get('length_s', 0)) + 0.1, 2) if i else 0.0
        tail = round(float(trans.get('length_s', 0)) + 0.1, 2)
        total = round(head + dur + tail, 3)
        if kind_of(sc) != '3d':        # a page or a layout: no shot spec; tools/pages.py and tools/vfx.py make its clip
            scenes.append({'id': sc['id'], 'beat': sc.get('beat', ''), 'duration_s': dur, 'transition': trans, 'vo': vo_text(sc),
                           'vo_lead_s': lead, 'vo_trail_s': 0.3, 'on_screen_text': sc.get('on_screen_text', ''),
                           'handles_s': {'head_s': head, 'tail_s': tail}, 'kind': kind_of(sc)})
            clips[sc['id']] = {'path': (out / 'clips' / f'{sc["id"]}.mp4').as_posix(), 'in_s': head, 'dur_s': dur, 'media_dur_s': total}
            total_s += dur
            print(f'SHOT {sc["id"]}: {dur:.2f} s (+{head}/{tail} handles), {kind_of(sc)} ({(sc.get("page") or sc.get("layout") or {}).get("type")})')
            continue
        env = jload(out / 'env' / sc['environment'] / 'env.json')
        g = Ground.from_json(env['ground'])
        if any('room' in p for p in s.envs[sc['environment']].get('set_pieces', [])):
            import room as RM
            g.floors = RM.floors(s.envs[sc['environment']]['set_pieces'], env['objects'])
        objs, tracks = [], []
        subjects, sources = [], set()
        hands = HD.plan(s.d, sc, models, head, dur, total)     # props that change hands: who stands where, and when
        gaits = {}
        met = CT.plan(s.d, sc, models, {o['id']: o for o in env['objects'] if o['kind'] == 'set_piece' and 'glb' in o}, out, head, dur, total, fps, ground=g.at,
                      around=[o for o in env['objects'] if o.get('kind') in ('tree', 'set_piece')], hands=hands)
        released(hands, met)                                    # a throw from a contact leaves from its baked hand
        for f in met['facts'] if met else []:
            print(f'CONTACT {sc["id"]}: ' + ', '.join(f'{k} {v}' for k, v in f.items()))
        hits, more = FL.scene(s, sc, hands, met, models, out, g, head, dur, total, fps, char_track)     # who a ball hits, and when
        for c in hands['cast'] if hands else sc.get('cast', []):
            info = models[c['id']]
            if met and c['id'] in met['who']:                    # its whole scene is one clip, made with the surface it touches
                m = met['who'][c['id']]
                objs.append(contact_object(s, sc, c, info, m, out, head, lead, total))
                if hands and (hands['people'].get(c['id']) or {}).get('spans'):     # what it holds follows its hands (contacts.holding)
                    objs[-1]['attach'] = HD.attach(c['id'], hands)
                tracks.append({'object': c['id'], 'prop': 'clip', 'keys': [[0.0, CT.CLIP]]})
                subjects.append({'id': c['id'], 'height': m['height'], 'keys': m.get('keys') or [[0.0, m['look']]]})    # the camera follows its walk
                sources |= set(m.get('sources', []))
                continue
            pos_k, rot_k = char_track(c, info, g, dur, head)
            if info.get('source') == 'shelf':
                sources.add('mesh2motion-models')
            obj = {'name': c['id'], 'parent': None, 'pos': pos_k[0][1], 'rot': rot_k[0][1], 'group': 'lead',
                   'shapes': [{'prim': 'cyl', 'size': [0.4 * info['height_m'], 0.4 * info['height_m'], info['height_m']],
                               'at': [0, 0, info['height_m'] / 2], 'rot': [0, 0, 0], 'color': '#C9A66B'}],
                   'model': {'glb': f'assets/{info["glb"]}'}}
            ft = face_track(s, sc, c, out, head, lead, total) if info.get('face') else None
            wins = voice_windows(s, sc, c, out, head, lead)
            if wins:                             # the talk clip runs while its lines are spoken, not at the guessed `talks`
                c = dict(c, talks=[[max(0.0, (a_ - 0.15 - head) / dur), min(1.0, (b_ + 0.15 - head) / dur)] for a_, b_ in wins])
            ck = clip_keys(c, info, dur, head, total)
            if ck:
                names = ['idle', 'talk'] + list(info['clips'].get('walk_speeds_mps', {'walk': 1})) \
                    + (['turn'] if 'turn' in (info['clips'].get('clips') or []) else [])
                obj['clips'], obj['loop_clips'] = CS.tracks(info, names, ck)
                sources |= set(CS.used(obj['clips'], ck))
                mine = hands['people'].get(c['id']) if hands else None
                ck = FL.react(c['id'], hits, ck, info, obj['clips'], obj['loop_clips'], pos_k, mine['moves'] if mine else [], total)
                if mine:
                    sources |= set(HD.used(mine))
                    ck = HD.clip_track(info, mine, ck, obj['clips'], obj['loop_clips'], total)
                    obj['attach'] = HD.attach(c['id'], hands)
                obj['xfade'] = 0.25
                tracks.append({'object': c['id'], 'prop': 'clip', 'keys': ck})
                pos_k = by_clips(pos_k, c, ck, obj['clips'], lambda n, info=info: clip_gait(out, info, n, gaits), g, dur, head, fps,
                                 lambda m: print(f'MOVE {sc["id"]}: {m}'))
            if ft:
                obj['face'] = dict(info['face'], mouth=ft['mouth'], blinks=ft['blinks'])
            cv = FC.for_shot(sc, c, out, head, lead, total, info.get('face_shapes'), lambda w, ch=s.characters[c['id']]: speaks(s, ch, w)) \
                if c['id'] in s.characters else None
            if cv:                               # the lips of its lines and its face cue, on its face shapes (face_player.gd)
                obj['face'] = dict(obj.get('face') or info.get('face') or {}, curves=cv)
            objs.append(obj)
            for lz in info.get('loose', []):          # a stand-in wears its prop as a child near the top of the head
                p = models[lz['prop']]
                objs.append({'name': f'{c["id"]}__{lz["prop"]}', 'parent': c['id'], 'pos': [0, 0, round(info['height_m'] * 0.97, 3)], 'rot': [0, 0, 0],
                             'group': 'lead', 'shapes': [], 'model': {'glb': f'assets/{p["glb"]}'}})
            if len(pos_k) > 1:
                tracks.append({'object': c['id'], 'prop': 'pos', 'keys': pos_k})
            if len(rot_k) > 1:
                tracks.append({'object': c['id'], 'prop': 'rot', 'keys': rot_k})
            hat = 0.1 * info['height_m'] if (info.get('attached') or info.get('loose')) else 0.0
            subjects.append({'id': c['id'], 'height': info['height_m'] + hat, 'keys': [[k[0], k[1]] for k in pos_k] if len(pos_k) > 1 else [[0.0, pos_k[0][1]]]})
        if more:
            objs += more[0]; tracks += more[1]; subjects += more[2]
        for o in env['objects']:
            if o['kind'] == 'set_piece':
                subjects.append({'id': o['id'], 'height': 2.0, 'keys': [[0.0, o['pos']]], 'piece': True})
        if not subjects:
            subjects = [{'id': '_centre', 'height': 1.8, 'keys': [[0.0, [0, 0, g.at(0, 0)]]]}]
        cam_keys = camera_keys(sc, subjects, g, total, head, dur)
        # a prop with a "light" shines, standing or carried (build_scene.gd puts the lamp in its node)
        for o in objs:
            lamp = s.props.get(o['name'], {}).get('light')
            if lamp:
                o['meta'] = {**o.get('meta', {}), 'lamp': {'color': lamp.get('color', '#FFB45A'), 'energy': lamp.get('energy', 2.0),
                                                           'range_m': lamp.get('range_m', 6.0), 'up_m': 0.5 * s.props[o['name']]['height_m']}}
        # trees that would stand between the camera and what it looks at are left out of this shot
        dropped = 0
        for o in env['objects']:
            if o['kind'] == 'tree':
                blocks = False
                for k in cam_keys:
                    d_, u = seg_dist(o['pos'], k['position'], k['target'])
                    if d_ < o.get('radius', 3.0) + 1.0 and u < 0.98 or math.hypot(o['pos'][0] - k['position'][0], o['pos'][1] - k['position'][1]) < o.get('radius', 3) + 2:
                        blocks = True
                if blocks:
                    dropped += 1
                    continue
            if o['kind'] == 'set_piece' and 'glb' not in o:
                continue
            if met and o.get('id') in met['pieces']:
                o = dict(o, glb=met['pieces'][o['id']])
                moving = {'clips': {CT.CLIP: CT.CLIP}, 'loop_clips': [], 'xfade': 0.0}
                tracks.append({'object': o['name'], 'prop': 'clip', 'keys': [[0.0, CT.CLIP]]})
            else:
                moving = {}
            objs.append({'name': o['name'], 'parent': None, 'pos': o['pos'], 'rot': o.get('rot', [0, 0, 0]), 'scale': o.get('scale', [1, 1, 1]), **moving,
                         'group': 'ground' if o['kind'] == 'land' else 'set', 'shapes': [], 'model': {'glb': f'assets/{o["glb"]}'},
                         'meta': {'surface': o['kind']}})
        for o in met['more'] if met else []:
            objs.append({'name': o['name'], 'parent': None, 'pos': o['pos'], 'rot': [0, 0, 0], 'group': 'set', 'shapes': [], 'model': {'glb': f'assets/{o["glb"]}', 'clear': True},
                         'clips': {CT.CLIP: CT.CLIP}, 'loop_clips': [], 'xfade': 0.0})
            tracks.append({'object': o['name'], 'prop': 'clip', 'keys': [[0.0, CT.CLIP]]})
        BE.add(s.d, sc, s.envs[sc['environment']], objs, out, models, met, g.at, head, dur)
        objs += sign_objects(s.envs[sc['environment']], g.at)             # neon signs (godot_addon/neon_sign.gd)
        if s.envs[sc['environment']].get('meadow') is not None:            # blades and flowers, planted by Godot (tools/meadow.py)
            objs.append(MD.shot_object(s.envs[sc['environment']], env['objects'], g.at, cam_keys, *BE.wind_of(s.envs[sc['environment']])))
        if RN.of(s.envs[sc['environment']], sc):                            # rain worked out from the shot's time (tools/rain.py)
            objs.append(RN.shot_object(s.envs[sc['environment']], sc, env['objects'], g.at, cam_keys, BE.wind_of(s.envs[sc['environment']])[0], out))
        spec = {'format': 'shotspec/1', 'id': sc['id'], 'title': sc.get('beat', sc['id']), 'fps': fps, 'duration_s': total, 'up': 'z', 'units': 'm',
                'source': {'script': s.path.name, 'scene': sc['id'], 'environment': sc['environment'], 'head_s': head, 'tail_s': tail, 'use_s': dur,
                           'trees_left_out': dropped},
                'floor': False, 'camera': {'sensor_mm': 36, 'keys': cam_keys}, 'objects': objs, 'tracks': tracks, 'labels': [], 'events': [],
                'palette': {'name': 'outdoor', 'outdoor': scene_light(s.envs[sc['environment']], env['outdoor'], sc)}}
        if sc.get('on_twos', s.d.get('on_twos', False)):                   # characters hold each pose two frames (shot_driver.gd)
            spec['on_twos'] = True
        if spec['palette']['outdoor'].get('mist'):                         # the mist lies on the land the camera looks at
            spec['palette']['outdoor']['mist']['foot'] = round(min(g.at(*k['target'][:2]) for k in cam_keys) - 0.5, 3)
        kept = apply_edits(spec, s.path.parent / 'edits' / f'{sc["id"]}.json')
        jsave(shots_dir / f'{sc["id"]}.shotspec.json', spec)
        scenes.append({'id': sc['id'], 'beat': sc.get('beat', ''), 'duration_s': dur, 'transition': trans, 'vo': vo_text(sc),
                       'vo_lead_s': lead, 'vo_trail_s': 0.3, 'on_screen_text': sc.get('on_screen_text', ''),
                       'handles_s': {'head_s': head, 'tail_s': tail}, **({'animation': sorted(sources)} if sources else {})})
        if 'unimate' in sources:
            print(f'SHOT {sc["id"]}: WARN it has UniMate clips ({CS.NOT_COMMERCIAL})')
        clips[sc['id']] = {'path': (out / 'clips' / f'{sc["id"]}.mp4').as_posix(), 'in_s': head, 'dur_s': dur, 'media_dur_s': total}
        total_s += dur
        print(f'SHOT {sc["id"]}: {dur:.2f} s (+{head}/{tail} handles), {len(sc.get("cast", []))} cast, {len(objs)} objects, '
              f'camera {sc["camera"]["shot"]}, {dropped} trees left out of view' + (f', {kept} edits from Godot kept' if kept else ''))
    doc = {'format': 'scenes.v1', 'episode': s.d['title'], 'fps': fps, 'scenes': scenes}
    jsave(out / f'{s.d["id"]}.scenes.v1.json', doc)
    jsave(out / 'clips.json', clips)
    print(f'SHOTS {len(scenes)} scenes, {total_s:.1f} s -> {out / (s.d["id"] + ".scenes.v1.json")}')
    return 0


# ---------------------------------------------------------------- Godot project, build, render

RENDERERS = {'compatibility': ('gl_compatibility', 'GL Compatibility'), 'forward_plus': ('forward_plus', 'Forward Plus'),
             'mobile': ('mobile', 'Mobile')}
DEFAULT_RENDERER = 'compatibility'   # OpenGL: about 25% faster and half the memory of Forward+ on a CPU (2026-12-20)


def renderer_of(s, a=None):
    # cloth and hair need a GPU device; mist needs volumetric fog; a focus or an aperture needs depth of field (spec direction D1)
    r = (getattr(a, 'renderer', None) if a else None) or s.d.get('renderer') or \
        ('forward_plus' if BE.wanted(s.d) or MI.wanted(s.d) or SC.blur_scenes(s.d) else DEFAULT_RENDERER)
    if r not in RENDERERS:
        r = {v[0]: k for k, v in RENDERERS.items()}.get(r, DEFAULT_RENDERER)
    return r


PROJECT = """; Built by tools/script3d.py for the video script "{title}". Godot 4.8, {feature} renderer.
config_version=5

[application]

config/name="{title}"
config/features=PackedStringArray("4.8", "{feature}")

[display]

window/size/viewport_width=1920
window/size/viewport_height=1080
window/stretch/mode="viewport"

[rendering]

renderer/rendering_method="{method}"
anti_aliasing/quality/msaa_3d=2
lights_and_shadows/directional_shadow/soft_shadow_filter_quality=3
lights_and_shadows/directional_shadow/size=4096
{fog}
[autoload]

ShotLook="*res://addons/previz2godot/shot_look.gd"

[editor_plugins]

enabled=PackedStringArray("res://addons/previz2godot/plugin.cfg")
"""


def light_models(s, out, quality=None):
    """the lighter copy of each model whose quality is medium or low -> {its full model: the copy}; the full one is kept"""
    swap = {}
    for c in [*s.props.values(), *s.characters.values()]:
        q, glb = quality or c.get('quality') or s.d.get('model_quality') or 'high', out / 'models' / f'{c["id"]}.glb'
        if q == 'high' or not glb.exists():
            continue
        copy = out / 'work' / 'quality' / f'{c["id"]}.{q}.glb'
        used, before, after, notes = MQ.cached(glb, copy, q)
        swap[glb] = copy
        print(f'QUALITY {c["id"]}: {used}, {before:,} -> {after:,} triangles' + ''.join(f'; {x}' for x in notes))
    return swap


def sync_tree(src, dst, exts=('.glb',), swap=None):
    n = 0
    for f in src.rglob('*'):
        if f.is_file() and f.suffix.lower() in exts and 'work' not in f.relative_to(src).parts and 'rc' not in f.relative_to(src).parts:
            t = dst / f.relative_to(src)
            f = (swap or {}).get(f, f)
            if not t.exists() or t.stat().st_size != f.stat().st_size or t.read_bytes() != f.read_bytes():
                t.parent.mkdir(parents=True, exist_ok=True)
                shutil.copyfile(f, t); n += 1
    return n


def cmd_godot(s, a):
    out = Path(a.out)
    proj = out / 'godot'
    proj.mkdir(parents=True, exist_ok=True)
    method, feature = RENDERERS[renderer_of(s, a)]
    lost = SC.blur_note(s.d, renderer_of(s, a))
    if lost:
        print(f'GODOT WARN: {lost}')
    if BE.wanted(s.d) and renderer_of(s, a) == 'compatibility':
        print('GODOT: capes, hair, flags, sheets and soft balls need --renderer forward_plus'); return 1
    fog = 'environment/volumetric_fog/volume_size=128\nenvironment/volumetric_fog/volume_depth=96\n' if MI.wanted(s.d) else ''   # finer shafts in mist
    (proj / 'project.godot').write_text(PROJECT.format(title=s.d['title'].replace('"', "'"), method=method, feature=feature, fog=fog),
                                        encoding='utf-8')
    fonts = STUDIO / 'round3' / 'pilot' / 'fonts'
    if fonts.exists() and not (proj / 'fonts').exists():
        shutil.copytree(fonts, proj / 'fonts', ignore=shutil.ignore_patterns('*.import'))
    n = sync_tree(out / 'models', proj / 'assets' / 'models', swap=light_models(s, out, a.quality)) + sync_tree(out / 'env', proj / 'assets' / 'env') + sync_tree(out / 'contacts', proj / 'assets' / 'contacts')
    for f in (proj / 'assets').rglob('*.glb.import'):       # Godot never tries a file again that it once could not read, not even a new one
        if 'valid=false' in f.read_text(encoding='utf-8', errors='replace'):
            f.unlink()
    godot = P('GODOT')
    t0 = time.time()
    rc, log, dt = run([godot, '--headless', '--path', proj, '--import'], timeout=3600)
    print(f'IMPORT {n} new or changed GLBs in {dt:.1f} s (rc {rc})')
    if rc != 0:
        print(log[-1500:]); return rc
    bad = [f.name[:-7] for f in (proj / 'assets').rglob('*.glb.import') if 'valid=false' in f.read_text(encoding='utf-8', errors='replace')]
    if bad:
        print(f'IMPORT FAILED: Godot cannot read {", ".join(bad)}'); return 1
    p2g = STUDIO / 'tools' / 'previz2godot' / 'previz2godot.py'
    for sc in s.scenes3d:
        if a.only and sc['id'] not in a.only.split(','):
            continue
        rc, log, dt = run([sys.executable, '-I', p2g, out / 'shots' / f'{sc["id"]}.shotspec.json', '--project', proj, '--models',
                           '--edits', s.path.parent / 'edits' / f'{sc["id"]}.json'])
        ok = rc == 0
        print(f'BUILD {sc["id"]}: {"ok" if ok else "FAILED"} in {dt:.1f} s')
        if not ok:
            print(log[-1500:]); return 1
    print(f'GODOT project {proj} ({time.time() - t0:.0f} s)')
    return 0


def sign_objects(env, ground):
    """shot objects for a place's neon signs: each a node at its spot, its bottom edge up_m above the ground, facing face_deg"""
    objs = []
    for i, sg in enumerate(env.get('signs', [])):
        x, y = sg['at']
        objs.append({'name': f'Sign{i + 1}', 'parent': None, 'pos': [x, y, round(float(ground(x, y)) + float(sg.get('up_m', 2.4)), 3)],
                     'rot': [0, 0, float(sg.get('face_deg', 0))], 'group': 'set', 'shapes': [],
                     'sign': {'seed': int(sg.get('seed', 3 + i)), 'letters': int(sg.get('letters', 4)), 'width_m': float(sg.get('width_m', 1.6)),
                              'color': sg.get('color', '#ff3fa0'), 'flicker': float(sg.get('flicker', 0.15))}})
    return objs


def anime_fx_args(sc, out, fps):
    """paint.py's options for a scene's anime_fx: a smear of the background and impact frames (two frames from each time,
    in seconds of the shot or the name of one of its events)"""
    fx = sc.get('anime_fx') or {}
    args = []
    if fx.get('smear') is not None:
        sm = fx['smear']
        args += ['--smear', 'radial' if sm == 'radial' else f'{sm[0]},{sm[1]}', '--smear-px', str(fx.get('smear_px', 40))]
    if fx.get('impact'):
        events = {}
        spec = out / 'shots' / f'{sc["id"]}.shotspec.json'
        if spec.exists():
            events = {e['name']: float(e['t']) for e in jload(spec).get('events', [])}
        frames = []
        for at in fx['impact']:
            if isinstance(at, str) and at not in events:
                raise SystemExit(f'{sc["id"]}: anime_fx impact at {at!r}, but the shot has no such event')
            f = int(round((events[at] if isinstance(at, str) else float(at)) * fps))
            frames += [f, f + 1]
        args += ['--impact-frames', ','.join(str(f) for f in frames)]
        if fx.get('impact_colour'):
            args += ['--impact-colour', fx['impact_colour']]
    return args


def cmd_render(s, a):
    out = Path(a.out)
    proj = out / 'godot'
    clips = out / 'clips'
    clips.mkdir(parents=True, exist_ok=True)
    tmp = out / 'work' / 'render'
    tmp.mkdir(parents=True, exist_ok=True)
    ff = P('FFMPEG', 'ffmpeg')
    r2 = STUDIO / 'tools' / 'previz2godot' / 'render.py'
    times = []
    for sc in s.scenes3d:
        if a.only and sc['id'] not in a.only.split(','):
            continue
        blur = int((sc.get('camera') or {}).get('motion_blur') or 0)        # sub-frames averaged in linear light (render.py --sub)
        paint = bool(getattr(a, 'paint', False))                           # painted background: PNG frames, a mask pass, paint.py
        args = [sys.executable, '-I', r2, '--project', proj, '--shot', sc['id'], '--look', a.look, '--format', 'png' if blur > 1 or paint else 'avi',
                '--res', a.res, '--out', tmp, '--name', sc['id'], '--label', f'script3d-{s.d["id"]}-{sc["id"]}',
                '--renderer', RENDERERS[renderer_of(s, a)][0], *(['--sub', str(blur)] if blur > 1 else [])]
        if a.frames:
            args += ['--from', '0', '--to', str(int(a.frames) - 1)]
        rc, log, dt = run(args, timeout=4 * 3600)
        src = tmp / sc['id'] / 'frame%08d.png' if blur > 1 or paint else tmp / f'{sc["id"]}.avi'
        if rc != 0 or not (src.parent.exists() if blur > 1 or paint else src.exists()):
            print(f'RENDER {sc["id"]}: FAILED\n{log[-1500:]}'); return 1
        for x in script_errors(log):
            print(f'RENDER {sc["id"]} WARN: {x}; the pictures can be wrong')
        if paint:
            # the same frames again as a mask (characters white), then the background painted (tools/paint.py)
            margs = list(args)
            margs[margs.index('--look') + 1] = 'anime'
            margs[margs.index('--name') + 1] = sc['id'] + '_mask'
            rc, log, dtm = run(margs + ['--extra', '--pass mask'], timeout=4 * 3600)
            if rc != 0:
                print(f'RENDER {sc["id"]}: the mask pass FAILED\n{log[-1500:]}'); return 1
            rc, log, dtp = run([sys.executable, '-I', HERE / 'paint.py', '--beauty', tmp / sc['id'], '--mask', tmp / (sc['id'] + '_mask'),
                                '--out', tmp / (sc['id'] + '_painted'), *anime_fx_args(sc, out, int(s.d.get('fps', 24)))], timeout=4 * 3600)
            if rc != 0:
                print(f'RENDER {sc["id"]}: painting FAILED\n{log[-1500:]}'); return 1
            dt += dtm + dtp
            for d in (sc['id'], sc['id'] + '_mask'):
                shutil.rmtree(tmp / d)
            src = tmp / (sc['id'] + '_painted') / 'frame%08d.png'
        mp4 = clips / f'{sc["id"]}.mp4'
        rate = ['-framerate', str(int(s.d.get('fps', 24)))] if blur > 1 or paint else []
        rc2, log2, _ = run([ff, '-y', '-v', 'error', *rate, '-i', src, '-c:v', 'libx264', '-preset', 'medium', '-crf', '16', '-pix_fmt', 'yuv420p', mp4])
        if rc2 != 0:
            print(log2[-800:]); return 1
        if blur > 1 or paint:
            shutil.rmtree(src.parent)
        else:
            src.unlink()
        frames = int(round(jload(out / 'shots' / f'{sc["id"]}.shotspec.json')['duration_s'] * int(s.d.get('fps', 24)))) if not a.frames else int(a.frames)
        times.append({'scene': sc['id'], 'seconds': round(dt, 1), 'frames': frames, 's_per_frame': round(dt / max(1, frames), 3), 'res': a.res,
                      'renderer': renderer_of(s, a)})
        print(f'RENDER {sc["id"]}: {frames} frames in {dt:.0f} s ({dt / max(1, frames):.2f} s a frame) -> {mp4}' + (f', motion blur from {blur} sub-frames' if blur > 1 else ''))
    with open(out / 'render_times.jsonl', 'a', encoding='utf-8') as f:
        for t in times:
            f.write(json.dumps(t) + '\n')
    return 0


def cmd_mix(s, a):
    """Mix the voices and the sound-effect stems. Hand edits of sound live in projects/<id>/sound_edits/ and win over the
    made files: voice_<scene>.wav for a scene's voice, the same name as a stem (sfx_whoosh.wav) for a stem, and any
    extra_*.wav as a full-length extra stem (foley, an ambience) that starts at 0. projects/<id>/mix.json sets levels in dB:
    {"music_db": -20, "sfx_db": -3, "stem_db": {"sfx_whoosh.wav": -6, "extra_rain.wav": -12}}: music_db the music, sfx_db
    added to the made sound effects (sfx_*.wav; 0 = as made), stem_db one number for every stem or one per file."""
    out = Path(a.out)
    edits = s.path.parent / 'sound_edits'
    stems = sorted((out / 'sfx').glob('sfx_*.wav'))
    voice_dir, used = out / 'voice', []
    if edits.exists():
        stems = [edits / p.name if (edits / p.name).exists() else p for p in stems] + sorted(edits.glob('extra_*.wav'))
        if any(edits.glob('voice_*.wav')):
            voice_dir = out / 'work' / 'mix_voice'
            if voice_dir.exists():
                shutil.rmtree(voice_dir)
            voice_dir.mkdir(parents=True)
            for w in sorted((out / 'voice').glob('*.wav')):
                mine = edits / f'voice_{w.name}'
                shutil.copyfile(mine if mine.exists() else w, voice_dir / w.name)
                if mine.exists():
                    used.append(mine.name)
        used += [p.name for p in stems if p.parent == edits]
    cmd = [sys.executable, '-I', STUDIO / 'tools' / 'mix.py', '--timeline', out / 'timeline.json', '--voice-dir', voice_dir,
           '--out', out / 'mix.wav', '--report', out / 'mix.report.json']
    lv, levels = s.path.parent / 'mix.json', {}
    if lv.exists():
        try:
            levels = json.loads(lv.read_text(encoding='utf-8-sig'))     # -sig: PowerShell writes a byte-order mark
        except ValueError as e:
            print(f'MIX: {lv} is not valid JSON ({e}); mixing without it')
    def num(v, what):
        try:
            return float(v)
        except (TypeError, ValueError):
            print(f'MIX: {what} in mix.json should be a number of dB, not {v!r}; using 0')
            return 0.0
    per_stem = levels.get('stem_db') if isinstance(levels.get('stem_db'), dict) else {}
    all_stems = num(levels['stem_db'], 'stem_db') if 'stem_db' in levels and not per_stem else 0.0
    sfx_shift = num(levels['sfx_db'], 'sfx_db') if 'sfx_db' in levels else 0.0
    gains = [all_stems + num(per_stem.get(p.name, 0.0), f'stem_db {p.name}') + (sfx_shift if p.name.startswith('sfx_') else 0.0)
             for p in stems]
    if stems:
        cmd += ['--stems', ','.join(p.as_posix() + (f'@{g:+.2f}' if g else '') for p, g in zip(stems, gains))]
    music = out / 'sounds' / 'music.wav'                 # made by tools/sa_library.py (Stable Audio); none = no music
    if (edits / 'music.wav').exists():                  # your own music (or an edit of the made one) wins
        music = edits / 'music.wav'; used.append('music.wav')
    if music.exists():
        mdb = levels['music_db'] if 'music_db' in levels else (s.d.get('music') or {}).get('db', -17) if isinstance(s.d.get('music'), dict) else -17
        cmd += ['--music', music, '--music_db', str(num(mdb, 'music_db'))]
        print(f'MIX: music {music.name} at {num(mdb, "music_db"):+.1f} dB, ducked under the voice (Powered by Stability AI)')
    elif 'music_db' in levels:
        cmd += ['--music_db', str(num(levels['music_db'], 'music_db'))]
    if any(gains):
        print('MIX levels from mix.json: ' + ', '.join(f'{p.name} {g:+.1f} dB' for p, g in zip(stems, gains) if g))
    if used:
        print('MIX uses your sound edits: ' + ', '.join(used))
    rc, log, _ = run(cmd)
    print((log.strip().splitlines() or [''])[-1][:240])
    if rc != 0:
        print(log[-900:])
    return rc


def cmd_verify(s, a):
    out = Path(a.out)
    name = s.d['id']
    tl = jload(out / 'timeline.json')
    mp4 = out / f'{name}_1080p.mp4'
    r = sp.run([P('FFPROBE', 'ffprobe'), '-v', 'error', '-show_streams', '-show_format', '-of', 'json', str(mp4)], capture_output=True, text=True)
    if r.returncode != 0:
        print('VERIFY FAILED: cannot probe', mp4, r.stderr[-300:]); return 1
    probe = json.loads(r.stdout)
    v = next((x for x in probe.get('streams', []) if x.get('codec_type') == 'video'), None)
    au = next((x for x in probe.get('streams', []) if x.get('codec_type') == 'audio'), None)
    dur = float(probe['format']['duration'])
    mixr = jload(out / 'mix.report.json')
    models = jload(out / 'models.json') if (out / 'models.json').exists() else {}
    # look at the delivered file itself, not only the reports: black stretches, long silences, the real peak
    # (the expert reviews found a black tail and dead air that the reports didn't show, Dec 21)
    look = sp.run([P('FFMPEG', 'ffmpeg'), '-hide_banner', '-nostats', '-i', str(mp4), '-vf', 'blackdetect=d=1.2:pix_th=0.06',
                   '-af', 'silencedetect=n=-45dB:d=2.5,ebur128=peak=true', '-f', 'null', '-'], capture_output=True, text=True)
    blacks = [(float(m.group(1)), float(m.group(2))) for m in re.finditer(r'black_start:([\d.]+) black_end:([\d.]+)', look.stderr)]
    quiet = [float(m.group(1)) for m in re.finditer(r'silence_duration: ([\d.]+)', look.stderr)]
    pk = re.findall(r'Peak:\s+(-?[\d.]+|-inf) dBFS', look.stderr)
    peak = float(pk[-1]) if pk and pk[-1] != '-inf' else None
    li = re.findall(r'I:\s+(-?[\d.]+) LUFS', look.stderr)
    loud = float(li[-1]) if li else None
    warnings = []
    if loud is not None and abs(loud - (-14.0)) > 1.0:
        warnings.append(f'the delivered sound is {loud:.1f} LUFS; the mix aims at -14')
    if quiet:
        warnings.append(f'{len(quiet)} silences of 2.5 s or more ({sum(quiet):.1f} s in all): add a room tone or ambience bed')
    if peak is not None and peak > -1.0:
        warnings.append(f'true peak of the delivered sound is {peak:.1f} dBTP, above -1.0')
    thumb = out / 'thumbnail.jpg'                    # made by the thumbnail step (tools/thumbnail.py), where the job has it
    thumb_ok = None
    if thumb.exists():
        try:
            from PIL import Image
            with Image.open(thumb) as im:
                thumb_ok = im.size == (1280, 720) and thumb.stat().st_size <= 2 * 1024 * 1024
        except Exception:
            thumb_ok = False
        if not thumb_ok:
            warnings.append('thumbnail.jpg is not 1280x720 under 2 MB, which YouTube asks for')
        elif thumb.stat().st_mtime < mp4.stat().st_mtime - 3600:
            warnings.append('thumbnail.jpg is older than the video by more than an hour: run the thumbnail step again')
        try:                                         # a design saved in the editor but not read back yet
            import thumb_designs
            for f in sorted((out / 'thumbnails').glob('*/layers.snapshot.json')):
                if thumb_designs.hand_edited(f.parent):
                    warnings.append(f'thumbnail design {f.parent.name} was changed in the editor but not synced: '
                                    'run tools/thumbnail.py sync')
        except Exception:
            pass
    checks = {
        'no_long_black': not blacks,
        'duration_matches_timeline': abs(dur - tl['total_s']) <= 0.25,
        'video_1920x1080': bool(v) and v.get('width') == 1920 and v.get('height') == 1080,
        'audio_stream': bool(au),
        'mix_loudness_ok': bool(mixr.get('ok')),
        'every_scene_rendered': all((out / 'clips' / f'{x["id"]}.mp4').exists() for x in s.scenes),
        'captions_files': all((out / f).exists() for f in ('captions.srt', 'captions.vtt', 'captions.ass')),
        'deliver_files': all((out / f).exists() for f in (f'{name}_1080p.mp4', f'{name}_720p.mp4', f'{name}.manifest.json', f'{name}.edl')),
    }
    res = {'ok': all(checks.values()), 'checks': checks, 'duration_s': dur, 'timeline_s': tl['total_s'],
           'integrated_lufs': mixr.get('integrated_lufs'), 'true_peak_dbtp': mixr.get('true_peak_dbtp'),
           'models_from_pictures': sorted(k for k, x in models.items() if x['source'] == 'pictures'),
           'stand_ins': sorted(k for k, x in models.items() if x['source'] == 'stand-in'),
           'generated': sorted(k for k, x in models.items() if x['source'].startswith('generated')),
           'uploaded': sorted(k for k, x in models.items() if x['source'] == 'uploaded'),
           'from_the_shelf': sorted(k for k, x in models.items() if x['source'] == 'shelf'),
           'black_s': [[round(a, 2), round(b, 2)] for a, b in blacks], 'silences_s': [round(q, 2) for q in quiet],
           'delivered_true_peak_dbtp': peak, 'delivered_lufs': loud, 'thumbnail_ok': thumb_ok, 'warnings': warnings}
    jsave(out / 'verify.json', res)
    print('VERIFY', 'OK' if res['ok'] else 'FAILED', json.dumps(checks))
    for w in warnings:
        print('VERIFY warning:', w)
    return 0 if res['ok'] else 1


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    if len(sys.argv) > 1 and sys.argv[1] == 'vfx':      # its own options: tools/vfx.py
        import vfx
        return vfx.main(sys.argv[2:])
    if len(sys.argv) > 1 and sys.argv[1] == 'pages':    # its own options: tools/pages.py
        import pages
        return pages.main(sys.argv[2:])
    if len(sys.argv) > 1 and sys.argv[1] == 'new':      # its own options: tools/new_project.py
        import new_project
        return new_project.main(sys.argv[2:])
    ap.add_argument('cmd', choices=['new', 'check', 'pictures', 'models', 'env', 'vo', 'shots', 'godot', 'render', 'pages', 'vfx', 'mix', 'verify'])
    ap.add_argument('script')
    ap.add_argument('--out'); ap.add_argument('--pictures'); ap.add_argument('--only'); ap.add_argument('--force', action='store_true')
    ap.add_argument('--res', default='1920x1080'); ap.add_argument('--look', default='outdoor'); ap.add_argument('--frames')
    ap.add_argument('--paint', action='store_true', help='render: paint the background behind the characters (tools/paint.py)')
    ap.add_argument('--renderer', choices=sorted(RENDERERS), default=None,
                    help='Godot renderer (default: the script\'s "renderer", else compatibility)')
    ap.add_argument('--quality', choices=list(MQ.LEVELS), help='godot: one model quality for everything (default: the script\'s "quality" and "model_quality")')
    ap.add_argument('--animation', choices=CS.SOURCES,
                    help='models: where clips come from when an action names no source (default: the character\'s "animation", else preset)')
    a = ap.parse_args()
    s = Script(a.script, a.pictures)
    if s.errors:
        print('SCRIPT has problems:\n  ' + '\n  '.join(s.errors))
        return 2
    if a.cmd == 'check':
        for n in s.notes:
            print(f'NOTE {n}')
        bad = SC.job_problems(s.d, a.script)
        if bad:
            print('SCRIPT is right, but its project has problems:\n  ' + '\n  '.join(bad))
            return 2
        print(f'SCRIPT ok: {len(s.characters)} characters, {len(s.props)} props, {len(s.envs)} places, {len(s.scenes)} scenes, '
              f'{sum(len(vo_text(x).split()) for x in s.scenes)} words of narration'
              + (f', {len(s.scenes) - len(s.scenes3d)} page or layout scenes' if len(s.scenes3d) < len(s.scenes) else '') + ('' if s.scenes else '; no scenes, so only models can be made from it'))
        return 0
    if not a.out:
        print('--out is needed'); return 2
    Path(a.out).mkdir(parents=True, exist_ok=True)
    return {'pictures': cmd_pictures, 'models': cmd_models, 'env': cmd_env, 'vo': cmd_vo, 'shots': cmd_shots,
            'godot': cmd_godot, 'render': cmd_render, 'mix': cmd_mix, 'verify': cmd_verify}[a.cmd](s, a)


if __name__ == '__main__':
    sys.exit(main())
