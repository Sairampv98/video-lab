# Expert reviews of video-lab, 2026-12-21

Six reviews of video-lab, one role per session, written by an outside model in the Antigravity app. Each used the
prompts in `docs/review/EXPERT_REVIEW_PROMPTS.md` (Part 1 plus one role) and reviewed commit 16b4f80 of
`linux-validation`, running the sample story `how_it_travelled` on a CPU-only Windows laptop.

| Role | Report |
|---|---|
| Video maker / director | [director.md](director.md) |
| Animator | [animator.md](animator.md) |
| VFX artist | [vfx.md](vfx.md) |
| Sound designer (SFX) | [sound-designer.md](sound-designer.md) |
| Mixing engineer | [mixing-engineer.md](mixing-engineer.md) |
| UI / UX expert | [ui-ux.md](ui-ux.md) |

Also in this folder:

- [merged.md](merged.md): the Part 3 merge of the six reports. Claude Code wrote it, not the outside model. It checked
  the top three findings against the code at 16b4f80 and marks which findings it thinks are wrong or out of scope.
- [ui-ux-proofs/](ui-ux-proofs/): what the UI/UX reviewer kept as proof: 23 screenshots of the review desk and the
  editing apps, plus logs and measurements. [PROOF_INDEX.md](ui-ux-proofs/PROOF_INDEX.md) lists them. The screenshots
  show pictures from the sample project (3.8 MB).
- [prompts/](prompts/): the six prompts as they were pasted into each session (Part 1 plus the role, with notes for the
  review computer added at the end).

The reports quote the reviewers' own file paths, for example `D:\video-review\<role>`. Those are scratch folders on the
review computer and are not in this repository.