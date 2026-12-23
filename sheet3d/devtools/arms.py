"""arms.py OUT CHARS TAGS : the outer arm from the side (body.png) and a close view of it (arm.png)"""
import sys
from PIL import Image, ImageDraw
from dev_paths import WORK as S
out, cs, ts = sys.argv[1], sys.argv[2].split(","), sys.argv[3].split(","); W = Image.new("RGB", (400 * len(ts) * 2, 620 * len(cs)), "white"); d = ImageDraw.Draw(W)
for i, c in enumerate(cs):
    for k, t in enumerate(ts):
        im = Image.open(S / f"ab/{t}/{c}/body.png").convert("RGB"); w, h = im.size; W.paste(im.crop((int(w * .57), int(h * .1), int(w * .68), int(h * .34))).resize((395, 610), Image.LANCZOS), (k * 800, i * 620))
        im = Image.open(S / f"ab/{t}/{c}/arm.png").convert("RGB"); w, h = im.size; W.paste(im.crop((w // 4, 0, w // 2, h // 2)).resize((395, 395)), (k * 800 + 400, i * 620)); d.text((k * 800 + 4, i * 620 + 4), f"{c} {t}", fill=(200, 0, 0))
W.save(S / out)
