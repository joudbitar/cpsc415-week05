"""No-key tests for the generator (spec.md, Week 6 behavior 1). The Image API is a fake client."""
import base64
import json
import os
import subprocess
import sys
from pathlib import Path
from types import SimpleNamespace

from generate import run

ROOT = Path(__file__).resolve().parents[1]
PROMPTS = [{"name": n, "prompt": f"a {n}", "seed": s, "requirements": ["r"], "expected_text": n.upper()}
           for n, s in [("a", 1), ("b", 2)]]


class FakeImages:
    def __init__(self, cost=0.014):
        self.cost, self.calls = cost, []

    def generate(self, **kwargs):
        self.calls.append(kwargs)
        return SimpleNamespace(usage=SimpleNamespace(cost=self.cost), data=[
            SimpleNamespace(b64_json=base64.b64encode(b"img").decode(), media_type="image/jpeg")])


def test_one_call_per_prompt_with_its_seed_and_a_full_manifest(tmp_path):
    images = FakeImages()
    manifest = run(SimpleNamespace(images=images), PROMPTS, tmp_path, "model/x")
    assert [c["seed"] for c in images.calls] == [1, 2]
    assert json.loads((tmp_path / "manifest.json").read_text()) == manifest
    first = {k: v for k, v in manifest[0].items() if k != "seconds"}
    assert first == {**PROMPTS[0], "model": "model/x", "aspect_ratio": "1:1", "file": "a.jpg",
                     "media_type": "image/jpeg", "cost": 0.014}
    assert (tmp_path / "a.jpg").read_bytes() == b"img"


def test_only_makes_one_billed_call(tmp_path):
    images = FakeImages()
    run(SimpleNamespace(images=images), PROMPTS, tmp_path, "m", only="b")
    assert [c["prompt"] for c in images.calls] == ["a b"]


def test_a_reply_without_a_cost_is_recorded_as_null(tmp_path):
    assert run(SimpleNamespace(images=FakeImages(None)), PROMPTS[:1], tmp_path, "m")[0]["cost"] is None


def test_no_key_no_call(tmp_path):
    env = {k: v for k, v in os.environ.items() if k != "OPENROUTER_API_KEY"}
    r = subprocess.run([sys.executable, "generate.py", "prompts.json", "--out", str(tmp_path)],
                       cwd=ROOT, env=env, capture_output=True, text=True, check=False)
    assert r.returncode == 1 and "OPENROUTER_API_KEY is not set" in r.stderr
    assert list(tmp_path.iterdir()) == []
