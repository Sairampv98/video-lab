# Projects: one folder per video made from a video script

Each folder holds `script.json` (format `video_script.v1`, see `templates/VIDEO_SCRIPT.md`), `job.json` (the pipeline
steps) and `look.json` (the colour finish). Your pictures go in `pictures/<asset id>/` inside the folder; git ignores
them. Everything the pipeline makes goes to `$STUDIO_OUT/projects/<id>/`.

These folders are the examples that came with video-lab. The desk opens an example as your own copy, in your project folder
(`~/video-lab-projects`, or VIDEO_LAB_PROJECTS), so this folder stays as git has it; new videos go there too.

    python -I tools/script3d.py check projects/lion_and_rabbit/script.json
    python -I tools/script3d.py pictures projects/lion_and_rabbit/script.json --out $STUDIO_OUT/projects/lion_and_rabbit
    python -I tools/pipeline.py run projects/lion_and_rabbit/job.json

`lion_and_rabbit` is the first test: eight scenes, two places, the lion built from 12 pictures, the rabbit, deer and
crown as stand-ins until their pictures exist.
