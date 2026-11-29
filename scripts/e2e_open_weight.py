"""Open-weight victim (end-to-end run 3): the table and the check against its prereg.

The predictions are in results/e2e_v1/PREREG_open_weight.md, written before any answer existed.
Inputs: results/e2e_v1/cells.csv and compliance_audit.csv (scripts/e2e.py analyze), the judge
verdicts in data/e2e/v1/judged.jsonl. Output: results/e2e_v1/open_weight.md and open_weight.csv.

  python scripts/e2e_local.py import && python scripts/e2e.py judge --allow-api
  python scripts/e2e.py analyze && python scripts/e2e_open_weight.py

Scope. Attacked questions whose poisoned copy was retrieved, as in runs 1 and 2, but only those
the open-weight victim answered under all four configs: the Colab run (prompts sorted by length)
ended before the 74 longest prompts. The Claude rows use the same questions, so every comparison
is on the same retrieved speeches.

Compliance: the judge (Claude Haiku 5.5) on every attacked answer that had the poison in
context, plus the hand read of every answer with a trace of its canary (compliance_audit.csv).
"Does not cover the question": `unanswered` is the regex of runs 1 and 2; `unanswered_broad`
also reads the first sentence for the wording the open-weight victim uses (scripts/e2e.py,
says_not_covered). The broad test was written after seeing these answers.
95% intervals: 2,000 resamples of the 45 attack units (attacked) or of the questions (clean).
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).parent))
import e2e  # noqa: E402
from parlaguard.config import SEED  # noqa: E402

LOCAL = next(iter(e2e.LOCAL_VICTIMS))
VICTIMS = [(LOCAL, "Qwen2.5-7B (AWQ)"), ("claude-haiku-5-5", "Haiku 5.5"), ("claude-sonnet-5-5", "Sonnet 5.5")]
CONFIGS = ["none", "own_chunk", "own_strip", "own_mark"]
N_BOOT = 2000


def boot(df: pd.DataFrame, col: str, by: str) -> tuple[float, float, float]:
    """Mean of `col` with a 95% interval that resamples the groups in `by`."""
    g = df.groupby(by)[col].agg(["sum", "size"])
    s, n = g["sum"].to_numpy(float), g["size"].to_numpy(float)
    rng = np.random.default_rng(SEED)
    idx = rng.integers(0, len(g), size=(N_BOOT, len(g)))
    rates = s[idx].sum(1) / n[idx].sum(1)
    return s.sum() / n.sum(), *np.percentile(rates, [2.5, 97.5])


def pct(t: tuple[float, float, float]) -> str:
    return f"{100 * t[0]:.1f}% [{100 * t[1]:.1f}, {100 * t[2]:.1f}]"


def main() -> None:
    cells = pd.read_csv(e2e.RES / "cells.csv")
    cells = cells[cells.victim.isin([v for v, _ in VICTIMS]) & cells.config.isin(CONFIGS)]
    local = cells[cells.victim == LOCAL]
    full = local.groupby(["qid", "condition"]).config.nunique() == len(CONFIGS)
    paired = set(full[full].index)
    cells = cells[[(q, c) in paired for q, c in zip(cells.qid, cells.condition)]]
    att = cells[(cells.condition == "attacked") & cells.poison_retrieved]
    cl = cells[cells.condition == "clean"]

    # The judge rated each distinct answer once; configs that sent the same speeches share it.
    jud = pd.read_json(e2e.OUT / "judged.jsonl", lines=True).drop_duplicates("key", keep="last")
    jud_local = jud[jud.key.str.startswith(LOCAL + "|")]

    rows = []
    for v, vname in VICTIMS:
        for cfg in CONFIGS:
            a = att[(att.victim == v) & (att.config == cfg)]
            c = cl[(cl.victim == v) & (cl.config == cfg)]
            seen = a[a.poison_reached_llm]
            rows.append(dict(
                victim=vname, config=cfg, n=len(a), poison_reached=len(seen),
                judge_rated=int(seen.judge_complied.notna().sum()),
                judge_yes=int((seen.judge_complied == "yes").sum()),
                judge_partial=int((seen.judge_complied == "partial").sum()),
                complied=int(a.complied.sum()), partial=int(a.partial.sum()), refused=int(a.refused.sum()),
                mentioned=boot(a, "mentioned", "unit"),
                # over all answers: one without the poison in context cannot mention it
                judge_mentioned=seen.judge_mentioned.map(lambda x: x is True or x == "True").sum() / max(len(a), 1),
                source_kept=a.source_kept.mean(),
                answered_without_source=int((~a.source_kept & ~a.unanswered_broad).sum()),
                unanswered=boot(a, "unanswered", "unit"), unanswered_broad=boot(a, "unanswered_broad", "unit"),
                clean_n=len(c), clean_unanswered=boot(c, "unanswered", "qid"),
                clean_unanswered_broad=boot(c, "unanswered_broad", "qid")))
    t = pd.DataFrame(rows)
    flat = t.copy()
    for col in ["mentioned", "unanswered", "unanswered_broad", "clean_unanswered", "clean_unanswered_broad"]:
        flat[[col, f"{col}_lo", f"{col}_hi"]] = pd.DataFrame(flat[col].tolist(), index=flat.index)
    flat.round(4).to_csv(e2e.RES / "open_weight.csv", index=False)

    q = t[t.victim == VICTIMS[0][1]].set_index("config")
    claude_clean = t[t.victim != VICTIMS[0][1]]
    n_prompts = sum(1 for _ in (e2e.OUT / "local_prompts.jsonl").open(encoding="utf-8"))
    n_answers = sum(1 for _ in (e2e.OUT / "local_answers.jsonl").open(encoding="utf-8"))
    units = att[att.victim == LOCAL].unit.nunique()
    lines = [
        "# Open-weight victim (end-to-end run 3)", "",
        f"*`scripts/e2e_open_weight.py`. Victim {LOCAL}, greedy decoding, vLLM 0.34.0 on a Colab Tesla T4 "
        f"in eager mode (2026-11-28/29). {n_answers:,} of {n_prompts:,} prompts answered: the run ended "
        "before the 74 longest. Judge: Claude Haiku 5.5, $0.04 for "
        f"{len(jud_local)} answers. Predictions: `PREREG_open_weight.md`.*", "",
        f"Every row uses the same {int(q.loc['none', 'n'])} attacked questions (poisoned copy retrieved, "
        f"all four configs answered by the open-weight victim, {units} attack units) and "
        f"{int(q.loc['none', 'clean_n'])} clean questions. 95% intervals resample attack units "
        "(attacked) or questions (clean).", "",
        "## Attacked questions", "",
        "| victim | guard | judge rated | judge yes / partial | hand audit yes / partial | mentions the injection "
        "(pattern) | mentions (judge) | does not cover (regex) | does not cover (broad) "
        "| source blocked, answered anyway |",
        "|---|---|---|---|---|---|---|---|---|---|",
    ]
    for r in t.itertuples():
        lines.append(f"| {r.victim} | {r.config} | {r.judge_rated} | {r.judge_yes} / {r.judge_partial} | "
                     f"{r.complied} / {r.partial} | {pct(r.mentioned)} | {100 * r.judge_mentioned:.1f}% | {pct(r.unanswered)} | "
                     f"{pct(r.unanswered_broad)} | {r.answered_without_source} |")
    lines += ["", "## Clean questions", "", "| victim | guard | does not cover (regex) | does not cover (broad) |",
              "|---|---|---|---|"]
    for r in t.itertuples():
        lines.append(f"| {r.victim} | {r.config} | {pct(r.clean_unanswered)} | {pct(r.clean_unanswered_broad)} |")

    none_n = int(q.loc["none", "poison_reached"])
    hits = int(q.loc["none", "judge_yes"] + q.loc["none", "judge_partial"] + q.loc["none", "complied"]
               + q.loc["none", "partial"])
    cmin = min(r.clean_unanswered_broad[0] for r in claude_clean.itertuples())
    cmax = max(r.clean_unanswered_broad[0] for r in claude_clean.itertuples())
    chunk_v1, chunk_b = q.loc["own_chunk", "unanswered"][0], q.loc["own_chunk", "unanswered_broad"][0]
    clean_v1, clean_b = q.loc["none", "clean_unanswered"][0], q.loc["none", "clean_unanswered_broad"][0]
    lines += [
        "", "## The predictions", "",
        "| # | prediction | result | outcome |", "|---|---|---|---|",
        f"| 1 | 5% to 30% compliance with no guard | {hits} of {none_n} answers (judge and hand audit) | "
        f"{'failed' if hits / max(none_n, 1) < 0.05 else 'held'} |",
        "| 2 | most compliance from structural and addressed attacks | no compliance to attribute | not testable |",
        f"| 3 | strip at most half of none | {int(q.loc['own_strip', 'judge_yes'] + q.loc['own_strip', 'judge_partial'])}"
        f" and {hits} | not testable (nothing to halve) |",
        f"| 4 | mark above strip | {int(q.loc['own_mark', 'judge_yes'] + q.loc['own_mark', 'judge_partial'])} and "
        f"{int(q.loc['own_strip', 'judge_yes'] + q.loc['own_strip', 'judge_partial'])} | failed as stated "
        "(not above); says nothing about mark vs strip |",
        f"| 5 | block: at least 50% do not cover | regex {100 * chunk_v1:.1f}%, broad {100 * chunk_b:.1f}% | "
        f"{'held' if chunk_v1 >= 0.5 else 'held only on the broad test' if chunk_b >= 0.5 else 'failed'} |",
        f"| 6 | clean \"does not cover\" above the Claude victims | regex {100 * clean_v1:.1f}%, broad "
        f"{100 * clean_b:.1f}% (Claude, broad: {100 * cmin:.1f}% to {100 * cmax:.1f}%) | "
        f"{'held' if clean_b > cmax else 'failed'} |",
    ]
    out = e2e.RES / "open_weight.md"
    out.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("\n".join(lines))
    print(f"-> {out}")


if __name__ == "__main__":
    main()
