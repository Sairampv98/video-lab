"""Mix voice, music and sound effects to YouTube loudness with ffmpeg (no extra Python packages).

First principles:
  * Loudness is not peak level. LUFS (Loudness Units relative to Full Scale, ITU-R BS.1770 /
    EBU R128) weights frequencies like the ear does and averages over time. YouTube turns loud
    uploads down to about -14 LUFS, so we master to -14 LUFS integrated, true peak <= -1 dBTP.
  * Voice is the anchor. Music sits 18-20 LU under it, and "ducks" (gets quieter) while the voice
    talks: a sidechain compressor listens to the voice and turns the music down when it is present.
  * Effects are short, so they are judged by peak: about -8 to -6 dBFS before the master.

Usage:
  python -I mix.py --voice v.wav [--music m.wav] [--sfx 1.20:whoosh.wav,3.4:chime.wav@-6] --out mix.wav [--dur 10]
  (an effect may end in @dB: its own gain on top of --sfx_db)
"""
import argparse, subprocess as sp, json

ap = argparse.ArgumentParser()
ap.add_argument('--voice', required=True); ap.add_argument('--music'); ap.add_argument('--sfx', default='')
ap.add_argument('--out', required=True); ap.add_argument('--dur', type=float, default=0)
ap.add_argument('--music_db', type=float, default=-20); ap.add_argument('--sfx_db', type=float, default=-9)
a = ap.parse_args()

inputs = ['-i', a.voice]; chains = ['[0:a]aresample=48000,aformat=channel_layouts=stereo,highpass=f=70,'
                                    'acompressor=threshold=-20dB:ratio=3:attack=8:release=120,asplit=2[v][key]']
mixes = ['[v]']
n = 1
if a.music:
    inputs += ['-stream_loop', '-1', '-i', a.music]
    chains.append(f'[{n}:a]aresample=48000,aformat=channel_layouts=stereo,volume={a.music_db}dB[m0]')
    chains.append('[m0][key]sidechaincompress=threshold=0.03:ratio=6:attack=40:release=600[m]')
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
    chains.append(f'[{n}:a]aresample=48000,aformat=channel_layouts=stereo,volume={a.sfx_db + db}dB,adelay={ms}|{ms}[s{n}]')
    mixes.append(f'[s{n}]'); n += 1
chains.append(f'{"".join(mixes)}amix=inputs={len(mixes)}:duration=first:normalize=0[pre]')
graph = ';'.join(chains)
dur = ['-t', str(a.dur)] if a.dur else []
# pass 1: measure loudness of the pre-master
meas = sp.run(['ffmpeg', '-hide_banner', '-nostats', *inputs, '-filter_complex', graph + ';[pre]loudnorm=I=-14:TP=-1:LRA=11:print_format=json[o]',
               '-map', '[o]', *dur, '-f', 'null', '-'], capture_output=True, text=True)
j = json.loads(meas.stderr[meas.stderr.rindex('{'):meas.stderr.rindex('}') + 1])
# pass 2: apply the measured correction linearly (keeps dynamics) and write 48 kHz WAV
ln = (f"loudnorm=I=-14:TP=-1:LRA=11:measured_I={j['input_i']}:measured_TP={j['input_tp']}:measured_LRA={j['input_lra']}"
      f":measured_thresh={j['input_thresh']}:offset={j['target_offset']}:linear=true")
sp.run(['ffmpeg', '-v', 'error', '-y', *inputs, '-filter_complex', graph + f';[pre]{ln},aresample=48000[o]', '-map', '[o]', *dur,
        '-c:a', 'pcm_s16le', a.out], check=True)
chk = sp.run(['ffmpeg', '-hide_banner', '-nostats', '-i', a.out, '-af', 'ebur128=peak=true', '-f', 'null', '-'], capture_output=True, text=True).stderr
summary = chk[chk.rindex('Summary:'):]
I = [l for l in summary.splitlines() if l.strip().startswith('I:')][0].split()[1]
TP = [l for l in summary.splitlines() if l.strip().startswith('Peak:')][0].split()[1]
print(f'RESULT {a.out} integrated {I} LUFS, true peak {TP} dBFS (target -14 LUFS, <= -1 dBTP)')
