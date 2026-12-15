import os as _os
_HERE = _os.path.dirname(_os.path.abspath(__file__))
KIT = _os.environ.get('DSA_KIT', _os.path.dirname(_HERE))          # the youtube-dsa folder
WORK = _os.environ.get('DSA_WORK', _os.path.join(KIT, 'work'))     # in-between files
MODELS = _os.environ.get('DSA_MODELS', _os.path.join(KIT, 'models'))  # Kokoro model files
import json, math
from PIL import Image, ImageDraw
from cards import *
O = WORK + '/cards/'; _os.makedirs(O, exist_ok=True)
def code_of(ep):
    for bt in json.load(open(f'{WORK}/beats_ep{ep}.json')):
        for sg in bt['segments']:
            if sg.get('code'): return sg['code']

# ---------- Episode 1 ----------
def jump_by_ten(path):
    im, d = canvas(); heading(d, 'Attempt two: jump ten at a time', 'Then step back one at a time')
    n, bw, x0, y = 30, 52, 150, 560
    for i in range(n):
        x = x0 + i * bw
        fill = PALE if i <= 23 else BG
        d.rectangle((x, y, x + bw - 8, y + 70), fill=(255, 236, 205) if i == 23 else fill, outline=INK, width=3)
    for k in range(3):
        xa = x0 + k * 10 * bw + 22; xb = x0 + (k + 1) * 10 * bw + 22
        if k == 2: xb = x0 + 29 * bw + 22
        d.arc((xa, y - 170, xb, y + 60), 200, 340, fill=TEAL, width=7)
    for k in range(6):
        xa = x0 + (29 - k) * bw + 22
        d.arc((xa - bw, y + 80, xa, y + 160), 20, 160, fill=ORANGE, width=5)
    d.text((x0 + 23 * bw - 40, y + 190), 'found it', font=font(40, 'Bold'), fill=ORANGE)
    d.text((x0, y + 300), '1,000 pages: about 100 jumps plus 10 steps back', font=font(48, 'SemiBold'), fill=INK)
    im.save(path)

jump_by_ten(O + 'ep01_jump_ten.png')
lines(O + 'ep01_halving.png', 'Keep halving', [
    ('100 → 50 → 25 → 13 → 7 → 4 → 2 → 1', TEAL), ('7 questions, and you always win', INK),
    ('200 numbers → 8 questions', INK), ('1,000 → about 10', INK), ('1,000,000 → about 20', INK), ('1,000,000,000 → about 30', ORANGE)],
    sub='Each yes/no answer can rule out at most half', size=54)
title(O + 'ep01_title.png', 'BINARY SEARCH', '"Binary" because every step splits the problem in two')
timeline(O + 'ep01_timeline.png', 'Simple idea, hard to get right', [
    ('c. 200 BCE', 'Sorted Babylonian\ntable of reciprocals'), ('1946', 'Mauchly, Moore School\nLectures'),
    ('1960', 'Lehmer: works for\nany length'), ('1962', 'Bottenbruch, ALGOL 60:\none comparison a step'),
    ('Bentley', 'About 90% of pros\ngot it wrong'), ('2006', 'Java library bug\nreported')])
src1 = code_of('01')
code(O + 'ep01_code.png', 'binary_search in Python', src1, note='The same loop works in Java, C, Rust, Zig or TypeScript')
code(O + 'ep01_code_cond.png', 'Detail 1: the loop condition', src1, hl=[3], note='low <= high, not low < high: a one-item range still gets checked')
code(O + 'ep01_code_step.png', 'Detail 2: plus one, minus one', src1, hl=[8, 10], note='Move past mid, or the range can stop shrinking')
code(O + 'ep01_code_mid.png', 'Detail 3: the middle', src1, hl=[4], note='(low + high) // 2 can overflow in Java or C. That was the 2006 bug.')
table(O + 'ep01_complexity.png', 'Double the data, add one step', [
    ['Items (n)', 'Steps (about log n)'], ['1,000', '10'], ['1,000,000', '20'], ['1,000,000,000', '30']],
    sub='Costs: the list must be sorted, and you must jump to the middle', col_w=[700, 700], size=56)
end_card(O + 'ep01_end.png', 'Next time', 'The coat check problem')

# ---------- Episode 2 ----------
def bag_pile(path):
    im, d = canvas(); heading(d, 'Attempt one: one big pile', 'Someone says "Sai", and you dig')
    import random; random.seed(3)
    for i in range(140):
        x = 960 + random.gauss(0, 330); y = max(470, 850 - abs(random.gauss(0, 1)) * 170 - random.random() * 120)
        c = random.choice([TEAL, ORANGE, (120, 90, 160), (70, 120, 190), (180, 70, 70), (90, 150, 80)])
        d.rounded_rectangle((x - 34, y - 26, x + 34, y + 26), 10, fill=c, outline=INK, width=2)
        d.arc((x - 16, y - 44, x + 16, y - 14), 180, 360, fill=INK, width=4)
    d.text((160, 300), "Up to 500 checks for one guest", font=font(56, 'Bold'), fill=RED)
    im.save(path)
bag_pile(O + 'ep02_pile.png')
lines(O + 'ep02_billion.png', 'Use the phone number as the hook?', [
    ('Phone numbers have 10 digits', INK), ('10,000,000,000 hooks', ORANGE), ('for about 500 bags', INK)], size=78, start_y=330)
def letters(path):
    im, d = canvas(); heading(d, 'One hook per first letter', 'Some hooks overflow, others sit empty')
    import string
    counts = {'S': 9, 'A': 6, 'R': 5, 'M': 5, 'P': 6, 'K': 5, 'D': 4, 'N': 4, 'V': 4, 'G': 3, 'B': 3, 'H': 2, 'J': 2, 'L': 2, 'T': 3, 'I': 2, 'U': 1, 'Y': 1, 'C': 2, 'E': 1, 'F': 1, 'O': 1, 'W': 1}
    x0, base = 150, 930
    for i, ch in enumerate(string.ascii_uppercase):
        x = x0 + i * 63; c = counts.get(ch, 0)
        for k in range(c):
            col = RED if ch == 'S' else TEAL
            d.rounded_rectangle((x, base - 60 - k * 52, x + 48, base - 18 - k * 52), 8, fill=col)
        d.text((x + 10, base), ch, font=font(40, 'Bold'), fill=RED if ch in 'SX' else INK)
    d.text((x0 + 18 * 63 - 60, base - 560), 'S: overloaded', font=font(40, 'Bold'), fill=RED)
    d.text((x0 + 23 * 63 - 70, base - 330), 'X: empty', font=font(40, 'Bold'), fill=RED)
    im.save(path)
letters(O + 'ep02_letters.png')
table(O + 'ep02_sums.png', 'Add the letters, keep the last digit', [
    ['Name', 'Letter sum', 'Hook'], ['SAI', '19 + 1 + 9 = 29', '9'], ['RAVI', '18 + 1 + 22 + 9 = 50', '0'],
    ['ANU', '1 + 14 + 21 = 36', '6'], ['MEERA', '13 + 5 + 5 + 18 + 1 = 42', '2'], ['DEV', '4 + 5 + 22 = 31', '1']],
    col_w=[380, 900, 300], highlight_last=True, size=48)
title(O + 'ep02_title.png', 'HASH TABLE', 'A recipe turns a key into a place')
lines(O + 'ep02_memo.png', 'Early 1953, IBM', [
    ('Hans Peter Luhn writes an internal memo', INK), ('Put items into numbered "buckets"', TEAL),
    ('Items that share a bucket go in a chain', TEAL)], size=58, start_y=330)
table(O + 'ep02_luhn.png', "Luhn's example", [
    ['Step', 'Result'], ['Phone number', '314-159-2652'], ['Split into pairs', '31 41 59 26 52'],
    ['Add each pair', '4  5  14  8  7'], ['Bucket', '45487']], col_w=[700, 800], highlight_last=True, size=52)
lines(O + 'ep02_people.png', 'Found more than once', [
    ('IBM 701 assembler team: Amdahl, Boehme (McGraw),', INK), ('Rochester and Samuel', INK),
    ('Dec 1956: Arnold Dumey, first in a journal', TEAL), ('1957: Andrey Ershov, independently, USSR', TEAL),
    ('"Hashing" in print: late 1960s', ORANGE)], size=50, start_y=300)
src2 = code_of('02')
c2 = '\n'.join(src2.split('\n')[:9])
code(O + 'ep02_code_hook.png', 'The recipe: _hook', c2, hl=[8], note='h * 31 mixes in each letter\'s position: SAI → 0, ISA → 4')
code(O + 'ep02_code_size.png', 'Why 11 hooks, not 10', c2, hl=[2], note='31 leaves remainder 1 when divided by 10. A prime size avoids that.')
lines(O + 'ep02_builtin.png', 'You rarely write this yourself', [
    ('Python: dict', TEAL), ('Java: HashMap', TEAL), ('C++: unordered_map', TEAL), ('Rust: HashMap', TEAL)],
    sub='All hash tables underneath, with better recipes', size=60, start_y=320)
lines(O + 'ep02_load.png', 'load = bags ÷ hooks', [
    ('Spread evenly, enough hooks: O(1)', TEAL), ('Bad recipe or too few hooks: back to a pile', RED),
    ('Real tables grow when the load gets high', INK), ('The price: no alphabetical order', ORANGE)], size=56, start_y=300)
end_card(O + 'ep02_end.png', 'Next time', 'The calculator that reads left to right')

# ---------- Episode 3 ----------
def calculators(path):
    im, d = canvas(); heading(d, 'Same keys, two answers', 'Two, plus, three, times, four')
    for k, (x, val, lab) in enumerate([(420, '20', 'basic'), (1120, '14', 'scientific')]):
        d.rounded_rectangle((x, 300, x + 380, 900), 40, fill=(60, 60, 64))
        d.rounded_rectangle((x + 30, 340, x + 350, 470), 18, fill=(210, 225, 200))
        f = font(96, 'Bold'); w = d.textlength(val, font=f); d.text((x + 330 - w, 352), val, font=f, fill=INK)
        for r in range(4):
            for c in range(4):
                bx = x + 30 + c * 82; by = 500 + r * 95
                d.rounded_rectangle((bx, by, bx + 66, by + 76), 14, fill=ORANGE if c == 3 else (110, 110, 116))
        d.text((x + 120, 920), lab, font=font(44, 'SemiBold'), fill=SOFT)
    im.save(path)
calculators(O + 'ep03_calcs.png')
lines(O + 'ep03_naive.png', 'Doing it as you read', [('2 + 3 = 5', INK, True), ('5 × 4 = 20', INK, True), ('Right answer: 14', TEAL)], size=96, start_y=320, gap=1.4)
def circle_times(path):
    im, d = canvas(); heading(d, 'Find the strongest operator first', 'Then rewrite, and look again')
    f = font(150, 'Bold'); s = '2 + 3 × 4'; x = (W - d.textlength(s, font=f)) / 2; y = 380
    d.text((x, y), s, font=f, fill=INK)
    xt = x + d.textlength('2 + 3 ', font=f); wt = d.textlength('×', font=f)
    d.ellipse((xt - 40, y - 10, xt + wt + 40, y + 190), outline=RED, width=8)
    center(d, 680, '2 + 12   →   14', font(110, 'Bold'), TEAL)
    center(d, 880, 'Scanning again and again is slow', font(46, 'SemiBold'), SOFT)
    im.save(path)
circle_times(O + 'ep03_circle.png')
def waiting(path):
    im, d = canvas(); heading(d, 'Back to arithmetic', 'The + has to wait for the ×')
    f = font(150, 'Bold'); center(d, 360, '2 + 3 × 4', f, INK)
    center(d, 640, 'Set the 2 and the + aside, on top of each other', font(52, 'SemiBold'), TEAL)
    im.save(path)
waiting(O + 'ep03_wait.png')
title(O + 'ep03_title.png', 'STACK', 'Push puts on top. Pop takes off the top.')
timeline(O + 'ep03_timeline.png', 'Last in, first out', [
    ('1945', 'Zuse Z4: a\ntwo-level version'), ('1946', 'Turing: bury\nand unbury'), ('1954', 'Hamblin works on\nit independently'),
    ('1955', 'Bauer and Samelson:\nthe "cellar"'), ('1957', 'Patent filed\n30 March'), ('1988', 'Bauer: IEEE Computer\nPioneer Award')])
src3 = code_of('03')
code(O + 'ep03_code.png', 'brackets_ok in Python', src3, hl=[6, 8], note='append pushes, pop pops from the end')
lines(O + 'ep03_builtin.png', 'A stack in every language', [('Python: list (append, pop)', TEAL), ('Java: ArrayDeque', TEAL), ('C++: std::stack', TEAL), ('Rust, Zig: a growable array', TEAL)],
      sub='The full two-stack calculator is about 25 lines, in ep03_stack.py', size=60, start_y=320)
lines(O + 'ep03_cost.png', 'Push and pop: O(1)', [('Each symbol goes on once and comes off once', TEAL), ('One pass, left to right', TEAL), ('The catch: you only see the top', ORANGE)], size=60, start_y=330)
lines(O + 'ep03_everywhere.png', 'Once you see it, it\'s everywhere', [('Ctrl+Z: undo the latest change first', INK), ('Back button: the latest page first', INK), ('Function calls: "stack overflow"', RED)], size=60, start_y=330)
end_card(O + 'ep03_end.png', 'Next time', 'The railway ticket counter')
print('cards done')
