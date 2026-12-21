"""Run TRELLIS (github.com/microsoft/TRELLIS, MIT) for tools/gen3d.py: text to 3D, or a new version of a mesh that follows
a text ("variant"). Written from the project's README examples (example_text.py, example_variant.py); it needs that
repo's own environment and an NVIDIA GPU. Not run on the studio's CPU-only test machine.

    python trellis_run.py --repo DIR --weights DIR --mode text|variant --prompt "..." [--mesh in.glb] --seed N --out mesh.glb
"""
import argparse, os, sys

ap = argparse.ArgumentParser()
ap.add_argument('--repo', required=True); ap.add_argument('--weights', required=True)
ap.add_argument('--mode', choices=['text', 'variant'], required=True); ap.add_argument('--prompt', required=True)
ap.add_argument('--mesh'); ap.add_argument('--seed', type=int, default=1); ap.add_argument('--out', required=True)
a = ap.parse_args()
sys.path.insert(0, a.repo)
os.environ.setdefault('SPCONV_ALGO', 'native')
from trellis.pipelines import TrellisTextTo3DPipeline   # noqa: E402
from trellis.utils import postprocessing_utils          # noqa: E402

pipe = TrellisTextTo3DPipeline.from_pretrained(a.weights)
pipe.cuda()
if a.mode == 'text':
    outputs = pipe.run(a.prompt, seed=a.seed)
else:
    import trimesh
    mesh = trimesh.load(a.mesh, force='mesh')
    outputs = pipe.run_variant(mesh, a.prompt, seed=a.seed)
glb = postprocessing_utils.to_glb(outputs['gaussian'][0], outputs['mesh'][0], simplify=0.95, texture_size=1024)
os.makedirs(os.path.dirname(os.path.abspath(a.out)), exist_ok=True)
glb.export(a.out)
print('TRELLIS wrote', a.out)
