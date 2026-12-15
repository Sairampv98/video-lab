#!/usr/bin/env bash
# e01-01: Natron comp frames + the mix -> 1080p master and a 720p copy (H.264 + AAC, +faststart).
#   bash round3/e01-01/encode.sh [lowpoly|highpoly]     (default lowpoly; the same audio and settings for both)
set -e
O=D:/video-studio-out/round3
V=${1:-lowpoly}
case "$V" in
  lowpoly)  F=$O/e01-01/comp ;;
  highpoly) F=$O/e01-01-hi/comp ;;
  *) echo "usage: encode.sh [lowpoly|highpoly]"; exit 2 ;;
esac
C="Music and sound effects: Powered by Stability AI (Stable Audio). Voice: Kokoro am_michael. Engine: Godot (MIT)."
ffmpeg -v error -y -framerate 24 -i $F/comp%04d.png -i $O/audio/e01-01_mix.wav \
  -map 0:v -map 1:a -c:v libx264 -crf 16 -preset medium -pix_fmt yuv420p -af apad -c:a aac -b:a 192k -shortest \
  -metadata title="e01-01 cold open ($V, round 3)" -metadata comment="$C" -movflags +faststart \
  $O/e01-01_${V}_1080p.mp4
ffmpeg -v error -y -i $O/e01-01_${V}_1080p.mp4 -vf "scale=1280:720:flags=lanczos" \
  -c:v libx264 -crf 18 -preset medium -pix_fmt yuv420p -c:a copy -metadata comment="$C" -movflags +faststart \
  $O/e01-01_${V}_720p.mp4
ffprobe -v error -show_entries format=duration,size:stream=codec_name,width,height,r_frame_rate,nb_frames -of compact $O/e01-01_${V}_1080p.mp4
ffprobe -v error -show_entries format=duration,size:stream=codec_name,width,height -of compact $O/e01-01_${V}_720p.mp4
# contact sheet: every 58th frame, 4 x 3
ffmpeg -v error -y -i $O/e01-01_${V}_1080p.mp4 -vf "select='not(mod(n\\,58))',scale=480:-1,tile=4x3" -frames:v 1 -q:v 3 $O/e01-01_${V}_sheet.jpg
