"""Export a video-lab composition to Shotcut or FilmCraft (--to filmcraft: .otio + .fcproj): the editor's project file (.mlt) plus the neutral editor timeline JSON.

Reads : the join-and-finish composition - scenes.v1.json + clips.json [+ timeline.json, voice dir, music, sfx dir] -
        or a phase-2 sample timeline.json (samples/run.py) with its rendered video, voice lines, music and sfx.
Writes: OUT/NAME.editor.json   editor_timeline.v1 (tracks, clips, markers, embedded video-lab context)
        OUT/NAME.mlt           Shotcut project (MLT XML): V1 one clip per scene, V2 overlay for assets, A1 voice,
                               A2 music, A3 sfx; boundaries as Shotcut markers whose text is the transition rule
Then   : Shotcut is launched on the project (pass --no-open to skip) so the timeline is shown in the real editor
         (Shotcut, GPL-3.0). Vet, trim, reorder, delete, add assets, edit markers, save. Then translate back and
         render the recommended pipeline:
             python -I tools/editor_import.py --project OUT/NAME.mlt --out DIR --plan --run

Usage:
  python -I tools/editor_export.py --scenes D:/video-studio-out/join/reel.scenes.v1.json --clips D:/video-studio-out/join/clips.json
         --out D:/video-studio-out/join/editor --name transition_reel
         [--timeline timeline.json] [--voice-dir DIR] [--music FILE] [--sfx-dir DIR] [--look look.json]
         [--fps 30] [--width 1920 --height 1080] [--music-db -20] [--sfx-db -9] [--no-open]
  python -I tools/editor_export.py --sample-timeline D:/video-studio-out/samples/work/s07/timeline.json
         --out D:/video-studio-out/samples/editor --name s07 [--video FILE] [--voice-dir DIR] [--music-dir DIR] [--sfx-dir DIR]
"""
import argparse
import json
import subprocess as sp
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
STUDIO = HERE.parent
sys.path.insert(0, str(HERE))
import editor_bridge as B      # noqa: E402
from paths import P            # noqa: E402


def shotcut_exe():
    """Shotcut's executable: SHOTCUT in studio.env / environment, the portable install, or Program Files."""
    cands = []
    try:
        cands.append(P('SHOTCUT', ''))
    except Exception:
        pass
    cands += ['D:/video-studio-out/tools/shotcut-26.11.15/Shotcut/shotcut.exe', 'C:/Program Files/Shotcut/shotcut.exe']
    for c in cands:
        if c and Path(c).exists():
            return str(Path(c))
    return None


def launch_shotcut(mlt_path):
    exe = shotcut_exe()
    if not exe:
        print(f'Shotcut not found: install Shotcut 26.x and set SHOTCUT in studio.env (project: {mlt_path})')
        return False
    sp.Popen([exe, str(Path(mlt_path).resolve())], cwd=str(Path(exe).parent), close_fds=True)
    print(f'opened {mlt_path} in Shotcut')
    return True


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--scenes'); ap.add_argument('--clips'); ap.add_argument('--timeline')
    ap.add_argument('--sample-timeline'); ap.add_argument('--video')
    ap.add_argument('--out', required=True); ap.add_argument('--name')
    ap.add_argument('--fps', type=int); ap.add_argument('--width', type=int, default=1920); ap.add_argument('--height', type=int, default=1080)
    ap.add_argument('--voice-dir'); ap.add_argument('--music'); ap.add_argument('--sfx-dir'); ap.add_argument('--look'); ap.add_argument('--captions')
    ap.add_argument('--music-dir'); ap.add_argument('--music-db', type=float); ap.add_argument('--sfx-db', type=float)
    ap.add_argument('--anchor', default='before', choices=['before', 'center', 'after']); ap.add_argument('--bpm', type=float)
    ap.add_argument('--to', default='shotcut', choices=['shotcut', 'filmcraft'],
                    help='filmcraft: also write NAME.otio and NAME.fcproj (FILMCRAFT_CLI in studio.env) and open FilmCraft')
    ap.add_argument('--no-open', action='store_true', help='write the project but do not launch the editor')
    ap.add_argument('--open', action='store_true', help='(default behaviour; kept for old command lines)')
    a = ap.parse_args()
    if not (a.scenes or a.sample_timeline):
        ap.error('give --scenes (+ --clips) for a join-and-finish composition, or --sample-timeline for a sample')
    t0 = time.time()
    out = Path(a.out); out.mkdir(parents=True, exist_ok=True)

    if a.sample_timeline:
        tl = json.loads(Path(a.sample_timeline).read_text(encoding='utf-8'))
        name = a.name or tl.get('slug') or Path(a.sample_timeline).parent.name
        vp = a.video or str(Path(a.sample_timeline).parent / 'video.mp4')
        vo_dir = a.voice_dir
        if not vo_dir:
            wavs = [s.get('wav') for s in tl.get('scenes', []) if s.get('wav') and Path(s['wav']).exists()]
            vo_dir = str(Path(wavs[0]).parent) if wavs else None
        music_dir = a.music_dir or str(Path(P('STUDIO_OUT')) / 'samples' / 'audio' / 'music')
        sfx_dir = a.sfx_dir or str(Path(P('STUDIO_OUT')) / 'samples' / 'audio' / 'sfx')
        spec = None
        sp_path = STUDIO / 'samples' / 'samples.json'
        if sp_path.exists():
            try:
                spec = next((s for s in json.loads(sp_path.read_text(encoding='utf-8')).get('samples', [])
                             if s.get('id') == tl.get('sid')), None)
            except Exception:
                spec = None
        ed = B.build_from_sample_timeline(name=name, tl=tl, video_path=vp, voice_over_dir=vo_dir, music_dir=music_dir,
                                          sfx_dir=sfx_dir, look=a.look, width=a.width, height=a.height,
                                          music_db=a.music_db if a.music_db is not None else -17.0,
                                          sfx_db=a.sfx_db if a.sfx_db is not None else -10.0,
                                          timeline_file=a.sample_timeline, sample_spec=spec)
    else:
        if not a.clips:
            ap.error('--clips clips.json is needed with --scenes (the scene list has no clip paths)')
        doc = json.loads(Path(a.scenes).read_text(encoding='utf-8'))
        clips = json.loads(Path(a.clips).read_text(encoding='utf-8'))
        tl = json.loads(Path(a.timeline).read_text(encoding='utf-8')) if a.timeline else None
        name = a.name or Path(a.scenes).stem.replace('.scenes.v1', '').replace('.scenes', '')
        ed = B.build_from_join_finish(name=name, scenes_doc=doc, clips=clips, timeline=tl, fps=a.fps, anchor=a.anchor,
                                      bar_lock={'bpm': a.bpm} if a.bpm else None, voice_dir=a.voice_dir, music=a.music,
                                      sfx_dir=a.sfx_dir, look=a.look, captions=a.captions, scenes_file=a.scenes,
                                      clips_file=a.clips, timeline_file=a.timeline, width=a.width, height=a.height,
                                      music_db=a.music_db if a.music_db is not None else -20.0,
                                      sfx_db=a.sfx_db if a.sfx_db is not None else -9.0)

    ed_path = out / f'{name}.editor.json'
    mlt_path = out / f'{name}.mlt'
    ed_path.write_text(json.dumps(ed, indent=1, ensure_ascii=False), encoding='utf-8')
    mlt_path.write_text(B.to_mlt(ed), encoding='utf-8')
    n_scenes = len([c for c in ed['clips'] if c['role'] == 'scene'])
    n_trans = len([m for m in ed['markers'] if m['kind'] in ('transition', 'outro', 'cut')])
    print(f'scenes {n_scenes}  clips {len(ed["clips"])}  markers {len(ed["markers"])}  '
          f'{ed["duration_s"]:.2f} s @ {ed["fps"]} fps  tracks {", ".join(t["name"] for t in ed["tracks"])}')
    print(f'wrote {ed_path}')
    print(f'wrote {mlt_path}  (Shotcut project: {n_scenes} clips on V1, {n_trans} transition markers)')
    if a.to == 'filmcraft':
        otio_path, fc_path = out / f'{name}.otio', out / f'{name}.fcproj'
        otio_path.write_text(B.to_otio(ed), encoding='utf-8')
        print(f'wrote {otio_path}  (OpenTimelineIO)')
        ok, msg = B.fcproj_from_otio(otio_path, fc_path)
        print(f'wrote {fc_path}  (FilmCraft project)' if ok else f'FilmCraft project not made: {msg}')
        _, gui = B.filmcraft_programs()
        if not a.no_open and gui:
            sp.Popen([gui, str(fc_path if ok else otio_path)])
        print('next: edit in FilmCraft and save (Ctrl+S), then run:')
        print(f'      python -I tools/editor_import.py --project {fc_path if ok else otio_path} --out {out / (name + "_vl")} --plan --validate --run')
        print(f'MEASURE {{"label": "editor-export", "wall_s": {time.time() - t0:.2f}}}')
        return
    if not a.no_open:
        launch_shotcut(mlt_path)
    print('next: edit and save in Shotcut, then run:')
    print(f'      python -I tools/editor_import.py --project {mlt_path} --out {out / (name + "_vl")} --plan --validate --run')
    print(f'MEASURE {{"label": "editor-export", "wall_s": {time.time() - t0:.2f}}}')


if __name__ == '__main__':
    main()