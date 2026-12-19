"""Automated Shotcut edit test on the exported character reel: programmatic edits in the .mlt, then editor_import.py.

Edits (on a copy char_reel.mlt -> auto_edit.mlt):
  1. trim V1 clip #2 (c03_girl_orbit): 180 frames -> 150 frames (5.0 s)
  2. split V1 clip #4 (c05_monkey_orbit) into two 90-frame halves (c05_monkey_orbit + _2)
  3. delete V1 clip #6 (c07_girl_close) from the timeline
  4. rewrite the 'whip' transition marker (m after c08_animejs) to 'transition dissolve 0.6s'
Then: python -I <38507>/tools/editor_import.py --project auto_edit.mlt --out auto_vl --plan --validate --save-edited
"""
import json
import subprocess
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

ST = Path(r'C:\Users\user\.cline\worktrees\38507\video-lab\studio')
sys.path.insert(0, str(ST / 'tools'))
import editor_bridge as B  # noqa: E402

D = Path(r'D:\video-studio-out\round6\shotcut')
FPS = 30
xml = (D / 'char_reel.mlt').read_text(encoding='utf-8')
root = ET.fromstring(xml)


def playlist_by_name(root, name):
    for pl in root.findall('playlist'):
        nm = pl.find("property[@name='shotcut:name']")
        if nm is not None and nm.text == name:
            return pl
    raise SystemExit('no playlist ' + name)


pl = playlist_by_name(root, 'V1')
entries = pl.findall('entry')
assert len(entries) == 10, len(entries)

# 1. trim entry 2
e = entries[2]
i_f, o_f = B.parse_time(e.attrib['in'], FPS), B.parse_time(e.attrib['out'], FPS)
print('entry2 frames:', i_f, o_f, 'dur', o_f - i_f + 1)
e.set('out', B.time_clock(i_f + 149, FPS))

# 2. split entry 4 into two 90-frame halves
e = entries[4]
i_f, o_f = B.parse_time(e.attrib['in'], FPS), B.parse_time(e.attrib['out'], FPS)
mid = i_f + 89
e2 = ET.Element('entry', {'producer': e.attrib['producer'], 'in': B.time_clock(mid + 1, FPS), 'out': B.time_clock(o_f, FPS)})
e.set('out', B.time_clock(mid, FPS))
pl.insert(list(pl).index(e) + 1, e2)

# 3. delete entry 6
pl.remove(entries[6])

# 4. marker text: whip -> dissolve 0.6s
mk = root.find(".//properties[@name='shotcut:markers']")
assert mk is not None
changed = 0
for m in mk.findall('properties'):
    t = m.find("property[@name='text']")
    if t is not None and t.text and t.text.startswith('transition whip'):
        print('marker before:', t.text)
        t.text = 'transition dissolve 0.6s'
        changed += 1
assert changed == 1, changed

out_mlt = D / 'auto_edit.mlt'
out_mlt.write_bytes(ET.tostring(root, encoding='utf-8', xml_declaration=True))

py = sys.executable
r = subprocess.run([py, '-I', str(ST / 'tools/editor_import.py'), '--project', str(out_mlt),
                    '--out', str(D / 'auto_vl'), '--plan', '--validate', '--save-edited'],
                   capture_output=True, text=True, encoding='utf-8', errors='replace')
print((r.stdout or '')[-1200:])
print((r.stderr or '')[-600:])
rep = json.loads((D / 'auto_vl' / 'import.report.json').read_text(encoding='utf-8'))
res = {
    'rc': r.returncode,
    'kept': rep['scenes']['kept'],
    'trimmed': rep['scenes']['trimmed'],
    'added': rep['scenes']['added'],
    'removed': rep['scenes']['removed'],
    'transitions_changed': rep['transitions']['changed'],
    'counts': rep['counts'],
    'total_s': rep.get('total_s'),
    'warnings': rep.get('warnings'),
    'validate_rc': None,
}
# validate output from --validate is in stdout; rerun explicit check
v = subprocess.run([py, '-I', str(ST / 'tools/validate_scenes.py'), str(D / 'auto_vl' / 'character_reel.scenes.v1.json')],
                   capture_output=True, text=True, encoding='utf-8', errors='replace')
res['validate_rc'] = v.returncode
res['validate_tail'] = (v.stdout or v.stderr).strip().splitlines()[-1][:160]
(D / 'automated_edit.result.json').write_text(json.dumps(res, indent=1), encoding='utf-8')
print(json.dumps(res, indent=1))
