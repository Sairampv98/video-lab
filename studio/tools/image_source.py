"""Image source stage: where the pictures of a video come from. Interface for three sources; only "supplied" is implemented.

Contract (every source, so the router can swap them):
  input : a request  {"id": str, "kind": "still"|"plate"|"texture", "prompt"?: str, "file"?: path, "size"?: [w, h]}
  output: a file under --dest (default STUDIO_OUT/images) and one entry in the manifest (JSON), written by this stage:
          {"id", "file", "sha256", "bytes", "width", "height", "source", "licence", "attribution", "url", "made_with", "added_utc"}
  The manifest is what ASSETS.md needs (`--assets-lines` prints Markdown rows for it); captions.py reads `attribution` for the description.

Sources:
  supplied  IMPLEMENTED. An image the owner (or anyone) hands over: the file is copied, its sha256 is recorded, and its source and
            licence are written down. Licences that forbid commercial use or derivatives are refused.
  owner     IMPLEMENTED as `supplied` with source "owner" and licence "owner-made" (the owner drew or photographed it).
  comfyui   NOT IMPLEMENTED (round 4: ComfyUI runs on the owner's Colab T4, driven from notebook cells through its local HTTP API; no tunnels,
            no web UI; FLUX.1 Schnell, Apache-2.0, never FLUX.1 dev; no template with the API badge). The stage will take a `prompt`, post a workflow to
            127.0.0.1 inside the Colab session, download the PNG into --dest and record made_with = "ComfyUI + <model> + seed". Until then this
            source exits with an explanation. The old route in D:/Generate_Videos/workflows, codex_frames.py, comfy_posters.py is left as it is.

Usage:
  python -I image_source.py supplied FILE --source "where it came from" --licence CC0 [--attribution TEXT] [--url URL] [--id NAME] [--dest DIR] [--manifest PATH]
  python -I image_source.py owner FILE [--made-with "Blender 5.3"]
  python -I image_source.py comfyui --prompt "..."          # prints what it will need, exits 2
  python -I image_source.py --assets-lines [--manifest PATH]  # Markdown rows for ASSETS.md
"""
import argparse, datetime, hashlib, json, shutil, sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

OK_LICENCES = {'CC0', 'public-domain', 'owner-made', 'CC-BY-4.0', 'CC-BY-3.0', 'CC-BY-SA-4.0', 'MIT', 'Apache-2.0', 'BSD-3-Clause', 'OFL-1.1', 'Unsplash', 'Pexels'}
REFUSE_WORDS = ('NC', 'ND', 'unknown', 'all-rights-reserved', 'editorial')
ATTRIBUTION_REQUIRED = ('CC-BY',)


def sha256(p):
    h = hashlib.sha256()
    with open(p, 'rb') as f:
        for b in iter(lambda: f.read(1 << 20), b''):
            h.update(b)
    return h.hexdigest()


def check_licence(lic):
    if lic in OK_LICENCES:
        return
    if any(w in lic.upper().replace('-', ' ').split() or w in lic for w in REFUSE_WORDS):
        sys.exit(f'refused: licence {lic!r} does not clearly allow commercial use and changes')
    sys.exit(f'licence {lic!r} is not on the accepted list {sorted(OK_LICENCES)}; add it to OK_LICENCES after reading its terms')


def supplied(file, source, licence, attribution='', url='', dest=None, manifest=None, id_=None, made_with=''):
    from PIL import Image
    from paths import out_dir
    src = Path(file)
    if not src.is_file():
        sys.exit(f'no such file: {src}')
    check_licence(licence)
    if licence.startswith(ATTRIBUTION_REQUIRED) and not attribution:
        sys.exit(f'{licence} needs an attribution line (--attribution "Title by Author, licence, URL")')
    digest = sha256(src)
    dest = Path(dest) if dest else out_dir('images')
    dest.mkdir(parents=True, exist_ok=True)
    name = f'{digest[:12]}_{src.name}'
    target = dest / name
    if not target.exists():
        shutil.copy2(src, target)
    with Image.open(target) as im:
        w, h = im.size
    entry = {'id': id_ or src.stem, 'file': str(target).replace('\\', '/'), 'original_name': src.name, 'sha256': digest, 'bytes': target.stat().st_size,
             'width': w, 'height': h, 'source': source, 'licence': licence, 'attribution': attribution, 'url': url, 'made_with': made_with,
             'added_utc': datetime.datetime.now(datetime.timezone.utc).isoformat()}
    mp = Path(manifest) if manifest else dest / 'image_manifest.json'
    data = json.loads(mp.read_text(encoding='utf-8')) if mp.exists() else {'format': 'image_manifest.v1', 'images': []}
    data['images'] = [e for e in data['images'] if e['sha256'] != digest] + [entry]      # the same bytes are recorded once
    mp.write_text(json.dumps(data, indent=1), encoding='utf-8')
    return entry, mp


def assets_lines(manifest):
    data = json.loads(Path(manifest).read_text(encoding='utf-8'))
    rows = ['| File | Source | Licence | Attribution | sha256 |', '|---|---|---|---|---|']
    for e in data['images']:
        rows.append(f'| {e["id"]} ({e["width"]}x{e["height"]}) | {e["source"]}{" " + e["url"] if e["url"] else ""} | {e["licence"]} | {e["attribution"] or "none needed"} | {e["sha256"][:16]} |')
    return '\n'.join(rows)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('mode', nargs='?', choices=['supplied', 'owner', 'comfyui'])
    ap.add_argument('file', nargs='?')
    ap.add_argument('--source', default=''); ap.add_argument('--licence', default=''); ap.add_argument('--attribution', default='')
    ap.add_argument('--url', default=''); ap.add_argument('--id'); ap.add_argument('--dest'); ap.add_argument('--manifest')
    ap.add_argument('--made-with', dest='made_with', default=''); ap.add_argument('--prompt', default='')
    ap.add_argument('--assets-lines', action='store_true')
    a = ap.parse_args()
    if a.assets_lines:
        from paths import out_dir
        print(assets_lines(a.manifest or out_dir('images') / 'image_manifest.json')); return
    if a.mode == 'comfyui':
        print('comfyui source is not implemented (round 4): needs a Colab T4 runtime, ComfyUI driven from cells through 127.0.0.1, FLUX.1 Schnell; '
              f'prompt received: {a.prompt!r}')
        sys.exit(2)
    if not a.mode or not a.file:
        ap.error('give a mode and a file')
    if a.mode == 'owner':
        a.source, a.licence = a.source or 'owner', 'owner-made'
    if not a.source or not a.licence:
        ap.error('--source and --licence are required for supplied images')
    e, mp = supplied(a.file, a.source, a.licence, a.attribution, a.url, a.dest, a.manifest, a.id, a.made_with)
    print(f'recorded {e["id"]} sha256 {e["sha256"][:16]} {e["width"]}x{e["height"]} {e["licence"]} -> {mp}')


if __name__ == '__main__':
    main()
