#!/usr/bin/env bash
# Repeat the tests of REPORT.md after setup_research.sh:   . ~/video-lab-research/env.sh ; bash run_research.sh [hands|faces|all]
# Results go to $VL_RESEARCH/out. Hands take about 5 minutes; faces 1 to 3 hours on 4 cores (the skill's camera step is most of it).
# Godot checks run only when video-lab's own Linux setup is there (GODOT_BIN, studio/tools/linux/godot-xvfb.sh).
set -euo pipefail
HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"; REPO="$(cd "$HERE/../../.." && pwd)"
: "${VL_RESEARCH:?first: . ~/video-lab-research/env.sh}"
O="$VL_RESEARCH/out"; mkdir -p "$O"; what="${1:-all}"
VPY="$FACE3D_CACHE/venv/bin/python"          # numpy and scipy are in the skill's environment too
godot() { [[ -n "${GODOT_BIN:-}" ]] && bash "$REPO/studio/tools/linux/godot-xvfb.sh" "$@"; }

if [[ $what == hands || $what == all ]]; then
  W="$O/hands"; mkdir -p "$W/true" "$W/godot"
  python3 -I "$HERE/hand_frames.py" "$ASTRA" "$W/frames" 640 1 6
  for v in 1 6; do
    python3 -I "$HERE/hand_build.py" "$ASTRA" "$W" "$v"
    "$W/driver-v$v" rest "$W/rest-v$v-1.5.bin" 1.5
    for a in 1 2 3 4 5 6 7 8; do
      "$W/driver-v$v" poses "$W/poses-v$v-a$a.bin" "$a"
      for f in 0 24 48 72; do "$W/driver-v$v" frame "$W/true/v$v-a$a-f$f.bin" "$a" "$f" 1.5; done
    done
    "$VPY" -I "$HERE/hand_export.py" "$W" "$v"
    "$VPY" -I "$HERE/hand_skin_error.py" "$W" "$v"
  done
  printf 'config_version=5\n[application]\nconfig/name="hand-test"\n[display]\nwindow/size/viewport_width=480\nwindow/size/viewport_height=270\n' > "$W/godot/project.godot"
  cp "$HERE/hand_godot.gd" "$W/godot/"
  for v in 1 6; do godot --path "$W/godot" -s hand_godot.gd -- "$W/hand-v$v.glb" "$W/v$v" || echo "Godot check left out"; done
  [[ "${LOOPS:-1}" == 0 ]] || bash "$HERE/hand_loops.sh" "$ASTRA" "$W/loops" 320 1 6     # LOOPS=0 leaves out the 16 films (about 40 minutes)
fi

if [[ $what == faces || $what == all ]]; then
  F="$O/faces"; mkdir -p "$F"
  if [[ ! -s "$F/films/orbit.mp4" ]]; then
    if [[ -s "$FILMS/orbit.mp4" ]]; then mkdir -p "$F/films" && cp "$FILMS"/* "$F/films/"
    else   # make them again: our GNM head, then 48 + 67 s of film (about 45 minutes)
      mkdir -p "$F/films"
      GNM_FIT="$REPO/studio/gen3d/adapters/gnm_fit.py" PYTHONPATH="$GNM_SRC" "$GNM_PY" "$HERE/gnm_testhead.py" "$FACE3D_CACHE/ict.npz" "$F/films/gnm_head.npz"
      TESTHEAD_GNM="$F/films/gnm_head.npz" "$VPY" -I "$HERE/face_testhead.py" "$F/films" --procs 4
    fi
  fi
  S="$FACE3D/scripts/face3d.py"; P="$F/project"
  [[ -f "$P/project.json" ]] || python3 -I "$S" new "GNM test head" --consent self --project "$P"
  python3 -I "$S" add "$F/films/orbit.mp4" "$F/films/moods.mp4" --project "$P" || true
  for kv in "clips.*.mirror false" "answers.beard no" "answers.hair short" "answers.glasses false"; do python3 -I "$S" set $kv --project "$P" > /dev/null; done
  # the faces of the film, named at their peak (frame of clip c2), as the skill asks its user to do when it is unsure
  for kv in "smile 120" "sad 720" "angry 870" "worried 1170" "skeptical 1320" "wink 1470" "sleepy 1770"; do
    set -- $kv; python3 -I "$S" set "tune.frames.moods.$1" "{\"clip\": \"c2\", \"idx\": $2}" --project "$P" > /dev/null
  done
  python3 -I "$HERE/measure.py" "$F/build.log" -- python3 -I "$S" build --project "$P" || true
  "$VPY" -I "$HERE/face_measure.py" "$F/films/gnm_head.npz" "$P" --json "$F/face_measure.json"
  "$VPY" -I "$HERE/face_glb.py" "$P" "$F/head.glb"
fi
