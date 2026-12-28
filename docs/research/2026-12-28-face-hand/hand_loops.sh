#!/usr/bin/env bash
# All 96 frames of all eight movements of the given astra-hand versions, small, then one film per version (2 rows of 4 movements), with times.
#   bash hand_loops.sh ASTRA_DIR OUT_DIR WIDTH VERSION...
set -euo pipefail
A=$1; O=$2; W=$3; shift 3
mkdir -p "$O"
for v in "$@"; do
  for a in wave rps snap squeeze flip roll pen walk; do
    s=$(date +%s.%N)
    python3 -I "$A/hand.py" render "$v" "$a" 0-95 --width "$W" --out "$O" --force > /dev/null
    echo "$v,$a,96,$W,$(echo "$(date +%s.%N) - $s" | bc)" >> "$O/loop_times.csv"
  done
  vv=$(printf %02d "$v"); in=()
  for k in 1 2 3 4 5 6 7 8; do in+=(-framerate 24 -i "$O/v$vv/0$k/%03d.png"); done
  ffmpeg -v error -y "${in[@]}" -filter_complex "[0][1][2][3]hstack=4[a];[4][5][6][7]hstack=4[b];[a][b]vstack" -c:v libx264 -crf 20 -pix_fmt yuv420p "$O/v$vv-eight.mp4"
done
