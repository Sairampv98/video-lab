"""Render the CC0 test models' character-sheet pictures (projects/cc0_zoo) from a Mesh2Motion clone.

    python -I tools/cc0_zoo_pictures.py MESH2MOTION_DIR OUT_DIR

Each model gets the eight views tools/sheet_views.mjs makes, under OUT_DIR/<id>/<id>_<view>.png. People are turned from
the T-pose into the A-pose (arms 50 degrees down); animals and the bird keep their own pose.
"""
import subprocess as sp, sys
from pathlib import Path

STUDIO = Path(__file__).resolve().parent.parent
MODELS = {  # id: (file under static/assets, arms down in degrees)
    'cat': ('fox/variations/cat.glb', 0), 'dog': ('fox/variations/dog.glb', 0), 'pony': ('fox/variations/horse.glb', 0),
    'horse': ('horse/model.glb', 0), 'eagle': ('bird/variations/eagle.glb', 0),
    'mannequin': ('human/variations/mannequin-female.glb', 50), 'police': ('human/variations/psx-17-female-police.glb', 50),
    'doctor': ('human/variations/psx-26-doctor.glb', 50), 'woman': ('human/variations/psx-female-08.glb', 50),
    'bunny': ('human/variations/bunny.glb', 50), 'monster': ('human/variations/psx-monster.glb', 50),
}


def main(argv=None):
    a = sys.argv[1:] if argv is None else argv
    if len(a) != 2:
        print(__doc__)
        return 2
    src, out = Path(a[0]) / 'static' / 'assets', Path(a[1])
    bad = 0
    for cid, (f, arms) in MODELS.items():
        glb = src / f
        if not glb.exists():
            print(f'ZOO {cid}: {glb} not found (is {a[0]} a Mesh2Motion clone?)')
            bad += 1
            continue
        (out / cid).mkdir(parents=True, exist_ok=True)
        r = sp.run(['node', str(STUDIO / 'tools' / 'sheet_views.mjs'), str(glb), '--out', str(out / cid), '--id', cid, '--arms', str(arms)],
                   cwd=STUDIO, capture_output=True, text=True)
        print(f'ZOO {cid}: ' + ('ok' if r.returncode == 0 else 'failed\n' + r.stdout[-400:] + r.stderr[-400:]))
        bad += r.returncode != 0
    return 1 if bad else 0


if __name__ == '__main__':
    sys.exit(main())
