"""bodies.py OUT BEFORE AFTER : all characters that both builds have, front, three-quarter and side, before above after -> ab/OUT"""
import sys
from PIL import Image, ImageDraw
from dev_paths import WORK as S
from rough import NAMES

if __name__ == "__main__":
    tags = sys.argv[2:4]; cs = [c for c in NAMES if all((S / "ab" / t / c / "body.png").exists() for t in tags)]
    W = Image.new("RGB", (1590, 500 * ((len(cs) + 2) // 3)), "white"); d = ImageDraw.Draw(W)
    for i, c in enumerate(cs):
        for k, t in enumerate(tags):
            im = Image.open(S / "ab" / t / c / "body.png").convert("RGB"); w, h = im.size; x, y = i % 3 * 530, i // 3 * 500 + k * 248
            for m in range(3): W.paste(im.crop((int(w * (m * .25 + .045)), 0, int(w * (m * .25 + .205)), h // 2)).resize((172, 245), Image.LANCZOS), (x + m * 174, y))
            d.text((x + 4, y + 4), f"{c} {t}", fill=(200, 0, 0))
    W.save(S / "ab" / sys.argv[1]); print(len(cs), "characters")
