# One sample of each kind sheet3d and the env step can build (22 Dec 2026)

The pictures and models (149 MB) stay on SAI's computer; git keeps the prompts, the scores and this page.
Each `pictures/` folder has `prompt.txt` (the exact words sent), `about.json`, the whole `sheet.jpg` (4K, made with
`gemini-nano-banana-3`) and the nine views cut from it. `match.json` is the score from `tools/match_views.py`.

| Sample | Kind | Made by | Outline / colour match, mean of 9 views |
|---|---|---|---|
| `two_legs` | person | `sheet_pictures.py make`, `sheet3d build --character --kind biped --height 1.75` | 85% / 83% |
| `four_legs` | fox | `--kind quadruped --height 0.6`, with the top picture | 88% / 82% |
| `wings` | small dragon | `--kind quadruped --height 0.9`, with the top picture | 89% / 78% |
| `two_legs_tail` | dinosaur | `--kind biped --height 2.5`, with the top picture | 89% / 83% |
| `bird` | hawk | `make --kind bird`, then `--kind biped --height 0.5`; its two rear 45 degree views came swapped and were renamed | 86% / 72% |
| `fish` | fish | `make --kind fish`, then `--kind legless --height 0.3`, with the top picture | 93% / 73% |
| `snake` | snake | `make --kind snake`, then `--kind legless --height 0.1`, with the top picture; its 45 degree views are drawn from above, without them it is 92% / 84% | 65% / 75% |
| `many_legs` | spider | `make --kind many_legs`, then `--kind many-legs --height 0.3`, with the top picture and all four 45 degree views | 73% / 71% |
| `tentacles` | octopus | `make --kind tentacles`, then `--kind many-legs --height 0.4`, with the same pictures | 82% / 67% |
| `prop_chest` | prop | `sheet3d build --prop --height 0.55`, with the top picture | 91% / 89% |
| `env_floor_plan` | room | `prompt.txt` to `plan.jpg`, then `tools/floorplan.py plan.jpg --width 8 --height 2.8` | - |
| `env_land` | outdoor place | words only: `place.json` through the `env` step (rootcause land and trees, a sculta well) | - |

The spider and the octopus have the right parts but patchy colours on the legs. The hawk is rough:
the wings of an upright bird are not found yet. Each gets a sample when its row in `docs/DECISIONS.md` is built.
