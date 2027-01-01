# Audit of video-lab, 1 January 2027

What every part of video-lab does, what it cannot do, which controls a person lacks in the review desk, and the faults found. Read this before you plan or build something new. It describes commit `65c633a`; later changes are not in it.

| File | What |
|---|---|
| `AUDIT.md` | The report. Sections 2, 6, 7 and 9 matter most for new work. |
| `ledger.csv` | One row for each of the 3,199 files: purpose, who needs it, how it was examined. |
| `gui_coverage.csv` | One row for each field, step, tool and option: in the desk, partly, or missing. |
| `pass2_notes.csv` | Reading notes on 417 files. Many faults in it are seen in the code only and not tested; look up line numbers before you quote them. |
| `review_ten.csv` | State of the ten worst problems from the review of 21 December 2026. |

The PDF (40 pages) and its pictures are in [video-lab-pictures](https://github.com/Sairampv98/video-lab-pictures/tree/main/audit/2027-01-01).
