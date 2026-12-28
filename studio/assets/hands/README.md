# The hand kit (batch 73)

A right hand made from astra-hand version 6 (https://github.com/petergpt/astra-hand, commit 7be9bec, MIT: `LICENSE-astra-hand.txt`),
for `studio/tools/hand_mesh.py`, which puts it on realistic people. Films, comics and games made with it may be sold; keep the licence.

- `hand_kit.npz`: the full mesh (65,349 triangles, a smooth hand plus its relief), 4 smaller meshes with UVs, 17 bones, the 8 movements
- `astra_relief.jpg`, `astra_pigment.jpg`: astra's own skin maps (two views of the open hand in rest space), halved
- `make_kit.py`: how the kit was made from the research's driver output; video-lab does not need it or astra-hand to run

The kit is never changed by a character: hand_mesh.py makes each character's hands again from it and a few numbers.
