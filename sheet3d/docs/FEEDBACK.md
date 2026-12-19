# Running feedback: what would help, and what's still limited

I add to this after every round of stress testing. Newest round first.

## Scenario to picture prompts (Dec 19)

New `SCENARIO_TO_SHEETS.md` and `sheet3d prompts`: a chat model turns a scenario into a cast list,
and the program writes the picture prompts for each character and prop from it, with the current
rules, file names and build commands. Tried on "the lion and the clever rabbit": a lion king, the
rabbit, a deer for the crowd, the crown as a separate prop, and the well, clearing and den as set
pieces for later. The cast list's rules steer away from what builds badly: long capes and robes,
hair over the face, open frames, see-through parts and garments of one colour.

Not yet: the chat model step isn't inside sheet3d (it needs a language model; a small local one
could run it later), and the browser page doesn't have it yet.

## Material regions (Dec 19, after round 10)

Every character build now splits the model into parts by colour, each with its own material, and
writes a second copy where each part's colour is one setting. On the cyclops: skin, tunic,
trousers and a dark-leather part; recolouring them works (purple skin, blue tunic). On the girl:
hair, skin, shirt, navy skirt with collar, socks, shoes and scarf. New commands: `sheet3d regions`
and `sheet3d recolour`.

Limits: parts of the same colour stay one part (the girl's skirt and collar), the cyclops's tunic
hem below the belt goes with the trousers, and the lion (tan fur, mane and dhoti) breaks into 11
small parts. The base body set (prompt section 8) is what separates clothes properly. MaterialCraft
materials can go on these parts in Blender or Godot now; joining it up automatically comes after
separate clothes.

## Round 10 (Dec 19): the cyclops and four props

### What I fixed

- **Upside-down hand close-ups.** The cyclops's hand pictures had the fingers pointing up. The
  reader now turns them over. It read palm 64%, fingers 30/36/29/15% of the hand.
- **Hands on heavy arms.** Chunky arms used to keep the outline's mitten hand. With hand close-ups
  given, they now get real fingers too.
- **Shoulders.** They are now placed a little under halfway from the armpit to the neck. That
  put the cyclops's at 1.70 m (the first build had 1.58 m, at the armpit), moved the lion's down
  6 cm, and left the girl's where they were.
- **Face painting for a single eye.** The face finder looks for two eyes, so the cyclops's face
  was painted from the front only above the eye. The face now starts no higher than 16% of the
  height below the top of the head.

### Results

- Cyclops: front and back match the pictures closely, the face is clean. The side picture shows
  the arm hanging lower than the front does, so the side and the angled views show the shoulder
  and upper arm with patches of tunic colour.
- Claypot: good, the handles keep their holes (`--keep-holes`). The inside isn't hollow: the top
  picture's opening is only painted on.
- Mace: good. It's held at its bottom end; `--offset` moves it up the hand.
- Turban: good, and it sits on the head bone.
- Crown: the front is good, but between the arches it fills in seen from the side, and there was
  no back view.

### Your questions

**MaterialCraft:** worth adding, a little later. It's MIT or Apache licensed, pure Rust, runs on a
CPU and has a command line, so it fits our limits. It makes tileable surface materials (leather,
woven cloth, rusty metal, stone) with colour, bump, roughness and metal maps. It doesn't recolour
what's painted on our models, so it pays off once each piece of clothing is its own material.

**Separate clothes, hair and materials:** yes, in this order:
1. **Material regions** (next round if you like): split the one painted texture into named parts,
   such as skin, tunic, trousers and belt, each with its own material. Then you can change a colour
   in Blender or Godot with one setting, and later put a MaterialCraft leather or cloth on a part.
2. **Clothes and hair as separate pieces over a base body:** this needs one more set of four
   pictures of the same character in a plain grey bodysuit and bald (prompt section 8). The body
   comes from that set; each garment and the hair come from the difference, all on the same
   skeleton. That makes clothes swappable and ready for cloth movement later.
3. **Fur:** keep it painted. Real strands are out of reach on a CPU-only setup.

A bodysuit is safer to ask for than a naked figure: image models often refuse nudity, and a
smooth suit gives the same body shape.

### Pictures I still want from you

1. If we go ahead with separate clothes: the base body set for the cyclops (section 8).
2. The crown's back view.

### Limits that remain

- Open frames (crown arches) fill in from the side.
- Hollow insides (the pot) aren't carved.
- Held props are gripped at their bottom end.
- Everything from rounds 8 and 9 (BoneDry, animation, loose clothes, painted fur).

## Round 9 (Dec 19): the lion in the dhoti

### What the lion showed, and what I fixed

- **Thin arms and spiky shoulders.** The mane hid the neck, so the program put the shoulders at
  the waist, and the angled pictures then cut the upper arms into thin fins. Shoulders are now
  found by following each arm in until it meets the body. This also moved the schoolgirl's
  shoulders up by 8 cm, where they belong.
- **Legs cut into strips.** The angled pictures don't agree on where the feet stand. They now shape
  only the part above the knees.
- **A close-up top view.** The top picture was taken from just above the head with perspective, so
  stretching it to fit made spikes. A top view that far off is now left out, with a note.
- **Hips too low.** The tail hanging between the legs looked like the crotch, and the dhoti hides
  the real one. Thin parts between the legs are now skipped, and long clothes fall back to hips
  at 47% of the height.
- **The hand close-ups had the dhoti in them** and the hand was tilted. The reader now keeps only
  the arm and hand and turns them upright: palm 71% of the hand, fingers 23/29/26/18%.
- **A seam across the lion's muzzle.** The face is now painted from the front picture down to
  below the chin, measured from the eyes when a muzzle or beard hides the chin.

### What I changed in the prompt

- Same pose in the side views (the lion's side view had the arms down).
- TOP view from far above, like a map.
- Hand close-ups with only the hand in the picture, fingers straight down.
- The side face close-up as a real profile, not half of the front.
- Section 6 on depth maps, section 7 with three props to test next.

### Depth maps (tested after round 9, with the model file you sent)

Image models can't give real depth maps, so the program now works depth out itself, as an
optional step (the `depth` folder, with its README). Depth Anything V2 Small (Apache 2.0) ran on
the CPU in about 1.5 seconds a picture. The engine has a new depth cut: it only cuts in, keeps the
side picture's outline, and leaves the edges alone.

On the lion it moved 2.4% of the surface by more than 1 cm (at most 3.9 cm): the dip between the
mane and the chest, the back of the mane, and the front of the dhoti, where the side picture's
hands had padded it out. It's a small correction, not new detail: the dhoti folds and the face
are a few pixels deep in a full-body picture. It may help more on props with hollows and on
close-ups. My cloud computer can't download models itself, so a new model has to come from you.

### Pictures I still want from you

1. **The three props** in section 7 of the prompt: a crown or turban, a mace and a clay pot.
2. **A LEFT side view** of the lion with the arms out like the front, to replace the side view.
3. A top view from far above, if the image model can manage it.

### Limits that remain

- **Generated angled views disagree.** They now only shape the body above the knees and never the
  arms, so their main job is colour. Where they disagree, the colours show patches (the dhoti).
- **Loose clothes are solid.** The dhoti is one piece with the legs; there's no cloth to move.
- **Fur and mane are a painted surface**, not strands. The mane's outline is kept.
- **The tail is part of the body mesh** with no bones of its own yet.
- BoneDry, animation: as in round 8.

## Round 8 (Dec 19)

### What I changed in the prompt

- The hand close-ups (views 11 and 12) are now used, and the view lines say which way up: wrist at
  the top, fingers pointing down, fingers spread with white space between them.
- A note on making hats and held items as props, then attaching them.

### Pictures I still want from you

1. **A character with hand close-ups**, made with the updated prompt, to test the hand reader on a
   real drawing rather than my test hand.
2. **A hat or held prop** (5 views) for that character, to test attaching on real pictures.
3. A prop or two with a handle, as before.

### Limits that remain

- **The hand reader needs separate fingers.** If the fingers touch in the close-up, it can't count
  them and falls back to typical proportions; the report says so.
- **The hat's placement is a first guess** from the head's shape; hair volume can make it sit high.
  `--offset` fixes it in one go.
- **No animation yet.** The hat swap from head to hand has to be keyed in Blender or Godot.
- **BoneDry isn't joined up yet:** its arm controls didn't move our joints, it dropped our texture,
  and cloth only moves once the body moves. Getting it working means changing how it treats our
  skeleton's joints, or how we hand our skeleton to it.

## Round 7 (Dec 19)

### What I changed in the prompt

- Characters: the front view must show the face straight on with eyes open and both eyes fully
  visible (new rule 12), because the builder now finds the eyes and chin to shape the face.
- Props: a hole you can see through (a handle) must show the plain background through it, and
  white parts of a prop are best avoided or named in the request, so `--keep-holes` can tell them apart.

### Pictures I still want from you

1. **A prop or two drawn with the props prompt**, one of them with a handle or another hole.
2. **A second character in another style** (realistic, or a chunky cartoon like the monkey). The
   face finder only knows human-like faces so far; this would show how it does on others.

### Limits that remain

- **Faces of animals and cartoon muzzles** aren't recognised, so they stay smooth. The relief is a
  light, general one: it doesn't copy a particular nose or cheekbone.
- **The inside of a cup or bowl** still comes out filled.
- **The monkey's sides** keep some soft bands, because its sheet has no 45-degree views.
- **Bigger files at the finer mesh:** the schoolgirl is now 17 MB (was 8.6 MB). Use `--detail 1`
  for background characters.
- **Windows builds** are rebuilt but untested on Windows.

## Round 6 (Dec 19)

### What I learned, and what I changed in the prompt

- The prompt now has a **props section** (`CHARACTER_SHEET_PROMPT.md`, section 5): one picture per
  view, five views, every surface opaque (clear glass would let the background show through).
- **No outline or glow** round the subject, and a **true straight-down top view**: both added to the
  rules, with fix-up lines for when the image model gets them wrong.
- **Face clear of hair** where the design allows (new rule 11).
- Face and hand close-ups are now optional: the program doesn't use them.

### Pictures I still want from you

1. **A real prop or two drawn by your image model** with the new props prompt, so I can test props
   from real pictures rather than my own test renders. A chair and a bottle would test two different paths.
2. **A second character** made with the updated prompt, ideally in a different style (realistic
   or chunky cartoon), to check nothing was tuned only for the schoolgirl.
3. The straight-down top view for the schoolgirl is still optional.

### Limits that remain

- **Flat face.** The head's outline matches the pictures; the face itself has no nose or brow shape,
  because outlines can't show shapes that face the camera. Fixing it needs a new idea: shading from
  the pictures, or a face template the builder fits. I can try the template next round.
- **Insides and enclosed holes of props** come out filled (a cup's inside, a mug handle's hole).
  Carve them by hand, or I can add an option that keeps enclosed holes for props drawn with opaque glass.
- **Fingers** are separate now but still close together, as in the pictures' pose.
- **Windows builds** are rebuilt each round but I can't run them on Windows here.

## Round 5 (Dec 18, after "Fix them")

### Pictures I still want

1. **A true top view, straight down** (optional, for heads). The current "top" picture is from the
   front and above, so it can't be used. A straight-down view would let the builder give the head
   its real depth instead of following the hair's outline.
2. **45-degree views for every character.** With them the model gets a sharp picture texture.
   Without them it falls back to blended colours, which are softer (the monkey shows this).
3. **Clean cut-outs, no glow.** Plain background, no white rim around the figure. A pale rim is read
   as part of the character and can end up on the body's sides.

### Pictures I no longer need

- **Hand close-ups:** the hands are now built from the forearm's width, so close-ups wouldn't change
  them. They'd only help later if we try to copy a specific hand pose.
- **45-degree face close-up:** it wouldn't fix the flat head, because the head's shape comes from the
  outlines, not the face picture. Skip it.

### Limits that remain

- **Head is a little flat and wide.** It follows the hair's outline, so at 45 degrees some hair from
  the front picture lands on the cheeks. Fixing it needs engine work: a head-shape rule, or the
  straight-down top view above.
- **Fingers read as a soft mitten from some angles.** They're separate and rigged, but close
  together. A finger-spread setting would help; I can add one.
- **Faint colour ring at the wrist** where the built hand meets the painted forearm.
- **Built hands only for slim arms** (under 2% of the height across). Chunky cartoon arms keep the
  outline hand, which has no finger bones.
- **Four-view sheets get soft colours.** See "45-degree views" above.
- **Clothing is part of the body.** The skirt and hair are one closed shell with the body, so they
  don't swing on their own. Separate cloth pieces would be a bigger feature.
- **Pose:** the model takes the arm pose of the front picture (A-pose here). A T-pose or A-pose sheet
  is best for rigging.

### A second opinion would help on

- Whether a modeller finds the 48-bone rig (with finger bones) easy to use in Blender, or would want
  a Rigify-compatible naming scheme.
- Whether blended colour or a sharp texture with some streaks is more useful for your videos.
