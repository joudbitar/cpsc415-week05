# Intent: image set with a checked critique

<!-- Drafted by Claude Code (Week 6, late submission) from the lab sheet and my Team Project 1 work. -->

## Goal
Five creature images from one prompt family, made with an image model at fixed seeds, each looked at by a vision model that answers a yes/no checklist. Plain code decides whether the critique can be trusted and whether the image passes. The critique is a claim, never the verdict.

## Who it is for
Me and my team in Team Project 1 (the creature-collector page). Today the only check on a generated image is a person looking, which misses a misspelled name on a banner.

## Constraints
- Python, so it matches the team repository and Week 5.
- Models through OpenRouter, using the `openrouter` SDK. The key comes from `OPENROUTER_API_KEY` and is never in the repo.
- Image models: `black-forest-labs/flux.2-klein-4b` (default) and `google/gemini-3.1-flash-lite-image` for one comparison image.
- Vision models: `minimax/minimax-m3`, checked against `xiaomi/mimo-v2.6-flash`.
- One generation per prompt, one critique per image, fixed seeds. No model call inside a loop in a test.
- The five images and their first critiques already exist from my Team Project 1 set (seeds 6201 to 6205, EMBERPUP, TIDEFIN, SPROUTLE, PEBBLOK, ZAPPLUME). I reuse them and say where they came from. Paying for them twice would add nothing.
- Late: the original date was November 2, and the Moodle cutoff of December 23, 12:00 PM passed before the code was written.

## Not in scope
- Fixing or regenerating an image that fails.
- Judging style or beauty.
- Choosing a best image out of several.
- A web page (Lane's part of Team Project 1).

## Success looks like
1. A critique that skips a requirement, invents one, or is not JSON is reported by name by the code, with no model call.
2. The ZAPPLUME banner, read as "ZAPLUME" by one critic, is flagged because the text is compared in code, and the second critic and my own eyes decide who was right.
3. `week06/CHECKS.md` says, for the open-ended critique, which claims were true, and which of the three checks (second model, narrow question compared in code, a person looking) I would keep.

## Open questions
- Reuse the five existing images (about $0.06 of new billing), or generate fresh ones (about $0.14)? This draft assumes reuse.

**Approved by:** Joud Bitar, 2026-12-23
