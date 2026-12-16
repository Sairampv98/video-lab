# Tutorials kit for Claude Duet

Start with `BRIEF.md`: it says what to make and how. Then read `GUIDE-FORMAT.md`, and open `exemplar/hand-animation/guide/guide.pdf`, which sets the quality bar.

- `exemplar/`: two finished guides in the house style. `hand-animation` has its source, its page, its PDF and its pictures. `natron-by-hand` has its source and its PDF.
- `style-reference/`: `d.pdf` and `f.pdf`, the owner's earlier guides.
- `tools/`: `guide/build_guide.py` builds the page and the PDF; `guide/annotate.py` draws the red callouts. `paths.py` reads environment variables first.
- `fonts/`: Inter and JetBrains Mono, both OFL. `annotate.py` reads them from here.
- `practice/`: the files every tutorial uses. `PRACTICE-FILES.md` lists them.
