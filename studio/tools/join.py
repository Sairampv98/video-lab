"""Join the clips of a timeline.json into one picture track: hard joins for cut/match, ffmpeg xfade or numpy for the blends.

Reads : timeline.json (plan_timeline.py), the clip files it names.
Writes: one lossless (FFV1) video-only master, plus join_report.json. The lossy encode happens once, in deliver.py.

How it saves work (only the overlap frames are blended and re-encoded):
  * every stretch where one scene is alone on screen is cut from its clip and written lossless ("solo" segment);
  * every blend is a short "window" segment made from the last frames of A and the first frames of B:
      tier ffmpeg  -> one ffmpeg xfade graph (names in transitions.py)
      tier numpy   -> A and B decoded to RGB through pipes, blended frame by frame by transitions.frame(), encoded back
  * the segments are joined with the concat demuxer and `-c copy`: no recompression.
  Frames missing at a clip's head or tail (no handle) are held: handles.py.
  Progress of a window: frame i of n has u = i/(n-1), so the first frame is A and the last is B.

Usage:
  python -I join.py timeline.json --out joined.mkv [--size 1920x1080] [--workdir DIR] [--keep]
Temporary segments go to --workdir (default: STUDIO_OUT/join/work, keep them on D:).
"""
import argparse, json, subprocess as sp, sys, time
from pathlib import Path
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import transitions as T          # noqa: E402
import handles as H              # noqa: E402

FFV1 = ['-c:v', 'ffv1', '-level', '3', '-g', '1', '-coder', '1', '-context', '1', '-slices', '4', '-slicecrc', '1']
TAGS = ['-colorspace', 'bt709', '-color_primaries', 'bt709', '-color_trc', 'bt709', '-color_range', 'tv']
SETP = 'setparams=colorspace=bt709:color_primaries=bt709:color_trc=bt709:range=tv'


def ff(args, **kw):
    r = sp.run(['ffmpeg', '-hide_banner', '-v', 'error', '-y', *args], stdin=sp.DEVNULL, capture_output=True, text=True, **kw)
    if r.returncode:
        raise RuntimeError('ffmpeg failed: ' + ' '.join(map(str, args))[:300] + '\n' + r.stderr[-1500:])


def _range_for(scene, local0, n, fps):
    c = scene['clip']
    rng = H.source_range(local0, n, c['in_f'], c['media_f'])
    if not c.get('path') or not Path(c['path']).exists():
        raise FileNotFoundError(f'{scene["id"]}: clip file missing: {c.get("path")}')
    return rng


def solo_segment(scene, s0, e0, tl, w, h, out, outro=None):
    fps = tl['fps']
    n = e0 - s0
    rng = _range_for(scene, s0 - scene['start_f'], n, fps)
    inp, vf, total, _ = H.clip_args(scene['clip']['path'], rng, fps, w, h)
    vf += ',' + SETP
    if outro:
        col = {'fadewhite': 'white'}.get(outro['type'], 'black')
        if outro['type'] == 'dip' and outro.get('color'):
            col = '0x' + outro['color'].lstrip('#')
        vf += f',fade=t=out:st={(n - outro["length_f"]) / fps:.6f}:d={outro["length_f"] / fps:.6f}:color={col}'
    ff([*inp, '-vf', vf, '-frames:v', str(n), '-an', *FFV1, '-pix_fmt', 'yuv420p', *TAGS, str(out)])


def window_xfade(bnd, tl, A, B, w, h, out):
    fps, n = tl['fps'], bnd['overlap_f']
    ia, va, _, _ = H.clip_args(A['clip']['path'], _range_for(A, bnd['win_start_f'] - A['start_f'], n, fps), fps, w, h)
    ib, vb, _, _ = H.clip_args(B['clip']['path'], _range_for(B, bnd['win_start_f'] - B['start_f'], n, fps), fps, w, h)
    name = T.TYPES[bnd['type']]['xfade']
    g = (f'[0:v]{va},settb=AVTB[a];[1:v]{vb},settb=AVTB[b];'
         f'[a][b]xfade=transition={name}:duration={(n - 1) / fps:.6f}:offset=0,format=yuv420p,{SETP}[o]')
    ff([*ia, *ib, '-filter_complex', g, '-map', '[o]', '-frames:v', str(n), '-an', *FFV1, '-pix_fmt', 'yuv420p', *TAGS, str(out)])


def _decoder(scene, local0, n, tl, w, h):
    fps = tl['fps']
    inp, vf, total, _ = H.clip_args(scene['clip']['path'], _range_for(scene, local0, n, fps), fps, w, h)
    cmd = ['ffmpeg', '-hide_banner', '-v', 'error', *inp, '-vf', vf + ',' + SETP + ',format=rgb24', '-frames:v', str(n),
           '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-']
    return sp.Popen(cmd, stdin=sp.DEVNULL, stdout=sp.PIPE, bufsize=w * h * 3 * 2)


def _read(p, nbytes):
    buf = p.stdout.read(nbytes)
    while len(buf) < nbytes:
        more = p.stdout.read(nbytes - len(buf))
        if not more:
            raise RuntimeError('decoder ended early')
        buf += more
    return buf


def window_numpy(bnd, tl, A, B, w, h, out):
    fps, n = tl['fps'], bnd['overlap_f']
    da = _decoder(A, bnd['win_start_f'] - A['start_f'], n, tl, w, h)
    db = _decoder(B, bnd['win_start_f'] - B['start_f'], n, tl, w, h)
    enc = sp.Popen(['ffmpeg', '-hide_banner', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{w}x{h}', '-r', str(fps),
                    '-i', '-', '-vf', f'scale=out_color_matrix=bt709:out_range=tv,format=yuv420p,{SETP}', '-an', *FFV1,
                    '-pix_fmt', 'yuv420p', *TAGS, str(out)], stdin=sp.PIPE)
    nb = w * h * 3
    try:
        for i in range(n):
            a = np.frombuffer(_read(da, nb), np.uint8).reshape(h, w, 3).astype(np.float32) / 255.0
            b = np.frombuffer(_read(db, nb), np.uint8).reshape(h, w, 3).astype(np.float32) / 255.0
            u = i / (n - 1) if n > 1 else 1.0
            o = T.frame(bnd['type'], a, b, u, bnd.get('params'))
            enc.stdin.write(T.to_u8(o).tobytes())
        enc.stdin.close()
        if enc.wait():
            raise RuntimeError('encoder failed for ' + str(out))
    finally:
        for p in (da, db):
            p.stdout.close(); p.kill() if p.poll() is None else None; p.wait()


def join(tl, out, size=(1920, 1080), workdir=None, keep=False, log=print):
    w, h = size
    wd = Path(workdir); wd.mkdir(parents=True, exist_ok=True)
    S = {s['id']: s for s in tl['scenes']}
    segs, report = [], []
    n_sc = len(tl['scenes'])
    t_all = time.time()
    for k, sc in enumerate(tl['scenes']):
        if k > 0 and not tl['boundaries'][k - 1]['hard']:
            b = tl['boundaries'][k - 1]
            f = wd / f'win_{k:03d}_{b["type"]}.mkv'
            t0 = time.time()
            A, B = S[b['from']], S[b['to']]
            (window_xfade if T.TYPES[b['type']]['tier'] == 'ffmpeg' else window_numpy)(b, tl, A, B, w, h, f)
            report.append({'kind': 'window', 'type': b['type'], 'frames': b['overlap_f'], 'tier': T.TYPES[b['type']]['tier'],
                           'file': str(f), 'wall_s': round(time.time() - t0, 2), 'at_f': b['win_start_f']})
            segs.append((b['win_start_f'], b['overlap_f'], f)); log(f'  window {k}: {b["type"]} {b["overlap_f"]} f  {report[-1]["wall_s"]} s')
        s0, e0 = sc['solo_f']
        if e0 > s0:
            f = wd / f'solo_{k:03d}_{sc["id"]}.mkv'
            t0 = time.time()
            outro = tl.get('outro') if k == n_sc - 1 else None
            solo_segment(sc, s0, e0, tl, w, h, f, outro)
            report.append({'kind': 'solo', 'scene': sc['id'], 'frames': e0 - s0, 'file': str(f), 'wall_s': round(time.time() - t0, 2), 'at_f': s0})
            segs.append((s0, e0 - s0, f)); log(f'  solo {k}: {sc["id"]} {e0 - s0} f  {report[-1]["wall_s"]} s')
    segs.sort()
    pos = 0
    for st, n, f in segs:           # the segments must tile the timeline exactly
        if st != pos:
            raise RuntimeError(f'gap or overlap at frame {pos}: next segment starts at {st} ({f.name})')
        pos += n
    if pos != tl['total_f']:
        raise RuntimeError(f'segments cover {pos} frames, timeline has {tl["total_f"]}')
    lst = wd / 'concat.txt'
    lst.write_text(''.join("file '%s'\n" % str(f).replace('\\', '/').replace("'", "'\\''") for _, _, f in segs), encoding='utf-8')
    Path(out).parent.mkdir(parents=True, exist_ok=True)
    ff(['-f', 'concat', '-safe', '0', '-i', str(lst), '-c', 'copy', str(out)])
    n_pkts = sp.run(['ffprobe', '-v', 'error', '-count_packets', '-select_streams', 'v:0', '-show_entries', 'stream=nb_read_packets',
                     '-of', 'csv=p=0', str(out)], capture_output=True, text=True).stdout.strip().strip(',')
    rep = {'out': str(out), 'size': [w, h], 'fps': tl['fps'], 'frames_expected': tl['total_f'], 'frames_in_file': int(n_pkts),
           'wall_s': round(time.time() - t_all, 2), 'segments': report,
           'recoded_blend_frames': sum(r['frames'] for r in report if r['kind'] == 'window'),
           'solo_frames': sum(r['frames'] for r in report if r['kind'] == 'solo')}
    Path(str(out) + '.report.json').write_text(json.dumps(rep, indent=1), encoding='utf-8')
    if not keep:
        for r in report:
            Path(r['file']).unlink(missing_ok=True)
        lst.unlink(missing_ok=True)
    if rep['frames_in_file'] != tl['total_f']:
        raise RuntimeError(f'output has {n_pkts} frames, expected {tl["total_f"]}')
    return rep


if __name__ == '__main__':
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    from paths import out_dir
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('timeline'); ap.add_argument('--out', required=True); ap.add_argument('--size', default='1920x1080')
    ap.add_argument('--workdir'); ap.add_argument('--keep', action='store_true')
    a = ap.parse_args()
    tl = json.loads(Path(a.timeline).read_text(encoding='utf-8'))
    wd = a.workdir or str(out_dir('join', 'work'))
    r = join(tl, a.out, tuple(int(x) for x in a.size.split('x')), wd, a.keep)
    print(f'joined {r["frames_in_file"]} frames in {r["wall_s"]} s: {r["solo_frames"]} solo (lossless), {r["recoded_blend_frames"]} blended -> {a.out}')
