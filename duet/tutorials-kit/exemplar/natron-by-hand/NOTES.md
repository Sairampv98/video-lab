---
title: Natron by hand: build a transition, open our comp graph, render from the window
summary: A beginner's tour of Natron, the node-based compositor the studio uses for its finish. You meet the window, make two pictures into a dissolve with a Merge node and a keyed Mix, set up a Write node and render from the window, then open the studio's own nine-node comp graph and change one number in it.
tool: Natron RB-2.6 (not 2.5.0, which crashes on this laptop)
group: Edit and assembly
licence: Natron is GPL-2.0, run only as a program; the sample pictures and the comp graph are ours
verdict: Good for a beginner who wants to see how our finish is built and to try a change by hand. Every step has a real screenshot of Natron RB-2.6: the dissolve (rendered from the window), Transform with keys and the Curve Editor, and Roto as a feathered, keyed mask on a Merge. The Roto-on-Grade case is described but not shown.
hero: guide/img/n03_annotated.png
repo: https://github.com/NatronGitHub/Natron
---

## What it is

Natron works with **nodes**. Each node does one job on a picture: read a file, change the colour, put one picture over
another, write a file. You join nodes with lines, and the picture flows along the lines, from the top node to the
bottom. The studio uses Natron for the finish of a few shots (colour, soft glow, vignette, film grain). This guide
teaches the parts you need to look at and change that graph by hand, and to make a simple transition from scratch.

The studio does the same work without a window with `catalogue/flagship/comp.py`. You do not need the window to render.
You need it to learn, to try a look, and to see what a node does.

You need: Natron RB-2.6 at `D:/video-studio-out/tools/natron-rb2.6/bin/Natron.exe`, and two pictures. This guide uses
`tA.png` and `tB.png`, two frames of the transition reel. Use any two 1920x1080 pictures.

## How it works from first principles

**Nodes and lines.** A picture is a grid of pixels. A node takes pixels in, changes them, and passes them on. Lines
show the order. A node that takes two pictures (a Merge) has two inputs, called A and B.

**Linear light.** Natron works on light as a physical amount, not on the numbers in a PNG. When it reads an sRGB PNG it
converts to linear, and it converts back when it writes. This matters because a Grade multiply of 1.035 in Natron is
a multiply of linear light, which is not the same as 1.035 on the PNG numbers. The numpy grade in `tools/grade.py`
does the same conversion so that the two match.

**A parameter can move over time.** Any number in a node (for example the **Mix** of a Merge) can have a key at one
frame and another key at a later frame. Natron fills in the frames between. That is all a transition is.

**The nodes you will meet:**

| Node | Does | Shortcut to make it |
|---|---|---|
| Read | Loads a picture or a numbered sequence | `R` |
| Merge | Puts picture A over picture B, or mixes them | `M` |
| Grade | Multiplies, offsets and changes the gamma of the colours | `G` |
| Transform | Moves, turns and scales a picture | `T` |
| Roto | Draws a shape (a mask) by hand | `O` |
| Write | Saves the result to files | `W` |

Press `Tab` in the Node Graph and type the name to make any other node.

## Part 1: the window

### 1. Open Natron and find the four areas

Start `Natron.exe`. It may ask two questions (the look of the window, and whether to check for updates); answer No.
The window has:

1. the **Viewer**, the picture of the node you are looking at;
2. the **Node Graph**, where you build;
3. **Properties**, the settings of the selected node (double-click a node to open them);
4. the **time bar**, with the frame range (1 to 250 by default) and play buttons;
5. tabs for the **Curve Editor** and the **Dope Sheet**, next to the Node Graph.

![The Natron window at the start](guide/img/n01_annotated.png)

### 2. Load a picture

Click in the Node Graph and press `R`. A dialog opens. Type the whole path of the picture in the field at the bottom
(for example `D:/video-studio-out/join/tmp/tA.png`) and press Enter. Do it again for `tB.png`. Natron may show a
`1-2` sequence name if the file names end in numbers; a single picture loads as one frame.

![The Open Sequence dialog](guide/img/n02_annotated.png)

You can also open the same menu by right-click, Image, Read. Every node is in the menu, grouped.

![The right-click menu lists every node](guide/img/n08_annotated.png)

## Part 2: a dissolve by hand

### 3. Merge the two pictures

Click the empty space, then press `M`. Join the lines: drag from the end of `Read1` to input **A2** of the Merge, and
from `Read2` to input **B**. Click `Viewer1` to put the viewer on the Merge: select the Merge and press `1`.

Set **Mix** to 0 and the viewer shows only the bottom picture. Set 1 and it shows the top one. Anything in between is
a blend: that is a dissolve.

![Read1 and Read2 joined to a Merge, shown in the viewer](guide/img/n03_annotated.png)

### 4. Key the Mix

Go to frame 1 (type 1 in the current-frame box). Right-click the Mix field and choose **Set key**, with value 0. Go to
frame 24, type 1 as the value, and Set key again. Move the time bar to frame 12 and the value is about 0.5: the
viewer shows both pictures half and half.

![At frame 12 the Mix is 0.478](guide/img/n04_annotated.png)

### 5. Look at the curve

Click the **Curve Editor** tab. The line goes from 0 at frame 1 to 1 at frame 24. Drag a point and the transition
speeds up or slows down. A straight line is a linear fade. The Friction guide shows the ease options for the same
idea.

![The Curve Editor shows the keyed Mix](guide/img/n05_annotated.png)

### 6. Write and render

Press `W` and join the Merge to the Write node. Open its properties. In **File** type
`D:/video-studio-out/join/tmp/hand_dissolve####.png`. The `####` becomes the frame number. Check:

- **Input Colorspace** is `linear/Linear` and **File Colorspace** is `sRGB` (the defaults), as the studio does;
- **Frame Range** is the project range, or set it to 1 to 24 to render only the transition.

Click **Render** at the bottom of the properties.

![The Write node's settings](guide/img/n06_annotated.png)

### 7. Watch the progress and check the files

A **Progress** panel opens and counts frames; the **Stop** button cancels. The default project range is 250 frames, so
set the range to 1 to 24 first, unless you want 250 frames. When it ends, the folder holds numbered PNGs. To make a
video, run ffmpeg on them:

```bash
ffmpeg -framerate 24 -i D:/video-studio-out/join/tmp/hand_dissolve%04d.png -c:v libx264 -crf 14 -pix_fmt yuv420p dissolve.mp4
```

![Rendering from the window](guide/img/n07_annotated.png)

## Part 3: Transform and Roto

Both parts use the same graph as Part 2: `Read1` (tA.png) and `Read2` (tB.png) into `Merge1`, then `Write1`, with the
time bar set to 1 to 24 (Project Settings, Frame Range). To start from that state without clicking, run
`NatronRenderer.exe --no-settings -t catalogue/natron-by-hand/guide/make_dissolve.py`; it saves
`D:/video-studio-out/join/natron-guide2/hand.ntp`, which you open with `Ctrl+O`.

### 8. Transform: add the node

Click `Read2` and press `T`. Natron puts a **Transform1** node between `Read2` and whatever it was joined to, and
shows its settings: **Translate** x and y, **Rotate**, **Scale**, skew, and the **Center** that the rotation and the
scale turn about (960, 540 is the middle of the picture). In the viewer a round handle appears on the picture; you can drag it
to move, turn or scale the picture. It does the same as typing the numbers.

![Transform1 added after Read2, and its handle in the viewer](guide/img/tr01_annotated.png)

### 9. Transform: key translate, rotate and scale

A number only moves over time once it has a key. Go to frame 1. Right-click the **Translate** field and choose **Set
Key (all dimensions)**; do the same for **Rotate** and **Scale** (their menu says **Set Key**). The fields turn blue.

![Right-click a field to set a key](guide/img/tr02_annotated.png)

Type the values for frame 1: translate x 900, rotate 20, scale 0.5. The picture sits to the right, turned and small, and
the viewer shows its handles around it.

![Frame 1: the picture moved, turned and scaled](guide/img/tr03_annotated.png)

Go to frame 24 (type 24 in the current-frame box under the viewer). Type translate x 0, rotate 0, scale 1. Because
the fields are already animated, Natron makes a key at frame 24 by itself. The time bar now shows marks at 1 and 24.

![Frame 24: back in place](guide/img/tr04_annotated.png)

At frame 12 the numbers are between the two keys (translate x 469, rotate 10.4, scale 0.74): the picture is half way
in, still turned a little.

![Frame 12: half way](guide/img/tr06_annotated.png)

### 10. Transform: read the keys in the Curve Editor

Click the **Curve Editor** tab. Each animated value has a line: Translate x falls from 900 to 0 over frames 1 to 24;
the others lie close to zero on this scale because their values are small. Click a value in the list on the left to
see it alone. Drag a key up or down to change it, or drag it left or right to move it in time.

![The Curve Editor shows the keys of Transform1](guide/img/tr05_annotated.png)

### 11. Roto: add the node and join it as a mask

Click on an empty place in the Node Graph (so nothing is selected) and press `O`. **Roto1** appears, its settings open,
and a small set of tools appears at the left of the viewer: select, points, Bezier, B-spline and others. A shape
list (Layer1) is at the bottom of the settings.

![Roto1 added: tools in the viewer and the shape list](guide/img/ro01_annotated.png)

A mask is the picture of how much of an effect to apply, from 0 to 1. Join it by dragging the **Mask** arrow of
`Merge1` onto `Roto1`; a dashed line shows the join. Select `Merge1` and press `1` so the viewer shows the result.
Until a shape exists the mask is empty, so the Merge shows only the B picture.

![Roto1 joined to the Mask input of Merge1](guide/img/ro02_annotated.png)

### 12. Roto: draw a Bezier shape

Select `Roto1`. With the Bezier tool active (the third tool), click four points on the viewer. Click the first point
again to close the shape. The tool switches back to select. **Bezier1** appears in the list, and inside the shape the
Merge now shows picture A over B; outside it only B. The red lines and dots are the shape and its points; drag a point
to move it.

![A four-point Bezier shape used as the mask](guide/img/ro03_annotated.png)

### 13. Roto: feather the edge

Open the **Shape** tab and type 60 in **Feather**. The edge of the mask becomes soft over about 60 pixels, so the
two pictures blend at the border instead of cutting.

![Feather 60](guide/img/ro04_annotated.png)

### 14. Roto: key the shape at two frames

Go to frame 1 and click the **set keyframe** button next to **Spline keyframe** (the diamond). Go to frame 24 and drag
one point of the shape to a new place. Natron keeps both shapes and moves the points between them. The counter reads
`of 2` (our first try made a third key at frame 12 because we drew the shape at frame 12; we removed it with the
**remove keyframe** button, the second diamond).

![Frame 1: the first shape](guide/img/ro05_annotated.png)

![Frame 24: one point moved](guide/img/ro05_annotated_24.png)

At frame 12 the shape is half way between the two.

![Frame 12: the shape between the two keys](guide/img/ro06_annotated.png)

Use a Roto as a mask on a Grade in the same way: join its output to the Grade's **Mask** input, and the Grade
works only inside the shape. The studio's vignette does exactly this with a `Radial` shape.

## Part 4: our comp graph

### 15. Build the studio graph

The finish of a shot is a graph of nine nodes. Build it without the window:

```bash
python -I catalogue/flagship/comp.py --plate D:/video-studio-out/round3/e01-01-hi/plate/frame########.png --overlay D:/video-studio-out/round3/e01-01/overlay/frame#####.png --first 300 --last 323 --out D:/video-studio-out/join/natron-guide --look catalogue/flagship/looks/warm.json
```

This writes `comp.ntp`, the project file, and renders it. To build it only, set `COMP_JSON` to the `comp.json` it
wrote and run the script inside Natron's own Python:

```bash
COMP_JSON=D:/video-studio-out/join/natron-guide/comp.json D:/video-studio-out/tools/natron-rb2.6/bin/NatronRenderer.exe -t catalogue/flagship/natron_graph.py
```

`natron_graph.py` places the nodes in one column so you can read them from the top.

### 16. Open it and read it

Start Natron and press `Ctrl+O`, then choose `comp.ntp`. Open the Node Graph. From the top:

1. `Read1`: the picture from Godot;
2. `Grade1`: the warm colour;
3. `Bloom1`: a soft glow around bright parts;
4. `Read1` (the second one): the 2D overlay with transparency;
5. `Merge1 (over)`: the overlay on the plate;
6. `Radial1`: a soft round mask;
7. `Grade1` again, with the Radial as its Mask: this makes the vignette (darker corners);
8. `SeGrain1`: film grain;
9. `Write1`: the PNG frames.

![The studio's comp graph, opened in Natron](guide/img/n09_annotated.png)

### 17. Change one number

Double-click the first `Grade1`. In **Multiply**, the red is 1.035, the green 1.0 and the blue 0.955: the warm look of the round-3 e01-01 finish used in the screenshot. (`looks/warm.json` gives 1.03, 1.0, 0.96, so a graph built from it shows those numbers.)
Change the blue to 0.9, look at the viewer, and put it back. The look file passed with `--look` (the `grade_multiply` key) holds the same numbers;
the studio changes the look there, not by hand, so that the numpy grade can read it too.

![The warm Grade and its Multiply numbers](guide/img/n10_annotated.png)

## Common problems

- **Natron closes when it starts.** You have 2.5.0. Use RB-2.6.
- **Out of memory on render.** The window version keeps many frames in its cache. On this laptop, the studio's
  headless renderer ran the full graph at 1.87 s a frame and 1.5 GB in its low-RAM mode, and 0.58 s a frame and 3.2 GB in
  its fast mode. Use the fast mode only when more than 5 GB is free.
- **A stale `comp.ntp.lock` file** after a crash makes Natron say the project is open elsewhere. Delete the lock file.
- **The render is darker or brighter than the picture.** Check the colorspace of the Read and of the Write; they must
  agree (sRGB file, linear working space).

## Measured here

Rendering the nine-node graph at 1080p over 24 frames gave 1.87 s a frame in low-RAM mode (peak 1476 MB) and 0.576 s a
frame in fast mode (peak 3189 MB). The numpy grade does the same look in about 0.4 to 0.66 s a frame and 650 MB. See the
Join and finish guide for the match.

## Licence

Natron is GPL-2.0 and is run only as a program. Nothing of it is copied into our scripts.

## Verdict

Natron is for the heavy cases (masks, moves, the real glow); the numpy grade takes the simple finish. If a task needs
Roto or Transform work, do it here, by hand.
