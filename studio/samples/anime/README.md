# The rain stops: a 10 s anime test film (cloud batches 24 and 29, docs/ANIME_FROM_CODE.md A10)

Mira, the Fox of the shelf (Mesh2Motion, CC0; `tools/shelf.py get fox`), walks into a wet street at sunset under two neon signs
in an invented script that hang out from the house walls. At 3.5 s the rain stops in a wave that spreads out from where she stands, she turns to the camera, and at 8 s it falls
again. The film uses the anime pieces together: the cel look and ink (batch 15), the painted background (16), characters on
twos (17), the film checks (18), the synth score (19), neon signs (21) and rain that stops (22); the second version also the
clean ink and calmer texture (26), feet that don't slide on twos (27) and a mask that follows the rain (28).

- `rain_stops.json`: the video script.
- `rain_stops.synth.json`: the score. The rain bed stops at 3.9 s and comes back at 8 s, with a bell when the rain stops.

Make it (about 5 minutes on the cloud machine, 1.1 s a frame at 960x540):

    OUT=~/rain_stops
    for s in check env vo models shots godot; do $PY -I tools/script3d.py $s samples/anime/rain_stops.json --out $OUT; done
    $PY -I tools/script3d.py render samples/anime/rain_stops.json --out $OUT --res 960x540 --look anime --paint
    $PY -I tools/synth.py samples/anime/rain_stops.synth.json --out $OUT/score.wav
    ffmpeg -i $OUT/clips/s01.mp4 -i $OUT/score.wav -t 10 -c:v libx264 -crf 18 -pix_fmt yuv420p \
        -af loudnorm=I=-14:TP=-2:LRA=11 -ar 48000 -c:a aac -b:a 192k $OUT/rain_stops.mp4
    $PY -I tools/film.py qc $OUT/rain_stops.mp4 --twos --sheet $OUT/keys.png
    $PY -I tools/film.py sound $OUT/score.wav

The narration line in the script is there because a scene needs one; the film has no voice yet.

What the first render showed (Dec 25): the hanging drops were small beads that were hard to see at 540p, Mira was a dark
stand-in, the signs stood in the air over the street, and a drop right at the camera drew one long streak.

The second version (batch 29): the shelf's Fox; sunset light under a cloudy sky; the signs hang from the house fronts, facing
the camera; drops of 8 mm falling at 12 m/s (a hanging drop is a bead about 20 mm across, a few pixels at 540p), 250 a square metre a second; and a rain area 9 m across round Mira, so no
drop comes within about 2 m of the camera (the wide shot comes to 6.45 m from her) while the frozen drops still hang between the
camera and her.
