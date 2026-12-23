"""trunksheet.py OUT CHARS TAG.. : grey trunk, front and 3/4, one row per character, one pair per tag"""
import sys
from pathlib import Path
from PIL import Image, ImageDraw
from dev_paths import WORK as S; out, cs, tags = sys.argv[1], sys.argv[2].split(","), sys.argv[3:]
W = Image.new("RGB", (len(tags) * 400, len(cs) * 500), "white"); d = ImageDraw.Draw(W)
for i, c in enumerate(cs):
    for k, n in enumerate(tags):
        p = S / "ab" / n / c / "body.png"
        if not p.exists(): continue
        im = Image.open(p).convert("RGB"); w, h = im.size; q = w // 4
        for s in (0, 1):
            W.paste(im.crop((s * q + int(q * .28), h // 2 + int(h * .08), (s + 1) * q - int(q * .28), h // 2 + int(h * .36))).resize((198, 495), Image.LANCZOS), (k * 400 + s * 199, i * 500))
        d.text((k * 400 + 4, i * 500 + 4), f"{c} {n}", fill=(200, 0, 0))
W.save(S / "ab" / out)
