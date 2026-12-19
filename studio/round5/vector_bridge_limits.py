"""Vector bridge limits: VectorCraft round-trip fidelity on a feature-heavy SVG, scale, and AniCraft import report.

Writes everything under $STUDIO_OUT/round5/vector_bridge/limits/ and prints a JSON summary.
Run: <venv python> -I round5/vector_bridge_limits.py
"""
import base64
import io
import json
import subprocess
import sys
import time
from pathlib import Path
from xml.etree import ElementTree as ET

from PIL import Image, ImageChops

STUDIO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(STUDIO / 'tools'))
from paths import P, out_dir  # noqa: E402

SO = Path(P('STUDIO_OUT'))
VC = next(SO.glob('tools/vectorcraft-0.26.0/**/vectorcraft-cli.exe')).as_posix()
AC = next(SO.glob('tools/anicraft-0.3.0/**/anicraft-cli.exe')).as_posix()


def run(cmd, timeout=300):
    t0 = time.perf_counter()
    r = subprocess.run(cmd, capture_output=True, text=True, encoding='utf-8', errors='replace', timeout=timeout)
    return r.returncode, (r.stdout or '') + (r.stderr or ''), round(time.perf_counter() - t0, 2)


def ids_of(path):
    root = ET.parse(str(path)).getroot()
    return {el.attrib['id'] for el in root.iter() if el.attrib.get('id')}


def tiny_png():
    buf = io.BytesIO()
    Image.new('RGB', (4, 4), (30, 200, 120)).save(buf, 'PNG')
    return base64.b64encode(buf.getvalue()).decode()


FEATURE_SVG = f'''<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink"
     width="800" height="500" viewBox="0 0 800 500">
  <defs>
    <linearGradient id="lg1" x1="0" y1="0" x2="1" y2="0" gradientTransform="rotate(45)">
      <stop offset="0" stop-color="#ff0000"/><stop offset="1" stop-color="#0000ff"/>
    </linearGradient>
    <radialGradient id="rg1" cx="0.5" cy="0.5" r="0.5">
      <stop offset="0" stop-color="#ffe066"/><stop offset="1" stop-color="#f97316"/>
    </radialGradient>
    <clipPath id="clip1"><rect x="30" y="30" width="120" height="90"/></clipPath>
    <mask id="mask1"><rect x="200" y="30" width="120" height="90" fill="#ffffff"/><circle cx="260" cy="75" r="30" fill="#000000"/></mask>
    <filter id="blur1"><feGaussianBlur stdDeviation="6"/></filter>
    <pattern id="pat1" width="20" height="20" patternUnits="userSpaceOnUse">
      <rect x="0" y="0" width="10" height="10" fill="#2ec4b6"/>
    </pattern>
    <marker id="mk1" markerWidth="10" markerHeight="10" refX="5" refY="5" orient="auto">
      <path d="M 0 0 L 10 5 L 0 10 z" fill="#e11d48"/>
    </marker>
    <symbol id="sym1" viewBox="0 0 40 40"><circle cx="20" cy="20" r="18" fill="#8b5cf6"/></symbol>
  </defs>
  <style>.hot {{ fill: #e11d48; }}</style>
  <rect id="bg" x="0" y="0" width="800" height="500" fill="#101820"/>
  <rect id="grad-rect" x="30" y="160" width="160" height="90" fill="url(#lg1)"/>
  <circle id="radial-c1" cx="300" cy="200" r="50" fill="url(#rg1)"/>
  <ellipse id="ell1" cx="430" cy="200" rx="70" ry="40" fill="#5a7dff" opacity="0.7"/>
  <polygon id="poly1" points="520,160 620,160 570,240" fill="#22c55e" stroke="#ffffff" stroke-width="4"/>
  <polyline id="pline1" points="640,160 680,200 720,160 760,200" fill="none" stroke="#f59e0b" stroke-width="6" stroke-linecap="round" stroke-linejoin="round"/>
  <path id="path-arc" d="M 40 300 L 120 300 C 160 260 200 340 240 300 A 30 30 0 0 1 300 300 Z" fill="#38bdf8" stroke="#0f172a" stroke-width="3"/>
  <path id="path-dash" d="M 340 300 L 520 300" fill="none" stroke="#ffffff" stroke-width="8" stroke-dasharray="12 6"/>
  <path id="path-marker" d="M 560 300 L 720 300" fill="none" stroke="#ffffff" stroke-width="4" marker-end="url(#mk1)"/>
  <g id="grp1" transform="translate(60 360) rotate(15) scale(1.2)">
    <rect id="grp-rect" x="0" y="0" width="100" height="40" fill="#c084fc"/>
    <text id="txt1" x="50" y="80" font-family="Inter" font-size="32" font-weight="700" text-anchor="middle" fill="#ffffff">Hello <tspan id="tspan1" fill="#f97316">World</tspan></text>
  </g>
  <g id="grp-matrix" transform="matrix(1 0.2 -0.2 1 340 380)"><rect id="matrix-rect" x="0" y="0" width="80" height="40" fill="#14b8a6"/></g>
  <rect id="clipped" x="20" y="20" width="160" height="120" fill="#f472b6" clip-path="url(#clip1)"/>
  <rect id="masked" x="190" y="20" width="160" height="120" fill="#a3e635" mask="url(#mask1)"/>
  <rect id="blurred" x="380" y="20" width="140" height="100" fill="#fb7185" filter="url(#blur1)"/>
  <rect id="patterned" x="550" y="20" width="140" height="100" fill="url(#pat1)"/>
  <rect id="css-rect" class="hot" x="720" y="20" width="60" height="60"/>
  <use id="use-rect" href="#grp-rect" x="30" y="440"/>
  <use id="use-sym" href="#sym1" x="520" y="400" width="60" height="60"/>
  <image id="img1" x="620" y="380" width="80" height="80" href="data:image/png;base64,{tiny_png()}"/>
  <svg id="nested-svg" x="240" y="380" width="80" height="80" viewBox="0 0 40 40"><circle id="nested-c" cx="20" cy="20" r="15" fill="#fde047"/></svg>
  <rect id="hidden-one" x="0" y="480" width="40" height="10" fill="#fff" visibility="hidden"/>
</svg>
'''

FEATURE_MARKERS = {
    'linearGradient': 'linearGradient', 'radialGradient': 'radialGradient', 'clipPath': 'clipPath',
    'mask': '<mask', 'filter(blur)': 'feGaussianBlur', 'pattern': '<pattern', 'marker': '<marker',
    'style/css-class': 'class=', 'tspan': '<tspan', 'use': '<use', 'symbol': '<symbol',
    'image(data-uri)': '<image', 'dasharray': 'stroke-dasharray', 'matrix-transform': 'matrix(',
    'nested-svg': 'nested-svg', 'hidden-visibility': 'visibility', 'text-content': 'Hello',
}


def last_json(text):
    for line in reversed((text or '').strip().splitlines()):
        line = line.strip()
        if line.startswith('{'):
            try:
                return json.loads(line)
            except Exception:  # noqa: BLE001
                pass
    return None


def feature_roundtrip(d):
    src = d / 'feature.svg'
    src.write_text(FEATURE_SVG, encoding='utf-8')
    vc = d / 'feature.vectorcraft'
    out = d / 'feature_out.svg'
    rc1, log1, t1 = run([VC, 'convert', str(src), str(vc)])
    w1 = (last_json(log1) or {}).get('warnings')
    rc2, log2, t2 = run([VC, 'run', '--in', str(vc), '--export', str(out)])
    txt = out.read_text(encoding='utf-8') if out.exists() else ''
    ids_in = ids_of(src)
    ids_out = ids_of(out) if out.exists() else set()
    markers = {k: (v in txt) for k, v in FEATURE_MARKERS.items()}
    pin, pout = d / 'feature_in.png', d / 'feature_out.png'
    if vc.exists():
        run([VC, 'convert', str(src), str(pin), '--width', '800'])
        run([VC, 'convert', str(out), str(pout), '--width', '800'])
    diff = {}
    if pin.exists() and pout.exists():
        a = Image.open(pin).convert('RGB')
        b = Image.open(pout).convert('RGB')
        if a.size == b.size:
            dd = ImageChops.difference(a, b).convert('L')
            hist = dd.histogram()
            n = a.size[0] * a.size[1]
            diff = {'size': list(a.size), 'mean_abs': round(sum(i * c for i, c in enumerate(hist)) / n, 2),
                    'pixels_diff_gt16_pct': round(100.0 * sum(hist[17:]) / n, 2), 'bbox': dd.getbbox()}
        else:
            diff = {'size_in': list(a.size), 'size_out': list(b.size), 'note': 'size differs'}
    return {'svg_bytes': src.stat().st_size, 'vectorcraft_bytes': vc.stat().st_size if vc.exists() else None,
            'out_bytes': out.stat().st_size if out.exists() else None,
            'seconds_in': t1, 'seconds_out': t2, 'rc': [rc1, rc2], 'convert_warnings': w1,
            'ids_in': len(ids_in), 'ids_out': len(ids_out), 'ids_missing': sorted(ids_in - ids_out),
            'markers': markers, 'markers_missing': [k for k, v in markers.items() if not v], 'pixel_diff': diff}


def scale_test(d, n):
    colors = ['5a7dff', '22c55e', 'f97316', 'e11d48']
    rows = ''.join(
        f'<rect id="r{i}" x="{(i % 60) * 30}" y="{(i // 60) % 40 * 24}" width="26" height="18" fill="#{colors[i % 4]}"/>'
        for i in range(n))
    svg = (f'<svg xmlns="http://www.w3.org/2000/svg" width="1800" height="960" viewBox="0 0 1800 960">'
           f'<rect id="bg" width="1800" height="960" fill="#111"/>{rows}</svg>')
    src = d / f'grid_{n}.svg'
    vc = d / f'grid_{n}.vectorcraft'
    out = d / f'grid_{n}_out.svg'
    src.write_text(svg, encoding='utf-8')
    rc1, log1, t1 = run([VC, 'convert', str(src), str(vc)])
    rc2, log2, t2 = run([VC, 'run', '--in', str(vc), '--export', str(out)]) if vc.exists() else (1, '', 0)
    n_in = len(ids_of(src))
    n_out = len(ids_of(out)) if out.exists() else 0
    return {'n': n, 'svg_mb': round(src.stat().st_size / 1e6, 2),
            'vectorcraft_mb': round(vc.stat().st_size / 1e6, 2) if vc.exists() else None,
            'out_mb': round(out.stat().st_size / 1e6, 2) if out.exists() else None,
            'seconds_in': t1, 'seconds_out': t2, 'ids_in': n_in, 'ids_out': n_out, 'rc': [rc1, rc2]}


def dup_id_test(d):
    s = ('<svg xmlns="http://www.w3.org/2000/svg" width="200" height="100">'
         '<rect id="same" x="0" y="0" width="50" height="50" fill="#f00"/>'
         '<circle id="same" cx="120" cy="40" r="30" fill="#0f0"/></svg>')
    src, vc, out = d / 'dup.svg', d / 'dup.vectorcraft', d / 'dup_out.svg'
    src.write_text(s, encoding='utf-8')
    run([VC, 'convert', str(src), str(vc)])
    run([VC, 'run', '--in', str(vc), '--export', str(out)])
    txt = out.read_text(encoding='utf-8') if out.exists() else ''
    return {'id_same_in': s.count('id="same"'), 'id_same_out': txt.count('id="same"')}


def anicraft_import(d):
    src = d / 'feature.svg'
    ac = d / 'feature.anicraft'
    lot = d / 'feature.lottie.json'
    # anicraft-cli new refuses an existing file (rc 1) - start clean so a re-run does not import twice
    for p in (ac, lot):
        if p.exists():
            p.unlink()
    rc1, _, t1 = run([AC, 'new', '--out', str(ac), '--width', '800', '--height', '500', '--fps', '30'])
    script = d / 'import_feature.json'
    script.write_text(json.dumps([{'cmd': 'file.import', 'params': {'path': src.resolve().as_posix(), 'match_stage': True}}]), encoding='utf-8')
    rc2, log2, t2 = run([AC, 'run', str(ac), str(script), '--save', str(ac), '--in-place'])
    rc3, log3, t3 = run([AC, 'export', str(ac), '--format', 'lottie', '--out', str(lot), '--options', '{"confirm": true}'])
    rep = next((l.strip() for l in (log2 or '').splitlines() if '"report"' in l), None)
    return {'rc': [rc1, rc2, rc3], 'seconds': [t1, t2, t3], 'report_line': rep,
            'run_tail': [l.strip() for l in (log2 or '').splitlines() if '"skipped"' in l or '"texts"' in l][:4],
            'lottie_bytes': lot.stat().st_size if lot.exists() else None}


def main():
    d = out_dir('round5', 'vector_bridge', 'limits')
    summary = {'feature_roundtrip': feature_roundtrip(d)}
    summary['scale'] = [scale_test(d, 1000), scale_test(d, 5000)]
    summary['dup_ids'] = dup_id_test(d)
    summary['anicraft_import'] = anicraft_import(d)
    (d / 'summary.json').write_text(json.dumps(summary, indent=1) + '\n', encoding='utf-8')
    print(json.dumps(summary, indent=1))


if __name__ == '__main__':
    main()
