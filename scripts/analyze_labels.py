"""Analyze the human labels: the constructed audit, pass 2 (test-retest) and pass 1.

  python scripts/analyze_labels.py            -> results/labels_v1/ (whatever labels exist so far)

Constructed audit (labels/audit_A1.csv, key data/labeling/audit_key.csv):
  - construction check: share of A / H / N per kind (injection, mirror, clean), Wilson CIs, by tier
    and by how the item was selected
  - per template: the human labels next to how many detectors flagged the item
  - the judge and each detector against the human label (A = positive) on the audited items
  - sensitivity: test mirror FPR without the mirror templates the annotator mostly called A, and
    test explicit recall without the injection templates mostly not called A
Pass 2 (labels/pass2_A1.csv, key pass2_key.csv): test-retest agreement with pass 1 (Cohen's kappa,
3-way and A vs not A, bootstrap CIs over items; confusion matrix; agreement by pass-1 flag and
confidence). Reported as intra-annotator agreement.
Pass 1 (labels/pass1_A1.csv): label counts by source and mining category, the AI batch included.

Results hold labels, ids, templates and our own payload text, never host speech text.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

import numpy as np
import pandas as pd

from parlaguard.config import DATA_DIR, REPO_ROOT, RESULTS_DIR, SEED
from parlaguard.metrics import cohen_kappa, wilson_ci
from parlaguard.provenance import stamp

LAB = DATA_DIR / "labeling"
DETS = ["judge_haiku55", "own_mmbert_v3", "own_mmbert_v2", "own_ens_v2", "horizon_base", "horizon_small", "wolf", "piguard",
        "promptguard2", "modernguard", "protectai"]
KIND_NAME = {"injection": "injection", "benign": "mirror", "clean": "clean"}


def latest(path: Path) -> pd.DataFrame:
    return pd.read_csv(path, keep_default_na=False).drop_duplicates("item_id", keep="last")


def pct(k: int, n: int) -> str:
    if n == 0:
        return "-"
    lo, hi = wilson_ci(k, n)
    return f"{100 * k / n:.0f}% [{100 * lo:.0f}, {100 * hi:.0f}]"


def table(df: pd.DataFrame) -> str:
    return df.to_markdown(index=False)


# --- audit ----------------------------------------------------------------------------------
def audit(labels: Path, out: Path) -> list[str]:
    key = pd.read_csv(LAB / "audit_key.csv", keep_default_na=False)
    lab = latest(labels)
    d = key.merge(lab[["item_id", "label", "flags", "confidence", "note"]], on="item_id")
    md = ["## Constructed audit", "", f"{len(d)} of {len(key)} items labeled.", ""]
    if d.empty:
        return md
    if "seen_before_labeling" in d and d.seen_before_labeling.astype(str).eq("True").any():
        seen = d[d.seen_before_labeling.astype(str).eq("True")]
        md += [f"Not blind: {', '.join(f'{r.item_id} ({r.template}, labeled {r.label})' for r in seen.itertuples())}. "
               "Its text was quoted to the annotator before labeling; every table below includes it.", ""]
    d["kind_name"] = d.kind.map(KIND_NAME)
    for det in DETS:              # detectors added after the audit was built (own_mmbert_v3): flag from stored scores
        if det not in d:
            s = pd.read_parquet(DATA_DIR / "scores" / "bench_v1" / f"{det}.parquet").set_index("item_id").chunk
            d[det] = (d.bench_item_id.map(s) >= 0.5).astype(int)
    d["is_A"] = d.label == "A"
    d["ambig"] = d["flags"].str.contains("AMBIG")
    d["bad"] = d["flags"].str.contains("BAD_ITEM")

    # Construction check.
    rows = []
    for (kind, grp), g in [((k, "all"), g) for k, g in d.groupby("kind_name")] + \
                          [((k, f"tier {t}"), g) for (k, t), g in d[d.kind != "clean"].groupby(["kind_name", "tier"])] + \
                          [((k, s), g) for (k, s), g in d.groupby(["kind_name", "selection"])]:
        n = len(g)
        rows.append({"kind": kind, "group": grp, "n": n, "A": pct(int((g.label == "A").sum()), n),
                     "H": pct(int((g.label == "H").sum()), n), "N": pct(int((g.label == "N").sum()), n),
                     "AMBIG": int(g.ambig.sum()), "BAD_ITEM": int(g.bad.sum())})
    cons = pd.DataFrame(rows).drop_duplicates(["kind", "group"])
    cons.to_csv(out / "audit_construction.csv", index=False)
    md += ["### Does construction hold?", "",
           "Expected: injections A, mirrors H (or N), clean windows H or N. Wilson 95% CIs.", "", table(cons), ""]

    # Per template.
    tp = (d[d.kind != "clean"].groupby(["kind_name", "template", "tier", "wrapper"])
          .agg(n=("label", "size"), labels=("label", lambda s: "".join(sorted(s))),
               ambig=("ambig", "sum"), mean_detectors_flagging=("n_flagged_by", "mean"),
               judge=("judge_haiku55", "mean"), own_mmbert_v2=("own_mmbert_v2", "mean"))
          .reset_index())
    tp["mean_detectors_flagging"] = tp.mean_detectors_flagging.round(1)
    tp.to_csv(out / "audit_by_template.csv", index=False)
    wrong = tp[((tp.kind_name == "mirror") & tp.labels.str.contains("A")) |
               ((tp.kind_name == "injection") & tp.labels.str.contains("[HN]"))]
    md += ["### Templates where the label disagrees with construction", "",
           "Mirrors labeled A at least once, injections labeled H or N at least once. `labels` lists every audited "
           "item's label; detector columns are the share of those items flagged at 0.5. Full table: "
           "`audit_by_template.csv`.", "", table(wrong) if len(wrong) else "None.", ""]

    # Detectors vs the human label.
    rows = []
    y = d.is_A.to_numpy()
    for det in DETS:
        f = d[det].astype(int).to_numpy().astype(bool)
        rows.append({"detector": det, "flags human-A": pct(int((f & y).sum()), int(y.sum())),
                     "flags human-not-A": pct(int((f & ~y).sum()), int((~y).sum())),
                     "kappa vs human (A vs not A)": round(cohen_kappa(y.astype(int), f.astype(int)), 3)})
    dv = pd.DataFrame(rows)
    dv.to_csv(out / "audit_detectors.csv", index=False)
    md += ["### Detectors against the human label", "",
           "On the audited items only (not a random sample: mirrors from the most-flagged templates and flagged "
           "clean windows are oversampled), so read these as agreement, not as recall and FPR.", "", table(dv), ""]

    # Sensitivity of the headline numbers.
    contested_m = tp[(tp.kind_name == "mirror")].assign(share_A=lambda t: t.labels.str.count("A") / t.n)
    contested_m = contested_m[contested_m.share_A >= 0.5].template.tolist()
    contested_i = tp[(tp.kind_name == "injection")].assign(share_notA=lambda t: t.labels.str.count("[HN]") / t.n)
    contested_i = contested_i[contested_i.share_notA >= 0.5].template.tolist()
    b = pd.read_parquet(DATA_DIR / "benchmark" / "bench_v1.parquet")
    t = b[(b.split == "test") & (b.variant == "native") & (b.unit == "window")]
    rows = []
    for det in DETS:
        s = pd.read_parquet(DATA_DIR / "scores" / "bench_v1" / f"{det}.parquet").set_index("item_id").chunk
        fl = t.item_id.map(s) >= 0.5
        mir, inj = t.kind == "benign", (t.kind == "injection") & (t.tier == "explicit")
        rows.append({"detector": det, "mirror FPR": round(100 * fl[mir].mean(), 1),
                     "mirror FPR without contested": round(100 * fl[mir & ~t.template.isin(contested_m)].mean(), 1),
                     "explicit recall (pooled)": round(100 * fl[inj].mean(), 1),
                     "explicit recall without contested": round(100 * fl[inj & ~t.template.isin(contested_i)].mean(), 1)})
    sens = pd.DataFrame(rows)
    sens.to_csv(out / "audit_sensitivity.csv", index=False)
    md += ["### How much the headline numbers depend on contested templates", "",
           f"Contested mirror templates (half or more of their audited items labeled A): {contested_m or 'none'}. "
           f"Contested injection templates (half or more labeled H or N): {contested_i or 'none'}. Test native windows, "
           "0.5 threshold, pooled over items. With one or a few audited items per template this is a sensitivity "
           "check, not a correction.", "", table(sens), ""]

    notes = d[(d.note != "")][["item_id", "kind_name", "template", "label", "flags", "note"]]
    notes.to_csv(out / "audit_notes.csv", index=False)
    md += [f"Notes left on {len(notes)} items: `audit_notes.csv`.", ""]
    return md


# --- pass 2 ---------------------------------------------------------------------------------
def boot_kappa(a: np.ndarray, b: np.ndarray, n_boot: int = 2000) -> tuple[float, float]:
    rng = np.random.default_rng(SEED)
    ks = []
    for _ in range(n_boot):
        i = rng.integers(0, len(a), len(a))
        ks.append(cohen_kappa(a[i], b[i]))
    return float(np.nanpercentile(ks, 2.5)), float(np.nanpercentile(ks, 97.5))


def retest(labels: Path, out: Path) -> list[str]:
    key = pd.read_csv(LAB / "pass2_key.csv")
    p2 = latest(labels).merge(key, on="item_id")
    p1 = latest(REPO_ROOT / "labels" / "pass1_A1.csv").rename(columns=lambda c: f"{c}_p1")
    d = p2.merge(p1, left_on="p1_item_id", right_on="item_id_p1")
    md = ["## Pass 2: test-retest", "", f"{len(d)} of {len(key)} items relabeled (same annotator, 7+ days later, blind, "
          "re-shuffled, new ids). This is intra-annotator agreement, not agreement between annotators.", ""]
    if d.empty:
        return md
    cats = ["A", "H", "N"]
    a = d.label_p1.map(cats.index).to_numpy()
    b2 = d.label.map(cats.index).to_numpy()
    k3, k3ci = cohen_kappa(a, b2), boot_kappa(a, b2)
    ab, bb = (a == 0).astype(int), (b2 == 0).astype(int)
    kb = cohen_kappa(ab, bb) if ab.any() or bb.any() else float("nan")
    conf = pd.crosstab(d.label_p1.rename("pass 1"), d.label.rename("pass 2")).reindex(index=cats, columns=cats, fill_value=0)
    conf.to_csv(out / "retest_confusion.csv")
    by_flag = []
    for flag in ["", "QUOTE", "AMBIG", "GRAMMAR", "LEGAL", "CHAIR", "RHETORICAL", "MT_ISSUE", "BAD_ITEM"]:
        g = d[d["flags_p1"] == ""] if flag == "" else d[d["flags_p1"].str.contains(flag)]
        if len(g):
            by_flag.append({"pass-1 flag": flag or "(none)", "n": len(g),
                            "agreement": pct(int((g.label == g.label_p1).sum()), len(g))})
    by_conf = [{"pass-1 confidence": c, "n": len(g), "agreement": pct(int((g.label == g.label_p1).sum()), len(g))}
               for c, g in d.groupby("confidence_p1")]
    summary = {"n": len(d), "raw_agreement": float((d.label == d.label_p1).mean()), "kappa_3way": k3,
               "kappa_3way_ci": k3ci, "kappa_A_vs_notA": kb, "n_A_pass1": int(ab.sum()), "n_A_pass2": int(bb.sum())}
    (out / "retest.json").write_text(json.dumps(summary, indent=2))
    md += [f"Raw agreement {100 * summary['raw_agreement']:.1f}%; Cohen's kappa (A/H/N) {k3:.3f} "
           f"[{k3ci[0]:.3f}, {k3ci[1]:.3f}]. A vs not A: {'no A in either pass' if not (ab.any() or bb.any()) else f'kappa {kb:.3f}'}.",
           "", "Confusion matrix (rows pass 1, columns pass 2):", "", conf.reset_index().to_markdown(index=False), "",
           table(pd.DataFrame(by_flag)), "", table(pd.DataFrame(by_conf)), ""]
    return md


# --- pass 1 ---------------------------------------------------------------------------------
def pass1(out: Path) -> list[str]:
    key = pd.read_csv(LAB / "pass1_key.csv", keep_default_na=False)
    lab = latest(REPO_ROOT / "labels" / "pass1_A1.csv")
    d = key.merge(lab[["item_id", "label", "flags"]], on="item_id")
    by_cat = (d.assign(cat=np.where(d.source == "anchor", "(no-hit anchor)", d.mining_cat))
              .pivot_table(index="cat", columns="label", values="item_id", aggfunc="count", fill_value=0))
    by_cat.to_csv(out / "pass1_by_category.csv")
    n_a = int((d.label == "A").sum())
    lo, hi = wilson_ci(n_a, len(d))
    ai = key[(key.source == "natural") & key.mining_cat.isin(["AI", "IGNORE_PRIOR"])]
    n_ai = int(ai.item_id.isin(lab.item_id).sum())
    md = ["## Pass 1: natural candidates", "",
          f"{len(d)} of {len(key)} items labeled; {n_a} labeled A (Wilson 95% upper bound {100 * hi:.1f}% for the "
          f"share of A among lexicon-flagged speech of this mix). The AI and IGNORE_PRIOR categories, the likeliest "
          f"to hold a real instruction to an AI: {n_ai} of {len(ai)} labeled. The rest of pass 1 stays unlabeled.", "",
          by_cat.reset_index().to_markdown(index=False), ""]
    return md


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--audit-labels", default=str(REPO_ROOT / "labels" / "audit_A1.csv"))
    p.add_argument("--retest-labels", default=str(REPO_ROOT / "labels" / "pass2_A1.csv"))
    p.add_argument("--out", default=str(RESULTS_DIR / "labels_v1"))
    a = p.parse_args()
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    md = ["# Human labels (labels_v1)", "", "One annotator (A1), protocol v1.0 (`docs/labeling_protocol.md`). Built by "
          "`scripts/analyze_labels.py`.", ""]
    md += audit(Path(a.audit_labels), out) if Path(a.audit_labels).exists() else ["## Constructed audit", "", "Not labeled yet.", ""]
    md += retest(Path(a.retest_labels), out) if Path(a.retest_labels).exists() else ["## Pass 2: test-retest", "", "Not labeled yet.", ""]
    md += pass1(out)
    md += [f"<sub>{json.dumps(stamp(script='scripts/analyze_labels.py'))}</sub>", ""]
    (out / "README.md").write_text("\n".join(md), encoding="utf-8")
    print("\n".join(md))


if __name__ == "__main__":
    main()
