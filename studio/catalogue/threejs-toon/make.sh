#!/usr/bin/env bash
# three.js toon pass: 8 s, 1920x1080, 30 fps. GPU (ANGLE/D3D11 on the Radeon) and CPU-only (SwiftShader) timings.
set -e; cd "$(dirname "$0")/../.."
PY="${PY:-$(grep ^VENV_BIN studio.env | cut -d= -f2)/python}"
O="${STUDIO_OUT:-$(grep -m1 "^STUDIO_OUT=" "$(dirname "$0")/../../studio.env" | cut -d= -f2)}/threejs-toon"; mkdir -p "$O"
$PY -I tools/measure.py --label threejs-toon-gpu --frames 240 --res 1920x1080 -- node tools/capture.mjs --page catalogue/threejs-toon/scene.html --grab canvas --out $O/find63_toon.mp4
$PY -I tools/measure.py --label threejs-toon-cpu --frames 240 --res 1920x1080 -- node tools/capture.mjs --page catalogue/threejs-toon/scene.html --grab canvas --cpu --out $O/find63_toon_cpu.mp4
cp $O/find63_toon.mp4 catalogue/threejs-toon/
node tools/capture.mjs --page catalogue/threejs-toon/scene.html --grab canvas --sheet catalogue/threejs-toon/sheet.jpg
