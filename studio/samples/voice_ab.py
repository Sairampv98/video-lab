"""Voice A/B clip: the first four sentences of e01-01 in am_michael (A, the channel voice), then af_heart (B), each
normalised to the same loudness, over a waveform and a label. Writes D:/video-studio-out/samples/voice_ab.mp4 (+ 720p).
Usage: python -I samples/voice_ab.py"""
import json, subprocess as sp, sys
from pathlib import Path
HERE = Path(__file__).resolve().parent; STUDIO = HERE.parent
sys.path.insert(0, str(STUDIO / 'tools'))
from paths import P
OUT = Path(P('STUDIO_OUT')) / 'samples'; AUD = OUT / 'audio'
ends = {}
for v in ('am_michael', 'af_heart'):
    d = json.loads((AUD / f'voice_{v}' / 'e01-01.timing.json').read_text(encoding='utf-8')); ends[v] = d['sentences'][3]['end'] + 0.35
A, B = ends['am_michael'], ends['af_heart']; GAP = 1.0; D = A + GAP + B + 0.8
font = (STUDIO / 'fonts' / 'Inter-ExtraBold.otf').as_posix().replace(':', '\\:')
lab = lambda s, a, b, y, size, c: f"drawtext=fontfile='{font}':text='{s}':x=(w-tw)/2:y={y}:fontsize={size}:fontcolor={c}:enable='between(t,{a:.2f},{b:.2f})'"
fc = (f"[0:a]atrim=0:{A:.2f},asetpts=PTS-STARTPTS,loudnorm=I=-16:TP=-2[a];[1:a]atrim=0:{B:.2f},asetpts=PTS-STARTPTS,loudnorm=I=-16:TP=-2[b];"
      f"anullsrc=r=24000:cl=mono,atrim=0:{GAP}[g];anullsrc=r=24000:cl=mono,atrim=0:0.8[g2];"
      f"[a]aresample=48000[a2];[b]aresample=48000[b2];[g]aresample=48000[g3];[g2]aresample=48000[g4];[a2][g3][b2][g4]concat=n=4:v=0:a=1,loudnorm=I=-14:TP=-1.5,asplit[out][w];"
      f"[w]showwaves=s=1600x300:mode=cline:colors=0xF5B731:rate=30[wv];color=c=0x1B1F2A:s=1920x1080:r=30:d={D:.2f}[bg];[bg][wv]overlay=160:520,"
      + ','.join([lab('Voice A/B · e01-01 cold open', 0, D, 120, 54, '0xC9C1B1'),
                  lab('A · am_michael (channel voice)', 0, A + GAP / 2, 300, 84, '0xF7F3EA'),
                  lab('B · af_heart', A + GAP / 2, D, 300, 84, '0x2EC4B6'),
                  lab('Kokoro-82M (Apache-2.0)', 0, D, 900, 36, '0x8C8577')]) + ',format=yuv420p[v]')
r = sp.run(['ffmpeg', '-v', 'error', '-y', '-i', str(AUD / 'voice_am_michael' / 'e01-01.wav'), '-i', str(AUD / 'voice_af_heart' / 'e01-01.wav'),
            '-filter_complex', fc, '-map', '[v]', '-map', '[out]', '-t', f'{D:.2f}', '-c:v', 'libx264', '-crf', '18', '-preset', 'medium',
            '-c:a', 'aac', '-b:a', '192k', str(OUT / 'voice_ab.mp4')])
if r.returncode: sys.exit(r.returncode)
sp.run(['ffmpeg', '-v', 'error', '-y', '-i', str(OUT / 'voice_ab.mp4'), '-vf', 'scale=1280:720', '-c:v', 'libx264', '-crf', '22', '-c:a', 'copy', str(OUT / 'voice_ab_720p.mp4')])
print(f'VOICE_AB {OUT / "voice_ab.mp4"} {D:.1f}s (A {A:.1f}s, B {B:.1f}s)')
