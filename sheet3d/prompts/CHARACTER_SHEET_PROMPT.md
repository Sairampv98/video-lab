# Prompts for image models: one picture per view (updated Dec 19, round 10; use this one)

**What changed in round 10** (from the cyclops and the four props):
- Hand close-ups can now be either way up: the program turns them. Wrist at the top is still best.
- Props: send the BACK view even when the prop looks the same from behind (the crown had none, so
  its back was copied from the front).
- Props with open frames (a crown's arches, a cage, a chair back) come out filled in between the
  frames when seen from the side: the program only cuts holes that the front and back pictures
  show. Nothing in the prompt can fix that yet.
- New section 8: the BASE BODY set for separate clothes and hair: a ready-to-paste prompt for an
  image model that takes reference pictures, for any character.

**What changed in round 9** (from testing the lion in the dhoti):
- Rule 5 now says the pose stays the same in the side views too. The lion's side view had the arms
  down and the hands together in front, so the side picture painted hands onto the hips.
- The TOP view line now asks for a camera far away, like a map. A top view taken from close above
  is now left out by the program, because it cut the head and shoulders into spikes.
- The hand close-up lines now ask for the hand alone, with no clothes or body beside it, and the
  fingers pointing straight down. The program now copes with a tilted hand and clothes in the
  picture, but a clean picture measures better.
- The face close-up of the side is a real profile of the whole head, not half of the front view.
- New section 6 explains depth maps: don't ask the image model for them.
- New section 7 lists the props to test next round.

**What changed in round 8:** the hand close-ups (views 11 and 12) are now used: the built hands take
their palm and finger lengths, finger widths and thickness from them. The view lines now say which
way up the hand goes (wrist at the top, fingers pointing down).

**What changed in round 7:** new rule 12 (face straight on, eyes open and fully visible in the front
view), because the builder now shapes the face from the eyes and chin it finds there. The props
prompt now covers holes and white parts.

**What changed in round 6** (from testing the schoolgirl, the monkey and five test props):
- Rule 2 now also bans a white outline or sticker border round the subject (the monkey's pale rim
  ended up on its sides).
- New rule 11: keep the face clear of hair where the design allows (hair hanging over the cheeks
  gets painted onto the face).
- The TOP view line is stricter: straight down and orthographic (the schoolgirl's top picture was
  taken from the front and above, so it couldn't be used).
- The face close-ups are now optional: the program doesn't use them, and the hands are built by the
  program, so hand close-ups aren't needed either.
- New section 5 has the prompts for **props**.

Your monkey sheet showed that image models repeat the front view and guess the angles when asked for
a whole sheet in one picture. Asking for **one view per picture**, with the front picture as the
reference, keeps every view exact. Use the main prompt once, then the follow-up prompt for each view.

## 1. Main prompt (first message, makes the FRONT view)

```
I need reference pictures of one character so a program can build a 3D model from them. The program measures the outline and colours of the character in each picture, so accuracy and consistency matter more than beauty. In this chat I will ask for one view per message. Start with the FRONT view.

Character: [who or what it is, body shape, height, clothes, colours, hair or fur, accessories]
Tail (if any): [its shape and where it points, for example "long, curving down and out to the character's own left, tip level with the knees"]
Style: [stylised 3D / realistic / cartoon]

Rules for every picture in this chat:
1. One view only: one character standing alone. No grid, no panels, no labels, no text, no second copy.
2. Square picture, at least 1024 x 1024 pixels. Plain, flat, pure white background. No floor, no horizon, no gradient, no shadow on the ground, no cast shadows, no reflections, no glow, and no white outline, sticker border or halo round the character: its own edge meets the white background directly.
3. Orthographic camera, like a technical drawing: no perspective, no lens distortion. The camera is exactly level at the character's mid-height, not looking up or down.
4. The whole character is in the picture, from the top of the head (or hat) to the soles of the feet, and the whole tail. It is centred, fills about 85% of the picture's height and has a small white margin all round. Nothing is cut off.
5. Always the same pose in every picture, the side views included: the arms never hang down by the sides or come together in front. Two legs: standing straight in an A-pose, arms straight and held about 40 degrees out from the body so there is clear white space between each arm and the body, hands open with fingers together and palms facing the legs, feet flat and about shoulder width apart with a clear gap between the legs, head level and looking straight ahead, mouth closed, neutral face. Four legs: standing square on all four straight legs, head level and looking ahead.
6. The tail keeps the same shape and position in every picture and does not touch the legs or body.
7. Even, flat studio light from all sides. No strong shadows on the body, no rim light, no bright highlights. Colours as they really are.
8. A crisp, clean outline. Short, tidy fur or hair with no loose strands. No motion blur, no depth of field.
9. Nothing in the hands, no props, nothing floating. No logos, brand names or writing anywhere.
10. The character stays exactly the same in every picture: the same design, proportions, colours, clothes, size and pose. Only the camera moves round it, as if the character stood still on a turntable.
11. Keep the face clear: where the design allows, hair falls behind the ears or behind the shoulders rather than over the cheeks, so the whole face and both ears can be seen from the front.
12. In the FRONT view the face looks straight at the camera with both eyes open and fully visible: no hair, hat brim, glasses glare or shadow across the eyes, nose or chin.

Now draw the FRONT view: the character faces the camera straight on, and we see its whole face and chest.
```

## 2. Follow-up prompt (one message per view)

Paste it once for each view below, replacing the last line with that view's line. If the image
model lets you attach a picture, attach your FRONT picture each time.

```
Same character, same pose, same size, same lighting, same plain white background, and all the same rules as before. Use the FRONT picture as the reference: do not change the design, clothes, colours, proportions, pose or tail. The character stands still and only the camera moves round it, staying level at mid-height.
The top of the head and the soles of the feet are at the same height in the picture as in the FRONT picture.

Now draw this view: [VIEW LINE]
```

View lines, in order of importance:

1. `BACK: the camera is directly behind the character. We see the back of the head and the whole back, and no part of the face.`
2. `LEFT SIDE: an exact side profile of the character's own left side. The character faces the LEFT edge of the picture. Only one eye is visible.`
3. `FRONT-LEFT, 45 degrees: the camera is halfway between the front and the character's own left side. The face points toward the LEFT edge of the picture, and we see the face and the left side equally.`
4. `FRONT-RIGHT, 45 degrees: the camera is halfway between the front and the character's own right side. The face points toward the RIGHT edge of the picture, and we see the face and the right side equally.`
5. `RIGHT SIDE: an exact side profile of the character's own right side. The character faces the RIGHT edge of the picture. Only one eye is visible.`
6. `BACK-LEFT, 45 degrees: the camera is halfway between the character's own left side and its back. The face points toward the LEFT edge of the picture and away from us; we see the back and the left side equally, and only the edge of the cheek.`
7. `BACK-RIGHT, 45 degrees: the camera is halfway between the character's own right side and its back. The face points toward the RIGHT edge of the picture and away from us; we see the back and the right side equally, and only the edge of the cheek.`
8. `TOP: the camera is far above the character and looks straight down, orthographic, with no perspective, like a map: the head looks no bigger than it really is compared with the feet, and the arms keep their full length. The character's front points to the TOP edge of the picture. We see the top of the head and hair, the shoulders, and the toes just past them. The face is NOT visible.`
9. (optional) `FACE CLOSE-UP, FRONT: head and neck only, straight on, filling the picture. Same light and background.`
10. (optional) `FACE CLOSE-UP, LEFT SIDE: the whole head and neck, an exact profile of the character's own left side, facing the LEFT edge of the picture. Not half of the front view: we see the side of the head, one eye, and the nose and chin in profile.`
11. (recommended) `HAND CLOSE-UP, BACK: the character's own left hand only, from the wrist to the fingertips, filling the picture top to bottom. The wrist is at the TOP edge of the picture and the fingers point straight DOWN. Fingers straight and slightly spread so there is clear white space between every finger, thumb relaxed out to the side, back of the hand facing the camera. The fingers point straight down, not at an angle. Only the hand and the end of the forearm: no clothes, belt or body beside it. Same light and background.`
12. (recommended) `HAND CLOSE-UP, SIDE: the same left hand seen from the thumb side, wrist at the TOP edge, fingers pointing straight DOWN, so we see the hand's thickness, fingers together. Only the hand and the end of the forearm: no clothes or body beside it. Same light and background.`

Views 1 to 7 give the shape and a sharp texture: without the four 45-degree views (3, 4, 6, 7) the
model gets softer, blended colours. View 8 helps the head. Views 9 and 10 aren't used by the program;
they're only for touching up the face by hand. Views 11 and 12 shape the hands: without them the
hands get typical proportions, sized from the forearm.

## 3. Fix-up prompts (when a picture comes out wrong)

- Wrong way round: `This faces the wrong way. In the LEFT SIDE view the character faces the LEFT edge of the picture. Redraw it.`
- Pose changed: `The pose changed. Redraw it with exactly the pose in the FRONT picture: arms straight and 40 degrees out from the body, feet shoulder width apart.`
- Shadow or floor: `Remove the shadow on the ground and the floor. The background is flat pure white everywhere.`
- Perspective: `The camera is looking down or has perspective. Redraw with a level, orthographic camera at mid-height.`
- Design drift: `The clothes/colours/tail changed. Match the FRONT picture exactly and redraw.`
- Outline or glow: `There is a white outline (or glow) round the character. Remove it: the character's own edge meets the plain white background directly.`
- Top view from an angle: `This top view is from the front and above. Redraw it looking straight down from directly above, orthographic, so the face is not visible.`

If it keeps drifting, start a new chat, paste the main prompt, attach your FRONT picture and say
"This is the FRONT view; keep this exact character", then use the follow-up prompt.

**Redoing one view from the review desk (Dec 20).** In video-lab, `pipeline.py desk projects/<id>/job.json` opens
the review desk. Its Pictures and prompts page shows each picture beside the prompt that asked for it, with a Copy
button. If one view is wrong, copy that view's prompt, add one fix-up line from the list above, make the picture
again in the same chat, and drop it on that view in the desk; the old picture is kept in `pictures/<id>/_old/`.
If the description itself was wrong (a colour, the clothes), change it in the desk, press Save to the script and
Make new prompts, and redo every view, because the views must match each other.

## 4. What to send back

Save each picture with these names and send them all together:

| View | File name |
|---|---|
| FRONT | front.png |
| BACK | back.png |
| LEFT SIDE | left.png |
| RIGHT SIDE | right.png |
| FRONT-LEFT 45 | a45.png |
| FRONT-RIGHT 45 | a-45.png |
| BACK-LEFT 45 | a135.png |
| BACK-RIGHT 45 | a-135.png |
| TOP | top.png |
| Face close-ups | face_front.png, face_left.png |
| Hand close-ups | hand_back.png, hand_side.png |

Command line, once you have them (characters):

```
sheet3d build --character --front front.png --back back.png --left left.png --right right.png --top top.png --angled a45.png:45 --angled a-45.png:-45 --angled a135.png:135 --angled a-135.png:-135 --hand-back hand_back.png --hand-side hand_side.png
```

Hats, swords and other things the character wears or holds: make them as props (section 5), then
put them on the character with `sheet3d attach character.glb hat.glb --bone head` (or
`--bone grip_r` for the right hand).

Angles: 0 is the front, 90 the character's own left side, 180 the back, -90 its right side.

Drawn sheets often turn their "45 degree" views less (the hare's are nearer 25 and 155 degrees). Since round 50 sheet3d checks
this on two-legged characters: after the first build it finds the angle each angled picture fits best and, where that is at least
10 degrees off and fits clearly better, builds again with it, keeping the build that matches better. `report.txt` says which
pictures moved. You can also give the true angle yourself (`--angled a45.png:25`).

## 5. Props (new in round 6)

Props use the same idea: one view per picture. Main prompt:

```
I need reference pictures of one object so a program can build a 3D model from them. The program measures the object's outline and colours in each picture, so accuracy and consistency matter more than beauty. In this chat I will ask for one view per message. Start with the FRONT view.

Object: [what it is, its size, shape, materials, colours, any parts that stick out such as handles or legs]

Rules for every picture in this chat:
1. One view only: the object alone. No grid, no panels, no labels, no text, no second copy, no hands holding it.
2. Square picture, at least 1024 x 1024 pixels. Plain, flat, pure white background. No floor, no table, no shadow on the ground, no reflections, no glow, no white outline round the object.
3. Orthographic camera, like a technical drawing: no perspective. Side views are exactly level with the object's middle; the top view looks straight down.
4. The whole object is in the picture, centred, filling about 85% of the picture, with a small white margin all round.
5. Even, flat light from all sides. No strong shadows, no shiny highlights, no mirror-like reflections.
6. Every surface is opaque: draw glass as frosted or tinted, never clear, so the background can't be seen through the object.
7. Where the object has a real hole through it (a handle, a ring, the gap between a chair's back and seat), the plain white background shows through the hole, with no shadow inside it.
8. Avoid pure white parts on the object itself; draw them off-white or light grey, so they aren't mistaken for background.
9. No logos, brand names or writing anywhere.
10. The object stays exactly the same in every picture. Only the camera moves round it, as if the object stood still on a turntable.

Now draw the FRONT view: the camera looks straight at the object's front, level with its middle.
```

Follow-up prompt: the same one as for characters (section 2), with "character" read as "object".
View lines for props:

1. `BACK: the camera is directly behind the object.`
2. `LEFT SIDE: the camera looks straight at the object's own left side, level with its middle. Its front points to the LEFT edge of the picture.`
3. `RIGHT SIDE: the camera looks straight at the object's own right side, level with its middle. Its front points to the RIGHT edge of the picture.`
4. `TOP: the camera is directly above and looks straight down, orthographic. The object's front points to the TOP edge of the picture.`

All five matter for props: the top view decides how round the object is. The program builds round
objects (vases, lamps, bottles) with Sculpta and boxy ones (tables, crates) with sculta on its own.

What a prop's pictures can't show: the inside of a cup, bowl or box; carve it by hand. A hole the
object surrounds, like the gap in a mug's handle, is filled unless you add `--keep-holes` (rules 7
and 8 make that work). Gaps open to the outside, like the space under a table or a lamp shade, are
always kept.

Command line for props:

```
sheet3d build --prop --front front.png --back back.png --left left.png --right right.png --top top.png --height 0.4
```

`--height` is the real height in metres. Add `--engine sculta` or `--engine sculpta` to choose the
engine yourself.

## 6. Depth maps and other maps (round 9)

Don't ask the image model for depth maps, normal maps or any other map beside the views. An image
model doesn't measure depth: it paints a picture that looks like a depth map, and each view's map
would disagree with the others in the same way the views already disagree on where the arms and
feet are. Wrong depth would make the model worse, not better.

Depth would help where outlines can't: hollows and bumps facing the camera, like eye sockets, the
folds of a dhoti, the gap between an arm and the body seen from the front. The reliable way is for
the program to work out depth from your plain pictures itself, with an open-source depth model
that runs on a normal computer without a graphics card. That's a possible next step; you only need
to keep sending the plain views.

What helps more than any map: the same pose in every view, an orthographic camera, and both side
views (LEFT and RIGHT).

## 7. Props to test next round

Make each one with section 5 (FRONT, BACK, LEFT, RIGHT and TOP, one picture each). These test what
props still need, and go with the lion:

1. A crown or turban for the lion's head (tests putting a prop on the head bone).
2. A mace (a club with a round head on a long handle) for his hand (tests a long, thin handle and
   the hand's grip bone).
3. A clay water pot with a spout and a loop handle (tests a hole the prop surrounds, and a round
   body with parts sticking out).

Name the files `crown_front.png`, `mace_left.png` and so on.

## 8. Base body set (for separate clothes and hair; works for any character)

The base body is the **same character, in the same pose, with its clothes and hair taken off**:
a plain grey suit without sleeves instead of clothes, and bald. Neck, arms, hands and feet show the
character's own skin, so nothing has to be repainted later. The program builds the body from these
pictures, and each garment and the hair from the difference with the normal pictures.

Use a new chat with an image model that takes a reference picture. Make the FRONT first, then use
it as a second reference for the other three views, so all four match.

**Message 1: attach your character's `front` picture, then send:**

```
This picture is the FRONT view of my character, for a program that builds a 3D model from pictures. Redraw exactly this character, from exactly this camera, in exactly this pose, size and position in the picture, with the same plain white background and the same flat, even light.

Change only this: take off all clothes, shoes, armour, jewellery and accessories, and the hair, and dress the character instead in a plain, smooth, close-fitting, mid-grey sports suit without sleeves. The suit covers the whole trunk, from the collarbones down, and the legs to the ankles. The neck, the arms from the shoulders to the fingers, and the feet are bare and show the character's own skin (or fur, or scales), in the same colour as its face and hands. The head is bald. The face and ears stay unchanged.

Keep the body's shape, proportions and muscles exactly as they would be under the clothes. Do not make it slimmer, taller or more muscular. No text, no labels, no second copy, no shadow on the ground.
```

**Messages 2 to 4: attach the new base FRONT picture and your character's picture of that view
(`back`, `left`, `right`), then send:**

```
The first picture is the base body FRONT view of my character. The second picture is the same character, with clothes and hair, from another camera. Draw the base body (the same grey suit without sleeves, bare neck, arms and feet, bald, the same body) from exactly the camera, pose, size and position of the second picture, with the same plain white background and flat light. Draw nothing from the second picture's clothes or hair.
```

Name them `base_front.png`, `base_back.png`, `base_left.png` and `base_right.png`, and send them
with the normal pictures. For the cyclops, the references are `front.jpg` for message 1, then
`back.jpg`, `left.jpg` and `right.jpg`.

If the model refuses or changes the body, say "a grey mannequin version of this exact character"
instead of "take off the clothes". A naked figure isn't needed, and many image models refuse one.

## 9. Words for each kind of subject

The main prompt asks for the same things of everything. These words are added for one kind, because each kind goes wrong
in its own way. `studio/tools/sheet_pictures.py make --kind NAME` puts them in; in a chat, paste them under the rules of
section 1 (or 5 for a prop). `Pose` replaces the pose in rule 5, each `Rule` is added at the end, and a line that starts
with a view's name is added to that view.

All kinds below can be built. `many_legs` and `tentacles` both use `sheet3d build --kind many-legs` and need the TOP picture.

### person

```
Pose: Standing straight in an A-pose: arms straight and held about 40 degrees out from the body, with clear white space between each arm and the body. Hands open, fingers together, palms facing the legs. Feet flat, about shoulder width apart, with a clear gap between the legs. Head level, looking straight ahead, mouth closed, neutral face.
Rule: The head and the arms keep exactly the same direction from the body in every view. They never turn toward the camera.
Rule: Pure white parts of the character are drawn light grey, so they aren't mistaken for the background.
LEFT SIDE: the profile of the nose, lips and chin is clear, and the near arm does not cover the chest's outline
RIGHT SIDE: the profile of the nose, lips and chin is clear, and the near arm does not cover the chest's outline
```

### two_legs_tail

A dinosaur, a kaiju, a lizard that walks upright.

```
Pose: Standing on two legs, body leaning as it naturally does. Both arms are held straight out to the sides, level, clear of the chest and of the hips. The legs are straight under the hips, side by side, with a clear gap between them. The tail points straight back in line with the body, without a bend to either side, off the ground and clear of the legs. Head level, looking straight ahead, mouth closed.
Rule: The head, arms and tail keep exactly the same direction from the body in every view. They never turn toward the camera.
Rule: Pure white parts of the character are drawn light grey, so they aren't mistaken for the background.
LEFT SIDE: the whole tail is visible to its tip, and both legs stand at the same place, so the near leg hides the far one
RIGHT SIDE: the whole tail is visible to its tip, and both legs stand at the same place, so the near leg hides the far one
TOP: the tail's real width and both arms are visible
```

### four_legs

```
Pose: Standing square on all four straight legs, each leg vertical under the body, with clear gaps between the legs. Head level, looking straight ahead along the body, mouth closed. The tail points straight back, clear of the legs, and does not hide the rump.
Rule: The head points exactly the same way as the body in every view. It never turns toward the camera, not even a little.
Rule: Thin parts such as ears, antlers and horns are complete to their tips in every view.
Rule: Pure white parts of the character are drawn light grey, so they aren't mistaken for the background.
FRONT: the sides of the chest are visible beside the head and between the legs
BACK: the camera is directly behind the tail, and the sides of the rump are visible on both sides of it
LEFT SIDE: the front legs stand at the same place, and so do the back legs, so each near leg hides the far one
RIGHT SIDE: the front legs stand at the same place, and so do the back legs, so each near leg hides the far one
```

### bird

```
Pose: Standing on two straight legs with a gap between them. Both wings are fully open and held straight out to the sides, flat and level, at the height of the back, not raised, not drooping and not folded. The body is level, the tail feathers point straight back. Head level, looking straight ahead, beak closed.
Rule: The feathers of a wing form one closed surface with a clean edge, without gaps between single feathers.
Rule: Both wings are complete to their tips in every view, inside the white margin.
Rule: Pure white parts of the character are drawn light grey, so they aren't mistaken for the background.
LEFT SIDE: the wing points at the camera, so only its thin edge is visible in front of the body
RIGHT SIDE: the wing points at the camera, so only its thin edge is visible in front of the body
TOP: the full shape of both open wings is visible
```

### winged_four_legs

A dragon, a griffin, a winged horse.

```
Pose: Standing square on all four straight legs, each leg vertical under the body, with clear gaps between the legs. Both wings are fully open and held straight out to the sides, flat and level, at the height of the back, not raised and not folded. Head level, looking straight ahead along the body, mouth closed. The tail points straight back, clear of the legs.
Rule: Each wing is one closed surface with a clean edge, complete to its tip in every view, inside the white margin.
Rule: The head points exactly the same way as the body in every view. It never turns toward the camera.
Rule: Pure white parts of the character are drawn light grey, so they aren't mistaken for the background.
FRONT: the body and the legs are visible below the wings
LEFT SIDE: the wing points at the camera, so only its thin edge is visible in front of the body
RIGHT SIDE: the wing points at the camera, so only its thin edge is visible in front of the body
TOP: the full shape of both open wings is visible, and the horns are at the TOP edge
```

### prop

```
Rule: Doors, lids and drawers are closed, and loose parts such as handles, rings and chains hang still in the same place in every view.
FRONT-LEFT 45: the camera stays level with the object's middle, so its top surface is not visible unless it slopes
FRONT-RIGHT 45: the camera stays level with the object's middle, so its top surface is not visible unless it slopes
BACK-LEFT 45: the camera stays level with the object's middle, so its top surface is not visible unless it slopes
BACK-RIGHT 45: the camera stays level with the object's middle, so its top surface is not visible unless it slopes
```

### fish

A fish, a shark, a whale.

```
Pose: Level, as if it hangs still in the air, with nothing under it. The body is perfectly straight from nose to tail. The side fins are held straight out to the sides, flat, clear of the body. The back fin stands straight up. Mouth closed.
Rule: Every fin is a closed surface with a clean edge, complete to its tip in every view.
Rule: Pure white parts of the character are drawn light grey, so they aren't mistaken for the background.
TOP: both side fins are visible at their full length
```

### snake

A snake, a worm, an eel.

```
Pose: Lying flat on its belly along the ground, like a straight stick on a table: the body is level from the head to the tip of the tail, never upright, not coiled, not curved, and the head is not raised. Head level, looking straight ahead along the body's line, mouth closed, tongue in.
Rule: The body is a little thicker and shorter than in nature, about twelve times as long as it is thick, so that it is not a thin line in the picture.
Rule: Because it lies down, it fills the picture's WIDTH in the side views, not its height.
Rule: Pure white parts of the character are drawn light grey, so they aren't mistaken for the background.
FRONT: only the face and the round front of the body are seen, because the body lies straight behind the head
BACK: only the tip of the tail and the round end of the body are seen, with the head behind them
LEFT SIDE: the body runs level across the whole cell, the head at the left edge and the tail at the right edge
RIGHT SIDE: the body runs level across the whole cell, the head at the right edge and the tail at the left edge
TOP: the back is seen, a straight body with the head at the top edge and the tail at the bottom edge
```

### many_legs

A spider, a crab, an insect. Only a spider has been tried.

```
Pose: Standing level with every leg spread straight out from the body like the spokes of a wheel, with clear white space between each leg and the next. No leg crosses or touches another one. The body is held clear of the ground.
Rule: The legs are a little thicker than in nature, and each one is complete to its tip in every view. The number of legs is the same in every view.
Rule: Pure white parts of the character are drawn light grey, so they aren't mistaken for the background.
TOP: every leg is visible at its full length, with white space between them
```

### tentacles

An octopus, a squid, a sea monster that stands on its arms.

```
Pose: The body stands upright in the middle. All its arms lie along the ground and spread straight out from under the body like the spokes of a wheel, evenly spaced and equally long, each one thick at the body and tapering to a point, with clear white space between each arm and the next. No arm is curled, raised, crossed or bent back, and none touches another one.
Rule: The arms are a little thicker than in nature, and each one is complete to its tip in every view. The number of arms is the same in every view.
Rule: The arms are held in exactly the same place in every view: nothing moves except the camera.
Rule: Pure white parts of the character are drawn light grey, so they aren't mistaken for the background.
TOP: every arm is visible at its full length, with white space between them
```

## 10. Paint over a rough model, so that the nine pictures agree

Picture models draw each view a little differently: on the fox, two pictures taken from opposite sides agreed only 72% at 45
degrees, so no single model can match both. `studio/tools/sheet_pictures.py repaint` films a rough model from nine exact
cameras, puts the nine pictures on one sheet and asks the picture model to paint over it with these words. Picture 1 is that
sheet; picture 2 is the FRONT picture of the first drawings. **Never send the whole first sheet as picture 2:** the picture
model then copies it, wrong cameras included.

```
Picture 1 is a sheet of nine photographs of one rough 3D model, taken by exact cameras: a grid of 3 columns and 3 rows. Picture 2 shows the colours and the face of the same {thing}, from the front only: {about}.

Paint over picture 1. Give back the same sheet: the same grid, the same nine cells in the same order, the same black lines, white background.

1. Every outline stays exactly where it is in picture 1. In each cell keep the position, the size, the pose, the direction it faces and the camera of picture 1. Do not turn it, do not straighten it, do not move a leg, do not redraw it from another side. Picture 1 decides the shape and the place of everything.
2. Take only the colours, the markings and the face from picture 2. Picture 2 does not decide the pose, the camera or the outline.
3. The nine cells show one single object. A marking, an eye, a nose or a colour border sits at the same place on the body in every cell that shows it.
4. The model is rough: it has smeared patches, doubled lines, jagged edges and stains. Replace them with the clean, smooth surface that the design has there. Small dents and spikes on an outline may be smoothed.
5. Flat, even light in every cell: no cast shadows, no floor, no highlights, no dark side, no gradient from the light. The same colour on every side of the body.
6. The camera is level with the middle of the body and far away. So in picture 1 the near feet and the far feet stand on the same height. Keep that: never show the subject from above, never move the far feet up.
7. No outlines drawn round the shapes, no text, no labels, nothing added.
```

One view alone (`redo` in such a folder); picture 1 is then the exact picture of that one view:

```
Edit picture 1. It is a photograph of a rough 3D model of a {thing}: {about}. Picture 2 shows its colours and its face, from the front only.

Give back picture 1 with its surface cleaned. Keep the outline exactly: the same position, size, pose, direction and camera, every leg where it is. The camera is level with the middle of the body and far away: never show the subject from above, never move the far feet up. Replace smeared patches, stains and jagged edges with the clean, smooth surface of the design. Flat, even light, no shadows, no floor, no highlights, plain white background, no text.
```

### By hand, without an API key

1. `sheet_pictures.py repaint MODEL.glb --pictures DIR --out DIR2 --dry-run` makes the files and sends nothing.
2. Open a new chat with an image model that can edit a picture. Attach `rough_sheet.jpg` first, then `design_front.jpg`.
   Paste the text of `prompt.txt`. Ask for the largest size it can give; 2K scored as well as 4K, smaller was not tried.
3. Save the answer and run `sheet_pictures.py cut ANSWER.png --out DIR2`. It names every view whose outline moved.
4. Look at the sheet yourself for what the check can't see:
   - nine cells in the same order, black lines between them, nothing written in them
   - the face only where the rough sheet has it: none on the BACK or TOP view
   - the same eyes, markings and colour borders in every cell that shows them
   - whole hands with the right number of fingers, whole sleeves, no leg missing or added
   - the same colour on every side, no shadow, no floor
5. If one or two views are wrong, tell the same chat which cell and what is wrong. If more are wrong, start a new chat. If the
   shape itself is wrong, the rough model is: take another one, because painting never repairs a shape.

### Which words and which picture model (measured Dec 24, round 56)

Every sheet below was drawn from the front picture of the same two people, a trader with a beard and a baker in an apron
dress, built with sheet3d and scored against its own pictures at the angles they were really drawn from (outline / colour,
mean of the tries). The sheets painted over our own first model agree partly with themselves, so look at the pictures too.

| Words | Camera guide | Picture model | Trader | Baker | What is seen |
|---|---|---|---|---|---|
| section 1 on one sheet (first drawings) | none | Nano Banana 3 | 94.0 / 91.5 | 93.3 / 93.5 | "45 degrees" is drawn at 25 to 30 |
| the same, with a grey mannequin | mannequin | Nano Banana 3 | 94.0 / 92.1 | 93.6 / 93.3 | right angles, but everybody gets the slim build of the mannequin |
| section 10 (`repaint`) | own first model | Nano Banana 3 | 96.3 / 96.9 | 94.4 / 94.6 | right angles and build; block hands stay in some views |
| **section 10 (`repaint`)** | own first model | **Nano Banana 2.1** | 95.9 / 94.0 | 95.6 / 96.8 | right angles and build, fingers in every view but the top; one try each |
| own model + first sheet as picture 2 | own first model | Nano Banana 3 | 95.8 / 91.9 | 93.7 / 92.9 | the best hands of Nano Banana 3 |
| own model + first sheet as picture 2 | own first model | Nano Banana 2.1 | 94.1 / 90.4 | 93.5 / 94.9 | copies the cameras of the first sheet; the top view was rejected both times |
| one view at a time, `studio/tools/colab_qwen/qwen_jobs.py` | own first model | Qwen-Image-Edit 2509 on a free T4 | 96.4 / 95.1 | 96.8 / 97.2 | right angles and build; block hands in the side views; the baker's top view was wrong; a third person, a police officer: 93.7 / 94.8 (`studio/guides/qwen-on-colab.md`) |

- Words alone don't turn the camera. The guide has to be the character's own first model.
- A sheet costs about $0.05 with Nano Banana 3 and $0.07 with Nano Banana 2.1 at 2K.
- Better pictures alone did not make better hands: sheet3d still builds a block where the pictures show fingers.
- `sheet3d/devtools/prompt_lab.py` draws, scores and lists such sheets. Add a line here when a new picture model is tried.

## Round 11 notes (Dec 21): grey clay pictures and long ears

- A plain grey or white clay render (no colours, no clothes) on a pure white background now builds: the models step
  sees that the subject has no colour and counts only near-white as background (`--shadow 4`). Keep the background
  pure white and the subject at least a little grey; a pure white body still can't be told from the background.
- Long ears (a hare, a rabbit) no longer confuse the neck and head bones: the neck is found from where the arms meet
  the body, and the head bone stops at the top of the head between the ears.
- Short legs that part at 20 to 30% of the height (a hare, a chibi) keep their own hips; only legs that part near the
  feet (a long robe) get hips put at 47%.
- Clay pictures make a grey model. For colour, either send coloured pictures, or recolour the parts later
  (`sheet3d recolour`), or keep the grey pictures as the base body (section 8) once clothes are built separately.

## Round 15 notes (Dec 21): no change to the prompts

- The prompts above stay as they are; the pictures already sent (lion, hare, crown, well) built without fixes this round.
- The review desk no longer offers "Edit in Blender" on a stand-in, because the next run makes the stand-in again and
  the edit would be lost. It says which pictures to add instead. Today that is only `forest_deer` (lion_and_rabbit).
- A character's voice is set by its `who` in `script.json` (`voices`), not by the pictures. A talking character now
  moves its talk clip on its own lines, with or without a jaw.
- Big pictures no longer make huge models: a character built over 300,000 triangles (a prop over 80,000) is built again
  at a lower detail (the lion 563k to 310k, the hare 470k to 277k, the crown 213k to 60k). Sending bigger pictures
  therefore doesn't add detail past that; a script asset can raise its own `max_triangles`.
- The face search now says when it found no eyes or no mouth line (`bones.py face` exits with 3). Clear eyes and a
  visible mouth line in the front picture (rule 11) are what it needs.

## Round 17 notes (Dec 21): the pictures also make the thumbnails

- No change to the prompts. The thumbnail step now draws each character from its own 3D model (three.js), in a pose
  of its clips and turned toward the title, so a clear front face and the costume colours in the pictures show up on
  the video's thumbnail too. A grey clay picture gives a grey figure there (the hare today).

# System prompt for image models: character and prop sheets for sheet3d

Paste the block below as the system prompt (or the first part of the prompt) in your image model.
Then describe the character or prop in one or two sentences, using the short template at the end.

Use an image model whose licence lets you use the output (for example an Apache-2.0 or MIT model,
or a hosted service whose terms you accept). Your own rules still apply: no FLUX.1 dev, Ideogram 4.6,
Qwen-Image 2.1, no logos or real brands, and a real person's likeness only from a photo they gave you
with their consent.

## Turnaround sheet (8 angles plus top and bottom), Dec 18

This is the sheet the next version of sheet3d builds from. More angles carve the body much closer
to its real shape than 4 to 6 views can. Paste this into the image model, with your description:

```
Create a 3D turnaround reference sheet of [DESCRIBE YOUR CHARACTER: who it is, body shape, clothes, colours, hair].

Layout: one image, at least 2048 pixels wide, with 10 equal panels in 2 rows of 5. Each panel has a thick dark border and a plain white background. Put the label under each panel, outside the border.
Row 1: 1 FRONT, 2 FRONT-LEFT, 3 LEFT, 4 BACK-LEFT, 5 BACK
Row 2: 6 BACK-RIGHT, 7 RIGHT, 8 FRONT-RIGHT, 9 TOP, 10 BOTTOM

The views, as if the character stands still on a turntable and turns 45 degrees between panels:
1 FRONT: facing the camera.
2 FRONT-LEFT: turned 45 degrees, so we see the face and the character's own left side equally.
3 LEFT: exact side view of the character's own left side; the character faces the LEFT edge of the panel.
4 BACK-LEFT: 45 degrees between the left side and the back.
5 BACK: the back, facing away from the camera.
6 BACK-RIGHT: 45 degrees between the back and the character's own right side.
7 RIGHT: exact side view of the character's own right side; the character faces the RIGHT edge of the panel.
8 FRONT-RIGHT: turned 45 degrees, so we see the face and the character's own right side equally.
9 TOP: looking straight down from above, head toward the top of the panel.
10 BOTTOM: looking straight up from below, head toward the top of the panel.

Rules for every panel:
- Orthographic camera at the character's mid-height, no perspective, no tilt, no foreshortening.
- The same character, the same pose and the same size in every panel. In panels 1 to 8 the top of the head and the soles of the feet sit on the same two lines across the whole row.
- Pose: standing A-pose, arms held 40 degrees away from the body with a clear gap between arms and body, legs slightly apart with a gap between them, fingers together, mouth closed, neutral face. For an animal: standing on all fours, legs straight, tail held out from the body.
- The whole character fits inside the panel with a small margin. Nothing is cut off.
- Flat, even studio light. No shadows on the ground, no cast shadows, no rim light, no glow, no background objects, no text other than the labels.
- No props in the hands unless I ask for them.
- Clean, sharp outline against the white background.
```

If the model mixes up views or changes the character between panels, make the FRONT view first,
then make each other view as its own picture with the FRONT picture as the reference image and the
same description, changing only the view line.


## Why the current sheets needed more

Your four test sheets were good for a person to look at, but the builder reads them like a
technical drawing, and these things hurt it:

- On both fox sheets the RIGHT panel is the LEFT view again, facing the same way. The tool now
  notices this and mirrors the left view, but a real right view is better (fur and markings differ).
- The panels are drawn with a perspective camera and soft studio shadows. The builder treats every
  view as a straight-on (orthographic) projection, so perspective makes legs and ears a little wrong,
  and shadows under the feet get glued to the model unless removed.
- Panels are not all at the same scale (the TOP and BOTTOM panels are smaller than FRONT). The tool
  rescales by the model's box, which works, but small panels lose detail.
- Glass and see-through parts (the capsule) look like holes from the side. The tool closes them by
  default; it cannot know what is glass unless you say so.
- 3/4 views, close-ups and the jump pose are ignored by the builder. They help you when you touch the
  model up by hand, so keep them, but they do not make the automatic model better.
- Fur, hair and soft edges blur the outline, so the outline comes out a little puffy.

## The system prompt

```
You make orthographic turnaround sheets that a computer program will read to build a 3D model.
Accuracy and consistency matter more than beauty. Follow every rule.

CANVAS AND LAYOUT
- One image, landscape, at least 2048 px wide.
- Pure flat light-grey background (#EEEEEE) everywhere. No gradient, no floor, no horizon,
  no texture, no vignette, no drop shadows, no contact shadows, no reflections, no glow, no particles.
- A grid of equal square panels, each with a thin solid black border (3 px) and a short label
  in plain black capital letters directly ABOVE the panel, outside the border.
- First row, in this order: FRONT, BACK, LEFT, RIGHT.
- Second row, in this order: TOP, BOTTOM, FRONT 3/4, BACK 3/4.
- Optional third row for close-ups (see below). Every label is used once only.

CAMERA
- Every panel in the first two rows is a true ORTHOGRAPHIC view (no perspective, no lens
  distortion), camera exactly level and square to the subject.
- FRONT looks at the subject's face/front. BACK is the exact opposite.
- LEFT shows the subject's own left side, so the subject faces toward the LEFT edge of the panel.
- RIGHT shows the subject's own right side, so the subject faces toward the RIGHT edge of the panel.
  LEFT and RIGHT must be different images and must face opposite directions.
- TOP looks straight down, with the subject's front pointing to the top of the panel.
- BOTTOM looks straight up, with the subject's front pointing to the top of the panel.
- The same scale in every panel: a 1 m object is the same number of pixels in every view.
  The subject fills about 80% of the panel in its largest view and is centred.
- The same height line: in FRONT, BACK, LEFT and RIGHT the feet (or base) sit on the same pixel
  row and the top of the head (or top of the object) is on the same pixel row.

SUBJECT
- Exactly the same design, colours, proportions and accessories in every panel.
- Even, flat, shadowless lighting from the front (like an albedo / base-colour texture).
  No rim light, no ambient occlusion, no specular highlights.
- Crisp, clean outline against the background. Short, neat fur or hair at the silhouette;
  no wispy strands sticking out.
- Nothing touching the panel border. No props held unless asked.
- No text, logos, brand names or symbols on the subject unless asked.

FOR A HUMAN OR OTHER TWO-LEGGED CHARACTER
- Neutral A-pose: standing straight, legs slightly apart (a gap between the legs in FRONT view),
  arms held 30-45 degrees away from the body so there is clear background between arm and torso
  in FRONT and BACK views, hands open and relaxed, fingers together.
- Arms must NOT overlap the torso in LEFT and RIGHT views; if they must, keep them straight down
  along the body seam.
- Face neutral, mouth closed, eyes open looking forward.
- Tight or simple clothing preferred; loose capes or long skirts hide the legs.

FOR A FOUR-LEGGED CHARACTER
- Standing square on all four legs, all four feet on the ground, head level and looking forward,
  tail held out straight behind (not curled over the back, not touching the legs).
- In LEFT and RIGHT views the near and far legs should be slightly apart so the gaps between the
  legs are visible.

FOR A PROP (hard-surface object)
- Upright in its natural resting position, no tilt.
- Mention in the label line which parts are see-through, for example "LEFT (glass sides)".

THIRD ROW (optional, for hand touch-up)
- FACE FRONT and FACE SIDE close-ups at 2x scale, orthographic, same lighting.
- Any detail that the main views hide (inside of a hand, under a hat brim, a buckle).
```

## Template for your own request (after the system prompt)

```
Subject: <what it is, in one sentence: species/type, age, build, height in metres>.
Style: <low-poly / stylised / realistic / toon>, colours: <main colours>.
Clothing or parts: <list>.
See-through parts: <none / glass panels on the sides / ...>.
Make it a <human / four-legged / prop> sheet.
```

Example: "Subject: a small red fox cub, 0.5 m long including the tail, stylised low-poly.
Colours: orange body, white chest and tail tip, dark brown legs. See-through parts: none.
Make it a four-legged sheet."

## Checking a sheet before you build

Open it in sheet3d (GUI or `sheet3d panels SHEET.png`) and check:

1. It finds 8 or more panels and gives panels 1 to 6 the views FRONT, BACK, LEFT, RIGHT, TOP, BOTTOM
   (fix any wrong one in the drop-down, or with --views on the command line).
2. LEFT and RIGHT face opposite ways.
3. The "views used" picture shows clean white shapes with no shadow blob under the feet.
   If a shadow remains, lower "shadow" in the settings.

## Round 19 notes (Dec 21): the base body set is now used

- Section 8's base body pictures now make clothes and hair their own pieces. Name them `base_front.png`,
  `base_back.png`, `base_left.png`, `base_right.png` and put them in the character's picture folder beside the normal
  ones; the models step builds the body from them and splits the clothes and hair off by itself (`studio/LAYERS.md`).
- Keep the base set in exactly the camera, pose and size of the normal set: the split compares the two models point by
  point. The suit must stay plain mid-grey: a coloured suit is taken for clothes.
- Without the base set, the review desk can still split a built character by its colour parts (no body under them).

## Round 20 notes (Dec 21): four legs, hands, a sample

Nothing changes in the prompts themselves. What changed in how the pictures are used:

* **Four-legged characters:** the 45-degree pictures now colour the model but no longer shape it. The forest deer's
  45s turned its head a little, and that was enough to cut its thin legs, antlers and snout into sticks; built from
  the front and both sides, it keeps them. The 45s still matter for a sharp texture, so keep asking for them. A
  straight BACK view (row 4b) shapes the rump and tail.
* **Two-legged characters:** every 45-degree picture gets a score for how far its outline lies inside the one the
  front and side pictures predict (in `report.txt`). One under 90% colours the model only. A score well under the
  others means that picture moved the head or a limb: make it again with the "only the camera moves" line.
* **Hands** take their colour from the hands in the front picture now, so any skin colour, or a glove, comes out
  right. In the A-pose the hands need some white around them in the front picture for this.
* **Fingers:** `"finger_spread": 2` on a character fans the built fingers apart if they read as a mitten.
* **A CC0 sample** (`studio/projects/cc0_sample/`) shows what pictures that work look like: eight views of a CC0 model,
  rendered in the A-pose on white by `studio/tools/sheet_views.mjs`, which can make the same set from any GLB.

## Round 21 notes (Dec 22): head shape

Nothing changes in the prompts. The 45-degree pictures are now slid sideways to where they fit the front and side
outlines best before they shape the model (`report.txt`: "moved 4.9 cm sideways to fit"). Before, the engine's own
guess of where they sit could be a few centimetres off, and that carved the head flat at the front or pointed at the
back. A move of more than a few centimetres is normal for a figure whose feet or face reach well forward; a move
close to a sixth of the picture's width (the most it looks) means that picture shows another pose.

## Round 22 notes (Dec 22): face template

Nothing changes in the prompts, but the side views matter more now: the nose is taken from the LEFT picture's profile.
Ask for a clean profile with the face turned exactly sideways, not three-quarters, and nothing (hair, a hand, a scarf)
in front of the nose or mouth. The report says what it found ("face template: a nose 5.1 cm long standing out 1.8
cm"). A snout or a beak is left as the outlines make it. If the nose comes out wrong, delete the two "face template"
lines in `model.sculpta` and put `left="left_mask.png"` back in the hull line.

## Round 23 notes (Dec 22): four-legged characters from above

Nothing changes in the prompts. For a four-legged character the BACK view now matters as much as the FRONT: sheet3d
works out the body's outline from above from them, taking the rump's and tail's width from the back picture and the
head's and chest's from the front one. A straight back view (row 4b for the forest deer) makes the rear of the body
much better. A real TOP view, when there is one, is used instead.

## Round 24 notes (Dec 22): four-legged bodies are round

Nothing changes in the prompts. A four-legged character's body is now round in section instead of a box: as tall as the
side picture shows, and as wide as fits inside the FRONT and BACK outlines at every height. So those two pictures should
show the body's sides beside the head and the legs, with the legs straight under the body and the tail not hiding the
rump. A head wider than the body no longer widens it.

To get the plain hull back, take `| keep(barrel, ...)` off the hull line in `model.sculpta`. `report.txt` says when the
body could not be measured (its sections then stay squarish). Heads and tails are not rounded yet.

## Round 25 notes (Dec 22, 2026)

- **One sheet instead of nine pictures.** `python -I studio/tools/sheet_pictures.py make --about "..." --out DIR` asks for
  all nine views in one 4K picture and cuts it up. It fills in the prompts of sections 1 and 5 above. `cut` takes a sheet
  made in a chat; `redo a135` makes one bad view again. It costs money (about $0.13 a sheet).
- **Style:** "matte clay figure, simple rounded forms, solid colours, almost no texture" gave the best models.
- **Wings:** spread them flat and straight out to the sides, and always give the TOP view: without it no wings are made.
- **TOP view:** the head must point to the TOP edge. sheet3d now relies on that; before, it guessed and could turn the
  picture back to front.
- `python -I studio/tools/match_views.py model.glb --pictures DIR` says how closely the model matches each picture.
- **Tail on two legs** (a dinosaur, a kaiju): the side view must show the whole tail, straight out behind the legs. The TOP
  view is not required, but it places the arms and shows the tail's real width.
- **Each kind has its own words** (section 9): `sheet_pictures.py make --kind bird` and so on. It also prints the build
  command with the pictures that kind needs. On our samples the two front 45 degree pictures did not improve the outline: a
  T-rex went from 92.3 to 88.9%, a kaiju from 91.5 to 89.9%, a person from 85.7 to 84.9%, and a fox, a dragon and a
  seagull stayed the same. So sheet3d leaves them out with a tail or wings on two legs, and `bird` has none in its
  command; the others keep them, for the colours and a person's head. The sheet still has all nine views, to measure the model with.
- **Look at every sheet before building.** One of eight had BACK-LEFT 45 and BACK-RIGHT 45 swapped (the names have to be
  swapped back by hand; the outline alone can't show it), and two came out as cartoons with black lines.
- The space between legs that meet at the feet, or that a shadow on the ground joins, is opened by itself now. It must be
  exactly the background's colour: a grey shadow between the legs still becomes part of the model.
- **Snakes:** the first words gave a snake standing upright like a post. "Lying flat" alone was not enough; saying where the
  head and the tail are in each cell fixed it. Its 45 degree views are still drawn from above, so the build leaves them out.
- **Fish:** always give the picture from above, or sheet3d can't find the side fins. The 45 degree views are left out: on the
  fish they gave hard seams and no closer match. Don't ask for a clownfish: the sheet came out close to a well-known film
  character. Describe your own colours and markings instead.
- **Wings on a chubby character:** a head wider than the body hides, from the front, where the wings start. sheet3d now
  follows each wing inward from its tip in the front and top pictures, so the wings are joined to the body. A picture
  from above with clear space between the head and the wings helps. Wings that sweep back past the body lose that tip in the side view.

## Round 26 notes (Dec 22, 2026): many legs and tentacles

- **The TOP picture decides.** Only there does each leg show on its own, so sheet3d traces the legs in it and stops with a
  message when it is missing or shows fewer than three legs. White space between the legs matters more than detail.
- **Picture models look down on these animals**, by 16 to 24 degrees, even when the prompt asks for a level camera, and may
  turn them: the octopus was drawn 23 degrees off, so that no arm points at the camera. sheet3d measures this and corrects it
  (see "pictures not taken by a level camera" in report.txt). The 45 degree pictures help it, so give all four.
- `report.txt` says how well the leg heights fit the pictures: about 0.2 to 0.4 on our three animals.
- Compare such a model with `match_views.py --look-down` as well, which also tries cameras from above.
- Look at the model, not only at the score: a spider in five loose pieces scored as high as a whole one.

## Round 27 notes (Dec 22, 2026): pictures that agree

- Section 10 is new: `sheet_pictures.py repaint` paints over exact pictures of a rough model. Outlines stayed 98 to 99% in
  place and opposite views agree 98 to 99%, on the fox, the spider and the octopus. One 4K sheet each.
- The first try sent the whole first sheet as the design. The picture model copied it: opposite 45 degree views agreed 72%, as
  before. With only the FRONT drawing it kept the cameras.
- The new pictures keep the rough model's faults: the octopus's raised arms became flat, and one spider foot has a spike.
  Look at `rough_sheet.jpg` first (`--dry-run` makes it and costs nothing).
- Give sheet3d the 45 degree pictures of such a set for four-legged animals too: the fox's colour went from 91.6 to 93.5%.
- All results, outline / colour in %, mean of nine views, `--detail 1`:

  | | Against the new pictures | Against the first drawings | Old model against the first drawings |
  |---|---|---|---|
  | Fox (rough model: TRELLIS, 4 pictures) | 91.3 / 93.5 | 81.6 / 78.8 | 87.8 / 82.3 |
  | Spider (rough model: sheet3d) | 93.4 / 85.5 | 71.7 / 71.9 | 73.1 / 71.0 |
  | Octopus (rough model: sheet3d) | 94.1 / 90.1 | 82.6 / 66.4 | 82.0 / 66.9 |
  | Person (rough model: TRELLIS, 4 pictures) | 91.9 / 90.7 | 85.7 / 82.5 | 85.4 / 83.2 |

- The person's torn sleeves came from the 45 degree drawings, which disagree with the straight ones. With the new pictures the
  big holes are gone; the underside is still ragged. The check named the person's FRONT view (94.2% kept, the limit is 95%); it was good enough to build from.
- Without an API key the same step works by hand in an image chat: see "By hand" in section 10. A test covers the checking;
  no real chat was tried.

## Round 28 notes (Dec 22, 2026): hands and sleeves

- Nothing in the prompt changes. The lump over the built hands and the torn sleeves were sheet3d's, not the pictures': the
  arm's line ran along the arm's lower edge in an A pose. It now follows the arm's middle in the front picture, and the
  outline's own hand is cut away whole. See DECISIONS row 15b-20.
- Keep asking for the A pose with the arms 40 degrees out and the hands hanging open: the arm's middle is found row by
  row in the front picture, which needs white space between the arm and the body.

## Round 29 notes (Dec 22, 2026): the arms' depth from the 45 degree pictures

- Nothing in the prompt changes. sheet3d now reads how far forward each arm hangs from the pictures taken part way
  round, where two or more agree within 3% of the height (CC0 walker: its 45 degree views match 90% instead of 79%).
- This is one more reason for 45 degree pictures that really are 45 degrees and agree with each other (section 10,
  `repaint`): the sample person's drawn 45s read the arms 15 cm apart, so they are not used for this.

## Round 30 notes (Dec 22, 2026): how square the trunk is, from the 45 degree pictures

- Nothing in the prompt changes. sheet3d now reads how square a standing body is in section from the widths the 45
  degree pictures show, and uses it from the crotch to the base of the neck; the head and the legs stay round. The
  report says so ("the 45 degree pictures agree that the body is squarer than an ellipse in section: exponent ...").
  CC0 walker 93.1 to 94.4% outline, doctor 92.5 to 94.7%.
- It needs at least two pictures taken part way round, nearer 45 than 30 or 60 degrees, that agree on the body's width
  within 4%. Drawn 45s that disagree more than that leave the sections as ellipses, as before.

## Round 31 notes (Dec 22, 2026): the back of the shoulders, from the 45 degree pictures

- Nothing in the prompt changes. Across the shoulders sheet3d now reads the front half and the back half of the body
  apart from the 45 degree pictures (the back across the shoulder blades is much squarer than the chest). The report
  names the exponents: "trunk front ..., back ...; shoulders front ..., back ...".
- The back half is read from the 135 degree pictures' edges too, so a sheet with all four angled views (45, -45, 135,
  -135) gives the surest result.

## Round 32 notes (Dec 23, 2026): the top picture on two legs

- Nothing in the prompt changes. On a two-legged character the top picture is used only when its length and width fit the
  front and side pictures to within about 22%; otherwise the report says it was left out. A misfit one did more harm than
  good (a flattened nose, ridges down the chest), and a two-legged body builds well without it.
- The arm now keeps its round shape above the armpit, so arms held clear of the body (the A pose) give the best shoulders.

## Round 47 notes (Dec 23, 2026): an open coat

- Nothing to change in the prompt. A long open coat whose back shows between the legs in the front picture now leaves the
  gap open, with the coat's back behind the legs. It is found by colour, so trousers that differ from the coat's lining
  help; trousers in the coat's own colour leave the gap closed, as before.

## Round 43 notes (Dec 23, 2026): the neck

- Nothing to change in the prompt. The 45 degree pictures no longer cut level grooves round the neck. Build an older
  character again to lose them.

## Round 42 notes (Dec 23, 2026): fingertips

- Nothing to change in the prompt. Hands drawn as one piece (fingers together, no thumb apart) whose fingertips curl in
  toward the leg now end round, seen from the side. Build such a character again to lose the flat cut and the nub under it.

## Round 41 notes (Dec 23, 2026): wrists

- Nothing to change in the prompt. Where fur or bare skin runs into the hand, the model now does the same; a sleeve that ends at the
  wrist keeps its edge if its colour is clearly another one than the hand's.

## Round 40 notes (Dec 23, 2026): the same light in every picture

- Ask for the same soft light from all sides. A bright front and a dark back are evened out where they meet on the arms, but
  the line between them can still be seen from close by.

## Round 39 notes (Dec 23, 2026): line drawings

- A drawing with a dark line round the figure can be used as it is: the line is taken off before the model is painted.
  Lines inside the figure (seams, pockets, fingers) stay.

## Round 38 notes (Dec 23, 2026): arms and long hair

- Nothing to change in the pictures. Build a character with built hands again to lose the ridge and the rough marks above
  the wrist, and one with long hair to lose a loose slab on its back.

## Round 37 notes (Dec 23, 2026): thick sleeves

- Nothing to change in the pictures. A figure with thick sleeves used to get its shoulders at the waist. Build an older
  character with thick sleeves again to get the right shoulders.

## Round 36 notes (Dec 23, 2026): pockets, belts and folds on two legs

- Nothing to change in the pictures. A pocket, a belt or a fold that sticks out a little no longer cuts a level ledge across
  the body. Its colour stays; its shape becomes a soft bulge. Build an older character again to get this.

## Round 35 notes (Dec 23, 2026): shoes on two legs

- Nothing to change in the pictures. A flat shoe used to get a spike on its instep or a knob on its tip, from the foot bone;
  the bone now ends at the ball of the foot, inside the shoe. Build an older character again to get this.

## Round 34 notes (Dec 23, 2026): tails, hands and the chest on two legs

- Nothing in the prompt changes.
- A tail that hangs behind the legs is built round when the side picture shows it clear of the legs and the front (or
  back) picture shows it between them. Hidden in one of the two, it stays as wide as the legs.
- The hands' colour comes from the front picture, the back picture and the close-up of the back of the hand, whichever is
  brightest. A palm in shade no longer darkens the built hands.
