"""Split an episode script (markdown export) into beats, directions and spoken sentences."""
import re, json, sys, html

def clean(t):
    t = html.unescape(t)
    t = t.replace('\\_', '_').replace('\\]', ']').replace('\\[', '[').replace('\\*','*')
    t = re.sub(r'\*\*(.+?)\*\*', r'\1', t)
    t = re.sub(r'\[([^\]]+)\]\([^)]+\)', r'\1', t)
    return t

SAY = [  # spoken forms for symbols in inline code
    (r'`low <= high`', 'low is less than or equal to high'),
    (r'`low < high`', 'low is less than high'),
    (r'`<`', 'less than'),
    (r'`low = mid`', 'low equals mid'),
    (r'`low \+ \(high - low\) // 2`', 'low plus half the gap between high and low'),
    (r'`\(low \+ high\) // 2`', 'low plus high, divided by two'),
    (r'`low \+ high`', 'low plus high'),
    (r'`git bisect`', 'git bisect'),
    (r'`mid`', 'mid'),
]
def speakable(t):
    for a, b in SAY:
        t = re.sub(a, b, t)
    t = re.sub(r'`([^`]+)`', r'\1', t)
    t = re.sub(r'\s+', ' ', t).strip()
    return t

SPEECH = [
    (r'^Now \(2 \+ 3\) × 4:', 'Now, bracket, 2 plus 3, close bracket, times 4.'),
    (r'^Read \(\.$', 'Read the opening bracket.'), (r'^Read \)\.$', 'Read the closing bracket.'),
    (r'Operators: \(, \+\.', 'Operators: opening bracket, plus.'),
    (r'314-159-2652', '3 1 4, 1 5 9, 2 6 5 2'), (r'45487', '4 5 4 8 7'),
    (r'h \* 31', 'h times 31'), (r'O\(1\)', 'O of 1'), (r'yes/no', 'yes or no'),
    (r'std::stack', 'standard stack'), (r'unordered_map', 'unordered map'), (r'C\+\+', 'C plus plus'),
    (r'in ep03_stack\.py', 'in the episode 3 code file'), (r'Z4', 'Z 4'),
    (r'×', ' times '), (r'÷', ' divided by '), (r'\+', ' plus '), (r' = ', ' equals '),
    (r'Inakibit-Anu', 'Inakibit Anu'),
    (r'\bSAI\b','Sai'),(r'\bISA\b','Isa'),(r'\bRAVI\b','Ravi'),(r'\bANU\b','Anu'),(r'\bMEERA\b','Meera'),(r'\bDEV\b','Dev'),(r'\bASHA\b','Asha'),
]
def to_speech(t):
    for a, b in SPEECH:
        t = re.sub(a, b, t)
    return re.sub(r'\s+', ' ', t).strip()

def sentences(p):
    parts = re.split(r'(?<=[.!?])\s+(?=[A-Z0-9"“(])', p)
    return [s.strip() for s in parts if s.strip()]

def parse(md):
    body = md.split('## Script', 1)[1].split('## Shot list', 1)[0]
    beats = []; cur = None; seg = None; in_code = False; code = []
    for raw in body.split('\n'):
        line = raw.rstrip()
        if line.startswith('```'):
            if in_code:
                cur['segments'][-1]['code'] = '\n'.join(code); code = []
            in_code = not in_code; continue
        if in_code: code.append(line); continue
        if line.startswith('### '):
            m = re.match(r'### (\d+)\. (.+?) \((.+)\)', line)
            cur = {'n': int(m.group(1)), 'title': m.group(2), 'time': m.group(3), 'segments': []}
            beats.append(cur); seg = None; continue
        if not line.strip() or cur is None: continue
        c = clean(line)
        if c.startswith('[') and c.endswith(']'):
            seg = {'direction': c[1:-1].strip(), 'paras': []}; cur['segments'].append(seg); continue
        if seg is None:
            seg = {'direction': None, 'paras': []}; cur['segments'].append(seg)
        c = re.sub(r'^\s*(\d+\.|-)\s+', '', c)
        c = re.sub(r'\s*\[Show this on screen:([^\]]*)\]', '', c)
        disp = re.sub(r'`([^`]+)`', r'\1', c)
        sents = []
        for s in sentences(c):
            sents.append({'show': re.sub(r'`([^`]+)`', r'\1', s), 'say': to_speech(speakable(s))})
        seg['paras'].append({'text': disp, 'sentences': sents})
    return beats

if __name__ == '__main__':
    md = open(sys.argv[1]).read()
    beats = parse(md)
    json.dump(beats, open(sys.argv[2], 'w'), indent=1, ensure_ascii=False)
    n = sum(len(p) for b in beats for g in b['segments'] for p in [g.get('sentences', [])])
    print(f'{len(beats)} beats written to {sys.argv[2]}')
