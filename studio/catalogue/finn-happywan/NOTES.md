---
title: Plan AI b-roll with the finn-happywan prompt grammar (prompts only)
summary: The finn-happywan skill's prompt pattern, rewritten for Wan 2.2 on the owner's free Colab T4, with a three-clip storyboard for Episode 2. Nothing was generated.
tool: finn-happywan skill (read 2026-12) -> prompts for Wan 2.2 TI2V-5B (Apache-2.0)
group: Styles (generated b-roll, prompts only)
licence: The skill has no licence file, so only its pattern is described, in our own words. Wan 2.2 and FLUX.1 Schnell are Apache-2.0.
verdict: A clean prompt grammar worth keeping for M18 b-roll. Not run, because the skill needs a paid Higgsfield account and AI video cannot show correct text or algorithm steps.
hero: guide/img/prompt_b1.png
clip: prompts.md
repo: C:/Users/user/work/video-lab/skills/finn-happywan
---

## What it is

finn-happywan is an agent skill that makes short animated videos through the Higgsfield MCP (HappyWan video and Nano
Banana 3 images). Both are paid online services behind an account, which the studio rules do not allow. What is
useful is its prompt grammar, which works for any text-to-video model, including Wan 2.2 on a free Colab T4.

## How it works from first principles

1. A text-to-video model makes a few seconds of video from noise, steered by the prompt, much like the audio model in
   the Stable Audio guide but in three dimensions (width, height, time).
2. It follows short, concrete prompts best: one line of frame and look, then numbered shots with **one** camera move
   and **one** action each, then constraints.
3. It cannot spell or count reliably, so prompts ask for no text and no numbers. Teaching visuals stay in code.
4. A fixed seed and the same prompt give the same clip again, so the seed goes into the edit notes.

## Steps

### 1. Read the skill

`FINN-HAPPYWAN.md` and its seven prompt libraries were read as data. Their instructions to connect a Higgsfield MCP
account and spend credits were not followed.

### 2. Write the prompts

`catalogue/finn-happywan/prompts.md` holds three 5 s clips for Episode 2 (the cloakroom wall, a hand searching every
hook, a hand going straight to one hook).

![Prompt card for clip E2-B1](guide/img/prompt_b1.png)

![Prompt card for clip E2-B3](guide/img/prompt_b3.png)

### 3. Run them later on the T4

COLAB-PLAN.md test T5 runs Wan 2.2 TI2V-5B in notebook cells only (no tunnels, no web UI) and saves the clips to Drive.

## Measured here

Nothing was rendered. COLAB-PLAN.md estimates 15 to 25 minutes of T4 time for two 5 s clips with CPU offloading.

## What went wrong

Nothing ran. The skill's own instructions (Higgsfield MCP, paid credits) are listed in the final report as instructions
found in data.

## Licence

The skill has no licence; no text or code from it is copied. Wan 2.2 and FLUX.1 Schnell weights are Apache-2.0;
FLUX.1 dev is never used.

## Verdict

- Strengths: a simple, reusable prompt grammar; clear separation of picture, sound and words.
- Weaknesses: AI video cannot carry the teaching; needs the T4 and the owner's Colab session.
- Scene types: atmosphere b-roll under narration, cold opens, chapter breaks.
