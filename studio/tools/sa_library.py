"""Music and a library of sound effects for one video, made with Stable Audio 3 Small on the CPU. Powered by Stability AI.

    python -I tools/sa_library.py SCRIPT.json --out OUT [--force] [--only music|sfx]
    (also the "sounds" stage of a job.json, after "plan")

What it makes (each kept in OUT/sounds/ and made again only when its prompt, seed or length changes):
  OUT/sounds/music.wav        one music track as long as the video (plus 1 s), from the script's "music" (or the default below)
  OUT/sounds/sfx/<kind>.wav   one sample per sound kind (pin, stamp, pen, pop, splash, chime, whoosh, riser, boom, impact)
                              and bed.wav, a 20 s ambience that sfx_cuts.py loops under the whole video
  OUT/sounds/sounds.json      what was made, from which prompt and seed, and how long it took
tools/sfx_cuts.py --library OUT/sounds/sfx places these samples where it would otherwise use its own synthesised sounds;
mix.py takes music.wav with --music and ducks it under the voice.

Script keys (all optional):
  "music":  {"prompt": "...", "seed": 11, "db": -17}      or "music": "none" for no music. db: the music's level (mix.json
            "music_db" wins); -17 sits about 15 dB under the voice before ducking.
  "sounds": {"pin": {"prompt": "...", "seed": 3}, "bed": "none", ...}   change or switch off any kind.
When SA_MUSIC_DIR / SA_SFX_DIR are not set up, it says so and writes sounds.json with nothing made, and the video keeps the
synthesised sounds and no music.

Licence of the models and of what they make: Stability AI Community License (free under US$1M yearly revenue; commercial use
needs the free registration with Stability AI; credit "Powered by Stability AI"; do not train other models on the outputs).
The text encoder also carries the Gemma Terms of Use. Each model run needs about 4 GB of memory: run it alone.
"""
import argparse, hashlib, json, math, sys, time
from pathlib import Path

import numpy as np
import soundfile as sf

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from paths import P  # noqa: E402

SR = 44100
DEFAULT_MUSIC = {'prompt': 'gentle storybook underscore for an Indian folk tale, soft bansuri flute, warm sitar and light tabla, '
                           'calm, curious and warm, steady, no vocals', 'seed': 11, 'db': -17}
# kind: (prompt, seed, seconds to keep). Short effects are made 5 s long and the event is cut out (sa_audio.cut_event).
DEFAULT_SFX = {
    'pin': ('a single push pin pressed into a cork map board, one short wooden tap, close up, dry', 3, 0.4),
    'stamp': ('a rubber stamp pressed hard onto paper on a wooden desk, one single thud', 4, 0.6),
    'pen': ('a felt-tip pen drawing one long smooth line on paper, steady soft scratch', 5, 3.0),
    'pop': ('a single soft paper card flicked onto a table, light short pop', 6, 0.4),
    'splash': ('a small stone dropped into a deep stone well, water splash with a short echo', 7, 1.6),
    'chime': ('one small bright bell chime, gentle magical sparkle', 8, 1.5),
    'whoosh': ('a quick soft air whoosh passing by', 9, 1.0),
    'riser': ('a short soft rising whoosh build-up', 10, 2.0),
    'boom': ('a deep soft cinematic boom with a long gentle tail', 12, 2.5),
    'impact': ('a soft muffled cinematic hit', 13, 1.0),
    'bed': ('quiet peaceful countryside ambience, soft breeze through dry grass, very distant birds, no voices, no music', 14, 20.0),
}


def key(*parts):
    return hashlib.sha1(json.dumps(parts, sort_keys=True).encode()).hexdigest()[:16]


def load(model_dir):
    import sa_audio
    return sa_audio, sa_audio.load(model_dir)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('script'); ap.add_argument('--out', required=True); ap.add_argument('--force', action='store_true')
    ap.add_argument('--only', choices=['music', 'sfx'])
    a = ap.parse_args(argv)
    script = json.loads(Path(a.script).read_text(encoding='utf-8'))
    out = Path(a.out)
    sdir = out / 'sounds'
    (sdir / 'sfx').mkdir(parents=True, exist_ok=True)
    rec_path = sdir / 'sounds.json'
    old = json.loads(rec_path.read_text(encoding='utf-8')) if rec_path.exists() else {}
    rec = {'about': 'Stable Audio 3 Small (CPU). Powered by Stability AI. Stability AI Community License.', 'music': None, 'sfx': {}}
    tl = json.loads((out / 'timeline.json').read_text(encoding='utf-8'))
    music_dir, sfx_dir = P('SA_MUSIC_DIR', ''), P('SA_SFX_DIR', '')

    # ---- music
    mspec = script.get('music', DEFAULT_MUSIC)
    if a.only != 'sfx':
        mwav = sdir / 'music.wav'
        if mspec == 'none' or (isinstance(mspec, dict) and mspec.get('prompt') == 'none'):
            if mwav.exists():
                mwav.unlink()
            rec['music'] = {'made': False, 'why': 'the script says "music": "none"'}
            print('MUSIC: none (the script says so)')
        elif not (music_dir and Path(music_dir, 'dit.onnx').exists()):
            rec['music'] = {'made': False, 'why': 'SA_MUSIC_DIR is not set up (see docs/GET_EVERYTHING.md)'}
            print('MUSIC: Stable Audio music model not found (SA_MUSIC_DIR); the video has no music')
        else:
            m = dict(DEFAULT_MUSIC, **mspec)
            secs = float(min(118, 4 * math.ceil((tl['total_s'] + 1.0) / 4)))   # whole 4 s, so a small timing change keeps the music
            k = key(m['prompt'], m['seed'], secs)
            if not a.force and mwav.exists() and (old.get('music') or {}).get('key') == k:
                rec['music'] = old['music']
                print(f'MUSIC: unchanged ({secs} s)')
            else:
                t0 = time.time()
                sa_audio, model = load(music_dir)
                audio = model.generate(m['prompt'], secs, seed=int(m['seed']))
                audio = sa_audio.fade(audio, 0.8, 2.5)
                audio = audio * 10 ** ((-20.0 - sa_audio.rms_db(audio)) / 20)      # -20 dBFS RMS; mix.py sets the level
                pk = float(np.abs(audio).max())
                if pk > 0.95:
                    audio *= 0.95 / pk
                sf.write(mwav, audio, SR)
                rec['music'] = {'made': True, 'key': k, 'prompt': m['prompt'], 'seed': m['seed'], 'seconds': secs, 'db': m['db'],
                                'took_s': round(time.time() - t0, 1)}
                print(f'MUSIC: {secs} s in {time.time() - t0:.0f} s -> {mwav}')
                del model
            if rec['music'].get('made') and tl['total_s'] + 1.0 > 118.0:
                print('MUSIC: the video is longer than one piece (118 s); mix.py loops it')

    # ---- sound effects
    sspec = script.get('sounds', {})
    if a.only != 'music':
        if not (sfx_dir and Path(sfx_dir, 'dit.onnx').exists()):
            print('SFX: Stable Audio sfx model not found (SA_SFX_DIR); sfx_cuts.py keeps its own synthesised sounds')
        else:
            sa_audio = model = None
            for kind, (prompt, seed, keep) in DEFAULT_SFX.items():
                mine = sspec.get(kind, {})
                wav = sdir / 'sfx' / f'{kind}.wav'
                if mine == 'none':
                    if wav.exists():
                        wav.unlink()
                    rec['sfx'][kind] = {'made': False, 'why': 'the script says "none"'}
                    continue
                prompt, seed, keep = mine.get('prompt', prompt), int(mine.get('seed', seed)), float(mine.get('seconds', keep))
                k = key(prompt, seed, keep)
                if not a.force and wav.exists() and (old.get('sfx', {}).get(kind) or {}).get('key') == k:
                    rec['sfx'][kind] = old['sfx'][kind]
                    continue
                if model is None:
                    sa_audio, model = load(sfx_dir)
                t0 = time.time()
                if keep > 5.0:                                    # a long sound (the bed): made whole, faded at both ends
                    audio = sa_audio.fade(model.generate(prompt, keep, seed=seed), 0.5, 0.5)
                    audio = audio * 10 ** ((-20.0 - sa_audio.rms_db(audio)) / 20)
                else:
                    audio = sa_audio.cut_event(model.generate(prompt, 5.0, seed=seed), keep)
                    audio = audio * (0.7 / max(1e-9, float(np.abs(audio).max())))
                pk = float(np.abs(audio).max())
                if pk > 0.95:
                    audio *= 0.95 / pk
                sf.write(wav, audio, SR)
                rec['sfx'][kind] = {'made': True, 'key': k, 'prompt': prompt, 'seed': seed, 'seconds': round(len(audio) / SR, 3),
                                    'took_s': round(time.time() - t0, 1)}
                print(f'SFX {kind}: {len(audio) / SR:.2f} s in {time.time() - t0:.1f} s')
            made = [k for k, v in rec['sfx'].items() if v.get('made')]
            print(f'SFX: {len(made)} kinds ready in {sdir / "sfx"}')
    else:
        rec['sfx'] = old.get('sfx', {})
    if a.only == 'sfx':
        rec['music'] = old.get('music')
    rec_path.write_text(json.dumps(rec, indent=1) + '\n', encoding='utf-8')
    return 0


if __name__ == '__main__':
    sys.exit(main())
