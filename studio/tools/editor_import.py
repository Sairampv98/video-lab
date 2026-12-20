"""Translate an edited Shotcut or FilmCraft project back into a video-lab composition (and optionally render it).

Reads : --project OUT/NAME.mlt (saved by Shotcut), OUT/NAME.fcproj (saved by FilmCraft; read through filmcraft-cli,
        FILMCRAFT_CLI in studio.env) or any OpenTimelineIO .otio. The original video-lab context
        (scene list, clips, voice/music/sfx paths) is embedded in the project (tractor property
        shotcut:videolab_project); --editor OUT/NAME.editor.json works as a fallback sidecar, and is
        what .fcproj and .otio use (found by itself next to the project).
Writes: OUT/NAME.scenes.v1.json   scene list rebuilt from the edited timeline (kept scenes keep all their fields)
        OUT/clips.json             clip paths and in/out points (seconds)
        OUT/composition.json       what tools/render_composition.py needs: voice files + trims, music/sfx clips,
                                   look, overlays, original paths
        OUT/import.report.json     every change: trimmed / added / removed / reordered scenes, transitions, voice,
                                   audio clips, gaps closed, warnings
        OUT/timeline.json          with --plan (plan_timeline.py on the new scene list)
Then  : python -I tools/render_composition.py --composition OUT/composition.json --out OUT/render --name NAME
        (or pass --run to run that now)

How edits map back:
  * a clip on V1 is a scene. Its length is duration_s, its in point is clips.json in_s. Its id and extra fields come
    from the producer property videolab:scene_id (so reordering and trimming keep the scene's vo, beat, camera, ...);
    a clip the user added becomes a new scene (id from its name); a split keeps the same producer, so the second
    half becomes <id>_2.
  * a transition is the marker nearest the boundary. Marker text wins: "transition whip 0.4s direction=right", "cut",
    "match cut", "outro fadeblack 1.0s". A range marker without seconds uses its width.
  * a clip on A1 is a voice line: its start sets vo_lead_s (a J cut), its end past the scene sets vo_trail_s (an L cut),
    its in point / length trims the wav. No clip on A1 -> that scene's line is left out of the mix.
  * clips on A2 / A3 (and clips added on any audio track) become music / sfx clips in composition.json.
  * clips on V2 (overlays) are recorded in composition.json and reported; the scene pipeline does not composite them.
  * gaps on V1 are closed (a scene list is contiguous) and reported in gaps_closed_s.

Usage:
  python -I tools/editor_import.py --project OUT/NAME.mlt --out DIR [--name NAME] [--editor sidecar.editor.json]
         [--plan] [--validate] [--save-edited] [--run] [--render-out DIR] [--stages plan,join,sfx,mix,grade,captions,deliver]
         [--size 1920x1080] [--no-720] [--crf 16]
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
import editor_bridge as B        # noqa: E402
import validate_scenes as V      # noqa: E402

IMG_EXT = ('.png', '.jpg', '.jpeg', '.webp', '.bmp', '.tif', '.tiff')


def context_from_editor_sidecar(ed):
    return {'format': B.CONTEXT_FORMAT, 'name': ed.get('name'), 'fps': ed.get('fps'), 'profile': ed.get('profile'),
            'tracks': [{'id': t['id'], 'name': t.get('name', t['id']), 'kind': t['kind'], 'role': t.get('role')}
                       for t in ed.get('tracks', [])],
            'markers': ed.get('markers', []), 'video_lab': ed.get('video_lab')}


def materialise_stills(res, out, fps, width, height):
    """A still image added to V1 is turned into a short video clip (join.py reads video files). Returns the ids."""
    made = []
    clip_dir = out / 'clips'
    for sid, cm in list(res['clips'].items()):
        p = cm.get('path')
        if not p or Path(p).suffix.lower() not in IMG_EXT:
            continue
        src = Path(p)
        if not src.exists():
            continue
        clip_dir.mkdir(parents=True, exist_ok=True)
        dst = clip_dir / f'{B.slug(sid)}.mp4'
        dur = float(cm.get('dur_s') or 1.0)
        vf = (f'scale={width}:{height}:force_original_aspect_ratio=decrease:flags=bicubic,'
              f'pad={width}:{height}:(ow-iw)/2:(oh-ih)/2:color=black,setsar=1,fps={fps},format=yuv420p')
        cmd = ['ffmpeg', '-hide_banner', '-v', 'error', '-y', '-loop', '1', '-i', str(src), '-t', f'{dur:.6f}', '-vf', vf,
               '-c:v', 'libx264', '-crf', '16', '-preset', 'veryfast', '-an', '-movflags', '+faststart', str(dst)]
        r = sp.run(cmd, capture_output=True, text=True)
        if r.returncode:
            res['report']['warnings'].append(f'{sid}: still image {src.name} could not be converted: {r.stderr[-200:]}')
            continue
        cm['path'] = dst.as_posix(); cm['in_s'] = 0.0; cm['media_dur_s'] = round(dur, 6)
        made.append(sid)
    return made


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--project', required=True, help='the edited project: Shotcut .mlt, FilmCraft .fcproj or an .otio')
    ap.add_argument('--editor', help='fallback: the exported NAME.editor.json context sidecar')
    ap.add_argument('--out', required=True); ap.add_argument('--name')
    ap.add_argument('--plan', action='store_true'); ap.add_argument('--validate', action='store_true')
    ap.add_argument('--save-edited', action='store_true', help='also write NAME.edited.editor.json')
    ap.add_argument('--run', action='store_true', help='run render_composition.py after the import')
    ap.add_argument('--render-out', dest='render_out'); ap.add_argument('--stages', default='')
    ap.add_argument('--size', default=''); ap.add_argument('--no-720', action='store_true'); ap.add_argument('--crf', type=int, default=16)
    a = ap.parse_args()
    t0 = time.time()
    project = Path(a.project)
    if not project.exists():
        raise SystemExit(f'project not found: {project}')
    parsed = B.read_edited(project, a.editor)       # Shotcut .mlt, OpenTimelineIO .otio or FilmCraft .fcproj
    context = parsed.get('context')
    if not context and a.editor:
        context = context_from_editor_sidecar(json.loads(Path(a.editor).read_text(encoding='utf-8')))
    if not context:
        raise SystemExit('no shotcut:videolab_project context in the project (use an .mlt written by editor_export.py, or pass --editor)')
    if parsed.get('context') is None:
        parsed['context'] = context
    res = B.compose_from_editor(parsed, context)
    name = a.name or context.get('name') or project.stem
    out = Path(a.out); out.mkdir(parents=True, exist_ok=True)
    comp = res['composition']
    comp['name'] = name
    comp['scenes_file'] = f'{name}.scenes.v1.json'
    comp['clips_file'] = 'clips.json'
    comp['source_project'] = project.resolve().as_posix()

    profile = comp.get('profile') or {}
    made = materialise_stills(res, out, int(comp['fps']), int(profile.get('width', 1920)), int(profile.get('height', 1080)))
    if made:
        res['report']['stills_materialised'] = made
    missing = [{'id': sid, 'path': cm.get('path')} for sid, cm in res['clips'].items()
               if not cm.get('path') or not Path(cm['path']).exists()]
    if missing:
        res['report']['warnings'].append(f'{len(missing)} scene clip(s) point at a file that does not exist: ' +
                                         ', '.join(m['id'] for m in missing[:6]))
    res['report']['missing_clips'] = missing

    scenes_path, clips_path = out / comp['scenes_file'], out / comp['clips_file']
    comp_path, rep_path = out / 'composition.json', out / 'import.report.json'
    scenes_path.write_text(json.dumps(res['scenes_doc'], indent=1, ensure_ascii=False), encoding='utf-8')
    clips_path.write_text(json.dumps(res['clips'], indent=1, ensure_ascii=False), encoding='utf-8')
    comp_path.write_text(json.dumps(comp, indent=1, ensure_ascii=False), encoding='utf-8')
    rep_path.write_text(json.dumps(res['report'], indent=1, ensure_ascii=False), encoding='utf-8')
    if a.save_edited:
        (out / f'{name}.edited.editor.json').write_text(json.dumps(parsed, indent=1, ensure_ascii=False), encoding='utf-8')

    r = res['report']; c = r['counts']
    print(f'{name}: {c["scenes"]} scenes ({c["kept"]} kept, {c["trimmed"]} trimmed, {c["added"]} added, {c["removed"]} removed), '
          f'{c["transitions_changed"]} transition(s) changed, {c["voice_files"]} voice line(s), {c["audio_clips"]} audio clip(s), '
          f'{r["total_s"]:.2f} s @ {r["fps"]} fps')
    if r['scenes']['removed']:
        print('  removed   ', ', '.join(r['scenes']['removed']))
    if r['scenes']['added']:
        print('  added     ', ', '.join(r['scenes']['added']))
    if r['scenes']['reordered']:
        print('  reordered')
    for t in r['scenes']['trimmed']:
        print(f"  trimmed   {t['id']}: {t['old_s']}s -> {t['new_s']}s")
    for t in r['transitions']['changed']:
        print(f"  transition {t['from']} -> {t['to']}: {t['old'].get('type')} {t['old'].get('length_s')}s -> "
              f"{t['new'].get('type')} {t['new'].get('length_s')}s")
    for v in r['voice']['moved']:
        print(f"  voice     {v['id']}: {v['field']} {v['old']} -> {v['new']}")
    if r['voice']['removed']:
        print('  voice off ', ', '.join(r['voice']['removed']))
    if r['gaps_closed_s']:
        print(f"  gaps closed: {r['gaps_closed_s']} s")
    for w in r['warnings']:
        print('  warn', w)
    print(f'wrote {scenes_path}')
    print(f'wrote {clips_path}')
    print(f'wrote {comp_path}')
    print(f'wrote {rep_path}')
    timeline_path = out / 'timeline.json'
    if a.validate or a.plan:
        E, W = V.validate(res['scenes_doc'])
        print(f'validate: {len(E)} error(s), {len(W)} warning(s)')
        for e in E[:10]:
            print('  ERROR', e)
        for w in W[:6]:
            print('  warn ', w)
        if E:
            raise SystemExit(1)
    if a.plan:
        cmd = [sys.executable, '-I', str(HERE / 'plan_timeline.py'), str(scenes_path), '--clips', str(clips_path),
               '--out', str(timeline_path), '--fps', str(comp['fps'])]
        rr = sp.run(cmd, capture_output=True, text=True)
        print((rr.stdout or '').strip() or (rr.stderr or '')[-800:])
        if rr.returncode:
            raise SystemExit('plan_timeline failed')
    if a.run:
        render_out = a.render_out or str(out / 'render')
        cmd = [sys.executable, '-I', str(HERE / 'render_composition.py'), '--composition', str(comp_path),
               '--out', render_out, '--name', name, '--crf', str(a.crf)]
        if a.stages:
            cmd += ['--stages', a.stages]
        if a.size:
            cmd += ['--size', a.size]
        if a.no_720:
            cmd += ['--no-720']
        print('running render_composition.py ->', render_out)
        rr = sp.run(cmd)
        if rr.returncode:
            raise SystemExit('render_composition failed')
    print(f'MEASURE {{"label": "editor-import", "wall_s": {time.time() - t0:.2f}}}')


if __name__ == '__main__':
    main()
