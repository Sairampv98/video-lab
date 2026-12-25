#!/bin/bash
# Proof film 2 (step 8d): "How small is a raindrop", a zoom through scales with three narrated lines.
# Usage: bash projects/proof_raindrop/run.sh [OUT] [RES]     (RES 960x540 is the half-size draft; 1920x1080 the film)
set -e
H=$(cd "$(dirname "$0")" && pwd); S=$(cd "$H/../.." && pwd)
. ~/video-lab-linux/env.sh >/dev/null 2>&1 || true
O=${1:-${STUDIO_OUT:-$S/out}/projects/proof_raindrop}; RES=${2:-960x540}
mkdir -p "$O"; cd "$S"
python -I tools/zoom.py render "$H/spec.json" --out "$O" --res "$RES"
V="$O/how_small_is_a_raindrop.mp4"
python -I tools/voice.py text "A raindrop on a leaf." "$O/l1.wav" --voice bf_emma >/dev/null
python -I tools/voice.py text "Inside it, only water." "$O/l2.wav" --voice bf_emma >/dev/null
python -I tools/voice.py text "And at the heart of each, an atom." "$O/l3.wav" --voice bf_emma >/dev/null
DUR=$(ffprobe -v error -show_entries format=duration -of csv=p=0 "$V")
ffmpeg -nostdin -y -v error -i "$O/l1.wav" -i "$O/l2.wav" -i "$O/l3.wav" -filter_complex \
 "[0]adelay=2600|2600[a];[1]adelay=5400|5400[b];[2]adelay=8000|8000[c];[a][b][c]amix=inputs=3:normalize=0,aresample=48000,aformat=channel_layouts=stereo,apad=whole_dur=$DUR" "$O/voice.wav"
for pass in 1 2 3; do       # level to the studio's loudness (tools/mix.py TARGET); the limiter keeps the peaks under it
  G=$(python -I -c "import sys; sys.path.insert(0,'tools'); import mix; I,TP=mix.measure('$O/voice.wav'); print(round(mix.TARGET['I']-I,2))")
  ffmpeg -nostdin -y -v error -i "$O/voice.wav" -af "volume=${G}dB,alimiter=limit=0.79:level=false" "$O/lev.wav" && mv "$O/lev.wav" "$O/voice.wav"
done
# stereo: this ffmpeg build's AAC encoder never finishes on mono 48 kHz at 192k
ffmpeg -nostdin -y -v error -i "$V" -i "$O/voice.wav" -map 0:v -map 1:a -c:v copy -c:a aac -b:a 192k -t "$DUR" "$O/how_small_is_a_raindrop_sound.mp4"
python -I tools/film.py sound "$O/how_small_is_a_raindrop_sound.mp4"
