"""tailsheet.py OUT TAG : hare's tail close up (f1c and TAG), then grey 3/4 bodies of walker, doctor, hare"""
import subprocess, sys
from PIL import Image, ImageDraw
from dev_paths import STUDIO, WORK as S
tag = sys.argv[2]
subprocess.run(["node", "tools/model_views.mjs", str(S / f"ab/{tag}/shashaka/model.glb"), "--out", str(S / f"ab/{tag}/shashaka/tail.png"), "--hand", "--centre", "-0.07,0.2,0"], cwd=STUDIO, capture_output=True, timeout=60)
W = Image.new("RGB", (1600, 1250), "white"); d = ImageDraw.Draw(W)
for k, n in enumerate(("f1c", tag)):
    im = Image.open(S / f"ab/{n}/shashaka/tail.png").convert("RGB"); w, h = im.size; W.paste(im.crop((0, h // 2, w, h)).resize((1600, 400)), (0, k * 405)); d.text((4, k * 405 + 4), n, fill=(200, 0, 0))
for i, c in enumerate(("walker", "doctor", "shashaka")):
    for k, n in enumerate(("f1c", tag)):
        im = Image.open(S / f"ab/{n}/{c}/body.png").convert("RGB"); w, h = im.size; q = w // 4
        W.paste(im.crop((q + int(q * .25), h // 2 + int(h * .03), 2 * q - int(q * .25), h // 2 + int(h * .37))).resize((190, 435), Image.LANCZOS), (i * 400 + k * 195, 812)); d.text((i * 400 + k * 195 + 4, 816), f"{c} {n}", fill=(200, 0, 0))
W.save(S / "ab" / sys.argv[1])
