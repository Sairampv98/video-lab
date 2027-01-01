# Rules for everyone who works on video-lab (people, Claude, Gemini, the cloud machine)

1. **It has to work after a git clone on a new computer.** A change is done only when `python studio/tools/newpc_check.py` says NEW COMPUTER OK and the GitHub job "New computer" is green.
2. New program, package or model? In the same change, make the setup bring it: `studio/toolchain/toolchain_manifest.json` and its release, `studio/tools/setup_windows.ps1`, `studio/tools/linux/setup_linux.sh`, `studio/tools/setup_check.py`. Then `newpc_check.py --accept "what, and how a new computer gets it"`. Never accept only to turn the check green.
3. No paths of one computer in code: `studio/tools/paths.py`, `paths.mjs`.
4. Trainings live in the private repo `video-lab-training`. A network comes here only when it passed its mark, was timed on the laptop, and video-lab works without it. Weights go to `studio/neural/`, with an entry in `networks.json`.
5. Never skip, weaken or remove these checks without SAI's word.
6. **Look before you build.** Read `docs/NOW.md`, `spec/INDEX.md` and the spec of the part first (`docs/CAPABILITIES.md` says what exists). Then say in the chat, in a few lines, what exists already, why the change is needed, and what it will not do. Only then build.
