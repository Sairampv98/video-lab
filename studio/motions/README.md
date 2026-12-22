# Movements of a person, as text

`human/` has one JSON file per movement and `rigs/mesh2motion.json` the skeleton they were read from. How to read, change
and play them: `python -I tools/motion_script.py --help`.

- A file with `joints` was read from Mesh2Motion's human clip named in its `source`. Those clips are CC0 1.0
  (https://github.com/Mesh2Motion), and so are the files here.
- A file with `from` and `changes` is ours: another movement here, changed.
- `styles.json` is ours too: changes with a name, put on any movement as `walk+tired`.

Scripts read from Mixamo or UniMate must not be put here. `motion_script.py` refuses to write them into a git folder.
