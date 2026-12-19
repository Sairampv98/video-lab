#!/usr/bin/env bash
# Run Godot on Linux with or without a screen. Movie Maker renders with Forward+ (Vulkan; software lavapipe when there
# is no GPU) and needs a display server, even when nothing is shown. With no DISPLAY / WAYLAND_DISPLAY this wraps Godot
# in xvfb-run, so render scripts behave the same on a desktop, a server and a cloud session.
# Point GODOT in studio.linux.env at this file; set GODOT_BIN to the real binary (default: godot on PATH).
set -euo pipefail
GODOT_BIN="${GODOT_BIN:-$(command -v godot-bin || command -v godot || true)}"
if [[ -z "$GODOT_BIN" ]]; then echo "godot-xvfb.sh: set GODOT_BIN to the Godot 4.8 binary" >&2; exit 2; fi
if [[ -z "${DISPLAY:-}" && -z "${WAYLAND_DISPLAY:-}" ]]; then
  if ! command -v xvfb-run >/dev/null; then echo "godot-xvfb.sh: no display and xvfb-run is missing (apt install xvfb)" >&2; exit 2; fi
  exec xvfb-run -a -s "-screen 0 3840x2160x24" "$GODOT_BIN" "$@"
fi
exec "$GODOT_BIN" "$@"
