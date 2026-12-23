"""Generate the image set through OpenRouter's Image API and write a manifest (spec.md, Week 6).

    python3 generate.py prompts.json --out images                       # needs OPENROUTER_API_KEY
    python3 generate.py prompts.json --only emberpup --out images-seed  # one billed call

Adapted from app/generator.py in the Team Project 1 repository (Ethan wrote it).
"""
import argparse
import base64
import json
import os
import sys
import time
from pathlib import Path

DEFAULT_MODEL = "black-forest-labs/flux.2-klein-4b"
EXT = {"image/jpeg": "jpg", "image/png": "png", "image/webp": "webp"}


def generate_one(client, model: str, prompt: str, seed: int | None, aspect_ratio: str = "1:1") -> dict:
    """One Image API call (POST /api/v1/images through the SDK): image bytes, media type, cost."""
    kwargs = {"seed": seed} if seed is not None else {}
    r = client.images.generate(model=model, prompt=prompt, aspect_ratio=aspect_ratio, **kwargs)
    if not getattr(r, "data", None):
        raise RuntimeError(f"{model} returned no image for this prompt")
    item = r.data[0]
    return {"bytes": base64.b64decode(item.b64_json), "media_type": item.media_type,
            "cost": getattr(r.usage, "cost", None) if r.usage is not None else None}


def run(client, prompts: list[dict], out: Path, model: str, aspect_ratio: str = "1:1",
        only: str | None = None) -> list[dict]:
    """Generate each prompt once (or only the named one), save the images, write manifest.json."""
    out.mkdir(parents=True, exist_ok=True)
    manifest = []
    for p in prompts:
        if only and p["name"] != only:
            continue
        t0 = time.time()
        g = generate_one(client, model, p["prompt"], p["seed"], aspect_ratio)
        path = out / f"{p['name']}.{EXT.get(g['media_type'], 'bin')}"
        path.write_bytes(g["bytes"])
        entry = {**p, "model": model, "aspect_ratio": aspect_ratio, "file": path.name,
                 "media_type": g["media_type"], "cost": g["cost"], "seconds": round(time.time() - t0, 1)}
        manifest.append(entry)
        # Written after every image, so a failure later in the run keeps the record of what was paid for.
        (out / "manifest.json").write_text(json.dumps(manifest, indent=2) + "\n")
        print(f"{path}  {g['media_type']}  seed={p['seed']}  ${g['cost']}  {entry['seconds']}s")
    if not manifest:
        (out / "manifest.json").write_text("[]\n")
    return manifest


def summary(manifest: list[dict]) -> str:
    """One line: image count and total cost, saying how many replies carried no cost."""
    missing = sum(1 for e in manifest if e["cost"] is None)
    line = f"{len(manifest)} image(s), ${sum(e['cost'] for e in manifest if e['cost'] is not None):.4f} total"
    return line + (f", cost missing for {missing} image(s)" if missing else "")


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("prompts", type=Path)
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--model", default=os.environ.get("IMAGE_MODEL", DEFAULT_MODEL),
                    help="image model slug (default: $IMAGE_MODEL, else FLUX.2 klein)")
    ap.add_argument("--aspect-ratio", default="1:1")
    ap.add_argument("--only", help="generate just the prompt with this name")
    args = ap.parse_args()

    key = os.environ.get("OPENROUTER_API_KEY")
    if not key:
        sys.exit("OPENROUTER_API_KEY is not set; image generation is a billed call. Nothing generated.")
    # Imported here so the no-key path and the tests never need it.
    from openrouter import OpenRouter

    manifest = run(OpenRouter(api_key=key), json.loads(args.prompts.read_text()), args.out,
                   args.model, args.aspect_ratio, args.only)
    print(summary(manifest))


if __name__ == "__main__":
    main()
