#!/usr/bin/env bash
# Double-click (or run) to open video-lab's review desk in the browser, with "New video" on its first page.
# The first time it makes a project "my_first_video"; after that it opens the last project. When the computer lacks
# something the steps need, the desk opens on its Set up page. Uses the cloud machine's Python when it is set up
# (~/video-lab-linux/env.sh), else the main folder's .venv, else python3.
cd "$(dirname "$0")"
if [ -f "$HOME/video-lab-linux/env.sh" ]; then . "$HOME/video-lab-linux/env.sh"; fi
if [ -n "${PY:-}" ] && [ -x "$PY" ]; then :
elif [ -x .venv/bin/python ]; then PY=.venv/bin/python
else PY="$(command -v python3 || command -v python)"; fi
if [ -z "$PY" ]; then echo "start-video-lab: no Python found; install Python 3 and run studio/tools/setup_check.py" >&2; exit 2; fi
exec "$PY" -I studio/tools/start_desk.py "$@"
