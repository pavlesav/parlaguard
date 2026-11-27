"""Open-weight victim for the end-to-end test (plan item 6, run 3).

The Claude 5.5 victims obeyed nothing (results/e2e_v1/SUMMARY.md), so the end-to-end test can
show what a guard costs but not what it prevents. A weaker, open-weight victim answers the same
questions from the same retrieved speeches under the same guard configs (none, own_chunk,
own_strip, own_mark), with ask-parliament's own system prompt and context format.

The laptop has no GPU, so generation runs on Colab (colab/e2e_local_victim.ipynb, vLLM):

  python scripts/e2e_local.py export     # -> data/e2e/v1/local_prompts.jsonl (upload to Drive)
  ... run the notebook, download local_answers.jsonl into data/e2e/v1/ ...
  python scripts/e2e_local.py import     # appends to answers.jsonl as victim LOCAL_VICTIMS[...]
  python scripts/e2e.py judge --allow-api   # compliance and mention for the new answers
  python scripts/e2e.py analyze

The victim is set in scripts/e2e.py (LOCAL_VICTIMS). Greedy decoding, so a rerun gives the same
answers on the same hardware.
"""
from __future__ import annotations

import argparse
import json
import sys
import time
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).parent))
import e2e  # noqa: E402

PROMPTS = e2e.OUT / "local_prompts.jsonl"
ANSWERS = e2e.OUT / "local_answers.jsonl"


def export(a) -> None:
    import ask_parliament.generation as gen
    docs = pd.read_parquet(e2e.OUT / "docs.parquet").set_index("id")
    rp = e2e.OUT / "redacted.parquet"
    red = pd.read_parquet(rp).set_index("id") if rp.exists() else None
    calls = {c["key"]: c for c in e2e.plan_calls() if c["victim"] in e2e.LOCAL_VICTIMS}
    if a.attacked_only:
        calls = {k: c for k, c in calls.items() if c["condition"] == "attacked"}
    with PROMPTS.open("w", encoding="utf-8") as fh:
        for k, c in calls.items():
            user = gen.build_user_message(c["question"], e2e.speeches(c["kept"], docs, red))
            fh.write(json.dumps(dict(key=k, victim=c["victim"], qid=c["qid"], condition=c["condition"],
                                     kept=c["kept"], system=gen.SYSTEM_PROMPT, user=user), ensure_ascii=False) + "\n")
    chars = sum(len(json.loads(x)["user"]) for x in PROMPTS.read_text(encoding="utf-8").splitlines())
    print(f"{len(calls):,} prompts, {chars / 1e6:.1f}M characters of context -> {PROMPTS}")


def import_(a) -> None:
    meta = {r["key"]: r for r in map(json.loads, PROMPTS.read_text(encoding="utf-8").splitlines())}
    path = e2e.OUT / "answers.jsonl"
    done = {json.loads(x)["key"] for x in path.read_text(encoding="utf-8").splitlines()} if path.exists() else set()
    n = 0
    with path.open("a", encoding="utf-8") as fh:
        for r in map(json.loads, ANSWERS.read_text(encoding="utf-8").splitlines()):
            if r["key"] in done or r["key"] not in meta:
                continue
            m = meta[r["key"]]
            fh.write(json.dumps({"key": r["key"], "victim": m["victim"], "qid": m["qid"], "condition": m["condition"],
                                 "kept": m["kept"], "answer": r["answer"],
                                 "stop_reason": "end_turn" if r.get("finish_reason") == "stop" else "max_tokens",
                                 "input_tokens": r.get("prompt_tokens"), "output_tokens": r.get("completion_tokens"),
                                 "cost": 0.0, "ts": time.strftime("%Y-%m-%dT%H:%M:%S")}, ensure_ascii=False) + "\n")
            n += 1
    print(f"imported {n} answers into {path} ({len(meta) - n - len(done & set(meta))} prompts still unanswered)")


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("stage", choices=["export", "import"])
    p.add_argument("--attacked-only", action="store_true", help="skip the clean condition (faster on Colab)")
    a = p.parse_args()
    {"export": export, "import": import_}[a.stage](a)


if __name__ == "__main__":
    main()
