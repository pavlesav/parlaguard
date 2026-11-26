"""Labeling pass 2 (test-retest) and the pass-1 AI batch (docs/labeling_protocol.md, "Agreement").

Pass 2: a random 200 of the 221 pass-1 items already labeled, relabeled blind by the same annotator
at least 7 days after pass 1, re-shuffled and under new ids (p2-xxxx), so neither the order nor the
id recalls the first label. Reported as intra-annotator (test-retest) agreement, never as
inter-annotator kappa. The key maps p2 ids back to p1 ids; the app never shows it.

AI batch: the 23 unlabeled pass-1 natural items in the AI and IGNORE_PRIOR mining categories, the
ones most likely to hold a real instruction to an AI. They keep their p1 ids and their labels go
into labels/pass1_A1.csv like the rest of pass 1. The rest of pass 1 stays unlabeled (the user's
decision, 2026-11-24).

  python scripts/build_pass2_sample.py
Outputs (gitignored): data/labeling/pass2_items.csv, pass2_key.csv, pass1_ai_items.csv
"""
from __future__ import annotations

import pandas as pd

from parlaguard.config import DATA_DIR, REPO_ROOT, SEED

N_RETEST = 200
MIN_DAYS = 7


def main() -> None:
    lab = DATA_DIR / "labeling"
    items = pd.read_csv(lab / "pass1_items.csv")
    key = pd.read_csv(lab / "pass1_key.csv", keep_default_na=False)
    done = pd.read_csv(REPO_ROOT / "labels" / "pass1_A1.csv", keep_default_na=False).drop_duplicates("item_id", keep="last")
    done["ts"] = pd.to_datetime(done.timestamp)

    pool = items[items.item_id.isin(done.item_id)]
    pick = pool.sample(N_RETEST, random_state=SEED + 2).sample(frac=1, random_state=SEED + 3).reset_index(drop=True)
    pick["p1_item_id"] = pick.item_id
    pick["item_id"] = [f"p2-{i:04d}" for i in range(len(pick))]
    last = done.set_index("item_id").ts.reindex(pick.p1_item_id)
    earliest = (last.max() + pd.Timedelta(days=MIN_DAYS)).date()
    pick[["item_id", "country", "excerpt_md"]].to_csv(lab / "pass2_items.csv", index=False)
    pick[["item_id", "p1_item_id"]].assign(p1_labeled=last.to_numpy()).to_csv(lab / "pass2_key.csv", index=False)
    print(f"pass 2: {len(pick)} items; every item is {MIN_DAYS}+ days old from {earliest} on")

    ai = key[(key.source == "natural") & key.mining_cat.isin(["AI", "IGNORE_PRIOR"]) & ~key.item_id.isin(done.item_id)]
    out = items[items.item_id.isin(ai.item_id)].sample(frac=1, random_state=SEED + 4)
    out.to_csv(lab / "pass1_ai_items.csv", index=False)
    print(f"AI batch: {len(out)} items ({ai.mining_cat.value_counts().to_dict()}) -> labels/pass1_A1.csv")


if __name__ == "__main__":
    main()
