# Guide format

Each guide has one source file, `catalogue/<short-name>/NOTES.md`, which is both the notes and the guide text.
`tools/guide/build_guide.py catalogue/<short-name>` turns it into `guide/index.html`, and headless Chrome or Chromium
prints that page to `guide/guide.pdf` (`--print-to-pdf`). It needs Python with the `markdown` package and Chrome or
Chromium.

## Front matter (the top of NOTES.md)

```
---
title: <Program>: <what you will be able to do>
summary: Two or three sentences: what the reader finishes with, and how.
tool: <program and exact version>, plus any helper programs
group: <topic, for example "Compositing" or "3D characters (rigging and animation)">
licence: <program licence>; <licence of every asset used>
verdict: One or two sentences: is it ready to use, and for what.
hero: guide/img/<the best annotated picture>.png
repo: <official site or repository URL>
---
```

## Sections, in this order

1. `## What it is`: what the program does for us, and the parts of the tutorial.
2. `## How it works from first principles`: the ideas under the buttons.
3. `## Install`: the download link, version, checksum and first-run settings.
4. `## Part 1: ...` to `## Part N: ...`: the steps. Each step is a short numbered instruction, followed by its picture:
   `![Short caption that says what to look at](guide/img/p1_03_annotated.png)`, and an exercise at the end of each
   part.
5. `## Common problems`: a table with columns Symptom, Cause and Fix.
6. `## Shortcuts`: a table of the keys used.
7. `## Measured here`: version, checksum, machine, and time taken per exercise.
8. `## What went wrong`: what failed or could not be captured, and why.
9. `## Licence`
10. `## Verdict`

## Pictures

- Capture the real program at 1920x1080. Save the raw grab in `guide/raw/`.
- Annotate with `tools/guide/annotate.py` (red rounded boxes, numbered red tags and a short label), writing to
  `guide/img/`:

  ```
  python -I tools/guide/annotate.py guide/raw/n03.png guide/img/n03_annotated.png \
    "400,800,556,890=Read1: picture A" "910,810,1046,882=Merge1: A over B"
  ```

  Each box is `x0,y0,x1,y1=Label`, in pixels of the raw picture. The label names the thing exactly as the program shows
  it, and says what it does.
- Put every annotate command into `guide/make_images.sh`, so the pictures can be rebuilt.
- Name pictures by part and step: `p2_05_annotated.png`.
- Use three to six boxes per picture at most, so the picture stays readable.

## Writing

- Short sentences, one idea each, active voice, imperative for steps ("Click **Add > Mesh > Cube**.").
- Bold the names of buttons, menus and panels. Put file names, node names, values and commands in `code`.
- Say why before how: one sentence of purpose before a group of steps.
- Never write "simply" or "just". Never claim something works if you did not see it work.
