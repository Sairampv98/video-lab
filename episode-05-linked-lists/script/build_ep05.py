"""Stage 1 script builder for Episode 5 (linked lists).

Generates:
  - episode-05-linked-lists/script/ep05.scenes.v1.json (validated against studio/schemas/scenes.v1.json)
  - episode-05-linked-lists/script/ep05.md (full script, shot list, music/SFX plan, verified sources)

Usage:
  python -I episode-05-linked-lists/script/build_ep05.py
"""
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
EP_DIR = HERE.parent
WPM = 150

PALETTES = {
    "railyard": {
        "bg": "#E9E2D4", "floor_shadow": "#332E29", "ink": "#1B1F2A",
        "track": "#4A5262", "coach": "#D97706", "head": "#2DC653",
        "tail": "#FF6D00", "next": "#3B82F6", "new": "#2EC4B6",
        "null": "#EF4444", "out": "#8C8577", "accent": "#8B5CF6",
    },
    "paper": {
        "bg": "#F7F3EA", "bg2": "#EDE6D8", "ink": "#1B1F2A", "ink2": "#4A5262",
        "low": "#3B82F6", "high": "#EF4444", "mid": "#F5B731",
        "found": "#2EC4B6", "out": "#C9C1B1", "accent": "#8B5CF6",
    },
    "night": {
        "bg": "#0F1420", "bg2": "#1A2233", "ink": "#F7F3EA", "key": "#FFF4E6",
        "low": "#3B82F6", "high": "#EF4444", "mid": "#F5B731", "found": "#2EC4B6",
    },
    "code": {
        "bg": "#1B1F2A", "text": "#E6E1D6", "keyword": "#8B5CF6",
        "string": "#2EC4B6", "number": "#F5B731", "comment": "#7D8597",
        "line_highlight": "#F5B73133",
    },
}

MUSIC_CUES = {
    "C1": {
        "mood": "curious, rhythmic rail pulse",
        "bpm": 96,
        "prompt": "Warm curious documentary underscore, marimba pulse, felt piano, soft brushed train-like rhythm, 96 BPM, D major, clean sparse arrangement, no vocals.",
    },
    "C2": {
        "mood": "thinking, mechanical puzzle",
        "bpm": 100,
        "prompt": "Minimal thinking underscore, muted plucked strings, soft synth pad, light woodblock tick, 100 BPM, A minor, steady pulse leaving room for narration, no vocals.",
    },
    "C3": {
        "mood": "aha reveal, warm clarity",
        "bpm": 88,
        "prompt": "Warm cinematic explainer reveal, gentle piano chords and swelling strings, subtle cymbal brush, 88 BPM, C major, uplifting clarity, no vocals.",
    },
    "C4": {
        "mood": "1950s computing history",
        "bpm": 76,
        "prompt": "Reflective mid-century history underscore, upright bass, soft vibraphone and muted strings, 76 BPM, D minor to F major, documentary mood, no vocals.",
    },
    "C5": {
        "mood": "focused code walkthrough",
        "bpm": 96,
        "prompt": "Focused lo-fi study beat, soft electric piano, subtle rimshot groove, warm bass, 96 BPM, F major, unobtrusive background, no vocals.",
    },
    "C6": {
        "mood": "hopeful outro, forward motion",
        "bpm": 104,
        "prompt": "Bright hopeful explainer outro, acoustic guitar arpeggio, soft glockenspiel, warm pad, 104 BPM, G major, uplifting ending, no vocals.",
    },
}

SFX_LIB = {
    "rail_coupler": "Heavy iron train coach coupling latching together with a solid metallic clank, close, dry.",
    "shunt_slide": "Heavy railway carriage rolling smoothly along steel rails for one second then stopping.",
    "tick_soft": "Single crisp wooden desk tick, short dry percussive tap.",
    "buzz_wrong": "Gentle low dull wooden buzzer for an error, short and non-harsh.",
    "chime_found": "Bright warm two-note glockenspiel chime for success, clean short tail.",
    "key_click": "Clean mechanical keyboard typing burst, five crisp clicks, close.",
}

METHODS = {
    "M01": "Godot 4.8 Forward+ pretty, 1920x1080, 30 fps",
    "M02": "Flagship: Godot 4.8 Forward+ pretty (30 fps) + 2D overlay PNG + numpy/Natron grade",
    "M05": "Motion Canvas 3.17, headless PlaybackManager, 30 fps",
    "M06": "Manim CE (Cairo), CPU, 30 fps",
    "M07": "DOM/SVG tween page (anime.js / d3), capture.mjs, 30 fps",
    "M12": "Kinetic type (cinetic seek(t)), capture.mjs, 30 fps",
    "M13": "Shiki magic-move code trace, capture.mjs, 30 fps",
    "M15": "Rough.js whiteboard SVG, capture.mjs, 30 fps",
    "M16": "Blender 5.3 EEVEE still (thumbnail)",
    "M17": "d3-geo map on Natural Earth 1:110m + Rough.js notes, capture.mjs, 30 fps",
}

SOURCES = [
    {
        "title": "Linked list, Wikipedia",
        "url": "https://en.wikipedia.org/wiki/Linked_list",
        "note": "Hans Peter Luhn January 1953 IBM internal memorandum on chained hash tables; Allen Newell, Cliff Shaw, and Herbert A. Simon 1955-1956 at RAND Corporation developing IPL; John McCarthy Lisp 1958 and 1960 CACM paper.",
    },
    {
        "title": "Logic Theorist & IPL-II on JOHNNIAC (RAND / CMU / History of Information)",
        "url": "https://en.wikipedia.org/wiki/Logic_Theorist",
        "note": "Newell, Shaw, and Simon implemented IPL-II on RAND's JOHNNIAC in 1956; Logic Theorist proved 38 of the first 52 theorems in Chapter 2 of Whitehead and Russell's Principia Mathematica; Newell and Simon received the 1975 ACM Turing Award.",
    },
    {
        "title": "CAR and CDR / Lisp (1958-1960, MIT / IBM 704)",
        "url": "https://en.wikipedia.org/wiki/CAR_and_CDR",
        "note": "McCarthy learned IPL at the 1956 Dartmouth workshop, designed Lisp at MIT in 1958, Steve Russell coded eval on the IBM 704, and McCarthy published 'Recursive Functions of Symbolic Expressions and Their Computation by Machine, Part I' in CACM (1960). IBM 704 had 36-bit words with two 15-bit fields: Address (CAR) and Decrement (CDR).",
    },
    {
        "title": "Laptop Python benchmark (measured 18 Dec 2026 on Ryzen 5 5600H)",
        "url": "../code/ep05_linked_list.py",
        "note": "n=100,000 items: Node prepend 0.176 us vs list.insert(0)+pop(0) 86.7 us; arr[50000] 0.025 us vs linked-list walk_to(50000) 1179.1 us.",
    },
]

OPEN_POINTS = [
    "Luhn's January 1953 IBM memo chained hash buckets, while Newell, Shaw, and Simon created general-purpose list processing (IPL) in 1955-1956. The script credits both clearly instead of picking one over the other.",
    "No single inventor paper is established for the doubly linked list; the script presents backward links as a natural structural symmetry.",
    "CPU cache-line width is stated as sixty-four bytes, typical for modern x86-64 desktop and laptop processors.",
]


def s(sid, beat, vo, instruct, method, pal, hold_s, music, trans, params, sfx=None, cam=None, shot=None,
      vo_lead=0.0, vo_trail=0.0, cont=False):
    clean_vo = " ".join(vo.split())
    words = len(clean_vo.split())
    dur = round(words / WPM * 60.0 + hold_s, 1)
    return {
        "id": sid,
        "beat": beat,
        "vo": clean_vo,
        "vo_words": words,
        "hold_s": hold_s,
        "duration_s": dur,
        "qwen3_instruct": instruct,
        "method": {"id": method, "name": METHODS[method]},
        "shot": shot,
        "palette": {"name": pal, **PALETTES[pal]},
        "music": {"cue": music, **MUSIC_CUES[music]},
        "sfx": [{"event": ev, "t": t, "name": nm, "prompt": SFX_LIB[nm]} for ev, t, nm in (sfx or [])],
        "camera": cam or [],
        "params": params,
        "transition": trans,
        "continues_into_next": cont,
        "vo_lead_s": vo_lead,
        "vo_trail_s": vo_trail,
        "sfx_on_cut": "auto",
    }


SCENES = [
    s(
        "e05-01",
        "Cold open: Platform 1 express",
        """Step right outside our railway ticket hall to Platform One. A train of four passenger coaches is waiting on the main line, ready to roll.
        Now imagine a rush of holiday passengers arrives at the last minute. The station master needs to add a brand-new dining coach right behind the engine, not at the back.
        In a real rail yard, you do not lift the other three coaches off the track or push the whole train down to make room. You uncouple one link, roll the new coach onto any open siding, and snap two couplings shut.
        Computers face this exact puzzle millions of times a second. Today we see how dropping numbered slots altogether unlocks instant middle edits, and the hidden price you pay for it.""",
        "Engaged, vivid documentary storyteller, warm and curious, clear pacing.",
        "M02",
        "railyard",
        2.5,
        "C1",
        {"type": "fade", "length_s": 0.5},
        {
            "location": "Platform 1 outside Reservation Hall",
            "on_screen_text": ["Platform 1", "insert behind Engine?"],
            "coaches": ["Engine", "Mail", "Sleeper", "Guard"],
            "new_coach": "Dining",
            "look": "pretty",
            "fps": 30,
        },
        sfx=[("train ready", 8.5, "shunt_slide"), ("uncouple link", 29.9, "rail_coupler"), ("coach rolls", 31.3, "shunt_slide"), ("snap couplings", 34.3, "rail_coupler")],
        cam=[{"t": 0.0, "pos": [-6.0, 3.2, 8.5], "target": [0.0, 1.0, 0.0], "lens": 35},
             {"t": 22.0, "pos": [1.5, 2.4, 6.2], "target": [0.5, 1.0, 0.0], "lens": 40}],
        shot="cold_open_platform",
    ),
    s(
        "e05-02",
        "Title card: The train with no numbered slots",
        """Episode five. The train with no numbered slots.""",
        "Confident, crisp, clear title announcement.",
        "M02",
        "railyard",
        4.2,
        "C1",
        {"type": "dip", "length_s": 0.6, "color": "#F7F3EA"},
        {
            "title": "The train with no numbered slots",
            "subtitle": "Linked Lists · DSA from first principles · 5",
            "look": "pretty",
            "fps": 30,
        },
        sfx=[("coupler snap", 0.4, "rail_coupler")],
        cam=[{"t": 0.0, "pos": [1.5, 2.4, 6.2], "target": [0.5, 1.0, 0.0], "lens": 45},
             {"t": 6.5, "pos": [2.2, 2.1, 5.2], "target": [0.5, 1.0, 0.0], "lens": 45}],
        shot="title_couplings",
    ),
    s(
        "e05-03",
        "The problem in the real world",
        """Last episode, our queue solved fair waiting by putting chairs in a numbered ring. Every slot sat side by side in one fixed block of memory.
        That works wonderfully when things only leave from the front or join at the back.
        But many real lists refuse to stay that tidy. Picture the undo history inside a code editor, when you branch and splice edits. Picture a music playlist where you drag a song straight into position three. Picture an operating system tracking scattered chunks of free memory as apps open and close.
        In all of these, items arrive or vanish in the middle, and you have no idea ahead of time whether the list will hold five items or five million.
        We want two things: inserting or removing anywhere without shifting everyone else, and growing smoothly without reserving one giant block up front.""",
        "Clear, analytical explainer pacing, steady and curious.",
        "M01",
        "railyard",
        2.0,
        "C2",
        {"type": "cut", "length_s": 0.0},
        {
            "on_screen_text": ["fixed slots vs middle edits", "undo history · playlist · free memory", "grow without moving"],
            "yard_tracks": 12,
            "overlay_cards": ["Undo History", "Playlist Drag", "OS Free Blocks"],
            "look": "pretty",
            "fps": 30,
        },
        sfx=[("card 1", 15.0, "tick_soft"), ("card 2", 21.0, "tick_soft"), ("card 3", 28.0, "tick_soft")],
        cam=[{"t": 0.0, "pos": [0.0, 7.5, 11.0], "target": [0.0, 0.5, 0.0], "lens": 35},
             {"t": 35.0, "pos": [4.0, 6.0, 10.0], "target": [0.0, 0.5, 0.0], "lens": 38}],
        shot="real_world_yard",
    ),
    s(
        "e05-04",
        "Naive attempts, and why they fail",
        """Attempt one: keep all coaches parked in consecutive numbered tracks, zero, one, two, three. That is a standard array.
        Now squeeze Dining in at track one. Because track one is already occupied by Sleeper, Sleeper has to shunt to track two, Guard shunts to track three, and if there are ten thousand coaches behind them, ten thousand coaches must move one track down. One tiny edit turns into a yard-wide traffic jam.
        Attempt two: leave empty buffer tracks between coaches, like parking on tracks zero, four, eight, and twelve. That buys you a few quick inserts.
        But soon one section fills up while the rest of the yard sits half empty. Worse, once all twelve tracks are full, you still have to rent a brand-new yard across town and copy every single coach over. Both attempts fail for the same hidden reason: they confuse order with adjacency.""",
        "Slightly amused and critical on the failures, crisp emphasis on 'confuse order with adjacency'.",
        "M15",
        "paper",
        2.5,
        "C2",
        {"type": "whip", "length_s": 0.4, "direction": "right"},
        {
            "on_screen_text": ["Attempt 1: array shunt -> 10,000 moves", "Attempt 2: sparse gaps -> wastes space & overflows", "Order != Adjacency"],
            "array_slots": ["Mail", "Sleeper", "Guard", "", ""],
            "insert_item": "Dining",
            "sparse_slots": ["Mail", "", "", "Sleeper", "", "", "Guard"],
        },
        sfx=[("array shunt", 10.0, "shunt_slide"), ("attempt 1 fail", 26.0, "buzz_wrong"), ("attempt 2 fail", 50.0, "buzz_wrong")],
    ),
    s(
        "e05-05",
        "The intuition and first principle",
        """So let us throw away the rule that neighbours in the list must be neighbours in the yard.
        Let coaches park on whatever empty siding happens to be free. Mail sits on track zero. Sleeper is over on track seven. Guard is way out on track two.
        Wait: if they are scattered across random tracks, how does anyone know which coach comes after Mail?
        Simple. Bolt a small signboard onto the back of every coach. On Mail's board, paint one number: next equals track seven. On Sleeper's board, paint next equals track two. And on Guard, the last coach, paint a bright red bumper that says null: end of the train.
        Now keep just one extra sign at the yard gate called head, pointing to track zero.
        Look at what just happened. The order of the train no longer comes from where a coach sits on the floor. Order lives inside the links. When order lives inside each node's link instead of its memory address, changing the order only rewrites two signs.""",
        "Enlightened, clear 'aha' tone, deliberate pause before 'Order lives inside the links'.",
        "M01",
        "railyard",
        2.8,
        "C3",
        {"type": "fade", "length_s": 0.5},
        {
            "on_screen_text": ["Track 0 (Mail) -> Track 7", "Track 7 (Sleeper) -> Track 2", "Track 2 (Guard) -> NULL", "Order lives in links, not addresses"],
            "scattered_nodes": [
                {"name": "Mail", "track": 0, "next_track": 7},
                {"name": "Sleeper", "track": 7, "next_track": 2},
                {"name": "Guard", "track": 2, "next_track": None},
            ],
            "head_track": 0,
            "look": "pretty",
            "fps": 30,
        },
        sfx=[("sign 1", 26.0, "tick_soft"), ("sign 2", 33.0, "tick_soft"), ("null bumper", 40.0, "rail_coupler"), ("aha chime", 66.0, "chime_found")],
        cam=[{"t": 0.0, "pos": [0.0, 9.5, 11.5], "target": [0.0, 0.5, 0.0], "lens": 34},
             {"t": 45.0, "pos": [-3.0, 6.5, 9.0], "target": [0.5, 0.8, 0.0], "lens": 38}],
        shot="scattered_yard_links",
    ),
    s(
        "e05-06",
        "Insert and delete in two pointer swaps",
        """Let us watch that superpower in action. Suppose we want Dining right after Mail.
        An empty siding opens up at track five. We park Dining there without touching Sleeper or Guard.
        Now watch the order of the two wiring steps, because doing them backwards breaks everything.
        First, point Dining's next sign to Sleeper at track seven. Now Dining knows the rest of the train.
        Second, change Mail's next sign from track seven to track five.
        Two boards updated, zero coaches moved. Even if ten million coaches sit behind Sleeper, they never feel a thing.
        What if you painted Mail's board first? Then you would overwrite the only copy of track seven before Dining ever saw it, and Sleeper and Guard would drift off into memory lost forever.
        Deleting Sleeper works the same way in reverse. Walk from Mail to Dining, copy Sleeper's next address onto Dining's board so Dining points straight to track two, and Sleeper uncouples cleanly.""",
        "Careful, instructional pacing with clear warning emphasis on the wrong-order trap.",
        "M01",
        "railyard",
        2.2,
        "C3",
        {"type": "match", "length_s": 0.0},
        {
            "on_screen_text": ["Step 1: Dining.next = Mail.next (Track 7)", "Step 2: Mail.next = Dining (Track 5)", "Wrong order loses the rest of the train!"],
            "insert_coach": {"name": "Dining", "track": 5},
            "bug_warning": True,
            "look": "pretty",
            "fps": 30,
        },
        sfx=[("park dining", 6.0, "shunt_slide"), ("step 1", 21.0, "rail_coupler"), ("step 2", 29.0, "rail_coupler"), ("wrong order trap", 42.0, "buzz_wrong"), ("delete bypass", 62.0, "rail_coupler")],
        cam=[{"t": 0.0, "pos": [-2.0, 5.5, 8.2], "target": [0.0, 0.8, 0.0], "lens": 38},
             {"t": 55.0, "pos": [1.5, 6.2, 8.8], "target": [0.0, 0.8, 0.0], "lens": 36}],
        shot="insert_delete_rewire",
        cont=True,
    ),
    s(
        "e05-07",
        "The reveal: Singly and doubly linked lists",
        """This structure is a linked list. Each unit is a node carrying two pieces: a value, and a pointer called next.
        Notice one limitation of our one-way signs. Standing at Sleeper, you can walk forward to Guard, because Sleeper stores track two.
        But ask Sleeper which coach is in front of it, and Sleeper has no idea. The link only points one way. That makes it a singly linked list.
        Want to walk backwards too, or unlink a coach when you only hold that coach itself? Give every coach a second signboard on its front bumper called previous.
        Now every node links forward and back, with a head pointer at the front and a tail pointer at the rear. That is a doubly linked list.""",
        "Clear reveal energy, triumphant then explanatory.",
        "M12",
        "paper",
        2.5,
        "C3",
        {"type": "fade", "length_s": 0.5},
        {
            "title": "LINKED LIST",
            "cards": [
                {"term": "Node", "desc": "value + next pointer"},
                {"term": "Singly Linked", "desc": "one direction: HEAD -> ... -> NULL"},
                {"term": "Doubly Linked", "desc": "two directions: prev <-> value <-> next"},
            ],
        },
        sfx=[("title chime", 0.5, "chime_found"), ("doubly latch", 34.0, "rail_coupler")],
    ),
    s(
        "e05-08",
        "Origin story part 1: Hans Peter Luhn, 1953",
        """Where did this chain-of-pointers trick come from? We actually met a cousin of it back in episode two.
        In January nineteen fifty-three, at IBM in New York, engineer Hans Peter Luhn wrote an internal memo solving hash table collisions by chaining overflowing items together with pointers to the next address.
        That was chaining for search buckets, scribbled years before modern programming languages even existed.""",
        "Documentary history tone, measured and grounded.",
        "M17",
        "night",
        2.0,
        "C4",
        {"type": "fade", "length_s": 0.5},
        {
            "map_center": [-73.9, 40.8],
            "pin_label": "IBM New York · Jan 1953",
            "quote": "Hans Peter Luhn — internal memo on chained buckets (1953)",
            "timeline": ["1953 Luhn (IBM)", "1955-56 Newell, Shaw, Simon (RAND)", "1958-60 McCarthy (MIT)"],
        },
        sfx=[("map pin", 6.0, "tick_soft")],
    ),
    s(
        "e05-09",
        "Origin story part 2: Newell, Shaw, Simon and IPL (1955-1956)",
        """Two years later, across the country at the RAND Corporation in Santa Monica and Carnegie Tech in Pittsburgh, the full general-purpose linked list was born.
        Allen Newell, Cliff Shaw, and Herbert Simon were building the Logic Theorist, often called the first artificial intelligence program, designed to prove mathematical theorems from Whitehead and Russell's Principia Mathematica.
        There was a problem. Nobody knew in advance how long a chain of logical deductions might grow, or when branches would split and vanish. Fixed arrays ran out of space or got in the way.
        So between nineteen fifty-five and nineteen fifty-six, the trio invented Information Processing Language, IPL, built around lists of paired cells where each cell held data plus a link to the next cell.
        They even rehearsed the algorithm by hand with people holding index cards before running IPL-Two on RAND's vacuum-tube computer, JOHNNIAC, where the Logic Theorist proved thirty-eight of the first fifty-two theorems. In nineteen seventy-five, Newell and Simon won the Turing Award.""",
        "Warm storytelling documentary pace, clear historical reverence.",
        "M15",
        "night",
        2.5,
        "C4",
        {"type": "fade", "length_s": 0.5},
        {
            "locations": ["Santa Monica (RAND)", "Pittsburgh (Carnegie Tech)"],
            "year": "1955–1956",
            "names": ["Allen Newell", "Cliff Shaw", "Herbert A. Simon"],
            "system": "IPL / IPL-II on JOHNNIAC",
            "milestone": "Logic Theorist: 38 of first 52 theorems · 1975 Turing Award",
        },
        sfx=[("card sketch", 18.0, "tick_soft"), ("johhniac prove", 52.0, "chime_found")],
    ),
    s(
        "e05-10",
        "Origin story part 3: McCarthy, Lisp, car and cdr (1958-1960)",
        """At the nineteen fifty-six Dartmouth workshop, MIT's John McCarthy saw what IPL could do, thought the low-level syntax was clunky, and set out to marry list processing with clean mathematical functions.
        In nineteen fifty-eight, McCarthy created Lisp, short for List Processor, and published its landmark design in nineteen sixty.
        Lisp ran on an IBM seven-oh-four computer, whose memory words were thirty-six bits wide. McCarthy's team split a single thirty-six-bit word into two fifteen-bit halves: one half held the value, the other held the link to the next cell.
        And because IBM's hardware instructions read the Address part and the Decrement part of a register, Lisp called them car and cdr, contents of address register and contents of decrement register. Those quirky nineteen-fifties hardware names still live inside programming languages today.""",
        "Engaged, clear technical history pacing.",
        "M06",
        "paper",
        2.2,
        "C4",
        {"type": "fade", "length_s": 0.5},
        {
            "word_bits": 36,
            "car_bits": 15,
            "cdr_bits": 15,
            "tag_bits": 6,
            "machine": "IBM 704 (1958-1960)",
            "terms": ["cons (build pair)", "car (Address -> value)", "cdr (Decrement -> next)"],
        },
        sfx=[("bit split", 18.0, "tick_soft"), ("car cdr", 34.0, "chime_found")],
    ),
    s(
        "e05-11",
        "Worked example: building and rewiring our yard",
        """Let us trace a full run by hand, watching both the rail yard and a memory address table side by side.
        Start with an empty yard: head equals null.
        One: prepend Guard at track nine. Guard's next sign points to null, and head becomes track nine.
        Two: prepend Sleeper at track two. Sleeper's next points to track nine, and head moves to track two.
        Three: prepend Mail at track zero. Mail's next points to track two, and head becomes track zero. Our train reads Mail, Sleeper, Guard.
        Four: insert Dining after Mail, parked on free track five. First wire Dining's next to Mail's next, track two. Then wire Mail's next to track five. Notice Sleeper and Guard never moved an inch.
        Five: delete Sleeper. Start at head, track zero, follow next to track five, Dining. Its next is track two, Sleeper. Rewire Dining's next to Sleeper's next, track nine. Now Sleeper drops off track two cleanly, leaving Mail, Dining, Guard.""",
        "Steady, step-by-step instructional pacing, pausing slightly at each numbered step.",
        "M01",
        "railyard",
        2.5,
        "C5",
        {"type": "fade", "length_s": 0.5},
        {
            "on_screen_text": ["HEAD = 0", "0: Mail -> 5", "5: Dining -> 9", "9: Guard -> NULL"],
            "steps": [
                {"op": "prepend('Guard')", "track": 9, "head": 9, "chain": ["9:Guard->NULL"]},
                {"op": "prepend('Sleeper')", "track": 2, "head": 2, "chain": ["2:Sleeper->9", "9:Guard->NULL"]},
                {"op": "prepend('Mail')", "track": 0, "head": 0, "chain": ["0:Mail->2", "2:Sleeper->9", "9:Guard->NULL"]},
                {"op": "insert_after(Mail, 'Dining')", "track": 5, "head": 0, "chain": ["0:Mail->5", "5:Dining->2", "2:Sleeper->9", "9:Guard->NULL"]},
                {"op": "delete('Sleeper')", "track": 2, "head": 0, "chain": ["0:Mail->5", "5:Dining->9", "9:Guard->NULL"]},
            ],
            "look": "pretty",
            "fps": 30,
        },
        sfx=[("step 1", 12.0, "rail_coupler"), ("step 2", 21.0, "rail_coupler"), ("step 3", 30.0, "rail_coupler"), ("step 4", 44.0, "rail_coupler"), ("step 5", 64.0, "shunt_slide")],
        cam=[{"t": 0.0, "pos": [0.0, 9.0, 11.2], "target": [-1.2, 0.5, 0.0], "lens": 34},
             {"t": 64.0, "pos": [1.0, 7.5, 9.8], "target": [-1.0, 0.5, 0.0], "lens": 36}],
        shot="worked_example_yard",
    ),
    s(
        "e05-12",
        "The code and real laptop benchmark",
        """Here is the Python code behind that exact trace. A Node class stores two slots: value and next.
        LinkedList holds a single attribute, head. To prepend, we create the new node pointing to self dot head first, then reassign self dot head. To insert after a given node, we hook node dot next to previous dot next before updating previous dot next.
        And look at our timing test on this laptop with one hundred thousand items. Prepending a new node took zero point one eight microseconds, while inserting at the front of a regular Python list took eighty-seven microseconds, nearly five hundred times slower.
        In real Python code, use collections dot deque, which uses a doubly-linked list of fixed blocks under the hood. In C++, std list gives a doubly-linked list, and in Java LinkedList does the same.""",
        "Clear, practical coding walkthrough tone.",
        "M13",
        "code",
        2.5,
        "C5",
        {"type": "cut", "length_s": 0.0},
        {
            "code_file": "../code/ep05_linked_list.py",
            "benchmarks": [
                {"label": "Node prepend (100k)", "us": 0.176},
                {"label": "list.insert(0) (100k)", "us": 86.7},
                {"label": "array[50000]", "us": 0.025},
                {"label": "linked walk(50000)", "us": 1179.1},
            ],
            "languages": ["Python: collections.deque", "C++: std::list", "Java: LinkedList"],
        },
        sfx=[("typing", 1.0, "key_click"), ("prepend highlight", 18.0, "tick_soft"), ("benchmark pop", 34.0, "chime_found")],
    ),
    s(
        "e05-13",
        "The catch: O(n) lookup, pointer cost, and cache misses",
        """Now for the catch, because linked lists lose badly whenever you pick the wrong job.
        Ask a Python list for item fifty thousand, and it jumps straight there in zero point zero two microseconds using simple arithmetic. Ask our linked list for item fifty thousand, and it must follow fifty thousand links one by one, taking over a thousand microseconds. That is forty-five thousand times slower.
        Worse still is modern computer hardware. Your CPU does not fetch one byte from memory at a time; it pulls sixty-four-byte cache lines. In an array, neighbours sit side by side inside the same cache line, so scanning is blazingly fast. In a linked list, nodes sit scattered across memory, so every pointer hop risks a slow trip back to main RAM.
        Plus, every node pays an extra pointer tax, eight bytes per link on a sixty-four-bit machine. So in modern systems, arrays and dynamic arrays usually beat linked lists unless you truly hold a pointer right at the edit spot.""",
        "Honest, incisive, slightly cautionary tone.",
        "M05",
        "paper",
        2.5,
        "C5",
        {"type": "fade", "length_s": 0.5},
        {
            "on_screen_text": ["arr[50000]: 0.025 us vs walk(50000): 1,179 us", "64-byte CPU cache line", "+8 bytes per pointer"],
            "cache_line_bytes": 64,
            "pointer_bytes": 8,
            "array_us": 0.025,
            "walk_us": 1179.1,
        },
        sfx=[("fast index", 10.0, "chime_found"), ("slow walk", 20.0, "buzz_wrong"), ("cache miss", 42.0, "buzz_wrong")],
    ),
    s(
        "e05-14",
        "Closing: where linked lists shine, and Episode 6 handoff",
        """Still, when you already hold a node in your hand and need instant splicing, nothing beats a pointer swap.
        Your image editor's undo chain links edits. Git stores each commit with a pointer to its parent commit. And the classic L-R-U cache combines episode two's hash table with a doubly linked list so any item jumps to the front in constant time.
        Now ask one last question that changes everything. Every coach in our train had just one next coupling, forming a single straight chain. What happens if each node carries two outgoing links instead of one, splitting like railway switches or folders inside folders? Next time, we step off the track and climb our first tree.""",
        "Warm, inspiring wrap-up, ending with curious anticipation for Episode 6.",
        "M01",
        "railyard",
        8.0,
        "C6",
        {"type": "fadeblack", "length_s": 1.0},
        {
            "on_screen_text": ["Undo chains · Git commits · LRU Cache", "Next Episode: Trees & Recursion"],
            "look": "pretty",
            "fps": 30,
            "end_card": True,
        },
        sfx=[("git chain", 14.0, "tick_soft"), ("switch split", 38.0, "rail_coupler"), ("outro chime", 46.0, "chime_found")],
        cam=[{"t": 0.0, "pos": [0.0, 9.0, 12.0], "target": [0.0, 0.5, 0.0], "lens": 34},
             {"t": 42.0, "pos": [0.0, 14.0, 16.0], "target": [2.0, 0.5, -2.0], "lens": 28}],
        shot="closing_switch_trees",
    ),
]


def main():
    # Ensure incoming transitions have matching head handles on the next scene (no held frames)
    for i in range(len(SCENES) - 1):
        tr = SCENES[i]["transition"]
        ln = tr.get("length_s", 0.0)
        head = ln if ln > 0 else 0.0
        SCENES[i + 1].setdefault("handles_s", {"head_s": 0.0, "tail_s": 0.0})
        SCENES[i + 1]["handles_s"]["head_s"] = max(SCENES[i + 1]["handles_s"]["head_s"], head)
        SCENES[i]["handles_s"] = SCENES[i].get("handles_s") or {"head_s": 0.0, "tail_s": 0.0}
        if ln > 0:
            SCENES[i]["handles_s"]["tail_s"] = max(SCENES[i]["handles_s"]["tail_s"], ln)
    SCENES[0].setdefault("handles_s", {"head_s": 0.0, "tail_s": 0.0})

    # Compute running start_s and validate key timestamps
    t = 0.0
    for sc in SCENES:
        d = sc["duration_s"]
        for x in sc["sfx"]:
            if x["t"] > d:
                raise ValueError(f"{sc['id']}: sfx '{x['event']}' t={x['t']} > duration_s={d}")
        for k in sc["camera"]:
            if k["t"] > d:
                raise ValueError(f"{sc['id']}: camera key t={k['t']} > duration_s={d}")
        sc["start_s"] = round(t, 1)
        m, sec = divmod(sc["start_s"], 60)
        sc["start"] = f"{int(m)}:{sec:04.1f}"
        t += sc["duration_s"]
    total_s = round(t, 1)
    total_words = sum(sc["vo_words"] for sc in SCENES)

    doc = {
        "format": "scenes.v1",
        "fps": 30,
        "episode": {
            "id": "ep05",
            "title": "Episode 5: The train with no numbered slots (linked lists)",
            "logline": "The viewer steps onto Platform 1, stops parking coaches in numbered slots, wires order into node links, learns why pointer swaps win at O(1) splices and lose at cache-bound indexing, and hands off to trees.",
            "deliver_dir": "D:/video-studio-out/ep05_linked_lists",
            "look": "Godot 4.8 Forward+ pretty, 30 fps, 1920x1080, zero facecam",
            "total_s": total_s,
            "total_words": total_words,
            "sources": SOURCES,
            "open_points": OPEN_POINTS,
        },
        "music_cues": MUSIC_CUES,
        "sfx_lib": SFX_LIB,
        "scenes": SCENES,
    }

    json_path = HERE / "ep05.scenes.v1.json"
    json_path.write_text(json.dumps(doc, indent=2) + "\n", encoding="utf-8")

    # Build readable ep05.md
    tm, ts = divmod(total_s, 60)
    lines = [
        f"# {doc['episode']['title']}",
        "",
        "Dec 18, 2026",
        "",
        "## At a glance",
        "",
        doc["episode"]["logline"],
        "",
        "| Item | Plan |",
        "| --- | --- |",
        f"| Running time | {int(tm)}:{ts:04.1f} ({total_s} s), {total_words} VO words at {WPM} wpm plus holds |",
        "| Frame rate & look | 1920x1080, 30 fps throughout, Godot Forward+ `pretty`, zero facecam |",
        "| Real-world hook | Platform 1 passenger train needing a dining coach spliced behind the engine |",
        "| What it reveals | Singly and doubly linked lists (`Node`, `head`, `next`, `prev`, `NULL`) |",
        "| Origin story | Luhn (IBM, 1953), Newell/Shaw/Simon (`IPL` & Logic Theorist on `JOHNNIAC`, 1955-1956), McCarthy (Lisp `cons`/`car`/`cdr` on IBM 704, 1958-1960) |",
        "| First principle | When order lives inside each node's link instead of its memory address, changing order only rewrites two pointers |",
        "| Code | `code/ep05_linked_list.py` (`Node`, `LinkedList`, `DoublyNode`, `collections.deque`, laptop benchmark) |",
        "| Delivery target | `D:/video-studio-out/ep05_linked_lists/` |",
        "| Hands off to | Episode 6 idea: nodes with two outgoing links instead of one (trees and recursion) |",
        "",
        "Generated by `script/build_ep05.py`. Edit `build_ep05.py`, not this file directly.",
        "",
        "## Music cues",
        "",
        "| Cue | Mood | BPM | Prompt |",
        "| --- | --- | --- | --- |",
    ]
    for cid, c in MUSIC_CUES.items():
        lines.append(f"| {cid} | {c['mood']} | {c['bpm']} | {c['prompt']} |")
    lines += ["", "## Sound effects", "", "| ID | Prompt |", "| --- | --- |"]
    for sid, pr in SFX_LIB.items():
        lines.append(f"| {sid} | {pr} |")
    lines += ["", "## Scenes", ""]
    for sc in SCENES:
        sfx_txt = '; '.join(f"{x['t']}s {x['event']} ({x['name']})" for x in sc['sfx']) or 'none'
        lines += [
            f"### {sc['id']} {sc['beat']} ({sc['start']}, {sc['duration_s']} s, {sc['method']['id']} {sc['method']['name']})",
            "",
            f"> {sc['vo']}",
            "",
            "| Field | Plan |",
            "| --- | --- |",
            f"| Voice instruct | {sc['qwen3_instruct']} |",
            f"| On-screen text | {' / '.join(sc['params'].get('on_screen_text', [])) or sc['params'].get('title', 'see params')} |",
            f"| Palette | {sc['palette']['name']} |",
            f"| Music | {sc['music']['cue']} ({sc['music']['mood']}, {sc['music']['bpm']} BPM) |",
            f"| SFX | {sfx_txt} |",
            f"| Transition out | {sc['transition']['type']} ({sc['transition']['length_s']} s) |",
            f"| Handles | head {sc['handles_s']['head_s']} s, tail {sc['handles_s']['tail_s']} s |",
            "",
        ]
    lines += ["## Sources and open points", ""]
    for src in SOURCES:
        lines.append(f"- [{src['title']}]({src['url']}): {src['note']}")
    lines += ["", "Open points to keep honest on camera:", ""]
    for op in OPEN_POINTS:
        lines.append(f"- {op}")
    lines.append("")

    md_path = HERE / "ep05.md"
    md_path.write_text("\n".join(lines), encoding="utf-8")
    print(f"WROTE {json_path} and {md_path}: {len(SCENES)} scenes, {total_words} words, {int(tm)}:{ts:04.1f} ({total_s} s)")


if __name__ == "__main__":
    main()
