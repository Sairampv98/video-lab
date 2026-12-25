# The rain stops: a 10 s anime test film (cloud batch 24, docs/ANIME_FROM_CODE.md A10)

Our own fox, Mira (a stand-in until her pictures exist), walks into a wet street at dusk under two neon signs in an invented
script. At 3.5 s the rain stops in a wave that spreads out from where she stands, she turns to the camera, and at 8 s it falls
again. The film uses the anime pieces together: the cel look and ink (batch 15), the painted background (16), characters on
twos (17), the film checks (18), the synth score (19), neon signs (21) and rain that stops (22).

- `rain_stops.json`: the video script.
- `rain_stops.synth.json`: the score. The rain bed stops at 3.9 s and comes back at 8 s, with a bell when the rain stops.

Make it (about 30 minutes on the cloud machine: heavy rain takes about 7 s a frame at 960x540):

    OUT=~/rain_stops
    for s in check env vo models shots godot; do $PY -I tools/script3d.py $s samples/anime/rain_stops.json --out $OUT; done
    $PY -I tools/script3d.py render samples/anime/rain_stops.json --out $OUT --res 960x540 --look anime --paint
    $PY -I tools/synth.py samples/anime/rain_stops.synth.json --out $OUT/score.wav
    ffmpeg -i $OUT/clips/s01.mp4 -i $OUT/score.wav -t 10 -c:v libx264 -crf 18 -pix_fmt yuv420p \
        -af loudnorm=I=-14:TP=-2:LRA=11 -ar 48000 -c:a aac -b:a 192k $OUT/rain_stops.mp4
    $PY -I tools/film.py qc $OUT/rain_stops.mp4 --twos --sheet $OUT/keys.png
    $PY -I tools/film.py sound $OUT/score.wav

The narration line in the script is there because a scene needs one; the film has no voice yet.

What the first render showed (Dec 25): the film passes `film.py qc` (no blank frames, stutters or jumps) and `film.py sound`
(-14.6 LUFS, -2.0 dBTP). Still wrong: the hanging drops are small beads that are hard to see at 540p, Mira is a stand-in and reads
dark against the dusk street, and a drop very close to the camera draws one long bright streak at about 2.5 s.
