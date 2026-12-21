"""The last stage: the final encode (picture + mix + optional burned captions), a 720p copy, a contact sheet, a manifest and an EDL.

Reads : the graded (or just joined) master video, the mixed audio, timeline.json, optional captions.ass, optional scenes.v1.json.
Writes: NAME_1080p.mp4, NAME_720p.mp4, NAME_sheet.jpg, NAME.manifest.json, NAME.edl (and a copy of the timeline as NAME.timeline.json).
This is the only lossy video encode of the pipeline (H.264 crf 20 capped at 12 Mbit/s, 720p crf 22 at 6 Mbit/s, AAC 192k, +faststart, BT.709 tags). The 720p copy is made from the master, not from the 1080p file.

Manifest (ported from D:/Generate_Videos/scripts/studio/render.py:458-530): sha256 of every source and output, ffprobe info, the encoder
settings, the wall time, the tool versions. EDL (render.py:531-563): CMX3600, cuts only, one event per scene on the nominal cut times
(the times the voice is locked to), a `* TRANSITION:` comment for every blend. Open it in Resolve or Premiere to re-time by hand.

Usage:
  python -I deliver.py --video graded.mkv --audio mix.wav --timeline timeline.json --out-dir DIR --name NAME
         [--ass captions.ass] [--scenes scenes.v1.json] [--title T] [--comment "credit lines"] [--crf 20] [--maxrate 12] [--sources extra1,extra2] [--sheet-every 60]
"""
import argparse, datetime, hashlib, json, platform, subprocess as sp, sys, time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import captions as C   # noqa: E402


def sha256(path):
    h = hashlib.sha256()
    with open(path, 'rb') as f:
        for b in iter(lambda: f.read(1 << 20), b''):
            h.update(b)
    return h.hexdigest()


def probe(path):
    r = sp.run(['ffprobe', '-v', 'error', '-show_entries', 'format=duration,size,bit_rate:stream=codec_name,codec_type,width,height,r_frame_rate,nb_frames,pix_fmt,sample_rate,channels',
                '-of', 'json', str(path)], capture_output=True, text=True)
    j = json.loads(r.stdout)
    v = next((s for s in j['streams'] if s['codec_type'] == 'video'), {})
    au = next((s for s in j['streams'] if s['codec_type'] == 'audio'), {})
    return {'video': {k: v.get(k) for k in ('codec_name', 'width', 'height', 'r_frame_rate', 'nb_frames', 'pix_fmt')},
            'audio': {k: au.get(k) for k in ('codec_name', 'sample_rate', 'channels')} if au else None,
            'duration_s': round(float(j['format'].get('duration', 0)), 3), 'bytes': int(j['format'].get('size', 0)), 'bitrate': j['format'].get('bit_rate')}


def tool_versions():
    v = sp.run(['ffmpeg', '-version'], capture_output=True, text=True).stdout.splitlines()[0]
    out = {'ffmpeg': v, 'python': platform.python_version(), 'platform': platform.platform()}
    try:
        import numpy; out['numpy'] = numpy.__version__
    except ImportError:
        pass
    return out


def edl(tl, title, fps):
    """CMX3600, non-drop frame, cuts only. One V event per scene on the nominal cut times; source in = the clip's own in point."""
    def f2tc(frames):
        h, r = divmod(int(frames), 3600 * fps); m, r = divmod(r, 60 * fps); s, fr = divmod(r, fps)
        return f'{h:02d}:{m:02d}:{s:02d}:{fr:02d}'
    L = [f'TITLE: {title}', 'FCM: NON-DROP FRAME', '']
    bounds = {b['to']: b for b in tl['boundaries']}
    for i, s in enumerate(tl['scenes'], 1):
        src_in = s['clip']['in_f']
        reel = (s['id'].replace('-', '_').upper() + '        ')[:8]
        L.append(f'{i:03d}  {reel} V     C        {f2tc(src_in)} {f2tc(src_in + s["dur_f"])} {f2tc(s["start_f"])} {f2tc(s["start_f"] + s["dur_f"])}')
        L.append(f'* FROM CLIP NAME: {Path(s["clip"]["path"]).name if s["clip"].get("path") else s["id"]}')
        if s.get('beat'):
            L.append(f'* COMMENT: {s["beat"]}')
        b = bounds.get(s['id'])
        if b and not b['hard']:
            L.append(f'* TRANSITION: {b["type"]} {b["overlap_s"]:.2f}s into this scene (blend frames {b["win_start_f"]}-{b["win_end_f"]}, anchor {b["anchor"]}); this EDL is cuts only')
        elif b and b['forced_by']:
            L.append(f'* TRANSITION: match cut (continues_into_next, requested {b["requested_type"]})')
        L.append('')
    if tl.get('outro'):
        o = tl['outro']
        L.append(f'* OUTRO: {o["type"]} {o["length_s"]:.2f}s ending at {f2tc(tl["total_f"])}')
    return '\n'.join(L) + '\n'


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--video', required=True); ap.add_argument('--audio', required=True); ap.add_argument('--timeline', required=True)
    ap.add_argument('--out-dir', dest='out_dir', required=True); ap.add_argument('--name', required=True)
    ap.add_argument('--ass'); ap.add_argument('--scenes'); ap.add_argument('--title', default=''); ap.add_argument('--comment', default='')
    ap.add_argument('--crf', type=int, default=20); ap.add_argument('--maxrate', type=float, default=12.0, help='Mbit/s cap for the 1080p file (720p gets half); 0 = no cap'); ap.add_argument('--sources', default=''); ap.add_argument('--sheet-every', dest='sheet_every', type=int, default=0)
    ap.add_argument('--no-720', action='store_true')
    ap.add_argument('--fast', action='store_true', help='draft: x264 preset veryfast (about 3x quicker, a bigger file)')
    a = ap.parse_args()
    t_start = time.time()
    out = Path(a.out_dir); out.mkdir(parents=True, exist_ok=True)
    tl = json.loads(Path(a.timeline).read_text(encoding='utf-8'))
    fps = tl['fps']
    n = Path(a.name)
    tags = ['-colorspace', 'bt709', '-color_primaries', 'bt709', '-color_trc', 'bt709', '-color_range', 'tv']
    meta = ['-metadata', f'title={a.title or a.name}'] + (['-metadata', f'comment={a.comment}'] if a.comment else [])
    vf_ass, cwd = (C.ass_filter(a.ass) if a.ass else (None, None))
    runs = []

    def cap(scale):
        if a.maxrate <= 0:
            return []
        m = a.maxrate / 2 if scale else a.maxrate
        return ['-maxrate', f'{m:g}M', '-bufsize', f'{2 * m:g}M']

    def encode(dest, scale):
        chain = []
        if vf_ass: chain.append(vf_ass)
        if scale: chain.append(f'scale={scale}:flags=lanczos')
        chain.append('format=yuv420p')
        cmd = ['ffmpeg', '-hide_banner', '-v', 'error', '-y', '-i', str(Path(a.video).resolve()), '-i', str(Path(a.audio).resolve()), '-map', '0:v', '-map', '1:a',
               '-vf', ','.join(chain), '-c:v', 'libx264', '-crf', str(a.crf if not scale else a.crf + 2), '-preset', 'veryfast' if a.fast else 'medium', *cap(scale), '-pix_fmt', 'yuv420p', *tags,
               '-c:a', 'aac', '-b:a', '192k', '-t', str(tl['total_s']), *meta, '-movflags', '+faststart', str(dest.resolve())]
        t0 = time.time()
        r = sp.run(cmd, cwd=cwd, capture_output=True, text=True)
        if r.returncode:
            raise SystemExit('encode failed:\n' + r.stderr[-1500:])
        runs.append({'output': str(dest), 'scale': scale, 'wall_s': round(time.time() - t0, 1), 'cmd': ' '.join(cmd)})

    f1080 = out / f'{n}_1080p.mp4'
    encode(f1080, None)
    f720 = out / f'{n}_720p.mp4'
    if not a.no_720:
        encode(f720, '1280:720')
    outputs = [f1080] + ([f720] if not a.no_720 else [])
    # contact sheet: one frame every N, 6 columns
    every = a.sheet_every or max(1, int(tl['total_f'] // 24))
    sheet = out / f'{n}_sheet.jpg'
    sp.run(['ffmpeg', '-hide_banner', '-v', 'error', '-y', '-i', str(f1080), '-vf', f"select='not(mod(n\\,{every}))',scale=320:-1,tile=6x4", '-frames:v', '1', '-q:v', '3', str(sheet)], check=True)
    outputs.append(sheet)
    edl_path = out / f'{n}.edl'
    edl_path.write_text(edl(tl, a.title or a.name, fps), encoding='utf-8')
    tl_copy = out / f'{n}.timeline.json'
    tl_copy.write_text(json.dumps(tl, indent=1), encoding='utf-8')
    outputs += [edl_path, tl_copy]
    # sources: every clip, the scene file, the master and the mix, the captions, the fonts they use
    src = {}
    for s in tl['scenes']:
        p = s['clip'].get('path')
        if p and Path(p).exists(): src[p] = 'clip'
    for p, role in ((a.video, 'picture master'), (a.audio, 'audio mix'), (a.ass, 'captions (ass)'), (a.scenes, 'scene list'), (a.timeline, 'timeline')):
        if p and Path(p).exists(): src[str(Path(p))] = role
    for p in filter(None, a.sources.split(',')):
        if Path(p).exists(): src[p] = 'extra source'
    if a.ass:
        for role in ('ui_semibold', 'display'):
            src[str(C.FONT_DIR / C.FONT_ROLES[role])] = f'font ({role}, OFL)'
    manifest = {
        'name': a.name, 'title': a.title, 'date_utc': datetime.datetime.now(datetime.timezone.utc).isoformat(),
        'sources': [{'path': p.replace('\\', '/'), 'role': r, 'sha256': sha256(p), 'bytes': Path(p).stat().st_size} for p, r in src.items()],
        'outputs': [{'path': str(p).replace('\\', '/'), 'sha256': sha256(p), 'bytes': Path(p).stat().st_size, **({'probe': probe(p)} if str(p).endswith('.mp4') else {})} for p in outputs],
        'encoder': {'video': f'libx264 crf {a.crf} (720p: crf {a.crf + 2}) maxrate {a.maxrate:g}M (720p: {a.maxrate / 2:g}M) preset medium yuv420p bt709 tv', 'audio': 'aac 192k', 'container': 'mp4 +faststart',
                    'captions': 'burned in with libass (ass filter), OFL fonts from studio/fonts' if a.ass else 'none'},
        'planned_duration_s': tl['total_s'], 'fps': fps, 'scenes': len(tl['scenes']),
        'timeline': [{'id': s['id'], 'start_s': s['start_s'], 'end_s': s['end_s'], 'transition_in': next((b['type'] for b in tl['boundaries'] if b['to'] == s['id']), None)} for s in tl['scenes']],
        'runs': runs, 'tools': tool_versions(), 'wall_s': round(time.time() - t_start, 1), 'assembler': 'studio/tools: plan_timeline, join, sfx_cuts, mix, grade, captions, deliver',
    }
    mp = out / f'{n}.manifest.json'
    mp.write_text(json.dumps(manifest, indent=1), encoding='utf-8')
    print(f'delivered {f1080.name} ({manifest["outputs"][0]["probe"]["duration_s"]} s, {manifest["outputs"][0]["bytes"] / 1e6:.1f} MB) in {manifest["wall_s"]} s; manifest {mp.name}, EDL {edl_path.name}')


if __name__ == '__main__':
    main()
