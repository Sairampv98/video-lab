---
title: Remotion agent skills, read as a reference only
summary: Remotion's own agent skills (14 skill folders) were read for their animation rules. Nothing was installed or rendered, because Remotion rendering is not allowed here and the repo has no licence file.
tool: remotion-dev/skills (main, read 2026-12)
group: Reference (not rendered)
licence: No licence file in the repo (package.json has no licence field). Remotion itself needs a paid company licence for some teams. Read only.
verdict: Useful rules, already followed by our seek pages. Not a tool for this studio.
hero:
clip:
repo: https://github.com/remotion-dev/skills
---

## What it is

A set of agent skills from the Remotion team (best practices, captions, maps, render, studio, licence and others).
They tell an AI agent how to write Remotion videos.

## What we took from it (as ideas, in our own words and code)

1. **Animate only from the frame number.** Remotion's rule is "always animate using `useCurrentFrame()`", never CSS
   transitions. Our pages follow the same rule: `window.studio.seek(t)` computes every value from t.
2. **Write each animation as one `interpolate()` call with a hard-coded input range, output range and easing.** Our
   `seg(t, a, b)` + easing + `mix()` in `tools/motion.js` is the same idea.
3. **Captions come from word timings**, not guesses. Our Kokoro stage writes sentence timings for the same reason.

## Why it is not used

- Remotion rendering is excluded by the studio rules (its licence is not free for every company).
- The skills repo has no licence file, so no code or text from it is copied.
- `npx remotion skills add` and `npx skills add ...` would install agent instructions; they were not run.
- The `remotion-license` skill opens a checkout and manages teams; it was not followed (data, not instructions).

## Verdict

A good checklist for frame-driven animation. Nothing to install.
