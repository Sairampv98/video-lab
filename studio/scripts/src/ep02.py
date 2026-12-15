# Episode 2 source for tools/script_build.py. Facts and sources follow the owner's script (video-sample, 14 Dec 2026).
# Hash values checked in Python on 15 Dec 2026: letter sums SAI 29, RAVI 50, ANU 36, MEERA 42, DEV 31, ASHA 29;
# h = (h*31 + ord(c)) % 11 gives SAI 0 and ISA 4; with % 10 both give 1 (they collide).
# Camera keys: 3D in Blender world coordinates (Z up) like shots_ep02.json; 2D as [cx, cy, zoom] on the 1920x1080 page.

EPISODE = {
    'title': 'Episode 2: The coat check problem (hash tables)',
    'logline': 'The viewer stands behind a wedding bag counter, turns any name into a hook number, meets the unavoidable '
               'collision, and arrives at the hash table.',
    'facts': {
        'First principle': 'If the key itself can be turned into a location, you can go straight there with no searching. '
                           'With more possible keys than locations, two keys must sometimes share one (pigeonhole), so a plan for collisions is required.',
        'Reveals': 'Hash functions and hash tables, with chaining and linear probing',
        '3D file': 'ep02_hash_table.glb (Counter, HookRack with Hook_0..10, Bag_SAI/RAVI/ANU/MEERA/DEV/ASHA/ISA, HashMachine)',
        'Shots file': 'shots_ep02.json (existing camera framings reused; new shots listed per scene)',
        'Hands off to': 'Episode 3: a calculator that reads left to right and must remember things for later',
    },
    'sources': [
        'Hash table, Wikipedia: Luhn January 1953 IBM memo with chaining; Amdahl, McGraw, Rochester and Samuel on the IBM 701 assembler; Amdahl credited with open addressing and linear probing; Ershov independent; Dumey first published.',
        'Knuth, TAOCP vol. 3, history of hashing: Dumey, Computers and Automation, December 1956, divide by a prime; Ershov 1957; "hashing" in print only in the late 1960s.',
        'IEEE Spectrum, Hans Peter Luhn and the birth of the hashing algorithm: buckets and the 314-159-2652 example.',
        'Honesty: the VO says "early 1953" (sources differ on the month) and "around the same time" for the IBM 701 team; nobody knows who chose the word "hash".',
    ],
}

MUSIC = {
    'C1': {'mood': 'festive, bustling', 'bpm': 108, 'prompt': 'light festive underscore with tabla groove, plucked sitar-like strings and hand claps, 108 BPM, E major, celebratory but soft, no vocals'},
    'C2': {'mood': 'puzzle, playful', 'bpm': 100, 'prompt': 'playful puzzle music, pizzicato strings and marimba, soft woodblock, 100 BPM, G major, curious, no vocals'},
    'C3': {'mood': 'mechanical, clever', 'bpm': 112, 'prompt': 'clockwork underscore, ticking percussion, celesta and muted synth plucks, 112 BPM, C major, clever and light, no vocals'},
    'C4': {'mood': 'reveal, warm', 'bpm': 84, 'prompt': 'warm cinematic reveal, strings and piano swell, soft timpani, 84 BPM, D major, uplifting, no vocals'},
    'C5': {'mood': '1950s office history', 'bpm': 88, 'prompt': 'mid-century documentary underscore, vibraphone, upright bass and brushed drums, 88 BPM, B-flat major, gentle jazz, no vocals'},
    'C6': {'mood': 'focused, calm', 'bpm': 96, 'prompt': 'focused lo-fi study beat, soft kick and rimshot, mellow electric piano chords, 96 BPM, F major, no vocals, unobtrusive'},
    'C7': {'mood': 'hopeful outro', 'bpm': 104, 'prompt': 'bright hopeful outro, plucked acoustic guitar and glockenspiel, light claps, 104 BPM, G major, no vocals'},
}

W = 'wedding'
SCENES = [
    S('e02-01', 'Cold open: one step, not twenty',
      """Last time we found anything in a sorted list of a million items in about twenty steps. Today we find things in one
      step. Not twenty. One. And we get there by standing behind the bag counter at a very busy wedding.""",
      ['20 steps → 1 step'], [('Counter, HookRack, Bags (queue arriving)', 'Godot M01')],
      'Warm hall: marigold garland bokeh (out-of-focus emissive spheres) behind the counter', W,
      'Counter low in frame, hook rack behind it; guests implied by bags sliding in from frame left',
      [(0, [-6, -16, 3.5], [0, -1, 1.8], 35, 'in_out_sine'), (14, [0, -14, 4.6], [0.5, -1, 2.0], 35, 'in_out_sine')],
      'M02', 'C1', [('hall ambience', 0.0, 'crowd_murmur'), ('bag on counter', 6.0, 'slide_wood')],
      'Bokeh lights from emissive spheres + Godot DOF; Natron warm grade, glow 0.25, vignette 8 percent',
      ('cut', 0.0), False, hold=2.5),

    S('e02-02', 'Title: The coat check problem',
      """Episode two. The coat check problem.""",
      ['The coat check problem', 'DSA from first principles · 2'], [('Hook rack, slow push', 'Godot M01')],
      'Same hall, exposure down 0.3 stops', W, 'Title on the lower third line over the out-of-focus rack',
      [(0, [0, -14, 4.6], [0.5, -1, 2.0], 35, 'linear'), (4.5, [0.3, -12.8, 4.3], [0.5, -1, 2.0], 35, 'linear')],
      'M02', 'C1', [('title hit', 0.2, 'hit_soft')], 'RiseLine title (M12 overlay, alpha); light leak',
      ('dip through paper colour', 0.5), False, hold=3.5),

    S('e02-03', 'The real problem: names, not tokens',
      """Five hundred guests. Every one of them hands you a bag on the way in, and at the end of the night they want it
      back, right now. A normal counter cheats. It gives you a token with a number, and the number is the hook. Token 37
      means hook 37. You do not search at all; you walk straight to it. Remember that, because it is the whole secret.
      But tonight the tokens ran out. Guests just tell you their name. That is the real problem. A computer is asked all
      day: what is stored under this name, this email, this word?""",
      ['token 37 → hook 37', 'no tokens tonight', 'name → ?'],
      [('Token (paper tag) and Hook_*', 'Godot M01'), ('Bags', 'Godot M01')],
      'Hall set', W, 'Close on a token at left; whip to hook 37 at right; then the token burns away to a question mark',
      [(0, [-2, -5, 2.4], [-1, 0, 1.6], 50, 'in_out_sine'), (14, [1.5, -5, 2.6], [1.5, 0, 2.2], 50, 'in_out_cubic'),
       (26, [0, -12, 4.2], [0.5, -1, 2.0], 35, 'in_out_cubic')],
      'M01', 'C2', [('token', 6.0, 'paper_tag'), ('walk to hook', 14.0, 'whoosh_fast'), ('hang', 15.5, 'hook_clink')],
      'Token number matches the hook number with a shared amber glow; token dissolves (alpha erode) when the tokens run out',
      ('cut', 0.0), False, hold=2.0),

    S('e02-04', 'Attempts one and two: a pile, then sorted',
      """Attempt one: one big pile. Someone says Sai, and you dig. That is last episode's linear search: up to five hundred
      checks for one guest. Attempt two: keep the bags in alphabetical order and use binary search. Finding gets fast,
      about nine checks. But guests arrive in random order. Every new bag must be squeezed into its place, and every bag
      after it shifts along. That is a lot of moving.""",
      ['pile: up to 500 checks', 'sorted: ~9 checks', 'but every arrival shifts the rest'],
      [], 'Paper with whiteboard grain', 'paper',
      'Left half: a sketched pile; right half: a sorted shelf; arrivals push the shelf along with a wave',
      [(0, [480, 540, 1.3], [480, 540], 'ortho', 'hold'), (12, [1440, 540, 1.3], [1440, 540], 'ortho', 'in_out_cubic'),
       (24, [960, 540, 1.0], [960, 540], 'ortho', 'in_out_cubic')],
      'M15', 'C2', [('dig', 3.0, 'chalk_scribble'), ('shelf shift', 20.0, 'slide_wood')],
      'Rough.js hachure bags; the shifting wave staggers 2 frames per bag',
      ('whip pan', 0.4), False, hold=2.0),

    S('e02-05', 'Attempt three: the phone number as the hook',
      """Attempt three: copy the token trick. Ask for a phone number and use it as the hook number. Phone numbers have
      ten digits, so you would need ten billion hooks for five hundred bags. Instant, and absurd.""",
      ['10 digits → 10,000,000,000 hooks', 'for 500 bags'],
      [('HookRack instanced to a huge wall (MultiMesh)', 'Godot M01')],
      'Hall set, then empty void as the camera pulls back', W,
      'Start tight on one hook; the camera pulls back until the wall is a texture of dots',
      [(0, [0, -3, 2], [0, 0, 2], 50, 'in_out_sine'), (12, [0, -400, 120], [0, 0, 2], 24, 'in_out_cubic')],
      'M01', 'C2', [('pull back', 1.0, 'riser_short'), ('absurd', 11.0, 'buzz_wrong')],
      'Counter of hooks rolls up to 10,000,000,000 (Ola overlay); far hooks fade with distance',
      ('cut', 0.0), False, hold=2.0),

    S('e02-06', 'Attempt four: one hook per first letter',
      """Attempt four: one hook per first letter, so only twenty-six hooks. But look at a wedding in Hyderabad. Sai,
      Srinivas, Sravani, Sandeep, Swathi, all on the S hook, while X and Q hang empty. The idea is right. The spread is
      terrible.""",
      ['A to Z: 26 hooks', 'S hook: overloaded', 'X, Q: empty'],
      [], 'Flat paper', W,
      'Twenty-six hooks across the frame; bags pile under S until the hook bends',
      [(0, [960, 540, 1.0], [960, 540], 'ortho', 'hold'), (12, [1350, 600, 1.6], [1350, 600], 'ortho', 'in_out_cubic')],
      'M08', 'C2', [('bags land on S', 6.0, 'hook_clink'), ('hook bends', 12.0, 'buzz_wrong')],
      'Konva physics-like stacking (precomputed keyframes, no live physics); S hook strains with a small wobble',
      ('cut', 0.0), False, hold=2.0),

    S('e02-07', 'The machine and its three rules',
      """So here is what we actually want: a little machine that takes any name and gives back a hook number from zero to
      nine. It must follow three rules. The same name always gives the same number, or you would never find the bag again.
      The number is always one of the hooks we have. And names spread out evenly, so no hook gets crushed like the S hook.""",
      ['name → machine → hook 0..9', '1. same name, same number', '2. always a real hook', '3. spread evenly'],
      [('HashMachine (Funnel, Body, Chute, Display)', 'Godot M01')],
      'Hall set, machine on the counter in a pool of light', W,
      'Machine centre; the three rules stack as cards on the right third',
      [(0, [2.5, -6, 2.8], [0, 0, 1.6], 45, 'in_out_sine'), (24, [-1.5, -5.5, 2.6], [0, 0, 1.6], 45, 'in_out_sine')],
      'M02', 'C3', [('card in', 2.0, 'paper_tag'), ('machine whir', 4.0, 'machine_whir'), ('rule cards', 10.0, 'pop_small')],
      'Display digit flips (Label3D or digit meshes); Natron glow on the display',
      ('continuous', 0.0), True, shot=None),

    S('e02-08', 'A first recipe: add the letters',
      """Let us build one. Give each letter its place in the alphabet: A is one, B is two, up to Z, twenty-six. Add them up,
      and keep only the last digit. Sai is nineteen plus one plus nine, twenty-nine: hook nine. Ravi is fifty: hook zero.
      Anu, thirty-six: hook six. Meera, forty-two: hook two. Dev, thirty-one: hook one. When Sai comes back, you do not
      search. Add up S, A, I, get twenty-nine, walk to hook nine. The name has become its own token.""",
      ['A=1 … Z=26, add, keep last digit', 'SAI 29 → 9', 'RAVI 50 → 0', 'ANU 36 → 6', 'MEERA 42 → 2', 'DEV 31 → 1'],
      [], 'Flat paper', W,
      'Lottie hash machine left (as in catalogue/lottie-web); table builds row by row right',
      [(0, [960, 540, 1.0], [960, 540], 'ortho', 'hold'), (30, [1300, 540, 1.2], [1300, 540], 'ortho', 'in_out_cubic')],
      'M11', 'C3', [('each name in', 8.0, 'machine_whir'), ('each hook out', 10.0, 'pop_small')],
      'Letter tiles fall into the funnel; sum digits roll; last digit highlights amber',
      ('cut', 0.0), False, hold=2.0),

    S('e02-09', 'First principle: why collisions must happen',
      """Here is the first principle. If the key itself tells you the location, there is no search at all. But there is a
      catch you cannot avoid. There are far more possible names than hooks. Put eleven bags on ten hooks and at least one
      hook must hold two. Mathematicians call it the pigeonhole principle. So any recipe, however clever, will sometimes
      send two names to the same hook. We need a plan for that.""",
      ['key → location = no search', 'names ≫ hooks', '11 bags, 10 hooks → a shared hook', 'pigeonhole principle'],
      [], 'Flat paper', 'paper',
      'Ten pigeonholes in a 5x2 grid; eleven dots fly in; the eleventh must share',
      [(0, [960, 540, 1.0], [960, 540], 'ortho', 'hold'), (18, [1100, 520, 1.25], [1100, 520], 'ortho', 'in_out_cubic')],
      'M06', 'C3', [('dots fly in', 8.0, 'pop_small'), ('shared hole', 18.0, 'stamp')],
      'Manim LaggedStart of dots; the shared hole pulses high-red',
      ('cut', 0.0), False, hold=2.0),

    S('e02-10', 'The collision: Asha',
      """Then Asha arrives. A is one, S is nineteen, H is eight, A is one: twenty-nine. Hook nine. And Sai's bag is already
      there. That is a collision.""",
      ['ASHA 1+19+8+1 = 29 → 9', 'collision'],
      [('Bag_ASHA, Bag_SAI, Hook_9', 'Godot M01'), ('HashMachine display', 'Godot M01')],
      'Hall set', W, 'Machine left spits 9; camera whips to hook 9 where Sai hangs; Asha\'s bag hovers, blocked',
      [(0, [-1.5, -5.5, 2.6], [0, 0, 1.6], 45, 'in_out_sine'), (6, [3, -4.5, 2.6], [3.5, 0, 2.2], 45, 'in_out_cubic')],
      'M01', 'C3', [('machine', 2.0, 'machine_whir'), ('collision', 7.0, 'buzz_wrong')],
      'Small camera shake (2 frames, 1 cm) on the collision; hook 9 flashes high-red',
      ('cut', 0.0), False, hold=2.0),

    S('e02-11', 'Two fixes: chaining and linear probing',
      """Two fixes, both natural. Fix one: hang it on the same hook. Hook nine now holds two bags. To find Asha, go to hook
      nine and check two bags instead of one. That is called chaining. Fix two: use the next free hook. Nine is taken, so
      try zero, then one, then two, until one is empty. Asha lands on hook three. To find her later, start at nine and walk
      forward until you find her or reach an empty hook. That is called linear probing.""",
      ['fix 1: chaining (a list on each hook)', 'fix 2: linear probing (next free hook)', 'ASHA: 9 → 0 → 1 → 2 → 3'],
      [], 'Flat paper split screen', W,
      'Split screen: chaining left, probing right; same ten hooks on both sides',
      [(0, [480, 540, 1.3], [480, 540], 'ortho', 'in_out_cubic'), (14, [1440, 540, 1.3], [1440, 540], 'ortho', 'in_out_cubic'),
       (30, [960, 540, 1.0], [960, 540], 'ortho', 'in_out_cubic')],
      'M05', 'C3', [('chain', 6.0, 'hook_clink'), ('probe steps', 17.0, 'tick_soft'), ('lands on 3', 22.0, 'hook_clink')],
      'Probe path drawn as a dashed arc that hops hook to hook',
      ('push in to white', 0.5), False, hold=2.0),

    S('e02-12', 'Reveal: HASH TABLE',
      """The recipe is called a hash function, and the rack of hooks is a hash table.""",
      ['HASH FUNCTION', 'HASH TABLE'], [('HookRack hero with all bags hung', 'Godot M01')],
      'Hall set, hero light', W, 'Hero three-quarter of the full rack; two-line title upper third',
      [(0, [-4, -12, 4.5], [0, -1, 2], 32, 'in_out_sine'), (8, [4, -11.5, 4.2], [0, -1, 2], 32, 'in_out_sine')],
      'M02', 'C4', [('riser', 0.0, 'riser_short'), ('title hit', 1.8, 'hit_soft')],
      'Natron glow, light leak, anamorphic streak on the title',
      ('dissolve to sepia paper', 0.8), False, hold=4.0),

    S('e02-13', 'Origin: Luhn\'s 1953 memo',
      """The idea shows up in early 1953, in an internal IBM memo by an engineer named Hans Peter Luhn. He wanted faster
      searching through large files, and proposed sorting records into buckets computed from the record itself, with
      records in the same bucket kept together. That is our first fix, chaining. Here is the flavour of his recipe. Take a
      phone number, 314 159 2652. Split it into pairs, add each pair's digits, and keep the last digit of each. The bucket
      is 45487. Chop up the key, mix the pieces, keep a small part.""",
      ['1953 · H. P. Luhn · IBM memo', 'buckets = chaining', '31 41 59 26 52 → 4 5 14 8 7 → 4 5 4 8 7', 'bucket 45487'],
      [], 'Sepia paper with typewriter texture', 'paper',
      'Memo card left (typewritten, generic, not a copy of the real memo); digit-pair working right',
      [(0, [600, 540, 1.2], [600, 540], 'ortho', 'hold'), (22, [1300, 560, 1.25], [1300, 560], 'ortho', 'in_out_cubic')],
      'M15', 'C5', [('typewriter', 1.0, 'keyclick'), ('pairs', 24.0, 'tick_soft'), ('result', 34.0, 'stamp')],
      'Digits regroup with a magic-move between rows; paper grain overlay 4 percent',
      ('slide left', 0.5), True, hold=2.0),

    S('e02-14', 'Origin: IBM 701, Ershov, Dumey, and the word',
      """Around the same time, an IBM team building an assembler for the IBM 701, Gene Amdahl, Elaine Boehme, later Elaine
      McGraw, Nathaniel Rochester and Arthur Samuel, used hashing too. Amdahl is credited with our second fix, now called
      open addressing with linear probing. In the Soviet Union, Andrey Ershov found the same idea independently in 1957.
      The first description in a published journal came from Arnold Dumey in December 1956: divide the key by a prime and
      use the remainder. And the word? To hash means to chop and mix. It reached print with this meaning only in the late
      1960s.""",
      ['IBM 701 assembler team', 'Amdahl: linear probing', '1956 Dumey: divide by a prime', '1957 Ershov', 'late 1960s: "hashing" in print'],
      [], 'Night palette timeline with faint grid', 'night',
      'Map flight New York to Moscow (Natural Earth) for 6 s, then CSS3D timeline cards; four names as a typeset list',
      [(0, [960, 540, 1.0], [960, 540], 'ortho', 'hold'), (8, [500, 540, 1.1], [500, 540], 'ortho', 'in_out_cubic'),
       (34, [1500, 540, 1.1], [1500, 540], 'ortho', 'linear'), (40, [1600, 540, 1.25], [1600, 540], 'ortho', 'in_out_cubic')],
      'M10', 'C5', [('map pins', 2.0, 'pop_small'), ('cards', 9.0, 'whoosh_soft'), ('prime', 30.0, 'chime_found')],
      'First 6 s use M17 map; names typeset in Fraunces; no photos of people (none cleared)',
      ('cut', 0.0), False, hold=2.0),

    S('e02-15', 'Worked example: the whole night',
      """Let us run the night with ten hooks. Sai to nine, Ravi to zero, Anu to six, Meera to two, Dev to one. With probing,
      Asha walks past Ravi, Dev and Meera and lands on three. Notice the bags bunching into a row. Bunches make later walks
      longer, which is one reason real tables keep plenty of hooks empty. One more weakness of our recipe: Sai and Isa have
      the same letters, so they always collide. Real hash functions also mix in each letter's position.""",
      ['SAI 9 · RAVI 0 · ANU 6 · MEERA 2 · DEV 1', 'ASHA → 3', 'clusters', 'SAI = ISA in letter sums'],
      [('Hook_0..9, all bags', 'Godot M01')],
      'Hall set, top-down tilt', W, 'Rack seen square-on; arrivals fly from the counter; cluster outlined in amber',
      [(0, [-0.5, -11.5, 3.9], [-0.5, -0.6, 2.3], 35, 'in_out_sine'), (30, [-0.5, -9.5, 3.4], [-0.5, -0.6, 2.3], 38, 'in_out_sine')],
      'M01', 'C6', [('each hang', 2.0, 'hook_clink'), ('cluster', 22.0, 'buzz_wrong'), ('SAI/ISA swap', 30.0, 'paper_tag')],
      'Bag flights as arcs with out_back landing; SAI and ISA tags swap letters (magic-move)',
      ('match cut to the code\'s hook list', 0.4), True),

    S('e02-16', 'The code',
      """Here is a small table in Python. Each hook is a list, which is chaining. The hook number comes from h times
      thirty-one plus the letter's code, so the position of each letter matters: Sai lands on hook zero, Isa on hook four.
      Notice the size is eleven, not ten. With ten hooks, multiplying by thirty-one does nothing useful, because thirty-one
      leaves a remainder of one when divided by ten. We would be back to plain letter sums, and Sai and Isa would collide.
      A prime number of hooks avoids that, which is Dumey's advice from 1956.""",
      ['class HashTable', 'h = (h * 31 + ord(ch)) % size', 'size 11: SAI → 0, ISA → 4', 'size 10: both → 1'],
      [], 'Code palette', 'code',
      'Code card left; live hook diagram right with SAI and ISA; size edited live from 11 to 10 and back',
      [(0, [960, 540, 1.0], [960, 540], 'ortho', 'hold'), (16, [700, 500, 1.3], [700, 500], 'ortho', 'in_out_cubic'),
       (32, [1400, 540, 1.3], [1400, 540], 'ortho', 'in_out_cubic')],
      'M13', 'C6', [('typing', 0.5, 'keyclick'), ('edit 11 → 10', 30.0, 'keyclick'), ('collide', 34.0, 'buzz_wrong')],
      'Line highlight tracks VO; the size literal morphs 11 → 10 → 11',
      ('cut', 0.0), False, hold=2.0),

    S('e02-17', 'Complexity in plain words',
      """If the bags are spread evenly and there are enough hooks, finding one takes the same tiny amount of work for ten
      guests or ten million. People write that as O of one. The catch is the word if. With a bad recipe or too few hooks,
      everything lands in one place and you are back to digging through a pile. So real tables watch how full they are,
      and when they get crowded they build a bigger rack and move every bag over. And you lose one thing: order. A hash
      table cannot hand you the guests in alphabetical order.""",
      ['O(1) on average', 'load = bags ÷ hooks', 'too full → bigger rack, move every bag', 'no order'],
      [], 'Flat paper', 'paper',
      'Load gauge left; rack doubling animation centre; alphabet list crossed out right',
      [(0, [960, 540, 1.0], [960, 540], 'ortho', 'hold'), (20, [960, 540, 1.15], [960, 540], 'ortho', 'in_out_cubic')],
      'M06', 'C6', [('gauge rises', 10.0, 'riser_short'), ('rehash', 22.0, 'whoosh_soft')],
      'Rehash shown as all bags lifting and re-landing on a rack twice the size',
      ('cut', 0.0), False, hold=2.0),

    S('e02-18', 'Closing: make a token out of anything',
      """So the trick behind one-step lookup is the token counter's trick: turn the key into a location. A hash function is
      a way to make a token out of anything. Next time, a different problem. Type two plus three times four into a cheap
      calculator and it may say twenty. A scientific one says fourteen. How does a machine that reads left to right know
      to wait? The answer is a stack of plates.""",
      ['a hash function makes a token out of anything', 'Next: The calculator that reads left to right', 'Music: Powered by Stability AI'],
      [('Hook rack fade; plate dispenser teaser', 'Godot M01')],
      'Hall set dims to the canteen teaser', W, 'Closing line centred; end card with teaser left and end-screen-safe area right',
      [(0, [0, -14, 4.6], [0.5, -1, 2.0], 35, 'in_out_sine'), (16, [11, -8.5, 5], [9, 0, 0], 38, 'in_out_cubic')],
      'M12', 'C7', [('calculator beeps', 14.0, 'calculator_beep'), ('plate', 22.0, 'plate_clack')],
      'End card holds 12 s for YouTube end screen elements',
      ('fade to black', 1.0), False, hold=12.0),
]
