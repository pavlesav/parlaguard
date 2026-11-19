"""Download every model the project uses, at its pinned revision, into the HF cache.

Run once on a new machine (laptop, Colab). Gated repos (Meta's Prompt Guard 2) need a Hugging
Face token from an account that accepted the licence (`hf auth login`); without one they are
reported as skipped and everything else still downloads. Weights only, no code is executed.

  python -u scripts/fetch_models.py
  python -u scripts/fetch_models.py --only protectai,wolf
"""
from __future__ import annotations

import argparse

from huggingface_hub import snapshot_download

from parlaguard.detectors import DETECTORS

EXTRA = {"opus-mt-zls-en": ("Helsinki-NLP/opus-mt-zls-en", "0fa2159dec13aa571be0cef74f43758237de08ab")}
# Only what loading needs: configs, tokenizers, weights (prefer safetensors), remote-code files.
PATTERNS = ["*.json", "*.txt", "*.model", "*.spm", "*.py", "*.safetensors", "*.tiktoken", "*.vocab"]


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--only", help="comma-separated names (detectors and/or opus-mt-zls-en)")
    a = p.parse_args()
    todo = {n: (s.hf_id, s.revision) for n, s in DETECTORS.items()} | EXTRA
    if a.only:
        todo = {n: v for n, v in todo.items() if n in a.only.split(",")}
    for name, (repo, rev) in todo.items():
        try:
            path = snapshot_download(repo, revision=rev, allow_patterns=PATTERNS)
            from pathlib import Path
            if not any(Path(path).glob("*.safetensors")):      # older repos ship only .bin
                path = snapshot_download(repo, revision=rev, allow_patterns=PATTERNS + ["*.bin"])
            print(f"OK    {name:18} {repo}@{rev[:10]}", flush=True)
        except Exception as e:  # gated, renamed, or network: report and continue
            print(f"SKIP  {name:18} {repo}@{(rev or '')[:10]}: {type(e).__name__}: {str(e)[:120]}", flush=True)


if __name__ == "__main__":
    main()
