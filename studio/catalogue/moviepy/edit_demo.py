"""MoviePy edit-stage demo: cut three catalogue clips, cross-fade them, add a lower third and the mixed audio.

  IMAGEIO_FFMPEG_EXE=<system ffmpeg> FFMPEG_BINARY=<system ffmpeg> \
  D:/video-studio-out/venvs/moviepy/Scripts/python.exe -I catalogue/moviepy/edit_demo.py --out $STUDIO_OUT/moviepy/edit_demo.mp4

MoviePy (MIT) is a Python editing library. A clip is a function of time: get_frame(t) returns an image (a numpy array),
so cutting is changing the time range, a cross-fade is a weighted mix of two clips' frames, and a lower third is
another clip drawn on top with its own start time. It renders by asking every clip for frame t, mixing them, and
piping raw frames to ffmpeg. It is a CPU tool. Here it is used only for the edit stage; animation stays in the
method pages.
"""
import argparse, time
from moviepy import VideoFileClip, AudioFileClip, TextClip, CompositeVideoClip, concatenate_videoclips, vfx, afx

ap = argparse.ArgumentParser()
ap.add_argument('--out', required=True); ap.add_argument('--threads', type=int, default=2)
a = ap.parse_args()
t0 = time.time()
X = 0.5                                                     # cross-fade length, seconds
cuts = [('catalogue/finn-kurzgesagt/finn-kurzgesagt.mp4', 0.0, 3.2),   # (file, in, out)
        ('catalogue/roughjs/roughjs.mp4', 4.4, 8.0),
        ('catalogue/katex/katex.mp4', 5.4, 9.0)]
clips = []
for i, (f, tin, tout) in enumerate(cuts):
    c = VideoFileClip(f, audio=False).subclipped(tin, tout)
    clips.append(c if i == 0 else c.with_effects([vfx.CrossFadeIn(X)]))
video = concatenate_videoclips(clips, method='compose', padding=-X)   # negative padding overlaps the clips by X
D = video.duration
lower = (TextClip(font='fonts/Inter-Bold.otf', text='Episode 1 - The dictionary problem', font_size=48, color='#FFFBF2',
                  bg_color='#1B1F2A', margin=(28, 14))
         .with_position((96, 930)).with_start(0.4).with_duration(2.4)
         .with_effects([vfx.CrossFadeIn(0.25), vfx.CrossFadeOut(0.25)]))
audio = AudioFileClip('catalogue/audio-mix/hook_mix.wav').subclipped(0, D).with_effects([afx.AudioFadeIn(0.2), afx.AudioFadeOut(0.8)])
final = CompositeVideoClip([video, lower], size=(1920, 1080)).with_audio(audio)
t1 = time.time()
final.write_videofile(a.out, fps=30, codec='libx264', audio_codec='aac', preset='medium', threads=a.threads, logger=None)
print(f'RESULT {{"out": "{a.out}", "seconds": {D:.2f}, "frames": {round(D * 30)}, "setup_s": {t1 - t0:.1f}, "render_s": {time.time() - t1:.1f}, "per_frame": {(time.time() - t1) / (D * 30):.3f}}}')
