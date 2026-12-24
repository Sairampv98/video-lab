"""annotate.py IN OUT: draws red numbered boxes on the editor pictures and a caption under each that explains the numbers."""
import json, sys, glob, os
from PIL import Image, ImageDraw, ImageFont
src, out = sys.argv[1:3]; os.makedirs(out, exist_ok=True)
RED, K = (235, 30, 40), 2
CAPTIONS = {
 '01': ('Switch the plugin on', ['Project > Project Settings, tab Addons', 'Tick On']),
 '02': ('Let the run repeat: double-click animal.glb', ['Choose the animation run', 'Loop Mode: Linear', 'Reimport']),
 '03': ('Drag animal.glb into the scene and open it up', ['Right-click Animal', 'Editable Children']),
 '04': ('Add the fur: select body, press +', ['Type FastHair3D', 'Create']),
 '05': ('Set the fur', ['Select FastHair3D', 'Strands: 15000', 'Length: 0.035', 'Shape > Comb: -1, -0.4, 0', 'Further down, Movement > Dry Seconds: 6']),
 '06': ('A holder that follows the neck', ['Add a BoneAttachment3D under Skeleton3D', 'Bone Name: neck_1']),
 '07': ('The collar', ['Add a MeshInstance3D with a TorusMesh under BoneAttachment3D', 'Position: -0.01, 0.165, 0', 'Rotation: 0, 0, -22']),
 '08': ('The cape', ['Add a FastSoftBody3D under Main', 'Mesh: New GarmentMesh', 'Top Radius: 0.2', 'Bottom Radius: 0.6', 'Height: 0', 'Arc: 160']),
 '09': ('Tie the cape to the neck (save and reopen the scene first)', ['Select Cape', 'Pinned Points: 0, 6, 12, 18, 24', 'Attachments 0 to 4: choose BoneAttachment3D in each']),
 '10': ('Keep the cape outside the body', ['Select Cape', 'GPU only > Dry Seconds: 6', 'Body Meshes: add one element, choose body']),
 '11': ('The pool', ['Add a FluidArea3D under Main', 'Its CollisionShape3D: BoxShape3D of 2, 1, 3', 'Water you can see: MeshInstance3D, BoxMesh of the same size']),
 '12': ('A camera that goes along', ['Add a Camera3D under Animal', 'FOV: 40', 'Position: 0.6, 1.5, 2.6', 'Rotation: -20, 13, 0']),
 '13': ('Move the fox: 7 seconds, Animal position from 0, 0, 0 to 7, 0, 0', ['Add an AnimationPlayer under Main', 'Autoplay on Load']),
 '14': ('Let it run', ["Select the animal's own AnimationPlayer", 'Choose run', 'Autoplay on Load']),
}
num, title, text = (ImageFont.truetype(f, s * K) for f, s in (('arialbd.ttf', 20), ('arialbd.ttf', 30), ('arial.ttf', 26)))
def badge(d, x, y, i):
    q = 15 * K
    d.ellipse([x - q, y - q, x + q, y + q], fill=RED, outline='white', width=2 * K)
    d.text((x, y), str(i), font=num, fill='white', anchor='mm')
for p in sorted(glob.glob(src + '/[0-9][0-9].png')):
    n = os.path.basename(p)[:2]; im = Image.open(p).convert('RGB'); W, H = im.size
    head, items = CAPTIONS[n]; probe = ImageDraw.Draw(im); at, x, row = [], 28 * K, 0
    for i, t in enumerate(items, 1):                       # the explanations flow into as many lines as they need
        w = 44 * K + probe.textlength(t, font=text) + 34 * K
        if x + w > (W - 10) * K and x > 28 * K: x, row = 28 * K, row + 1
        at.append((x, row, i, t)); x += w
    bar = 66 + 42 * (row + 1) + 10
    big = Image.new('RGB', (W * K, (H + bar) * K), (24, 24, 28)); big.paste(im.resize((W * K, H * K), Image.LANCZOS)); d = ImageDraw.Draw(big)
    seen = set()
    for i, x, y, w, h in json.load(open(src + '/%s.json' % n)):
        if y > H - 12 or y < 0: continue
        seen.add(int(i)); d.rounded_rectangle([x * K, y * K, (x + w) * K, min(y + h, H - 3) * K], 6 * K, outline=RED, width=4 * K)
        badge(d, max((x - 4) * K, 17 * K), (y + min(h, 40) / 2) * K, int(i))
    d.rectangle([0, H * K, W * K, (H + 4) * K], fill=RED)
    d.text((28 * K, (H + 38) * K), 'Step %d. %s' % (int(n), head), font=title, fill='white', anchor='lm')
    for x, row, i, t in at:
        y = (H + 66 + 21 + 42 * row) * K; badge(d, x + 15 * K, y, i); d.text((x + 42 * K, y), t, font=text, fill=(235, 235, 235), anchor='lm')
    q = out + '/%s.jpg' % n; big.resize((W, H + bar), Image.LANCZOS).save(q, quality=88, subsampling=0, optimize=True)
    print(n, os.path.getsize(q) // 1024, 'KB', '' if len(seen) == len(items) else 'without a box: %s' % (set(range(1, len(items) + 1)) - seen), end='; ')
