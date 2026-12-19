"""Work out a depth picture for each view picture with Depth Anything V2 Small (ONNX).

Needs: Python 3.9+, then  pip install onnxruntime numpy pillow
Model: depth_anything_v2_vits.onnx (Depth Anything V2 Small, Apache 2.0 licence), put next to
this script or give its path with --model.

Use:   python make_depth.py front.png back.png right.png ...  [--model depth_anything_v2_vits.onnx]
Writes front_depth.png and so on beside each picture: white = near the camera, black = far.
Runs on the CPU, a few seconds per picture.
"""
import sys, os, argparse
import numpy as np
from PIL import Image
import onnxruntime as ort

ap = argparse.ArgumentParser()
ap.add_argument("pictures", nargs="+")
ap.add_argument("--model", default=os.path.join(os.path.dirname(os.path.abspath(__file__)), "depth_anything_v2_vits.onnx"))
ap.add_argument("--size", type=int, default=518, help="input size, a multiple of 14")
a = ap.parse_args()

sess = ort.InferenceSession(a.model, providers=["CPUExecutionProvider"])
inp = sess.get_inputs()[0]
mean = np.array([0.485, 0.456, 0.406], np.float32)
std = np.array([0.229, 0.224, 0.225], np.float32)
for path in a.pictures:
    im = Image.open(path).convert("RGB")
    W, H = im.size
    x = np.asarray(im.resize((a.size, a.size), Image.BICUBIC), np.float32) / 255.0
    x = ((x - mean) / std).transpose(2, 0, 1)[None]
    d = sess.run(None, {inp.name: x})[0]
    d = np.squeeze(d).astype(np.float32)  # relative inverse depth: larger = nearer
    d = (d - d.min()) / max(1e-6, d.max() - d.min())
    d = np.asarray(Image.fromarray(d, "F").resize((W, H), Image.BICUBIC), np.float32).clip(0, 1)
    out = Image.fromarray((d * 65535).astype(np.uint16))
    name = os.path.splitext(path)[0] + "_depth.png"
    out.save(name)
    print("wrote", name)
