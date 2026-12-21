"""Mix voice, music and sound effects to YouTube loudness with ffmpeg (no extra Python packages).

First principles:
  * Loudness is not peak level. LUFS (Loudness Units relative to Full Scale, ITU-R BS.1770 /
    EBU R128) weights frequencies like the ear does and averages over time. YouTube turns loud
    uploads down to about -14 LUFS, so we master to -14 LUFS integrated, true peak <= -1.5 dBTP (the AAC encode adds about
    0.5 dB of peak, so -1.5 here keeps the delivered file under -1).
  * Voice is the anchor. Music sits 18-20 LU under it, and "ducks" (gets quieter) while the voice
    talks: a sidechain compressor listens to the voice and turns the music down when it is present.
  * Effects are short, so they are judged by peak: about -8 to -6 dBFS before the master.
  * Master: pass 1 measures the loudness, pass 2 applies ONE gain to reach -14 LUFS and then a limiter (4x oversampled, so it
    catches true peaks) at -2 dBFS. A gain plus a limiter is what loudnorm's "linear" mode means to do, without its silent fall back
    to dynamic mode. When the limiter takes off enough to move the loudness, the gain is corrected and the mix made once more.
  * The end: the mix is padded or cut to exactly the timeline's length, with a 0.25 s fade-out so it never stops mid-waveform.

Voice placement: one file (--voice) or, for a whole video, --timeline timeline.json --voice-dir DIR (DIR/<scene id>.wav). Each scene's
voice starts at the time the timeline gives it: the scene's start minus vo_lead_s (a J cut: the voice leads the picture). vo_trail_s
(an L cut) lets the voice run that long past the picture end; the mixer warns when two voices overlap by more than the lead plus the trail.

Ducking numbers live in DUCK below and nowhere else (STYLE.md section 10 points here; `--duck_attack`/`--duck_release` override for a test).

Usage:
  python -I mix.py --voice v.wav [--music m.wav] [--sfx 1.20:whoosh.wav,3.4:chime.wav@-6] [--stems a.wav,b.wav] --out mix.wav [--dur 10]
  python -I mix.py --timeline timeline.json --voice-dir DIR [--music m.wav] [--stems sfx_whoosh.wav,...] --out mix.wav
  (an effect may end in @dB: its own gain on top of --sfx_db; stems are full-length and start at 0, and may end in @dB too)
"""
import argparse, json, subprocess as sp, sys
from pathlib import Path

# The one place the ducking numbers live. threshold is linear (0.03 = -30 dBFS) on the compressed voice.
DUCK = {'threshold': 0.03, 'ratio': 6, 'attack': 30, 'release': 400}      # ms for attack and release
TARGET = {'I': -14.0, 'TP': -1.5, 'LRA': 11.0}
LIMIT_DB = -2.0           # the limiter's ceiling (sample peak, 4x oversampled); leaves room for the true peak between samples
FADE_S = 0.25
SR = 48000


def duration(path):
    r = sp.run(['ffprobe', '-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', str(path)], capture_output=True, text=True)
    return float(r.stdout.strip())


def ffjson(stderr):
    return json.loads(stderr[stderr.rindex('{'):stderr.rindex('}') + 1])


def measure(path):
    chk = sp.run(['ffmpeg', '-hide_banner', '-nostats', '-i', str(path), '-af', 'ebur128=peak=true', '-f', 'null', '-'], capture_output=True, text=True).stderr
    summary = chk[chk.rindex('Summary:'):]
    I = float([l for l in summary.splitlines() if l.strip().startswith('I:')][0].split()[1])
    TP = float([l for l in summary.splitlines() if l.strip().startswith('Peak:')][0].split()[1])
    return I, TP


def build(a):
    """-> (inputs, filter graph ending in [pre], voice placements)"""
    inputs, chains, place = [], [], []
    n = 0
    vmix = []
    if a.timeline:
        tl = json.loads(Path(a.timeline).read_text(encoding='utf-8'))
        vd = Path(a.voice_dir)
        for s in tl['scenes']:
            f = vd / f'{s["id"]}.wav'
            if not f.exists():
                continue
            v = s['voice']
            inputs += ['-i', str(f)]
            ms = int(round(v['start_s'] * 1000))
            chains.append(f'[{n}:a]aresample={SR},aformat=channel_layouts=stereo,adelay={ms}|{ms}[vo{n}]')
            place.append({'id': s['id'], 'start_s': v['start_s'], 'end_s': v['start_s'] + duration(f), 'lead_s': v['lead_s'],
                          'trail_s': v['trail_s'], 'limit_end_s': v['limit_end_s']})
            vmix.append(f'[vo{n}]'); n += 1
        if not vmix:
            raise SystemExit(f'no <scene id>.wav found in {vd}')
        a.dur = a.dur or tl['total_s']
        chains.append(f'{"".join(vmix)}amix=inputs={len(vmix)}:normalize=0:duration=longest,apad=whole_dur={a.dur}[vbus]')
    else:
        inputs += ['-i', a.voice]
        chains.append(f'[0:a]aresample={SR},aformat=channel_layouts=stereo[vbus]'); n = 1
    chains.append('[vbus]highpass=f=70,acompressor=threshold=-20dB:ratio=3:attack=8:release=120,asplit=2[v][key]')
    mixes = ['[v]']
    if a.music:
        inputs += ['-stream_loop', '-1', '-i', a.music]
        chains.append(f'[{n}:a]aresample={SR},aformat=channel_layouts=stereo,volume={a.music_db}dB[m0]')
        chains.append(f'[m0][key]sidechaincompress=threshold={DUCK["threshold"]}:ratio={DUCK["ratio"]}:attack={a.duck_attack}:release={a.duck_release}[m]')
        mixes.append('[m]'); n += 1
    else:
        chains.append('[key]anullsink')
    for item in filter(None, a.sfx.split(',')):
        t, f = item.split(':', 1)
        db = 0.0
        if '@' in f:
            f, db = f.rsplit('@', 1); db = float(db)
        inputs += ['-i', f]
        ms = int(float(t) * 1000)
        chains.append(f'[{n}:a]aresample={SR},aformat=channel_layouts=stereo,volume={a.sfx_db + db}dB,adelay={ms}|{ms}[s{n}]')
        mixes.append(f'[s{n}]'); n += 1
    for f in filter(None, a.stems.split(',')):
        db = 0.0
        if '@' in f and f.rsplit('@', 1)[1].lstrip('+-').replace('.', '', 1).isdigit():
            f, db = f.rsplit('@', 1); db = float(db)          # a stem's own gain on top of --stem_db
        inputs += ['-i', f]
        chains.append(f'[{n}:a]aresample={SR},aformat=channel_layouts=stereo,volume={a.stem_db + db}dB[s{n}]')
        mixes.append(f'[s{n}]'); n += 1
    chains.append(f'{"".join(mixes)}amix=inputs={len(mixes)}:duration=first:normalize=0[pre]')
    return inputs, ';'.join(chains), place


def check_overlaps(place):
    warns = []
    place = sorted(place, key=lambda p: p['start_s'])
    for p, q in zip(place, place[1:]):
        over = p['end_s'] - q['start_s']
        allowed = q['lead_s'] + p['trail_s'] + 0.05
        if over > allowed:
            warns.append(f'voice {p["id"]} runs {over:.2f}s into {q["id"]} (J/L allowance {allowed:.2f}s): add vo_lead_s/vo_trail_s or lengthen the scene')
    return warns


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--voice'); ap.add_argument('--timeline'); ap.add_argument('--voice-dir', dest='voice_dir')
    ap.add_argument('--music'); ap.add_argument('--sfx', default=''); ap.add_argument('--stems', default='')
    ap.add_argument('--out', required=True); ap.add_argument('--dur', type=float, default=0)
    ap.add_argument('--music_db', type=float, default=-20); ap.add_argument('--sfx_db', type=float, default=-9); ap.add_argument('--stem_db', type=float, default=0)
    ap.add_argument('--duck_attack', type=float, default=DUCK['attack']); ap.add_argument('--duck_release', type=float, default=DUCK['release'])
    ap.add_argument('--report')
    a = ap.parse_args()
    if bool(a.voice) == bool(a.timeline):
        ap.error('give either --voice, or --timeline with --voice-dir')
    if a.timeline and not a.voice_dir:
        ap.error('--timeline needs --voice-dir')
    inputs, graph, place = build(a)
    warns = check_overlaps(place)
    for w in warns: print('WARN', w)
    n_overlap = len(warns)
    dur = ['-t', str(a.dur)] if a.dur else []
    tgt = TARGET
    # pass 1: measure loudness of the pre-master
    meas = sp.run(['ffmpeg', '-hide_banner', '-nostats', *inputs, '-filter_complex', graph + ';[pre]ebur128=peak=true[o]',
                   '-map', '[o]', *dur, '-f', 'null', '-'], capture_output=True, text=True)
    if meas.returncode:
        raise SystemExit(meas.stderr[-1500:])
    summ = meas.stderr[meas.stderr.rindex('Summary:'):]
    pre_I = float([l for l in summ.splitlines() if l.strip().startswith('I:')][0].split()[1])
    j = {'input_i': pre_I}
    total = a.dur or duration(a.voice)

    def render(gain):
        lim = 10 ** (LIMIT_DB / 20)
        tail = (f'volume={gain:.3f}dB,aresample={SR * 4},alimiter=limit={lim:.4f}:level=disabled,aresample={SR},'
                f'apad=whole_dur={total:.4f},atrim=0:{total:.4f},afade=t=out:st={max(0.0, total - FADE_S):.4f}:d={FADE_S}')
        sp.run(['ffmpeg', '-v', 'error', '-y', *inputs, '-filter_complex', graph + f';[pre]{tail}[o]', '-map', '[o]',
                '-c:a', 'pcm_s16le', a.out], check=True)
        return measure(a.out)
    gain = tgt['I'] - pre_I
    I, TP = render(gain)
    passes = 2
    while abs(I - tgt['I']) > 0.3 and passes < 4:       # the limiter took off enough to lower the loudness: push the gain once more
        gain += tgt['I'] - I
        I, TP = render(gain); passes += 1
    if TP > tgt['TP'] + 0.05:
        warns.append(f'true peak {TP} dBTP is over {tgt["TP"]}: lower LIMIT_DB in mix.py')
    ok = abs(I - tgt['I']) <= 0.5 and TP <= tgt['TP'] + 0.05
    out_dur = duration(a.out)
    if abs(out_dur - total) > 0.01:
        warns.append(f'mix is {out_dur:.3f} s, the video {total:.3f} s')
    rep = {'out': a.out, 'integrated_lufs': I, 'true_peak_dbtp': TP, 'target': tgt, 'ok': ok, 'passes': passes, 'measured_pass1': j,
           'master': {'gain_db': round(gain, 2), 'limiter_db': LIMIT_DB, 'mode': 'one gain + oversampled limiter', 'fade_out_s': FADE_S,
                      'duration_s': round(out_dur, 4)},
           'duck': {**DUCK, 'attack': a.duck_attack, 'release': a.duck_release}, 'voices': place, 'warnings': warns}
    if a.report:
        Path(a.report).write_text(json.dumps(rep, indent=1), encoding='utf-8')
    for w in warns[n_overlap:]:
        print('WARN', w)
    print(f'RESULT {a.out} integrated {I} LUFS, true peak {TP} dBTP (target -14 LUFS, <= {tgt["TP"]} dBTP) {"OK" if ok else "OUT OF TARGET"} ({passes} passes, gain {gain:+.1f} dB)')
    sys.exit(0 if ok else 3)


if __name__ == '__main__':
    main()
