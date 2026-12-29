#!/usr/bin/env bash
# Double-click (or run) to open video-lab's review desk in the browser, with "New video" on its first page.
# The first time it makes a project "my_first_video"; after that it opens the last project. When the computer lacks
# something the steps need, the desk opens on its Set up page. Uses the cloud machine's Python when it is set up
# (~/video-lab-linux/env.sh), else the main folder's .venv, else python3.
cd "$(dirname "$0")"
# a computer with only this clone: offer the setup (Ubuntu 24.04; it asks for the sudo password for system packages)
if [ ! -f "$HOME/video-lab-linux/env.sh" ] && [ ! -x .venv/bin/python ] && [ -t 0 ] && command -v apt-get >/dev/null; then
  read -r -p "video-lab is not set up here. Download and set it up into ~/video-lab-linux now? [y/N] " a
  case "$a" in y|Y|yes) bash studio/tools/linux/setup_linux.sh || exit 1;; esac
fi
if [ -f "$HOME/video-lab-linux/env.sh" ]; then . "$HOME/video-lab-linux/env.sh"; fi
if [ -n "${PY:-}" ] && [ -x "$PY" ]; then :
elif [ -x .venv/bin/python ]; then PY=.venv/bin/python
else PY="$(command -v python3 || command -v python)"; fi
if [ -z "$PY" ]; then echo "start-video-lab: no Python found; install Python 3 and run studio/tools/setup_check.py" >&2; exit 2; fi
exec "$PY" -I studio/tools/start_desk.py "$@"
