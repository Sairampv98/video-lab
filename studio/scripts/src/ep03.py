# Episode 3 source for tools/script_build.py. Facts and sources follow the owner's script (video-sample, 14 Dec 2026).
# Camera keys: 3D in Blender world coordinates (Z up) like shots_ep03.json; 2D as [cx, cy, zoom] on the 1920x1080 page.

EPISODE = {
    'title': 'Episode 3: The calculator that reads left to right (stacks)',
    'logline': 'The viewer builds a calculator that reads each symbol once, discovers it must set things aside and finish '
               'the newest first, and arrives at the stack.',
    'facts': {
        'First principle': 'In properly nested work, whatever was opened last must be closed first, so only the newest unfinished item ever matters.',
        'Reveals': 'The stack (last in, first out) with push and pop',
        '3D file': 'ep03_stack.glb (PlateDispenser, Plate_Round/Square/Curly, Tok_* bracket tokens, Tile_* symbols, Tray_Numbers, Tray_Ops, Cellar)',
        'Shots file': 'shots_ep03.json (existing framings reused; new shots listed per scene)',
        'Hands off to': 'Episode 4 idea: a railway ticket queue, first come first served',
    },
    'sources': [
        'Stack (abstract data type), Wikipedia: Turing "bury" and "unbury" (1946, citing his 1945 proposal), Z4 two-level stack 1945, Bauer and Samelson "Operationskeller" 1955, patent DE 1094019 of 30 March 1957, Hamblin independent, Bauer 1988 IEEE Computer Pioneer Award after Samelson\'s death.',
        'History of Stacks and Queues, Pomona College CS62: Bauer and Samelson at TU Munich proposed and patented the stack in 1957, motivated by ALGOL.',
        'Honesty: Hamblin is "at about the same time" (sources give 1954 and 1957); the VO does not name who first used the plate picture; the two-stack method is later known through Dijkstra\'s shunting yard, left out to keep the story on Bauer and Samelson.',
    ],
}

MUSIC = {
    'C1': {'mood': 'quirky, curious', 'bpm': 100, 'prompt': 'quirky curious underscore, bouncy synth bass, muted electric piano and finger snaps, 100 BPM, F major, playful, no vocals'},
    'C2': {'mood': 'thinking, steady', 'bpm': 100, 'prompt': 'minimal thinking music, marimba ostinato over a soft synth pad, 100 BPM, A minor, steady pulse, no vocals, leaves space for a voice'},
    'C3': {'mood': 'reveal, warm', 'bpm': 84, 'prompt': 'warm cinematic reveal, swelling strings and piano, gentle timpani roll, 84 BPM, E-flat major, uplifting, no vocals'},
    'C4': {'mood': '1940s to 1950s history', 'bpm': 76, 'prompt': 'post-war documentary underscore, solo piano with soft clarinet and low strings, 76 BPM, D minor turning to F major, reflective, no vocals'},
    'C5': {'mood': 'focused, calm', 'bpm': 96, 'prompt': 'focused lo-fi study beat, soft kick and rimshot, mellow electric piano chords, 96 BPM, F major, no vocals, unobtrusive'},
    'C6': {'mood': 'hopeful outro', 'bpm': 104, 'prompt': 'bright hopeful outro, plucked acoustic guitar and glockenspiel, light claps, 104 BPM, G major, no vocals'},
}

C = 'canteen'
SCENES = [
    S('e03-01', 'Cold open: 20 or 14?',
      """I am going to type the same thing into two calculators. Two, plus, three, times, four. This one says twenty. This
      one says fourteen. Fourteen is right, because multiplication comes first. But think about the machine. It reads one
      symbol at a time, left to right. When it sees two plus, it cannot add yet, because it does not know what comes next.
      So how does it wait?""",
      ['2 + 3 × 4', '= 20 ?', '= 14 ✓'], [('Tiles 2, +, 3, ×, 4 (Tile_*)', 'Godot M01'), ('Two calculator bodies (new, Blender)', 'Godot M01')],
      'Canteen-cool studio grey, soft top light', C,
      'Two calculators side by side, displays readable; symbol tiles slide in from the right along the lower third',
      [(0, [0, -7, 3], [0, 0, 1], 40, 'in_out_sine'), (10, [-1.2, -5, 2.4], [-1.2, 0, 1], 45, 'in_out_cubic'),
       (16, [1.2, -5, 2.4], [1.2, 0, 1], 45, 'in_out_cubic'), (26, [0, -8, 3.2], [0, 0, 1], 38, 'in_out_sine')],
      'M02', 'C1', [('keys', 2.0, 'calculator_beep'), ('20', 9.0, 'buzz_wrong'), ('14', 15.0, 'chime_found')],
      'Display glow in Natron; tiles cast soft shadows; vignette 6 percent',
      ('cut', 0.0), False, hold=2.5),

    S('e03-02', 'Title: The calculator that reads left to right',
      """Episode three. The calculator that reads left to right.""",
      ['The calculator that reads left to right', 'DSA from first principles · 3'], [('Tiles row, slow push', 'Godot M01')],
      'Same set, exposure down 0.3 stops', C, 'Title on the lower third line over the out-of-focus tiles',
      [(0, [0, -8, 3.2], [0, 0, 1], 38, 'linear'), (5, [0, -7.2, 3.0], [0, 0, 1], 38, 'linear')],
      'M02', 'C1', [('title hit', 0.2, 'hit_soft')], 'RiseLine title (M12 overlay with alpha); light leak',
      ('dip through paper colour', 0.5), False, hold=3.5),

    S('e03-03', 'The problem, precisely',
      """Here is the problem precisely. Symbols arrive one at a time, left to right, and we want to read each one only once.
      We need the correct answer: multiplication before addition, and anything in brackets before everything else. This is
      not only about calculators. Every programming language does this with your code, and your editor does a small
      version every time it highlights the bracket that matches the one under your cursor.""",
      ['read each symbol once', '× before +', '( ) first'],
      [], 'Flat paper', 'paper',
      'Symbol stream enters from the right through a reading window at centre; three rule cards bottom',
      [(0, [960, 540, 1.0], [960, 540], 'ortho', 'hold'), (20, [960, 700, 1.2], [960, 700], 'ortho', 'in_out_cubic')],
      'M07', 'C2', [('each symbol', 1.0, 'tick_soft'), ('cards', 12.0, 'pop_small'), ('editor match', 24.0, 'click_ui')],
      'Reading window as a glass lens over the stream; editor bracket-match mini clip at the end',
      ('cut', 0.0), False, hold=2.0),

    S('e03-04', 'Naive attempts',
      """Attempt one: calculate as you go. Two plus three is five, times four is twenty. Fast, simple, and wrong. That is
      exactly what the cheap calculator did. Attempt two: read the whole thing first. Find the multiplication, do it,
      rewrite the expression, then scan again for the next job. It works, but you scan over and over, and with brackets
      inside brackets inside brackets you keep hunting for the innermost pair. We wanted to read each symbol once.""",
      ['as you go: (2 + 3) × 4 = 20 ✗', 'rescan: works, but reads again and again'],
      [], 'Paper with whiteboard grain', 'paper',
      'Left: running total crossed out in red; right: rescans as repeated sweeps over the expression',
      [(0, [480, 540, 1.3], [480, 540], 'ortho', 'hold'), (14, [1440, 540, 1.3], [1440, 540], 'ortho', 'in_out_cubic'),
       (28, [960, 540, 1.0], [960, 540], 'ortho', 'in_out_cubic')],
      'M15', 'C2', [('cross out', 8.0, 'chalk_scribble'), ('sweeps', 18.0, 'whoosh_soft')],
      'Rough.js strokes; each rescan leaves a faint pass mark, piling up visibly',
      ('whip pan', 0.4), False, hold=2.0),

    S('e03-05', 'A simpler problem: brackets',
      """Let us start with something simpler than arithmetic: checking brackets. Is this line balanced? Curly, square,
      round, close round, close square, close curly. When I see an opening bracket, I cannot do anything with it yet. I have
      to remember it until its partner shows up. So I set it aside.""",
      ['{ [ ( ) ] }', 'balanced?', 'set it aside'],
      [('Tok_CurlyOpen … Tok_CurlyClose (BracketTokens)', 'Godot M01')],
      'Canteen studio', C, 'Six tokens in a row at eye level; each opener lifts and moves to a side shelf',
      [(0, [-1.2, -10, 2.6], [-1.2, 0, 1.3], 40, 'in_out_sine'), (18, [-0.5, -8, 2.3], [-0.5, 0, 1.3], 42, 'in_out_sine')],
      'M01', 'C2', [('token lift', 8.0, 'slide_wood'), ('set aside', 14.0, 'drawer_close')],
      'Openers glow push-blue, closers stay neutral until matched',
      ('continuous', 0.0), True),

    S('e03-06', 'First principle: the newest must close first',
      """Now a closing round bracket arrives. Which of the brackets I set aside must it match? Not the first one. The most
      recent one. Here is why. Brackets nest: each pair sits completely inside another or completely outside it, never
      half across. If this round bracket closed the curly one instead, it would have to cross the square and round pairs
      still open inside. So the last bracket opened is always the first that must close. I only ever need the newest one.""",
      ['which one does ) match?', 'pairs nest, never cross', 'last opened → first closed'],
      [], 'Flat paper', 'paper',
      'Brackets drawn as nested arcs over the line; a wrong crossing arc is tried in red and snaps away',
      [(0, [960, 540, 1.0], [960, 540], 'ortho', 'hold'), (22, [960, 430, 1.3], [960, 430], 'ortho', 'in_out_cubic')],
      'M06', 'C2', [('arc tries', 14.0, 'buzz_wrong'), ('newest', 30.0, 'chime_found')],
      'Manim arcs; the illegal crossing flashes high-red and retracts',
      ('cut', 0.0), False, hold=2.5),

    S('e03-07', 'The plate dispenser',
      """That is exactly how a spring-loaded stack of plates in a canteen works. You put a clean plate on top. You can only
      ever take the top plate. The last plate in is the first plate out.""",
      ['last in, first out'], [('PlateDispenser (Tube, Spring, Platform), Plate_Round/Square/Curly', 'Godot M01')],
      'Canteen studio, steel and soft daylight', C, 'Dispenser centre, slightly low angle; plates drop in; spring sinks',
      [(0, [11, -8.5, 5], [9, 0, 0], 38, 'in_out_sine'), (12, [10, -6, 3.2], [9, 0, 0.8], 45, 'in_out_sine')],
      'M01', 'C2', [('plate in', 3.0, 'plate_clack'), ('spring', 3.4, 'spring_settle'), ('plate out', 9.0, 'plate_clack')],
      'Brushed steel material from the shading layer; plate symbols as decals',
      ('continuous', 0.0), True),

    S('e03-08', 'The bracket rule',
      """So, the rule. When an opening bracket arrives, put it on the stack. When a closing bracket arrives, take the top
      plate and check that it matches. If it does not, or the stack is empty, the line is broken. If the stack is empty at
      the very end, everything matched.""",
      ['open → push', 'close → pop and compare', 'empty at the end → balanced'],
      [], 'Flat paper', 'paper',
      'The existing Manim bracket check (catalogue/manim): line at top, plates stacking at bottom',
      [(0, [960, 540, 1.0], [960, 540], 'ortho', 'hold'), (16, [960, 540, 1.0], [960, 540], 'ortho', 'hold')],
      'M06', 'C2', [('push', 3.0, 'plate_clack'), ('pop', 7.0, 'plate_clack'), ('balanced', 15.0, 'chime_found')],
      'Plates drop with out_back; mismatches flash high-red',
      ('cut', 0.0), False, hold=2.0),

    S('e03-09', 'Back to arithmetic',
      """Arithmetic is the same idea. When I see two plus, I cannot finish, so I set the two and the plus aside. Then three,
      then times. Times is stronger than plus, so the plus has to keep waiting underneath it. Again, the newest thing set
      aside is the first one we finish.""",
      ['2 + … wait', '× is stronger than +', 'newest finishes first'],
      [('Tiles drop into Tray_Numbers and Tray_Ops', 'Godot M01')],
      'Canteen studio', C, 'Two trays side by side, numbers left, operators right; tiles drop in as read',
      [(0, [0, -6, 3.5], [0, 0, 0.8], 40, 'in_out_sine'), (16, [0.8, -5, 3.0], [0.8, 0, 0.8], 42, 'in_out_sine')],
      'M01', 'C2', [('tile drop', 2.0, 'plate_clack'), ('× on +', 10.0, 'plate_clack')],
      'Operator tiles colour-coded op-violet; the waiting plus dims slightly',
      ('push in to white', 0.5), False, hold=2.0),

    S('e03-10', 'Reveal: STACK',
      """This is a stack. You can push something on top, and you can pop the top off. That is all, and it is enough for a
      surprising amount of computing.""",
      ['STACK', 'push · pop'], [('PlateDispenser hero', 'Godot M01')],
      'Canteen studio hero light', C, 'Low hero angle on the dispenser; title upper third',
      [(0, [12, -9.5, 3.5], [9, 0, 1], 32, 'in_out_sine'), (8, [7, -9.5, 3.5], [9, 0, 1], 32, 'in_out_sine')],
      'M02', 'C3', [('riser', 0.0, 'riser_short'), ('title hit', 1.8, 'hit_soft')],
      'Natron glow, light leak; push and pop words animate as arrows up and down',
      ('dissolve to dark', 0.8), False, hold=4.0),

    S('e03-11', 'Origin: Turing and Zuse',
      """The first hints are older than you might think. In 1945 and 1946 Alan Turing was designing a computer in Britain.
      He needed a way for the machine to jump into a small piece of code, a subroutine, and later get back. He called the
      two moves bury and unbury. If one subroutine calls another, the return points pile up, and the last one buried is
      the first one unburied. In Germany, Konrad Zuse's Z4 of 1945 already had a two-level version of this.""",
      ['1945–46 · Turing: "bury" / "unbury"', 'return points pile up', '1945 · Zuse Z4: two levels'],
      [], 'Night palette with faint grid', 'night',
      'Map: London and Germany (Natural Earth) 6 s; then return points stack as cards in CSS3D',
      [(0, [960, 540, 1.0], [960, 540], 'ortho', 'hold'), (8, [600, 540, 1.1], [600, 540], 'ortho', 'in_out_cubic'),
       (28, [1400, 540, 1.1], [1400, 540], 'ortho', 'in_out_cubic')],
      'M10', 'C4', [('pins', 2.0, 'pop_small'), ('bury', 18.0, 'drawer_close'), ('unbury', 24.0, 'drawer_close')],
      'First 6 s use M17 map; cards lower into the page on bury and rise on unbury',
      ('dissolve', 0.6), False, hold=2.0),

    S('e03-12', 'Origin: the operation cellar',
      """The version we built today, for reading formulas, comes from Munich. In 1955 Friedrich Bauer and Klaus Samelson were
      working out how a machine could translate formulas written by people. They called their idea the Operationskeller,
      the operation cellar. You put things down into the cellar, and you always fetch the one on top. They filed a patent
      on it on the thirtieth of March, 1957.""",
      ['1955 · Bauer & Samelson, Munich', 'Operationskeller = operation cellar', 'patent filed 30 March 1957'],
      [('Cellar (Door, Pit, Label)', 'Godot M01, look night')],
      'Dark cellar set, warm lamp from above', 'clay',
      'Trapdoor opens at centre; symbol tiles go down into the cellar and the top one comes back up',
      [(0, [0, -5, 4], [0, 0, 0], 40, 'in_out_sine'), (22, [0, -2.5, 3.2], [0, 0, -0.5], 35, 'in_out_cubic')],
      'M01', 'C4', [('trapdoor', 3.0, 'trapdoor'), ('tile down', 12.0, 'slide_wood'), ('stamp patent', 24.0, 'stamp')],
      'Dust motes; lamp flicker 2 percent; Natron grain',
      ('slide left', 0.5), True, look='night'),

    S('e03-13', 'Origin: Hamblin, 1988, and the plates',
      """At about the same time, on the other side of the world, the Australian philosopher and computer scientist Charles
      Hamblin reached a similar idea independently. In 1988 Bauer received the IEEE Computer Pioneer Award for the stack
      principle. Samelson had died by then, so he never shared that recognition. Nobody seems to know who first compared it
      to a stack of plates. But the picture stuck.""",
      ['Charles Hamblin, Australia: independently', '1988 · IEEE Computer Pioneer Award · Bauer', 'who said "plates"? unknown'],
      [], 'Night palette', 'night',
      'Globe turn to Sydney (M17) then type cards; ends on a plate icon',
      [(0, [960, 540, 1.0], [960, 540], 'ortho', 'hold'), (18, [1200, 540, 1.15], [1200, 540], 'ortho', 'in_out_cubic')],
      'M12', 'C4', [('pin', 2.0, 'pop_small'), ('award', 12.0, 'chime_found')],
      'MarkPhrase underline on "independently"; quiet hold on Samelson line (no SFX)',
      ('cut', 0.0), False, hold=2.0),

    S('e03-14', 'Worked example: 2 + 3 × 4 with two stacks',
      """We keep two stacks, one for numbers and one for operators. The rule: before you put an operator down, finish any
      operator on top that is at least as strong. Read two: numbers, two. Read plus: operators, plus. Read three. Read
      times: the plus on top is weaker, so it waits. Operators: plus, times. Read four. At the end, pop times: three times
      four is twelve. Numbers: two, twelve. Pop plus: two plus twelve is fourteen.""",
      ['numbers | operators', 'rule: finish ops on top that are at least as strong', '3 × 4 = 12', '2 + 12 = 14'],
      [('Tray_Numbers, Tray_Ops, Tile_2/3/4/Plus/Times/12/14', 'Godot M01')],
      'Canteen studio', C, 'Trays centre; a state table overlay at the right third (M05 alpha)',
      [(0, [0, -6, 3.5], [0, 0, 0.8], 40, 'in_out_sine'), (29, [0.5, -5.2, 3.2], [0.5, 0, 0.8], 42, 'in_out_sine')],
      'M02', 'C5', [('each tile', 4.0, 'plate_clack'), ('pop and combine', 24.0, 'machine_whir'), ('14', 29.5, 'chime_found')],
      'Combined tiles fuse into the result tile with a short flash; overlay table from Motion Canvas',
      ('match cut to the 2D table', 0.4), True),

    S('e03-15', 'Worked example: (2 + 3) × 4',
      """Now brackets. Read an opening bracket: it goes on the operator stack as a wall. Read two, plus, three. Read the
      closing bracket: pop operators until the wall. Two plus three is five, and the wall is thrown away. Read times, then
      four. At the end, five times four is twenty. Each symbol went onto a stack once and came off once. One pass, left to
      right.""",
      ['( is a wall', ') → pop to the wall: 2 + 3 = 5', '5 × 4 = 20', 'each symbol: on once, off once'],
      [], 'Flat paper', 'paper',
      'Two stack columns centre; the expression ribbon at the top with a reading cursor',
      [(0, [960, 540, 1.0], [960, 540], 'ortho', 'hold'), (24, [960, 600, 1.15], [960, 600], 'ortho', 'in_out_cubic')],
      'M05', 'C5', [('wall', 4.0, 'stamp'), ('pop to wall', 12.0, 'plate_clack'), ('20', 22.0, 'chime_found')],
      'Wall drawn as a brick tile; it crumbles when discarded',
      ('cut', 0.0), False, hold=2.0),

    S('e03-16', 'The code',
      """Here is the bracket checker in Python. A plain list already works as a stack: append pushes, pop pops from the end.
      For each character, an opener is pushed. A closer pops the top and compares. If the stack is empty or the pair is
      wrong, the line is broken. At the end the line is balanced only if nothing is left. Java has ArrayDeque, C++ has
      std::stack, and Rust and Zig use a growable array the same way.""",
      ['brackets_ok(text)', 'append = push · pop = pop', 'return not plates'],
      [], 'Code palette', 'code',
      'Code card left; live plate stack right following a sample line',
      [(0, [960, 540, 1.0], [960, 540], 'ortho', 'hold'), (14, [700, 520, 1.3], [700, 520], 'ortho', 'in_out_cubic'),
       (30, [960, 540, 1.0], [960, 540], 'ortho', 'in_out_cubic')],
      'M13', 'C5', [('typing', 0.5, 'keyclick'), ('push', 10.0, 'plate_clack'), ('pop', 14.0, 'plate_clack')],
      'Line highlight tracks the VO; the full two-stack calculator is linked in the description',
      ('cut', 0.0), False, hold=2.0),

    S('e03-17', 'Complexity in plain words',
      """Pushing and popping touch only the top, so each takes the same tiny amount of work however tall the stack is. Each
      symbol goes on once and comes off once, so checking a line of n symbols takes work in proportion to n. The cost: you
      can only see the top. If you need something from the middle, a stack is the wrong tool.""",
      ['push, pop: O(1)', 'a line of n symbols: O(n)', 'only the top is visible'],
      [], 'Flat paper', 'paper',
      'Tall stack at left with a flashlight on the top only; linear growth line at right',
      [(0, [960, 540, 1.0], [960, 540], 'ortho', 'hold'), (14, [600, 540, 1.2], [600, 540], 'ortho', 'in_out_cubic')],
      'M06', 'C5', [('line grows', 6.0, 'tick_soft'), ('middle blocked', 16.0, 'buzz_wrong')],
      'Everything below the top plate sits in shadow',
      ('cut', 0.0), False, hold=2.0),

    S('e03-18', 'Closing: stacks everywhere',
      """Once you see it, it is everywhere. Undo takes back your most recent change first. The back button returns to the
      most recent page. And every time one function calls another, your computer does what Turing described: it buries the
      return point on a stack. Call too many functions inside each other and you run out of room. That is where the name
      stack overflow comes from. Next time, the opposite rule. At a railway ticket counter, the first to arrive is served
      first. What changes when the oldest item matters instead of the newest?""",
      ['undo · back · function calls', 'stack overflow', 'Next: first come, first served', 'Music: Powered by Stability AI'],
      [('Plate dispenser overflowing (plates spill)', 'Godot M01')],
      'Paper, then the canteen set', 'paper', 'Three quick vignettes in thirds; then the dispenser overflows; end card',
      [(0, [960, 540, 1.0], [960, 540], 'ortho', 'hold'), (22, [11, -8.5, 5], [9, 0, 0], 38, 'in_out_cubic')],
      'M12', 'C6', [('undo', 3.0, 'click_ui'), ('back', 6.0, 'click_ui'), ('overflow spill', 24.0, 'plate_clack')],
      'Overflow spill is precomputed (seeded) motion, no live physics; end card holds 12 s for end screen elements',
      ('fade to black', 1.0), False, hold=12.0),
]
