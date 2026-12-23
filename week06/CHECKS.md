# Week 6 checks

Late: the Moodle cutoff passed before this was built. The code, the billed runs and this file are from 2026-12-23.

## Where the images come from
The five images, `prompts.json`, `images/manifest.json`, `critique.json` and `critique-mimo.json` were made for Team Project 1 and copied here from `images/joud/` and `prompts/joud.json` in https://github.com/weambrossi/cpsc415-tp1-creatures. `generate.py` is adapted from Ethan's generator in that repository and `critique.py` from my critic-checker. This version is stricter in two places. The banner text has to match exactly, and `"yes"` in place of `true` counts as unmet.

## Per image
FLUX.2 klein (`black-forest-labs/flux.2-klein-4b`), $0.014 each, $0.07 in all.

| Image | Seed | MiniMax M3 | Text it read | MiMo v2.6 flash | Text it read |
|---|---|---|---|---|---|
| emberpup | 6201 | pass | EMBERPUP | pass | EMBERPUP |
| tidefin | 6202 | pass | TIDEFIN | pass | TIDEFIN |
| sproutle | 6203 | pass | SPROUTLE | pass | SPROUTLE |
| pebblok | 6204 | pass | PEBBLOK | pass | PEBBLOK |
| zapplume | 6205 | **fail** | ZAPLUME | pass | ZAPPLUME |

The critiques cost $0.0081 on MiniMax and $0.0018 on MiMo.

## Seed check
`images-seed/emberpup.jpg` is the same prompt and seed 6201, run again on 2026-12-23 for $0.014. The two files are not identical (`cmp` differs at byte 24) and neither are the pixels (PSNR 21.8 dB). The puppy, the pose and the banner are the same drawing. The tail flame, the eye color and the ember spots changed, and the new banner has a small dot after the P. Here the seed kept the composition and did not reproduce the image.

## Comparison model
`google/gemini-3.1-flash-lite-image` drew zapplume from the same prompt (`images-nb/`), $0.0341. MiniMax passed all six requirements and read ZAPPLUME, $0.0012. It costs 2.4 times what FLUX does. It put the name in glowing letters with no banner behind them, and the critic still said the banner requirement was met. It also added sparks and a pale glow around the bird. It accepted the `seed` field. I did not test whether it uses it.

## Step 5: checking the critic
**Disagreement.** `critique.py --compare` finds one: the zapplume banner. The banner says ZAPPLUME. My note: "MiMo read it correctly, while MiniMax missed one P." So the one failure in the table above is the critic's mistake.

**My note on the five images.** "All other automated checks passed, although that doesn't guarantee the images were flawless."

**Open-ended critique.** One call to MiniMax on zapplume, asking for an opinion with no checklist, $0.0011. The reply is in `critique-open.json`. The plan said I would run it by hand. Claude Code ran it and compared the claims with the image:

| Claim | In the image |
|---|---|
| The banner says ZAPPLUME and is legible | True. This is the model that read ZAPLUME when asked only for the text. My question contained the spelling. |
| The crest is a lightning bolt on the forehead | True. There is also a second, smaller yellow shard beside it, which it did not mention. |
| The background is plain white | True |
| The feathers look like ordinary blue and white plumage more than storm clouds | Fair. The checklist critique marked this requirement met. |
| It is not enough of a "monster" and needs teeth or sharper claws | Not a requirement. The prompt asked for cute. |
| It meets "3 out of 5 requirements" and scores 7/10 | Invented. The reply lists four things as met, and nothing defines the score. |

**Which check caught something.** "The second AI identified the correct spelling, exposing a disagreement with MiniMax's assessment."

**Which check I would keep.** "I'd keep the second AI check because it provides an independent assessment and flags cases that require human review."

## Tests and lint
`pytest -m "not needs_key"`: 78 passed, including the Week 5 tests. The Week 6 tests were committed before the code. `ruff check .` first reported three unsorted import blocks, which are fixed, and is now clean. The test file is `test_critique.py` because Week 5 already has a `test_checker.py` and pytest refused two files with one name.

New billing for this lab: about $0.05.

## Review
- Pull request: https://github.com/weambrossi/cpsc415-tp1-creatures/pull/3, branch `week06-joud`, merged 2026-11-02.
- Reviewer: a separate agent against `REVIEW.md`. Its findings are a comment on the pull request.
- Pass 1: none.
- Pass 2, all fixed with tests: `--compare` crashed on an entry without a text requirement, the JSON search failed when the prose had other braces, and a list instead of text from the SDK would have crashed the parser.
- Pass 3: fixed, except one I answered. When the text read failed after the checklist call, the checklist's cost (about $0.001) was lost. The version in this repository keeps it.
- Gate after the fixes: ruff clean and 67 of 67 no-key tests. I have no record of the review script's exit code.
- Approved by Lane Faison.
