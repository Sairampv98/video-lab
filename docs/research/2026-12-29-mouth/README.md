# Batch 74: the mouth from the voice's timing (cloud machine, 29 December 2026)

`studio/tools/mouth.py` turns a plain list of sounds with their times into ARKit's 52 face shapes over time, and puts them on a head
as an animation `lips` (all 52 on a head that has them, else jawOpen, else a jaw joint). `studio/tools/voice.py` now writes that list
beside every scene: `<scene>.phonemes.json`, `{"alphabet": "ipa", "sounds": [{"sound", "start", "end"}]}`. Kokoro is only the first
to write it (SAI, 29 December: the narrator may become KittenTTS): another voice writes the same list and the lips do not change.

## Measured

20 sentences full of m, b, p (`sentences.txt`), spoken by Kokoro am_michael: 62 s, 640 sounds, 151 m, b, p, 72 a (a, ɑ, æ).
The list is in `studio/tests/mouth_twenty.phonemes.json`, so the test needs no voice.

| | on the numbers (`mouth.py check`) | on GNM's real face (`gnm_lips.py`) |
|---|---|---|
| lips shut at the middle of m, b, p | 151 of 151 | 151 of 151: the gap between the lips at most 0.67 mm (0.52 at rest; shut is under 1.5) |
| jaw open at the middle of a | 72 of 72 (jawOpen 0.3 or more) | 72 of 72: lips 13.3 mm apart in the median (open is over 5) |

The mark was 95 % and 90 %. Before two changes the jaw was open on only 61 of 72 a: the a of "my", "by", "map" is 25 to 50 ms
between a shut sound and ɪ. Now m, b, p, f, v pull 4 times as hard and a 2.5 times, only in their own time. The blend is made
every 2.5 ms and smoothed over 12 ms, so at 60 keys a second no shape jumps by more than 0.31 between two keys; every m, b, p,
f, v has a key at its middle, so no frame rate skips the closed lips. In pauses longer than 0.14 s the mouth rests.

- `strip_60.png` (video-lab-pictures `track-e/batch74/`): 60 pictures at 24 a second of "Pam made a plum pie for the people
  upstairs" on GNM's OpenXR head, the sound and its sounds under them; `talking.mp4`: 9 s with the voice.
- `gnm_lips.py` needs GNM's `gnm_openxr_head.npz` (not in video-lab) and the ARKit table of `gen3d/adapters/gnm_fit.py`;
  `gnmlite.py` is the numpy renderer of the GNM research. video-lab works without them.

## Not done

- The models step does not call it yet: a script's scenes have the list, a head with shapes can get `lips` by hand
  (`mouth.py put`). Joining it to the shots is the next step.
- Rhubarb and Gemini's `t7_pca16` were not run against it here; the network stays out unless it beats this.
- Teeth and tongue meshes follow the shapes only where the head has them on its own shapes (gnm_head.py does).
