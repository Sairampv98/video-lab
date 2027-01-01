# Open items from the batches

Things a batch found and left open, one line each, with the batch that found them. Remove a line in the change that settles it.
Faults in the audit stay in [the audit](../docs/research/2027-01-01-audit/AUDIT.md), section 9; only new ones go here.

| Found in | Part | What is open | Where it goes |
|---|---|---|---|
| 84 | desk-safe | "Run on / re-render" still asks with a browser dialog (`confirm` in `runOn`); K5 covers leaving a page only | desk-run, or ask SAI |
| 84 | desk-safe | The Pictures page save (`/api/fields`) is not tested for K1: it needs the prompts of a run. It writes only the words it shows | a test once a small run gives prompts |
| 84 | desk-safe | On Movements, an action "in its hands" whose kind is changed (pick up to throw) starts fresh and drops its other fields | ask SAI: keep them or not |
| 85 | desk-safe | A reload or a closed window does not ask first: only the browser's own dialog could, and K5 says no browser dialog | ask SAI |
| 85 | desk-safe | On Movements, Models and Choices one row's Save clears the "not saved" mark of the whole page | a mark for each row |
| 85 | desk-safe | Undo (K6) is on the Script page only; a caption removed with ✕ comes back only by not saving | K6 for Captions, if wanted |
| 86 | memory | The checks of M1 and M3 need a fresh session: ask it the questions in spec/memory/questions.md | SAI's next new session |
| 86 | memory | Check 6 names each tool file and folder of studio/tools, not the tools inside its folders | enough for now |
| 87 | desk-script | Listen on Choices plays a speaker's first line; Listen on Script plays any line: two buttons for one thing | ask SAI |
| 87 | desk-script | A whole film with two speakers was checked up to the vo step here, not rendered (the voice step is heavy on this machine) | SAI's computer |
