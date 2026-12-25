# What makes a shot look made by a computer

The list for step 4 of SKILL.md (six stills) and for the review desk's stage pages. Work down it in this order, because each
group hides the ones below it: a wrong light makes every surface look wrong, and a floating cup makes nobody look at its glaze.
Name the three worst things you see, fix the first, and look again.

## 1. Light

- **No dark side.** Everything is lit from everywhere. Let one side of each thing fall into shadow; the key light comes from one place.
- **Shadows the wrong colour.** Outside, shadows are a little blue (sky) and light is a little warm (sun); indoors the other way round
  is common. Grey on grey reads as a test render.
- **Fog or rays with no light behind them.** Haze shows only where light passes through it. Place the light, then the haze.
- **Black that is grey, or grey that is black.** Usually the picture was tone-mapped twice or a colour map was read as data.

## 2. Contact

- **Things float.** Every object that rests needs a dark line where it meets what holds it up, darker than the shadow round it.
- **Feet that slide.** A planted foot must not move (`film.py motion` counts it). A hand that holds must not pass through.
- **Things pass through each other.** Cloth through a leg, a cup through a table, hair through a shoulder.

## 3. Scale

- **Toy world.** Big things that move quickly, blur that is too strong for the lens, or texture grain that is too coarse for the
  size. Give everything its real size in metres and let heavy things move slowly.
- **The camera at the wrong height.** A person's eye line is about 1.6 m; a child's view, a cat's view or a crane all say something.

## 4. Material

- **One roughness everywhere.** Real surfaces are rougher where hands touch, shinier where they are polished, dusty on top.
- **Clean and new.** Add the history: a worn edge, a water stain, scratches near a handle, dust in corners.
- **Copies.** The same tree, rock or window over and over, all turned the same way, all the same size. Vary size, turn, colour and
  spacing from a seed, and leave a gap somewhere.
- **Bumps too big.** Surface detail sized to the object instead of the world: a hill with pores the size of rocks.

## 5. Camera

- **A camera that starts and stops like a machine.** Ease in and out; let it react a little late, as a person holding it would.
- **A move with no reason.** Each move follows something or shows something. If it does neither, hold still.
- **Everything sharp.** A real lens keeps one distance sharp; choose what the eye should rest on.

## 6. Effects

- **Glow on everything.** Only the brightest things bloom: a lamp, the sun on water.
- **Smoke and splashes made of round blobs.** Many small pieces, stretched along their motion, lit from behind.
- **Everything fades in.** Things arrive, are pushed, unfold or were there from the first frame.
- **Plain lettering.** One face with character and a clear difference between big and small.

## Three habits while looking

- **Shrink it** to the size of a stamp (about 120 px wide). If the main subject disappears, the light is wrong.
- **Turn it grey.** If the picture goes flat, the colours were hiding weak light and dark.
- **Flip it left to right.** An unbalanced frame is easy to see in the mirror image.
