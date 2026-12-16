"""Handles: spare frames before and after a scene, and the hold (freeze-frame) that stands in when a clip has none.

Ported from the idea of the old clip source (D:/Generate_Videos/scripts/studio/shots.py:227-309: `in`, `hold`, frame index clamped to
the first and last decoded frame), made frame-exact and made into a helper for join.py:

    source_range(local_start_f, n_f, in_f, media_f)  which source frames a stretch of a scene needs, and how many frames
                                                     fall before the file starts or after it ends (those are held)
    clip_filter(...)                                 the ffmpeg filter that trims such a stretch and holds the missing frames
    extend(in, out, head_s, tail_s)                  CLI: make a clip longer by holding its first/last frame

Local time: frame 0 of a scene is where its visible part starts. Source frame = in_f + local frame, so negative local frames
read the head handle (the file before in_f) and local frames past the scene's length read the tail handle.

Which method stage can render TRUE handles cheaply (no hold needed) is listed in METHODS.md "Join and finish".

Usage:
  python -I handles.py extend in.mp4 out.mp4 --head 0.5 --tail 0.5 [--fps 30] [--crf 14]
"""
import argparse, subprocess, sys


def source_range(local_start_f, n_f, in_f, media_f):
    """The stretch [local_start_f, local_start_f + n_f) of a scene, in source frames.

    Returns dict(first, count, pre_hold, post_hold): read `count` source frames from `first`; repeat the first of them
    `pre_hold` times in front and the last of them `post_hold` times behind, so the result has exactly n_f frames.
    """
    s0 = in_f + local_start_f
    s1 = s0 + n_f                              # exclusive
    first = max(0, s0)
    last = min(media_f, s1)                    # exclusive
    if last <= first:                          # the whole stretch is outside the file: hold the nearest edge frame
        edge = 0 if s1 <= 0 else media_f - 1
        return {'first': edge, 'count': 1, 'pre_hold': n_f - 1 if s1 <= 0 else n_f - 1, 'post_hold': 0, 'all_held': True}
    pre = first - s0
    post = s1 - last
    return {'first': first, 'count': last - first, 'pre_hold': pre, 'post_hold': post, 'all_held': False}


def video_filter(w, h, fps):
    """One normalising chain so every clip meets the others on the same grid, size and pixel format."""
    return (f'fps={fps},scale={w}:{h}:force_original_aspect_ratio=decrease:flags=bicubic,'
            f'pad={w}:{h}:(ow-iw)/2:(oh-ih)/2:color=black,setsar=1,format=yuv420p')


def clip_args(path, rng, fps, w, h):
    """ffmpeg arguments (input options, -i, filter chain, frame count) that deliver exactly the stretch `rng` as video."""
    ss = rng['first'] / fps
    pre, post, cnt = rng['pre_hold'], rng['post_hold'], rng['count']
    vf = video_filter(w, h, fps)
    # the first/last frame are repeated with tpad (start/stop count frames)
    if pre or post:
        vf += f',tpad=start={pre}:start_mode=clone:stop={post}:stop_mode=clone'
    total = cnt + pre + post
    return ['-ss', f'{ss:.6f}', '-i', str(path)], vf, total, cnt


def extend(src, dst, head_s, tail_s, fps=30, crf=14):
    """Make a longer copy of a clip: hold its first frame for head_s and its last frame for tail_s."""
    vf = f'fps={fps},tpad=start={round(head_s * fps)}:start_mode=clone:stop={round(tail_s * fps)}:stop_mode=clone,format=yuv420p'
    cmd = ['ffmpeg', '-v', 'error', '-y', '-i', str(src), '-vf', vf, '-c:v', 'libx264', '-crf', str(crf), '-preset', 'medium',
           '-an', '-movflags', '+faststart', str(dst)]
    subprocess.run(cmd, check=True)
    return dst


if __name__ == '__main__':
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest='cmd', required=True)
    e = sub.add_parser('extend'); e.add_argument('src'); e.add_argument('dst')
    e.add_argument('--head', type=float, default=0.0); e.add_argument('--tail', type=float, default=0.0)
    e.add_argument('--fps', type=int, default=30); e.add_argument('--crf', type=int, default=14)
    a = ap.parse_args()
    if a.cmd == 'extend':
        extend(a.src, a.dst, a.head, a.tail, a.fps, a.crf)
        print('wrote', a.dst)
