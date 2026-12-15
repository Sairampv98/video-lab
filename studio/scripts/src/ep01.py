# Episode 1 source for tools/script_build.py. Facts and sources follow the owner's script (video-sample, 14 Dec 2026).
# Camera keys: 3D scenes use Blender world coordinates (metres, Z up), the same as shots_ep01.json; Godot converts them.
# 2D scenes use a stage camera on the 1920x1080 page: position [cx, cy, zoom], target [cx, cy], lens "ortho".
# S(id, beat, vo, text, els, bg, pal, comp, cam, method, music, sfx, vfx, trans, cont, hold=, look=, tech=, shade=, shot=)

EPISODE = {
    'title': 'Episode 1: The dictionary problem (binary search)',
    'logline': 'The viewer opens a dictionary, rebuilds binary search from the fact that a yes/no answer can rule out at most half, '
               'and learns why professionals got it wrong for decades.',
    'facts': {
        'First principle': 'Each yes/no answer can rule out at most half of the options, so halving is the best any comparison method can do.',
        'Reveals': 'Binary search on a sorted array',
        '3D file': 'ep01_binary_search.glb (dictionary, 16-cell array, low/mid/high pointers, number line, clay tablet)',
        'Shots file': 'shots_ep01.json (existing shots: dict_orbit, array_dolly, linear_walk, numberline, halving, pages_split, tablet, find63, search50, hero)',
        'Hands off to': 'Episode 2: things arrive in random order and cannot be kept sorted',
    },
    'sources': [
        'Binary search algorithm, WikiJournal of Science (2019), doi 10.15347/WJS/2019.005: Inakibit-Anu tablet, Mauchly 1946, Lehmer 1960, Bottenbruch 1962, Bentley 90 percent, Java bug present more than nine years.',
        'The 2006 Java bug date comes from the Google Research blog post (2 June 2006) cited by that article; the owner did not open it. Check before publishing.',
        'Honesty: nobody knows whether Babylonian scribes searched by halving; the VO says so. Bentley\'s figure comes from his own classes, not a formal study.',
    ],
}

MUSIC = {
    'C1': {'mood': 'curious, light', 'bpm': 92, 'prompt': 'curious playful underscore, felt piano and soft pizzicato strings, light brushed percussion, 92 BPM, D major, sparse, no vocals, warm documentary feel'},
    'C2': {'mood': 'thinking, steady', 'bpm': 100, 'prompt': 'minimal thinking music, marimba ostinato over a soft synth pad, 100 BPM, A minor, steady pulse, no vocals, leaves space for a voice'},
    'C3': {'mood': 'reveal, warm', 'bpm': 84, 'prompt': 'warm cinematic reveal, swelling strings and piano, gentle timpani roll, 84 BPM, C major, uplifting, no vocals'},
    'C4': {'mood': 'history, ancient to modern', 'bpm': 72, 'prompt': 'documentary history underscore, plucked oud-like strings over a low drone moving into a soft analog synth arpeggio, 72 BPM, D dorian, no vocals'},
    'C5': {'mood': 'focused, calm', 'bpm': 96, 'prompt': 'focused lo-fi study beat, soft kick and rimshot, mellow electric piano chords, 96 BPM, F major, no vocals, unobtrusive'},
    'C6': {'mood': 'hopeful outro', 'bpm': 104, 'prompt': 'bright hopeful outro, plucked acoustic guitar and glockenspiel, light claps, 104 BPM, G major, no vocals'},
}

P = 'paper'
SCENES = [
    S('e01-01', 'Cold open: find quokka',
      """Find the word quokka in a dictionary. Picture your hands doing it. You did not start at page one. Nobody does.
      You opened it near the middle, glanced, and jumped. Today we work out exactly what your hands just did, from nothing.
      By the end you will have rebuilt an algorithm that, by one famous count, nine out of ten professional programmers
      could not write correctly.""",
      ['quokka?'], [('Dictionary (Book_Cover, Book_Pages_Left, Book_Pages_Right)', 'Godot M01, model from the episode GLB')],
      'Warm studio grey-cream gradient; shadow-catcher floor fades into it', 'studio3d',
      'Dictionary at left third, 3/4 view, spine toward camera; word "quokka?" as a handwritten Caveat callout upper right',
      [(0, [-3.5, -9, 3.2], [0, 0, 0.6], 50, 'in_out_sine'), (12, [-1.5, -6.5, 2.4], [0, 0, 0.6], 50, 'in_out_sine'),
       (22, [0.8, -5.8, 2.6], [0, 0, 0.8], 50, 'in_out_cubic')],
      'M02', 'C1', [('book lands', 0.4, 'book_thud'), ('pages riffle to the middle', 9.5, 'page_riffle'), ('glance tick', 13.0, 'tick_soft')],
      'Godot DOF on the book; Natron grade: warm highlights, 6 percent vignette, 2 percent film grain; callout drawn on with a stroke reveal',
      ('cut on the word "correctly"', 0.0), False, hold=2.5, shot='dict_orbit'),

    S('e01-02', 'Title: The dictionary problem',
      """Episode one. The dictionary problem.""",
      ['The dictionary problem', 'DSA from first principles · 1'], [('Dictionary closed, slow push', 'Godot M01')],
      'Same studio set, exposure lowered 0.3 stops so the title reads', 'studio3d',
      'Title centred on the lower third safe line; book softly out of focus behind it',
      [(0, [0.8, -5.8, 2.6], [0, 0, 0.8], 50, 'linear'), (4.5, [0.6, -5.2, 2.4], [0, 0, 0.8], 50, 'linear')],
      'M02', 'C1', [('title hit', 0.2, 'hit_soft')],
      'Kinetic type RiseLine per word (M12 overlay PNG with alpha); light leak sweep across the title in Natron',
      ('dip through paper colour', 0.5), False, hold=3.5),

    S('e01-03', 'The problem, stated plainly',
      """Here is the problem, stated plainly. We have a long list, and the list is in order. A dictionary is in alphabetical
      order. So are your phone's contacts, a bank's account numbers, a game's high-score table. We want to answer one
      question fast: is this thing in the list, and if so, where? A person's dictionary has about a thousand pages. A
      computer's list might hold a billion entries, and it gets asked thousands of times a second. So fast really matters.""",
      ['sorted list', 'Is it here? Where?', '1,000 pages · 1,000,000,000 entries'],
      [('ArrayRow, Cell_00 to Cell_15 with values', 'Godot M01'), ('Row extends to infinity (instanced cells)', 'Godot M01, MultiMesh')],
      'Studio set; cells recede into fog-free fade to background', 'studio3d',
      'Low dolly along the array, cells fill the lower half; questions appear as lower-third cards',
      [(0, [-9, -6, 1.6], [-4, 0, 0.6], 35, 'in_out_sine'), (16, [2, -6, 1.8], [6, 0, 0.6], 35, 'in_out_sine'),
       (28, [6, -16, 6], [0, 0, 0.6], 28, 'in_out_cubic')],
      'M01', 'C1', [('cards slide in', 6.0, 'whoosh_soft'), ('number counter rolls up', 22.0, 'tick_soft')],
      'Numbers roll from 1,000 to 1,000,000,000 (Ola overlay); slight motion blur from 2-frame accumulation',
      ('match cut: 3D row becomes the flat 2D row', 0.6), True, shot='array_dolly'),

    S('e01-04', 'Attempt one: check every cell',
      """Attempt one: start at the beginning and check every item until you find it. It always works, even when the list
      is not sorted. But a thousand pages can mean a thousand checks, and a million items, a million checks. And notice
      what we wasted. The list is sorted, and we ignored that completely. The order is information, and we threw it away.""",
      ['Attempt one: check every cell', 'checks so far: 13', '1,000,000 items? Up to 1,000,000 checks.'],
      [], 'Flat paper', P,
      'Title top left at the safe line; 16-cell row centred; counter bottom left; red verdict bottom right (as in catalogue/animejs)',
      [(0, [960, 540, 1.0], [960, 540], 'ortho', 'hold'), (18, [960, 540, 1.0], [960, 540], 'ortho', 'hold'),
       (22, [1300, 520, 1.25], [1300, 520], 'ortho', 'in_out_cubic')],
      'M07', 'C2', [('each check', 2.0, 'tick_soft'), ('found', 13.0, 'chime_found'), ('"threw it away" crumple', 24.0, 'chalk_scribble')],
      'Checked cells grey out with a 6-frame ease; the word "order" glows amber then is struck through',
      ('cut', 0.0), False, hold=2.0),

    S('e01-05', 'Attempt two: jump by ten',
      """Attempt two: use the order a little. Jump ten pages at a time, and when you overshoot, step back one page at a
      time. For a thousand pages, that is at most a hundred jumps and nine steps back. Better. But look at what we just
      did. We jumped, then searched a smaller piece. Why stop at one level? Why not jump again inside the smaller piece,
      and again?""",
      ['Attempt two: jump by ten', '≤ 100 jumps + 9 steps back', 'Why stop at one level?'],
      [], 'Paper with faint whiteboard grain', P,
      'Hand-drawn row of 100 boxes in 10 groups across the middle; jump arcs above; step-back arrows below',
      [(0, [960, 540, 1.0], [960, 540], 'ortho', 'hold'), (14, [700, 560, 1.6], [700, 560], 'ortho', 'in_out_cubic'),
       (26, [960, 540, 1.0], [960, 540], 'ortho', 'in_out_cubic')],
      'M15', 'C2', [('each jump arc', 1.5, 'whoosh_soft'), ('overshoot', 7.5, 'buzz_wrong'), ('steps back', 9.0, 'tick_soft'),
                    ('question drawn', 22.0, 'chalk_scribble')],
      'Rough.js strokes draw on over 8 frames; the smaller piece zooms out of the row and splits again (recursive hint)',
      ('whip pan right', 0.4), False, hold=2.0),

    S('e01-06', 'Guess the number',
      """Let us play a game. I am thinking of a number from 1 to 100. You guess, and I only answer higher or lower. What
      is your first guess? Most people say 50. Why? Because whatever I answer, half the numbers are gone. Say I answer
      higher: 1 to 50 are dead. Any other first guess risks leaving you the bigger piece.""",
      ['1 to 100', 'higher? lower?', '50'],
      [('NumberLine, RangeBar, GuessMarker(_Label)', 'Godot M01')],
      'Studio set, slightly cooler key for the game', 'studio3d',
      'Number line spans the frame at eye level; guess marker drops from above at 50; dead half sinks and greys',
      [(0, [0, -12, 3.0], [0, 0, 0.5], 32, 'in_out_sine'), (14, [0, -10, 2.4], [0, 0, 0.5], 35, 'in_out_sine'),
       (22, [3, -9, 2.2], [3, 0, 0.5], 40, 'in_out_cubic')],
      'M01', 'C2', [('marker drops at 50', 12.0, 'pop_small'), ('half sinks', 17.0, 'slide_wood')],
      'Dead half desaturates to the out colour and drops 0.3 m with an out_back ease',
      ('continuous: camera keeps moving into the next scene', 0.0), True, shot='numberline'),

    S('e01-07', 'The halving table',
      """So keep halving. 100, 50, 25, 13, 7, 4, 2, 1. Seven questions, and you always win. Now the surprising part.
      Double the range to 200, and you need only one more question. A thousand needs ten. A million needs twenty. A
      billion needs about thirty.""",
      ['100 → 50 → 25 → 13 → 7 → 4 → 2 → 1', '7 questions', '1,000 → 10 · 1,000,000 → 20 · 1,000,000,000 → 30'],
      [('RangeBar halves per step', 'Godot M01 (plate)'), ('Table', 'overlay')],
      'Number line plate darkened 40 percent behind a paper card', 'studio3d',
      'Halving chain across the upper third; question count big at left; growth table at right',
      [(0, [3, -9, 2.2], [3, 0, 0.5], 40, 'in_out_sine'), (18, [0, -14, 3.4], [0, 0, 0.5], 32, 'in_out_sine')],
      'M02', 'C2', [('each halving', 1.0, 'tick_soft'), ('seven', 7.0, 'chime_found'), ('table rows', 12.0, 'pop_small')],
      'Overlay table from Motion Canvas (alpha PNG) over the Godot halving plate; Natron blur 6 px on the plate under the card',
      ('cut', 0.0), False, hold=2.0, shot='halving'),

    S('e01-08', 'First principle: why halving is the limit',
      """Here is why nothing built on comparisons can do better. Each answer is a yes or a no. Picture every possible
      secret number as a leaf at the bottom of a tree of questions. One question splits the leaves into two groups, so
      after one answer, at least half of them can still be the secret. After k answers, at least n over two to the k are
      left. To get down to one, two to the k must reach n. For a million, k must be at least twenty. Halving is not just
      a good trick. It is the limit.""",
      ['yes / no', 'after k answers: ≥ n ÷ 2ᵏ left', '2ᵏ ≥ n  ⇒  k ≥ log₂ n', '1,000,000 → k ≥ 20'],
      [], 'Flat paper', P,
      'Binary decision tree grows from the top centre; leaves along the bottom; inequality builds at right third',
      [(0, [960, 300, 1.4], [960, 300], 'ortho', 'hold'), (10, [960, 540, 1.0], [960, 540], 'ortho', 'in_out_cubic'),
       (30, [1400, 540, 1.3], [1400, 540], 'ortho', 'in_out_cubic')],
      'M06', 'C2', [('tree splits', 3.0, 'pop_small'), ('inequality lands', 26.0, 'stamp'), ('"the limit"', 36.0, 'hit_soft')],
      'Manim TransformMatchingTex for the inequality; surviving leaves glow found-teal, ruled-out leaves fade to 30 percent',
      ('dissolve', 0.5), False, hold=2.5),

    S('e01-09', 'Back to the dictionary',
      """And that is what your hands did with the dictionary. You opened near the middle, saw whether quokka comes before
      or after, and threw half the book away. Then you did it again.""",
      ['before or after?'], [('Book_Pages_Left, Book_Pages_Right split; one half slides away', 'Godot M01')],
      'Studio set', 'studio3d', 'Book centred, top-down 3/4; the discarded half exits frame right',
      [(0, [0, -6, 4.5], [0, 0, 0.5], 40, 'in_out_sine'), (12, [0.5, -4.5, 3.6], [0.5, 0, 0.5], 40, 'in_out_cubic')],
      'M01', 'C2', [('book opens', 1.0, 'page_riffle'), ('half slides away', 7.0, 'slide_wood'), ('again', 10.0, 'slide_wood')],
      'DOF pulls from the left half to the right half as it leaves',
      ('push in to white light', 0.5), True, shot='pages_split'),

    S('e01-10', 'Reveal: BINARY SEARCH',
      """This idea has a name: binary search. Binary, because every step splits what is left in two.""",
      ['BINARY SEARCH', 'bi- = two'], [('16-cell array, pointers lit, hero camera', 'Godot M01')],
      'Studio set, warm sun, glowing found cell', 'studio3d',
      'Hero framing of the array (owner hero shot), title over the upper third',
      [(0, [-4, -17, 8], [0, 3, 1], 32, 'in_out_sine'), (9, [4, -16, 7.5], [0, 3, 1], 32, 'in_out_sine')],
      'M02', 'C3', [('riser', 0.0, 'riser_short'), ('title hit', 2.0, 'hit_soft')],
      'Natron glow on the title and the found cell, anamorphic streak 0.2, light leak; MarkPhrase underline on "two"',
      ('dissolve to dark', 0.8), False, hold=4.0, shot='hero'),

    S('e01-11', 'Origin: the Babylonian tablet',
      """The habit behind it, putting things in order so you can find them, is very old. This is a reconstruction of the
      Inakibit-Anu tablet, from around 200 BCE. It lists about five hundred numbers in base sixty with their reciprocals,
      in sorted order. We do not know whether the scribes looked things up by halving. We do know that someone sorted a
      table so it would be easier to use.""",
      ['Inakibit-Anu tablet · c. 200 BCE', '~500 base-60 numbers, sorted', 'reconstruction'],
      [('Tablet (clay, carved rows)', 'Godot M01, look night')],
      'Near-black warm background, single warm key light from top left', 'clay',
      'Tablet turns slowly at centre; caption in Fraunces at lower left; "reconstruction" tag always visible',
      [(0, [0, -3.2, 1.2], [0, 0, 0.9], 65, 'in_out_sine'), (24, [0.9, -2.6, 1.6], [0, 0, 0.9], 65, 'in_out_sine')],
      'M01', 'C4', [('stylus on clay', 4.0, 'clay_scrape')],
      'Dust motes (GPUParticles3D, seeded); Natron grain 3 percent; vignette 12 percent',
      ('dissolve through a map', 0.8), False, hold=2.0, look='night', shot='tablet'),

    S('e01-12', 'Origin: 1946 to 2006',
      """Jump to 1946, at the Moore School of Electrical Engineering in Philadelphia. In a lecture series there, John
      Mauchly, one of the designers of the ENIAC, gave the first known mention of binary search in computing. Then it
      gets strange. For fourteen years, the published versions only worked when the list length was one less than a power
      of two: 1, 3, 7, 15, 31. In 1960 Derrick Henry Lehmer published one that works for any length. In 1962 Hermann
      Bottenbruch wrote one in ALGOL 60 with a single comparison per step. And it stayed tricky. Jon Bentley gave the
      problem to professional programmers in his classes, and about ninety percent could not write a correct version in
      several hours. Java's own library carried a binary search bug for about nine years, reported in 2006. Keep that bug
      in mind.""",
      ['1946 Mauchly, Moore School', '1, 3, 7, 15, 31 (2ᵏ − 1)', '1960 Lehmer', '1962 Bottenbruch, ALGOL 60',
       '~90% (Bentley\'s classes)', '2006 Java bug'],
      [], 'Dark paper (night palette) with a faint grid', 'night',
      'Map of Philadelphia for 6 s, then five timeline cards in CSS3D receding left to right, each card lifts forward when spoken',
      [(0, [960, 540, 1.0], [960, 540], 'ortho', 'hold'), (8, [400, 540, 1.1], [400, 540], 'ortho', 'in_out_cubic'),
       (48, [1500, 540, 1.1], [1500, 540], 'ortho', 'linear'), (55, [1600, 540, 1.3], [1600, 540], 'ortho', 'in_out_cubic')],
      'M10', 'C4', [('map pin', 3.0, 'pop_small'), ('each card', 10.0, 'whoosh_soft'), ('"bug"', 57.0, 'buzz_wrong')],
      'First 6 s use M17 (Natural Earth map, pin on Philadelphia); cards have a 2 px paper edge and soft shadow; 90 percent counts up with Ola',
      ('cut', 0.0), False, hold=2.0),

    S('e01-13', 'Worked example: find 63',
      """Let us run it by hand. Sixteen sorted numbers, indexes 0 to 15. We are looking for 63. Low starts at 0, high at
      15. The middle is index 7, which holds 35. 35 is smaller than 63, so 63 must be to the right, and low moves to 8.
      The middle of 8 to 15 is 11, which holds 58. Still smaller. Low moves to 12. The middle of 12 to 15 is 13, which
      holds 70. Too big. High moves to 12. Low and high are both 12, and index 12 holds 63. Found it in four checks.""",
      ['find 63', 'low · mid · high', 'checks: 4'],
      [('Cell_00..15 (Mat_Cell_* dim per step)', 'Godot M01'), ('Ptr_Low, Ptr_Mid, Ptr_High', 'Godot M01')],
      'Studio set', 'studio3d',
      'Array across the lower middle at 3/4 view; pointers above; a 3-row state card (low, mid, high) at upper right',
      [(0, [0, -14, 7], [0, 0, 0.9], 31, 'in_out_sine'), (20, [2, -12, 6], [2, 0, 0.9], 33, 'in_out_cubic'),
       (36, [3.5, -9, 4.5], [3.5, 0, 0.9], 38, 'in_out_cubic')],
      'M01', 'C5', [('pointer moves', 4.0, 'whoosh_fast'), ('compare', 8.0, 'tick_soft'), ('found 63', 36.0, 'chime_found')],
      'Cells outside low..high dim to the out colour over 8 frames; found cell lifts 0.2 m and glows',
      ('match cut to the same row in 2D', 0.4), True, shot='find63'),

    S('e01-14', 'Worked example: search 50 (absent)',
      """Now search for 50, which is not there. Index 7 holds 35, too small, so low becomes 8. Index 11 holds 58, too big,
      so high becomes 10. Index 9 holds 47, too small, so low becomes 10. Index 10 holds 52, too big, so high becomes 9.
      Now low has passed high. The range is empty, so 50 is not in the list. And a bonus: low stopped at 10, exactly
      where 50 would go if you wanted to insert it.""",
      ['find 50', 'low > high → not found', 'insert at 10'],
      [], 'Flat paper', P,
      'Same row layout as e01-13 in 2D (match cut); state table at the bottom; ghost cell for 50 slides in at index 10',
      [(0, [960, 540, 1.0], [960, 540], 'ortho', 'hold'), (24, [1250, 540, 1.35], [1250, 540], 'ortho', 'in_out_cubic')],
      'M05', 'C5', [('steps', 3.0, 'tick_soft'), ('low passes high', 20.0, 'buzz_wrong'), ('ghost cell', 27.0, 'pop_small')],
      'Low and high arrows cross with a small swap animation; ghost cell dashed outline',
      ('cut', 0.0), False, hold=2.0),

    S('e01-15', 'The code',
      """Here it is in Python. The same loop works in Java, C, Rust or TypeScript. Three details are where people go wrong.
      First, the loop runs while low is less than or equal to high. With less-than alone, a one-item range never gets
      checked. Second, after checking the middle we move past it, plus one or minus one. Write low equals mid, and the
      range can stop shrinking, so the loop never ends. Third, the middle is low plus half the distance to high, not low
      plus high over two. In Python both work. In Java or C, low plus high can overflow and wrap to a negative number.
      That was the Java library bug.""",
      ['binary_search.py', 'while low <= high', 'low = mid + 1 · high = mid - 1', 'mid = low + (high - low) // 2',
       'Java/C: low + high can overflow'],
      [], 'Code palette, full-frame editor card on dark', 'code',
      'Code card left 60 percent; variable panel right (low, mid, high live values); the three details appear as numbered pins',
      [(0, [960, 540, 1.0], [960, 540], 'ortho', 'hold'), (12, [700, 470, 1.35], [700, 470], 'ortho', 'in_out_cubic'),
       (28, [700, 560, 1.35], [700, 560], 'ortho', 'in_out_cubic'), (40, [960, 540, 1.0], [960, 540], 'ortho', 'in_out_cubic')],
      'M13', 'C5', [('typing', 0.5, 'keyclick'), ('pin 1', 12.0, 'pop_small'), ('pin 2', 22.0, 'pop_small'), ('overflow', 40.0, 'buzz_wrong')],
      'Line highlight follows the VO; overflow shown as an odometer rolling past 2,147,483,647 to a negative number',
      ('cut', 0.0), False, hold=2.0),

    S('e01-16', 'Complexity in plain words',
      """How many steps? As many as the times you can halve n before one item is left. Mathematicians call that the
      base-two logarithm of n. In plain words: double the data, add one step. But binary search has two costs. The list
      must already be sorted. And you must be able to jump straight to the middle, which is why it works on an array, a
      row of numbered lockers, and not on a chain you have to walk along.""",
      ['steps ≈ log₂ n', 'double the data → +1 step', 'cost 1: sorted', 'cost 2: jump to the middle (array, not chain)'],
      [], 'Flat paper', P,
      'Growth chart left (n on a log axis, steps as bars); two cost cards right; array versus chain at the bottom',
      [(0, [960, 540, 1.0], [960, 540], 'ortho', 'hold'), (22, [1350, 600, 1.2], [1350, 600], 'ortho', 'in_out_cubic')],
      'M06', 'C5', [('bars grow', 6.0, 'tick_soft'), ('cost cards', 18.0, 'stamp')],
      'Chain links light one by one to show walking; the array jumps straight to the middle',
      ('cut', 0.0), False, hold=2.0),

    S('e01-17', 'Closing: git bisect and the hand-off',
      """You will use this far beyond lists. If a program worked last month and is broken today, with a thousand changes
      in between, test the middle change, then the middle of the bad half. About ten tests find the guilty change. Git
      even has a command for it: git bisect. But remember the first cost: the list must be sorted. What if things arrive
      all day, in random order, and you need any of them instantly? Next time, we stand behind the coat-check counter at
      a crowded wedding.""",
      ['git bisect', '1,000 commits → ~10 tests', 'Next: The coat check problem', 'Music: Powered by Stability AI'],
      [('Hero array fades; wedding counter teaser silhouette', 'Godot M01')],
      'Terminal card on paper, then the studio set darkens to a warm teaser', P,
      'Terminal card centre for git bisect; then end card with next-episode teaser left and subscribe-safe area right',
      [(0, [960, 540, 1.0], [960, 540], 'ortho', 'hold'), (20, [960, 540, 1.0], [960, 540], 'ortho', 'hold'),
       (26, [0, -10, 3], [0, 0, 1], 35, 'in_out_sine')],
      'M12', 'C6', [('terminal keys', 6.0, 'keyclick'), ('good/bad stamps', 12.0, 'stamp'), ('teaser', 28.0, 'crowd_murmur')],
      'Terminal drawn from captured text (term.py look); end card holds 12 s for YouTube end screen elements',
      ('fade to black', 1.0), False, hold=12.0),
]
