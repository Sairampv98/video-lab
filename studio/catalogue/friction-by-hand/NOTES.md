---
title: Friction by hand: import pictures, animate a fade, add text, render
summary: A beginner's tour of Friction, a free 2D motion-graphics editor with a timeline, keyframes and vector tools. You make a scene, import two pictures, key an opacity transition, add a text layer, learn the graph editor's ease options and find the Render queue. Friction cannot render without its window, so the studio uses it by hand only.
tool: Friction 1.0.0 (Windows, portable)
group: Edit and assembly
licence: Friction is GPL-3.0, run only as a program; the sample pictures are frames of our own transition reel
verdict: Easy to learn and good for hand-made titles, SVG motion and overlays, but the studio cannot automate it: there is no headless render in 1.0.0. The render button and queue were found but a full render was not run for this guide. Use it for one-off pieces, not for the pipeline.
hero: guide/img/fr05_annotated.png
repo: https://github.com/friction2d/friction
---

## What it is

Friction is a 2D animation program in the same family as After Effects, but free and open source. You make a **scene**
with a size, a length and a frame rate, put **layers** in it (pictures, video, shapes, text, SVG), and animate any
value of a layer with **keyframes** on a timeline. It exports video through a render queue.

For the studio it fills a gap: hand-made vector motion and titles. It is not part of the automatic pipeline, because
version 1.0.0 has no command that renders without the window, and the free tier of everything else we use is built
around commands. So this guide is for a person at the keyboard.

You need Friction 1.0.0 at `D:/video-studio-out/tools/friction-1.0.0/friction-1.0.0/friction.exe` and two pictures
(this guide uses `tA.png` and `tB.png`, frames of the transition reel).

## How it works from first principles

**A scene is a box with a clock.** Width and height, and a number of frames at a frame rate. Frame 0 is the first.

**Layers stack.** The layer on top is drawn over the ones below it, using a blend mode (the default, `SrcOver`, is
"put this over that"). Each layer has a **transform** (translation, rotation, scale, shear, pivot) and an **opacity**.

**A key stores one value at one frame.** Move the time to another frame, change the value, and Friction adds a key.
Between two keys it fills in the frames. Opacity 100 at frame 0 and 0 at frame 30 is a fade out.

**Ease.** By default the fill is straight. The graph editor can ease in, ease out, or both, so the motion starts or
ends gently.

## Step by step

### 1. Start, answer the first-run questions, make a scene

The first run asks for a memory limit and some presets. The studio started it with the memory slider at 30 percent so
the laptop keeps room; choose what suits yours. In portable mode Friction keeps its settings in its own `config`
folder next to the program, so nothing is written to your user profile.

The start page shows a **New** button. The window is divided into: the toolbar (New, Open, Save, Import, Link, Render,
SVG preview and export), the tools on the left (select, nodes, pen, shapes, text), the canvas, the Fill, Stroke and
layer panels on the right, the timeline below, and the size, resolution and layout strip at the bottom.

![The start window of Friction](guide/img/fr01_annotated.png)

### 2. Set the scene size

Click **New**. A **Scene Properties** window opens. Set Width 1920 and Height 1080, **Duration** from 0 to 59 frames, and
**Fps** 30. Click **Ok**. The timeline appears.

(The Name field did not take typed text in our test; the name stayed `Scene 0`. It does not matter for rendering.)

![The scene properties](guide/img/fr02_annotated.png)

### 3. Import the pictures

Click **Import** in the toolbar. In the file window type the whole path in the **File name** field, with backslashes,
for example `D:\video-studio-out\join\tmp\tA.png`, and press Enter. A forward-slash path gave "The file name is not
valid" in this dialog. The file window lists `.friction`, `.svg`, `.avi` and `.mp4` among its types, and Friction also takes pictures and audio.

Each import makes a layer. The first one becomes layer `tA`. Import `tB.png` the same way: it lands on top.

![The first picture, imported as a layer](guide/img/fr04_annotated.png)

### 4. Key a fade: opacity

Click the layer `tB`. The panel at the right shows the layer with a **transform** line; click the arrow next to it. The
list has translation, rotation, scale, shear, pivot and **opacity**.

1. Go to frame 0 (type 0 in the current-frame box under the canvas).
2. Set **opacity** to 0 in the right panel. The dot next to it turns red: it is animated and has a key.
3. Go to frame 30. Set opacity to 100.

Two key dots now show on the layer's line in the timeline, at 0 and 30. This is a dissolve from `tA` to `tB`.

The same layer panel has translation, rotation and scale. Key translation x from 1920 to 0 for a slide, or scale from
1.2 to 1 for a push-in.

![Keys at frames 0 and 30 on the opacity of tB](guide/img/fr05_annotated.png)

### 5. Scrub and check

Type 15 in the current-frame box. The canvas shows half of each picture.

![Frame 15: half way through the dissolve](guide/img/fr06_annotated.png)

### 6. Ease the motion with the graph editor

Click the small curve button at the bottom right of the timeline. A menu offers **Ease In**, **Ease Out** and **Ease
In/Out**, each with a list of curve shapes. In/Out is the usual choice for a fade that should look soft at both ends.
We opened this menu but did not apply a curve for this guide, so try it on a copy of your scene.

![The ease options of the graph editor](guide/img/fr08_annotated.png)

### 7. Add text

Click the **A** tool in the left strip, then click on the canvas. A text layer appears and the panel at the right
shows the font, the style, the size and a box to type the words. Type the words there. The Fill and Stroke panels above
set the colour. (We typed `Transition` and left the font on Arial, size 72.) Click the arrow tool to leave the text
tool.

A text layer has the same transform and opacity as a picture, so it can be keyed in the same way. An SVG file
imported with **Import** is a layer too; its shapes can be opened and keyed as vectors.

![A text layer on top of the pictures](guide/img/fr09_annotated.png)

### 8. Render

Click **Render** in the toolbar. The **Queue** tab at the right opens with your scene and a **Render** button. The scene
is checked: untick it to leave it out. Then click **Render** in the queue.

We opened the queue and saw its controls, but we did not run a render for this guide. Check the output format and
frame range before you run one, and set the folder to a place on `D:`.

![The render queue](guide/img/fr07_annotated.png)

## Common problems

- **The file dialog says "The file name is not valid".** Use backslashes in the path you type.
- **The window is small on start.** Maximise it with the button at the top right.
- **Nothing happens when you type a name for the scene.** It is a field that did not take typing in 1.0.0; leave it.
- **No command line render.** Right: do the render from the window.
- **Wasteful in memory.** The status strip shows its memory use (about 500 MB with two pictures). Close the program
  when you have finished and delete the `config` folder if you want to start from a clean first run.

## Measured here

With a 1920x1080 scene and two imported pictures the status strip showed 510 to 730 MB of memory. The first-run
setup took a few clicks and needed no network.

## Licence

Friction is GPL-3.0 and is run only as a program. We copy none of its code.

## Verdict

Use Friction for hand-made vector motion and titles. For anything that must run in the pipeline, use the join and
finish scripts and Natron's command line.
