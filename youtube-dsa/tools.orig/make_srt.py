"""Write a YouTube caption file (.srt) from the narration timing.
Run: python tools/make_srt.py 01   ->  captions/ep01.srt"""
import os, sys, json
KIT = os.environ.get('DSA_KIT', os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
WORK = os.environ.get('DSA_WORK', os.path.join(KIT, 'work'))
ep = sys.argv[1]
T = json.load(open(os.path.join(WORK, 'audio', f'timing_ep{ep}.json')))
def ts(t):
    ms = int(round(t * 1000)); h, ms = divmod(ms, 3600000); m, ms = divmod(ms, 60000); s, ms = divmod(ms, 1000)
    return f'{h:02}:{m:02}:{s:02},{ms:03}'
os.makedirs(os.path.join(KIT, 'captions'), exist_ok=True)
out = os.path.join(KIT, 'captions', f'ep{ep}.srt')
with open(out, 'w', encoding='utf-8') as f:
    for i, s in enumerate(T['sentences'], 1):
        f.write(f"{i}\n{ts(s['start'])} --> {ts(s['end'] + 0.15)}\n{s['show']}\n\n")
print(len(T['sentences']), 'captions written to', os.path.relpath(out))
