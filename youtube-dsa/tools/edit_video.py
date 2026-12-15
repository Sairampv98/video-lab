"""Assemble one episode in Blender's Video Sequence Editor and render the MP4.
Pictures (cards and 3D shots) on channel 1, music on 2, narration on 3, captions on 4.
Run: blender -b -P tools/edit_video.py -- 01 [--blend-only] [--start S --seconds N for a short test]"""
import os as _os
_HERE = _os.path.dirname(_os.path.abspath(__file__))
KIT = _os.environ.get('DSA_KIT', _os.path.dirname(_HERE))          # the youtube-dsa folder
WORK = _os.environ.get('DSA_WORK', _os.path.join(KIT, 'work'))     # in-between files
MODELS = _os.environ.get('DSA_MODELS', _os.path.join(KIT, 'models'))  # Kokoro model files
import bpy, sys, json, os
a = sys.argv[sys.argv.index('--') + 1:]
ep = a[0]; blend_only = '--blend-only' in a
t_from = float(a[a.index('--start') + 1]) if '--start' in a else 0.0
t_len = float(a[a.index('--seconds') + 1]) if '--seconds' in a else None
W = WORK; OUT = KIT
FPS = 24
V = json.load(open(f'{W}/visuals_ep{ep}.json')); T = json.load(open(f'{W}/audio/timing_ep{ep}.json'))
total = T['duration'] + 2.5
bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
sc.render.resolution_x, sc.render.resolution_y, sc.render.fps = 1920, 1080, FPS
sc.view_settings.view_transform = 'Standard'  # keep cards and shots at their true colours (the default AgX greys them)
sc.frame_start = 1; sc.frame_end = int(total * FPS)
se = sc.sequence_editor_create(); S = se.strips
F = lambda t: int(round(t * FPS)) + 1

def zoom(strip, f0, f1, s0=1.0, s1=1.04):
    tr = strip.transform; b = tr.scale_x  # keep the scale that 'fit' chose, zoom on top of it
    s0, s1 = s0 * b, s1 * b
    tr.scale_x = tr.scale_y = s0; tr.keyframe_insert('scale_x', frame=f0); tr.keyframe_insert('scale_y', frame=f0)
    tr.scale_x = tr.scale_y = s1; tr.keyframe_insert('scale_x', frame=f1); tr.keyframe_insert('scale_y', frame=f1)

vis = V['visuals']; vis[0]['t'] = 0.0
for i, v in enumerate(vis):
    t0 = v['t']; t1 = vis[i + 1]['t'] if i + 1 < len(vis) else total
    f0, f1 = F(t0), F(t1)
    if f1 <= f0: continue
    if v['kind'] == 'card':
        st = S.new_image(f'card{i}', v['file'], channel=1, frame_start=f0, fit_method='FIT')
        st.frame_final_duration = f1 - f0; zoom(st, f0, f1)
    else:
        d = f"{W}/shots/ep{ep}/{v['shot']}"
        mv = S.new_movie(f'shot{i}', f'{d}/clip.mp4', channel=1, frame_start=f0, fit_method='FIT')
        n = mv.frame_final_duration
        if n >= f1 - f0: mv.frame_final_duration = f1 - f0
        else:  # the clip ends before the narration moves on: hold its last frame
            st = S.new_image(f'hold{i}', f'{d}/last.png', channel=1, frame_start=f0 + n, fit_method='FIT')
            st.frame_final_duration = f1 - f0 - n; zoom(st, f0 + n, f1, 1.0, 1.03)

mu = S.new_sound('music', f'{W}/music/music_ep{ep}.wav', channel=2, frame_start=1)
mu.frame_final_duration = sc.frame_end
for f, vol in [(1, 0.0), (F(2), 0.11), (sc.frame_end - FPS * 3, 0.11), (sc.frame_end, 0.0)]:
    mu.volume = vol; mu.keyframe_insert('volume', frame=f)
S.new_sound('voice', f'{W}/audio/voice_ep{ep}.wav', channel=3, frame_start=1)

# sound effects on channel 5 (made by tools/sa_audio.py sfx): a soft whoosh on each change of picture,
# and a chime on the sentence where the answer lands
CHIMES = {'01': ['Found it in four checks.'], '02': ['One step, just like the token.'],
          '03': ['Pop +: 2 + 12 is 14.', '5 × 4 is 20.']}
SFX = f'{W}/sfx'
if os.path.isdir(SFX):
    def fx(name, t, vol):
        st = S.new_sound(f'{name}{F(t)}', f'{SFX}/{name}.wav', channel=5, frame_start=F(t)); st.volume = vol
    for i, v in enumerate(vis):
        if i and v['t'] > 1.0: fx('whoosh', max(0.0, v['t'] - 0.15), 0.18)
    for s in T['sentences']:
        if s['show'] in CHIMES.get(ep, []): fx('chime', s['end'] - 0.2, 0.30)

for k, s in enumerate(T['sentences']):
    f0, f1 = F(s['start']), F(s['end']) + 4
    txt = S.new_effect(name=f'cap{k}', type='TEXT', channel=4, frame_start=f0, length=max(1, f1 - f0))
    txt.frame_final_duration = max(1, f1 - f0)
    txt.text = s['show']; txt.font_size = 46; txt.color = (1, 1, 1, 1)
    txt.use_box = True; txt.box_color = (0.06, 0.15, 0.14, 0.82); txt.box_margin = 0.012; txt.box_roundness = 0.4
    txt.location = (0.5, 0.06); txt.anchor_x = 'CENTER'; txt.anchor_y = 'BOTTOM'; txt.alignment_x = 'CENTER'; txt.wrap_width = 0.8
    font = os.path.join(KIT, 'fonts', 'Inter-SemiBold.otf')
    txt.font = bpy.data.fonts.load(font, check_existing=True)

r = sc.render
r.image_settings.media_type = 'VIDEO' if hasattr(r.image_settings, 'media_type') else None
r.image_settings.file_format = 'FFMPEG'
r.ffmpeg.format = 'MPEG4'; r.ffmpeg.codec = 'H264'; r.ffmpeg.constant_rate_factor = 'HIGH'; r.ffmpeg.ffmpeg_preset = 'GOOD'
r.ffmpeg.audio_codec = 'AAC'; r.ffmpeg.audio_bitrate = 192; r.ffmpeg.audio_channels = 'STEREO'; r.ffmpeg.audio_mixrate = 48000
os.makedirs(f'{OUT}/videos', exist_ok=True); os.makedirs(f'{OUT}/blender', exist_ok=True)
names = {'01': 'ep01_binary_search', '02': 'ep02_hash_table', '03': 'ep03_stack'}
bpy.ops.wm.save_as_mainfile(filepath=f'{OUT}/blender/edit_{names[ep]}.blend')
if t_len:
    sc.frame_start = F(t_from); sc.frame_end = F(t_from + t_len); r.filepath = f'{W}/test/edit_test_ep{ep}.mp4'
else:
    r.filepath = f'{OUT}/videos/{names[ep]}.mp4'
if not blend_only:
    bpy.ops.render.render(animation=True)
print('EDIT DONE', ep, r.filepath)
