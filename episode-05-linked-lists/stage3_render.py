"""Stage 3 deterministic lossless visual renderer for Episode 5.

Renders Godot 3D shots, 2D browser standalone scenes, 2D transparent overlays, and Manim scene
via studio/tools/measure.py (recording peak RAM + wall time to studio/catalogue/timings.jsonl),
composites overlays onto their matching 3D plates in lossless FFV1 MKV, and writes clips.json
for plan_timeline.py & join.py.
"""
import argparse, json, shutil, subprocess as sp, sys, time
from pathlib import Path
import psutil

ROOT = Path(r"C:\Users\user\work\video-lab-ep05")
STUDIO = ROOT / "studio"
OUT = Path(r"D:\video-studio-out\ep05_linked_lists")
RAW_DIR = OUT / "renders" / "raw"
CLIPS_DIR = OUT / "renders" / "clips"
GODOT = Path(r"D:\video-studio-out\tools\godot-4.8\Godot_v4.8-stable_win64_console.exe")
GODOT_PROJ = ROOT / "episode-05-linked-lists" / "godot"
MANIM_EXE = Path(r"D:\video-studio-out\venvs\manim\Scripts\manim.exe")
MANIM_FILE = ROOT / "episode-05-linked-lists" / "manim" / "e05_10_lisp.py"
MEASURE = STUDIO / "tools" / "measure.py"
PY = sys.executable

FFV1 = ['-c:v', 'ffv1', '-level', '3', '-g', '1', '-coder', '1', '-context', '1', '-slices', '4', '-slicecrc', '1']
TAGS = ['-colorspace', 'bt709', '-color_primaries', 'bt709', '-color_trc', 'bt709', '-color_range', 'tv']
SETP = 'setparams=colorspace=bt709:color_primaries=bt709:color_trc=bt709:range=tv'

GODOT_SHOTS = {"e05-01", "e05-02", "e05-03", "e05-05", "e05-06", "e05-11", "e05-14"}
OVERLAYS = {"e05-01": "ov-01", "e05-02": "ov-02", "e05-03": "ov-03", "e05-11": "ov-11", "e05-14": "ov-14"}
BROWSE_2D = {"e05-04", "e05-07", "e05-08", "e05-09", "e05-12", "e05-13"}
MANIM_SHOTS = {"e05-10"}


def check_ram(min_gb=1.35):
    for attempt in range(6):
        free = psutil.virtual_memory().available / (1024 ** 3)
        if free >= min_gb:
            print(f"[RAM] Free system RAM: {free:.2f} GB")
            return
        if attempt < 5:
            print(f"[RAM] Waiting for memory settle: {free:.2f} GB (< {min_gb:.2f} GB)...")
            time.sleep(10)
    raise RuntimeError(f"Free RAM too low: {free:.2f} GB (< {min_gb:.1f} GB)")


def run_measured(label, frames, cmd, cwd=None, min_gb=1.35):
    check_ram(min_gb)
    mcmd = [
        PY, "-I", str(MEASURE),
        "--label", label,
        "--frames", str(frames),
        "--res", "1920x1080",
        "--min-free-gb", str(min_gb),
    ]
    if cwd:
        mcmd += ["--cwd", str(cwd)]
    mcmd += ["--", *[str(x) for x in cmd]]
    r = sp.run(mcmd, cwd=str(cwd) if cwd else None)
    if r.returncode != 0:
        raise RuntimeError(f"Job failed ({label}): exit={r.returncode}")


def ff_probe_frames(path):
    r = sp.run(
        ["ffprobe", "-v", "error", "-select_streams", "v:0", "-count_packets",
         "-show_entries", "stream=nb_read_packets", "-of", "csv=p=0", str(path)],
        capture_output=True, text=True
    )
    return int(r.stdout.strip() or 0)


def ff_run(args):
    r = sp.run(["ffmpeg", "-hide_banner", "-v", "warning", "-y", *args], text=True)
    if r.returncode != 0:
        raise RuntimeError(f"ffmpeg failed: {' '.join(map(str, args))[:250]}")


def render_godot(scene, force=False):
    sid = scene["id"]
    h = scene.get("handles_s") or {}
    head_s = float(h.get("head_s", 0.0))
    tail_s = float(h.get("tail_s", 0.0))
    dur_s = float(scene["duration_s"])
    total_s = head_s + dur_s + tail_s
    total_frames = round(total_s * 30)

    has_ov = sid in OVERLAYS
    final_clip = CLIPS_DIR / (f"{sid}_3d.mkv" if has_ov else f"{sid}.mkv")
    if final_clip.exists() and not force and ff_probe_frames(final_clip) >= total_frames:
        print(f"[SKIP] {final_clip.name} ({total_frames} frames ok)")
        return final_clip

    png_dir = RAW_DIR / f"{sid}_3d"
    if png_dir.exists() and force:
        shutil.rmtree(png_dir)
    png_dir.mkdir(parents=True, exist_ok=True)
    existing = sorted(png_dir.glob("frame*.png"))
    if len(existing) < total_frames:
        for p in existing:
            p.unlink()
        cmd = [
            GODOT, "--path", str(GODOT_PROJ),
            "--rendering-method", "forward_plus",
            "--write-movie", str(png_dir / "frame.png"),
            "--fixed-fps", "30",
            "--resolution", "1920x1080",
            "--", "--shot", sid,
            "--head", f"{head_s}", "--dur", f"{dur_s}", "--tail", f"{tail_s}",
        ]
        run_measured(f"ep05-{sid}-godot", total_frames, cmd, cwd=GODOT_PROJ, min_gb=1.35)

    frames = sorted(png_dir.glob("frame*.png"))
    if len(frames) < total_frames:
        raise RuntimeError(f"{sid}: Godot wrote {len(frames)} PNGs, expected >= {total_frames}")

    # Godot 4.8 Movie Maker writes 8-digit zero-padded PNGs: frame00000000.png ...
    first_num = int(frames[0].stem.replace("frame", ""))
    pad_len = len(frames[0].stem.replace("frame", ""))
    pat = f"frame%0{pad_len}d.png"
    CLIPS_DIR.mkdir(parents=True, exist_ok=True)
    if has_ov:
        ff_run([
            "-framerate", "30", "-start_number", str(first_num),
            "-i", str(png_dir / pat),
            "-frames:v", str(total_frames), "-an",
            *FFV1, "-pix_fmt", "bgr0", str(final_clip)
        ])
    else:
        ff_run([
            "-framerate", "30", "-start_number", str(first_num),
            "-i", str(png_dir / pat),
            "-frames:v", str(total_frames), "-an",
            "-vf", f"format=yuv420p,{SETP}",
            *FFV1, "-pix_fmt", "yuv420p", *TAGS, str(final_clip)
        ])
    if ff_probe_frames(final_clip) >= total_frames:
        shutil.rmtree(png_dir, ignore_errors=True)
    return final_clip


def render_overlay_and_composite(scene, force=False):
    sid = scene["id"]
    ov = OVERLAYS[sid]
    h = scene.get("handles_s") or {}
    total_s = float(h.get("head_s", 0.0)) + float(scene["duration_s"]) + float(h.get("tail_s", 0.0))
    total_frames = round(total_s * 30)

    comp_clip = CLIPS_DIR / f"{sid}.mkv"
    if comp_clip.exists() and not force and ff_probe_frames(comp_clip) >= total_frames:
        print(f"[SKIP] {comp_clip.name} (composited {total_frames}f ok)")
        return comp_clip

    base_3d = CLIPS_DIR / f"{sid}_3d.mkv"
    if not base_3d.exists():
        raise FileNotFoundError(f"Render 3D base first: {base_3d}")

    ov_dir = RAW_DIR / ov
    if force and ov_dir.exists():
        shutil.rmtree(ov_dir)
    ov_dir.mkdir(parents=True, exist_ok=True)

    # Chunk in 600-frame slices so Chrome never accumulates memory across long overlays
    chunk = 600
    for start_f in range(0, total_frames, chunk):
        end_f = min(total_frames, start_f + chunk)
        needed = [ov_dir / f"frame{f:05d}.png" for f in range(start_f, end_f)]
        if all(p.exists() for p in needed):
            continue
        cmd = [
            "node", "tools/capture.mjs",
            "--page", f"episodes/ep05/{ov}/scene.html",
            "--png-dir", str(ov_dir),
            "--fps", "30",
            "--dur", f"{total_s:.4f}",
            "--from", str(start_f),
            "--to", str(end_f),
        ]
        run_measured(f"ep05-{ov}", end_f - start_f, cmd, cwd=STUDIO, min_gb=1.35)

    CLIPS_DIR.mkdir(parents=True, exist_ok=True)
    ff_run([
        "-i", str(base_3d),
        "-framerate", "30", "-start_number", "0", "-i", str(ov_dir / "frame%05d.png"),
        "-filter_complex", f"[0:v]format=rgba[bg];[1:v]format=rgba[fg];[bg][fg]overlay=0:0:shortest=1,format=yuv420p,{SETP}[o]",
        "-map", "[o]", "-frames:v", str(total_frames), "-an",
        *FFV1, "-pix_fmt", "yuv420p", *TAGS, str(comp_clip)
    ])
    if ff_probe_frames(comp_clip) >= total_frames:
        shutil.rmtree(ov_dir, ignore_errors=True)
        base_3d.unlink(missing_ok=True)
    return comp_clip


def render_2d_standalone(scene, force=False):
    sid = scene["id"]
    h = scene.get("handles_s") or {}
    total_s = float(h.get("head_s", 0.0)) + float(scene["duration_s"]) + float(h.get("tail_s", 0.0))
    total_frames = round(total_s * 30)

    clip = CLIPS_DIR / f"{sid}.mkv"
    if clip.exists() and not force and ff_probe_frames(clip) >= total_frames:
        print(f"[SKIP] {clip.name} ({total_frames}f ok)")
        return clip

    png_dir = RAW_DIR / sid
    if force and png_dir.exists():
        shutil.rmtree(png_dir)
    png_dir.mkdir(parents=True, exist_ok=True)

    chunk = 600
    for start_f in range(0, total_frames, chunk):
        end_f = min(total_frames, start_f + chunk)
        needed = [png_dir / f"frame{f:05d}.png" for f in range(start_f, end_f)]
        if all(p.exists() for p in needed):
            continue
        cmd = [
            "node", "tools/capture.mjs",
            "--page", f"episodes/ep05/{sid}/scene.html",
            "--png-dir", str(png_dir),
            "--fps", "30",
            "--dur", f"{total_s:.4f}",
            "--from", str(start_f),
            "--to", str(end_f),
        ]
        run_measured(f"ep05-{sid}-2d", end_f - start_f, cmd, cwd=STUDIO, min_gb=1.35)

    CLIPS_DIR.mkdir(parents=True, exist_ok=True)
    ff_run([
        "-framerate", "30", "-start_number", "0", "-i", str(png_dir / "frame%05d.png"),
        "-frames:v", str(total_frames), "-an",
        "-vf", f"format=yuv420p,{SETP}",
        *FFV1, "-pix_fmt", "yuv420p", *TAGS, str(clip)
    ])
    if ff_probe_frames(clip) >= total_frames:
        shutil.rmtree(png_dir, ignore_errors=True)
    return clip


def render_manim(scene, force=False):
    sid = scene["id"]
    h = scene.get("handles_s") or {}
    total_s = float(h.get("head_s", 0.0)) + float(scene["duration_s"]) + float(h.get("tail_s", 0.0))
    total_frames = round(total_s * 30)

    clip = CLIPS_DIR / f"{sid}.mkv"
    if clip.exists() and not force and ff_probe_frames(clip) >= total_frames:
        print(f"[SKIP] {clip.name} ({total_frames}f ok)")
        return clip

    media_dir = RAW_DIR / "manim_media"
    media_dir.mkdir(parents=True, exist_ok=True)
    mp4_out = media_dir / "videos" / "e05_10_lisp" / "1080p30" / "LispIBM704.mp4"
    if force or not mp4_out.exists():
        cmd = [
            MANIM_EXE, "render",
            "-r", "1920,1080", "--fps", "30",
            "--media_dir", str(media_dir),
            str(MANIM_FILE), "LispIBM704"
        ]
        run_measured(f"ep05-{sid}-manim", total_frames, cmd, cwd=MANIM_FILE.parent, min_gb=1.35)

    CLIPS_DIR.mkdir(parents=True, exist_ok=True)
    ff_run([
        "-i", str(mp4_out), "-an",
        "-vf", f"fps=30,scale=1920:1080,tpad=stop_mode=clone:stop_duration=1.0,format=yuv420p,{SETP}",
        "-frames:v", str(total_frames),
        *FFV1, "-pix_fmt", "yuv420p", *TAGS, str(clip)
    ])
    return clip


def write_clips_json(doc):
    clips = {}
    for s in doc["scenes"]:
        sid = s["id"]
        h = s.get("handles_s") or {}
        head_s = float(h.get("head_s", 0.0))
        tail_s = float(h.get("tail_s", 0.0))
        dur_s = float(s["duration_s"])
        clip = CLIPS_DIR / f"{sid}.mkv"
        clips[sid] = {
            "path": str(clip),
            "in_s": round(head_s, 6),
            "dur_s": round(dur_s, 6),
            "media_dur_s": round(head_s + dur_s + tail_s, 6),
        }
    out_p = OUT / "work" / "clips.json"
    out_p.write_text(json.dumps(clips, indent=2), encoding="utf-8")
    print("WROTE", out_p)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--phase", choices=["godot", "ov", "2d", "manim", "all"], default="all")
    ap.add_argument("--only", nargs="*", default=None)
    ap.add_argument("--force", action="store_true")
    a = ap.parse_args()

    doc = json.loads((ROOT / "episode-05-linked-lists" / "script" / "ep05.scenes.v1.json").read_text(encoding="utf-8"))
    scenes = doc["scenes"]
    if a.only:
        only_set = set(a.only)
        scenes = [s for s in scenes if s["id"] in only_set]

    if a.phase in ("godot", "all"):
        for s in scenes:
            if s["id"] in GODOT_SHOTS:
                render_godot(s, force=a.force)
    if a.phase in ("ov", "all"):
        for s in scenes:
            if s["id"] in OVERLAYS:
                render_overlay_and_composite(s, force=a.force)
    if a.phase in ("2d", "all"):
        for s in scenes:
            if s["id"] in BROWSE_2D:
                render_2d_standalone(s, force=a.force)
    if a.phase in ("manim", "all"):
        for s in scenes:
            if s["id"] in MANIM_SHOTS:
                render_manim(s, force=a.force)

    write_clips_json(doc)


if __name__ == "__main__":
    main()
