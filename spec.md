# Spec

## Intent
[`intent/receipts.md`](intent/receipts.md).

## Components

### reader
- **What it does:** sends one receipt image to a vision model, takes the JSON out of the reply, and turns it into a `Receipt` (merchant, date, items, subtotal, discount, tax, total). It does no arithmetic.
- **Language:** Python 3.11+. **Why:** Week 4 was Python with only the standard library, and `urllib` plus `base64` cover one HTTPS call with an image. Java would need an HTTP client and a JSON library for the same call. The trade-off is no static types on the parsed JSON, so the parser checks types by hand.
- **Model:** `minimax/minimax-m3` (default) compared with `xiaomi/mimo-v2.6-flash`, both through OpenRouter, both accept images. **Why:** minimax is the class model and reads the faded date only with reasoning on. mimo is the cheaper flash model, but on 2026-10-19 it started spending its whole output budget on hidden reasoning, so it needs `"reasoning": {"enabled": false}`. Reasoning is a per-model setting: a table in the code (minimax on, mimo off), overridable with `CHAT_REASONING=on|off`. Results for both models on the five receipts are in `CHECKS.md`.
- **Interfaces:** `read_receipt(path) -> ReadResult` (the receipt or an error, plus tokens in and out and `finish_reason`). `parse_reply(text) -> Receipt` raises `ReadError`. Environment: `OPENROUTER_API_KEY` (required for a read), `CHAT_MODEL` (default `minimax/minimax-m3`), `CHAT_REASONING`.
- **Dependencies:** none at run time (standard library only).

### checker
- **What it does:** takes a `Receipt` and returns a list of problems, each with what was checked, the expected value, the printed value and the difference. An empty list means the receipt adds up. No model, no network.
- **Language:** Python, same as the reader. **Why:** same package, and the checker is pure functions that are easy to test.
- **Model:** none. The checker exists so that the program does not trust the model's arithmetic.
- **Interfaces:** `check(receipt) -> list[Problem]`.
- **Dependencies:** none.

### Dependencies (development only)
- `pytest`: the test runner. Without it we would write our own discovery, skip markers and assertion messages.
- `ruff`: the linter the lab asks for (`ruff check .`).

## Behavior
1. The reader sends the image as a base64 data URL content part next to a text prompt that asks for one JSON object with the fields above and nothing else.
2. A reply that is not JSON is a failed read (`ReadError` with the first 200 characters of the reply), never a crash.
3. A reply with JSON inside prose or a ```json fence is accepted: the parser takes the outermost `{...}`.
4. An empty reply with `finish_reason: length` is a failed read whose message says the model ran out of output tokens (reasoning budget).
5. Money values are parsed to cents (`Decimal`, rounded to 0.01). Strings such as `"$4.36"` are accepted. A missing subtotal, discount or tax is `null`. A missing total is a failed read.
6. A discount is stored as a positive amount, whatever sign the model or the receipt used.
7. Each item has a name, a quantity (default 1) and a unit price. If the model gives only a line total, the unit price is the line total divided by the quantity.
8. The date is ISO `YYYY-MM-DD`. A two-digit year counts as printed (`10/04/26` is 2026-10-04). When no year is printed at all (`Oct 3`), the date is `null`. The prompt says so, and the parser also turns any date the model did not give as a full ISO date into `null`.
9. The checker compares the sum of quantity times unit price over all items with the subtotal. When there is no subtotal, it compares the items with the total, minus tax, plus discount.
10. The checker compares subtotal minus discount plus tax with the total.
11. A receipt whose numbers do not add up is reported with the check's name, the expected value, the printed value and the difference. Tolerance is one cent per item for rounding of unit prices (for example 3 × 0.89 printed as 2.67).
12. The command line prints the JSON and then either `OK: the numbers add up` or one line per problem, and exits 0 on a successful read even with problems, 1 on a failed read.
13. The eval reads every image in a folder (`images/` by default, `RECEIPT_DIR` to change it) once, and for each image compares merchant, date, number of items and total with `expected.json`, and checks that the checker reports no problems. Merchant matching ignores case, punctuation and word order ("Bake Sale - CS Club" matches "CS Club Bake Sale").

## Failure handling
- No `OPENROUTER_API_KEY`: the command line exits with a message naming the variable. Tests that call a model are skipped.
- HTTP error or timeout (60 s): a failed read with the status and the message from OpenRouter.
- A refusal or a description in prose with no JSON: a failed read (behavior 2).
- A hallucinated number: the reader cannot know, so the checker catches it when it breaks the arithmetic. A misread that still adds up (for example a wrong merchant) only the eval catches.

## Cost estimate
One call per receipt: about 700 to 1,000 tokens in (the image is most of it) and 300 to 600 out with reasoning. At OpenRouter prices for both models that is well under $0.01 per receipt. Ten receipts a week for a semester is a few hundred calls, under a dollar.

## Out of scope
From the intent: fixing misread numbers, multi-receipt photos, PDFs, categories, a front end. The design also rules out a JSON-schema `response_format`, because the lab compares raw replies and behavior 2 has to hold anyway.

---

## Week 6: image set
Intent: [`intent/image-set.md`](intent/image-set.md). Code in `week06/`. Drafted by Claude Code, approved by Joud Bitar, 2026-12-23.

### generator
- **What it does:** for each prompt in `prompts.json` it makes one image with the Image API at the prompt's seed, saves it, and writes `images/manifest.json` with prompt, requirements, expected text, seed, model, aspect ratio, file, media type, cost from the reply, and seconds.
- **Language:** Python 3.11+. **Why:** same as Weeks 4 and 5 and the team repository, and the SDK is a Python package. Java would mean writing the HTTP request by hand.
- **Model:** `black-forest-labs/flux.2-klein-4b` (default), with `google/gemini-3.1-flash-lite-image` as the one comparison model (`--model`). **Why:** FLUX is the class model and costs about $0.014 an image. Gemini is priced per image token (about $0.034) and accepts a seed, so the same prompt and seed can be compared across two models.
- **Interfaces:** `python3 generate.py prompts.json --out DIR [--model SLUG] [--only NAME]`. Needs `OPENROUTER_API_KEY`; without it, it stops with one line naming the variable and makes no call.
- **Dependencies:** the `openrouter` SDK. **Reason:** it is the official client for `client.images.generate` and `client.chat.send`, so we do not hand-build two HTTPS requests and the base64 handling.

### critic-checker
- **What it does:** sends each image and a yes/no checklist made from the prompt's requirements to a vision model, parses the JSON, then compares the checklist with the requirements in code. A second call asks only for the text printed in the banner, and the code compares it with `expected_text`.
- **Language:** Python 3.11+, same package as the generator. **Why:** the checker is pure functions, easy to test without a key.
- **Model:** `minimax/minimax-m3` (default), checked by `xiaomi/mimo-v2.6-flash` through `--compare`. **Why:** minimax is the class vision model. A critic can be wrong (the October 19 "Integratlon" case), and only a second, different model or a person looking can catch a critic that says "met" when it is not. mimo is about a quarter of the price, so it is the cheap second opinion.
- **Interfaces:** `python3 critique.py MANIFEST [--model SLUG] [--out FILE]` and `python3 critique.py --compare A.json B.json` (no key needed). `check(requirements, critique) -> Check(ok, unmet, missing, extra)`.
- **Dependencies:** `openrouter` (above). Development: `pytest` and `ruff`, already in `requirements-dev.txt`.

### Behavior (Week 6)
1. The generator makes one call per prompt and records the cost from the reply's `usage.cost`, not an estimate.
2. The same prompt and seed is run twice for one image, and CHECKS.md records whether the pictures match and whether the files are byte-identical. The two answers can differ.
3. The critic is sent the requirements as a numbered checklist and must answer each with `true` or `false` and a short reason.
4. A critique that is not JSON is a failed critique (`ok = false`, the first 200 characters kept), never a crash.
5. JSON inside prose or a code fence is accepted: the parser takes the first object that has a `checks` list.
6. A requirement the critic did not answer is a problem, named in `missing`.
7. An answer for a requirement that was not asked (an invented requirement) is a problem, named in `extra`.
8. A requirement answered `false` is `unmet`. An answer that is not the boolean `true` (for example `"yes"`) is not met.
9. The banner text is read by a separate, narrow call and compared with `expected_text` in code, ignoring nothing but surrounding whitespace. "AI Integration" against "AI Integratlon" is a mismatch.
10. A reply cut off at `finish_reason: length` is a failed critique.
11. `--compare` lists every image where two critique files disagree on a requirement or on the text read.
12. A model call that raises is recorded as a failed critique for that image and does not stop the others; its cost is still added.
13. The cost of every critique is recorded from `usage.cost`.
14. No test calls a model. Tests that need a key are marked and skipped when `OPENROUTER_API_KEY` is unset.

### Failure handling
- No key: the programs stop with one line and exit 1. Nothing is billed.
- HTTP error, timeout, or a model that rejects `seed`: recorded for that image. If the comparison model refuses a seed, the finding is that reproducibility is not on offer.
- Not JSON: behavior 4.

### Cost estimate (new billing)
Seed repeat one FLUX image $0.014; one Gemini comparison image about $0.034 and its critique about $0.002; one open-ended critique about $0.004; the second critic on any new image about $0.001. The five existing images and their two critiques ($0.080) were paid in Team Project 1 and are copied, not rerun. Total new billing about $0.06. Generating all five fresh instead adds $0.070 and the two critiques, about $0.14 in all.

### Out of scope
Regenerating failed images, style scoring, a web front end.

