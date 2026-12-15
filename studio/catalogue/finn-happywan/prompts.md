# finn-happywan: prompts and storyboard only

Nothing here was rendered. The finn-happywan skill drives HappyWan and Nano Banana 3 through the Higgsfield MCP,
which needs an account and paid credits. Our rules forbid both (no accounts, no paid APIs), so this entry keeps only
the useful part: its prompt grammar, rewritten for **Wan 2.2 TI2V-5B (Apache-2.0) on the owner's Colab T4**
(COLAB-PLAN.md test T5). Nano Banana is a closed Google model; use FLUX.1 Schnell (Apache-2.0) on the T4 instead
for start frames, or a Godot still from our own scene.

## The prompt grammar worth keeping

The skill's prompts follow one pattern, and it works for any text-to-video model:

1. One line of frame and look: aspect, style, light, palette, length.
2. Numbered shots. Each shot names **one** camera move and **one** action.
3. Sounds in angle brackets `<...>`, music cues in round brackets `(...)`, spoken words in curly braces `{...}`,
   on-screen text in 【...】. Wan 2.2 makes no sound, so we strip `<>` `()` `{}` and keep them as notes for our
   own Stable Audio and Kokoro stages.
4. A constraints line: keep the subject identical across shots, no subtitles, no logos, no watermarks.

## Where AI video fits this channel

Only as short b-roll **with no text, numbers or diagrams in it**. Teaching visuals stay in code (Godot, Manim,
browser tools), because generated video warps letters and cannot show a correct algorithm step. Each clip is
labelled "AI-generated b-roll" in the edit notes. Wan 2.2 TI2V-5B at 1280x704 needs about 20 to 25 GB of VRAM
in its default setup; on a 16 GB T4 it needs offloading and runs slowly (see COLAB-PLAN.md T5).

## Storyboard: three b-roll clips for Episode 2 (the coat check)

Each is 5 s at 1280x704, 24 fps, then upscaled to 1080p in the edit.

```text
Clip E2-B1 (cold open, behind the narrator's first line)
Horizontal 16:9, warm cinematic interior, tungsten light, shallow depth of field, 5 seconds.
Shot 1: Slow dolly forward along a long wall of brass coat hooks in an old theatre cloakroom, coats and bags
hanging, dust drifting in a beam of light.
Constraints: one continuous shot, no people's faces, no text, no numbers, no logos, no watermarks.
```

```text
Clip E2-B2 (the problem: searching every hook)
Horizontal 16:9, same cloakroom and light as clip B1, 5 seconds.
Shot 1: Close-up, a hand moves along the hooks one by one, lifting each paper tag and letting it fall,
camera tracks sideways with the hand.
Constraints: tags are blank, no readable text, same brass hooks and warm light as B1, no logos, no watermarks.
```

```text
Clip E2-B3 (the payoff: going straight to one hook)
Horizontal 16:9, same cloakroom and light, 5 seconds.
Shot 1: Fixed camera, a hand reaches directly to one hook in the middle of the wall and lifts a teal bag off it
in one smooth motion.
Constraints: no searching motion, blank tags, no text, no logos, no watermarks.
```

Start frame (optional): render a still of the Godot coat-check room, or generate one with FLUX.1 Schnell using the
first line of the prompt. Keep the seed in the edit notes so a clip can be made again.

## Licence notes

- Wan 2.2 weights: Apache-2.0. FLUX.1 Schnell: Apache-2.0. FLUX.1 dev: never (non-commercial).
- The finn-happywan skill has no licence file; this page only describes its prompt pattern in our own words.
- The skill's instruction to connect a Higgsfield MCP account was not followed (it is listed in the final report).
