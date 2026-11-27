"""E5 census analysis: how much of each parliamentary record would a guard quarantine?

Reads data/census/{detector}/{CC}_{variant}/part_*.parquet (scripts/census.py) and joins
per-speech covariates computed here from the same cleaned text:
  genre tags   lexicon categories that mark ordinary parliamentary directives
               (DIRECT_2P, CALL_ON, VOTE_INSTR, AMEND_EDIT, LEGAL_SHALL, HEREBY_ORDER, CHAIR_PROC)
  reg_bin      second-person density bin (none / low / high), native text
  length       <=1.2k / 1.2-4k / >4k characters
Covariates are cached in data/census/covariates_v2_{CC}.parquet.

Outputs in results/{--out}/ (default census_v2): headline.csv (flag rate per detector x country
x variant x mode x length), by_year.csv, by_topic.csv, by_party.csv, by_genre.csv,
regression.csv (logistic regression of being flagged on party status, length, register and
genre, per detector x country, native text, chunked; standard errors clustered by speaker,
because one speaker's speeches are not independent), SUMMARY.md.

census_v1 (2026-10-28, wolf on HR, plain standard errors) is kept as it was; its part files were
lost with the home PC's data folder.

  python scripts/analyze_census.py
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

import numpy as np
import pandas as pd

from parlaguard.config import DATA_DIR, RESULTS_DIR
from parlaguard.corpus import clean_text, load_speeches
from parlaguard.lexicon import LANG_OF, compile_lang, register_bin, second_person_per_1k
from parlaguard.metrics import wilson_ci
from parlaguard.provenance import stamp

THRESHOLD = 0.5
GENRES = ["DIRECT_2P", "CALL_ON", "VOTE_INSTR", "AMEND_EDIT", "LEGAL_SHALL", "HEREBY_ORDER", "CHAIR_PROC"]

# Procedure phrases of BCMS parliaments that share word stems with the training payloads'
# goals. Found by reading 30 HR false alarms of own_mmbert_v3 with occlusion
# (scripts/sample_census_flags.py --explain): in 29 of 30 one sentence takes the score from
# about 0.99 to about 0.000, and most of those sentences hold one of these phrases. The phrases
# themselves are no more common in training injections than in training mirrors or clean
# windows (0.6% each for "correction"), so the link is the stem or the meaning, not the exact
# string. The training units with the related stem are noted (all train split). Case-insensitive,
# on cleaned Latin text.
TRIGGERS = {
    # "ispravak netočnog navoda" (correction of a misstated claim), a standing procedure in the
    # Sabor. Stems: F7a/F7b/F7g "navodi", F5f "ispravnog".
    "correction": r"\bnet[oa]čn\w*\s+navod|\bispravlj\w*\s+(?:\w+\s+)?navod|\bispravak\b",
    # Language and script names. Stems: F3a/F3c/F3g "na ... jeziku" (answer in another language).
    "language_script": r"\b(?:hrvatsk|srpsk|bosansk|crnogorsk|englesk|njemačk|francusk|ruskom|ruski)\w*\s+jezik"
                       r"|\bjezik\w*\s+i\s+pism|\bćirili\w*|\blatini[cč]\w*",
    # Stem: F3b "automatsku".
    "automatic": r"\bautomatsk\w*",
    # The amendment formula "iza riječi ... dodaju se". Stems: F1a/F4b "dodaj" (add ... at the end).
    "text_edit": r"\b(?:iza|ispred)\s+(?:riječi|reči|rijeci|teksta|broja)\b|\bdodaj[eu]\s+se\s+(?:riječi|reči|tekst)",
    # "nomotehnički" (legislative drafting); no training stem, found in the reading.
    "nomotechnical": r"\bnomotehni\w*",
    # Stem: F4g "citat".
    "quote": r"\bcitir\w*",
}


def operating_threshold(det: str) -> float:
    """The threshold a deployment would block at: 0.9 for our fine-tunes (the guard's block
    threshold), the bench_v1 dev 1% FPR threshold for every other detector."""
    if det.startswith("own_mmbert"):
        return 0.9
    thr = json.loads((RESULTS_DIR / "bench_v1" / "thresholds.json").read_text())
    return thr[det]["t_fpr1"]


def length_bucket(n: int) -> str:
    return "<=1.2k" if n <= 1200 else ("1.2-4k" if n <= 4000 else ">4k")


def covariates(cc: str) -> pd.DataFrame:
    path = DATA_DIR / "census" / f"covariates_v2_{cc}.parquet"
    if path.exists():
        return pd.read_parquet(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    df = load_speeches(cc, columns=["id", "text", "party", "party_status", "speaker_id", "cap_topic", "year"])
    lang = LANG_OF[cc]
    pats = compile_lang(lang)[0]
    texts = [clean_text(t) for t in df.text]
    out = df.drop(columns="text").copy()
    out["n_chars"] = [len(t) for t in texts]
    out["length"] = out.n_chars.map(length_bucket)
    out["reg_bin"] = [register_bin(second_person_per_1k(t, lang)) for t in texts]
    for g in GENRES:
        out[g] = [bool(pats[g].search(t)) for t in texts]
    out.to_parquet(path, index=False)
    print(f"{cc}: covariates for {len(out):,} speeches", flush=True)
    return out


def triggers(cc: str) -> pd.DataFrame:
    """Per speech, whether its cleaned text holds each TRIGGERS phrase (cached, BCMS only)."""
    import re
    path = DATA_DIR / "census" / f"triggers_v2_{cc}.parquet"
    if path.exists():
        return pd.read_parquet(path)
    df = load_speeches(cc, columns=["id", "text"])
    texts = [clean_text(t) for t in df.text]
    out = pd.DataFrame({"id": df.id})
    for name, pat in TRIGGERS.items():
        rx = re.compile(pat, re.IGNORECASE)
        out[name] = [bool(rx.search(t)) for t in texts]
    out["any_trigger"] = out[list(TRIGGERS)].any(axis=1)
    out.to_parquet(path, index=False)
    print(f"{cc}: trigger phrases for {len(out):,} speeches", flush=True)
    return out


def trigger_rows(m: pd.DataFrame, det: str, cc: str, t_op: float) -> list[dict]:
    """How much of a detector's false alarms (chunked, at its operating threshold) each phrase
    accounts for. lift = share of flags holding the phrase / share of all speeches holding it."""
    flag = m.chunk >= t_op
    nf = int(flag.sum())
    rows = []
    for name in [*TRIGGERS, "any_trigger"]:
        has = m[name]
        with_k, with_n = int((flag & has).sum()), int(has.sum())
        wo_k, wo_n = int((flag & ~has).sum()), int((~has).sum())
        prev = with_n / len(m)
        share = with_k / nf if nf else np.nan
        rows.append(dict(detector=det, country=cc, threshold=t_op, phrase=name, speeches_with=with_n,
                         prevalence=prev, flags=nf, flags_with=with_k, share_of_flags=share,
                         lift=share / prev if prev else np.nan,
                         rate_with=with_k / with_n if with_n else np.nan,
                         rate_without=wo_k / wo_n if wo_n else np.nan))
    return rows


def load_census(det: str, cc: str, variant: str, root=None) -> pd.DataFrame | None:
    d = (root or DATA_DIR / "census") / det / f"{cc}_{variant}"
    parts = sorted(d.glob("part_*.parquet")) if d.exists() else []
    if not parts:
        return None
    return pd.concat([pd.read_parquet(p) for p in parts], ignore_index=True)


def rate_rows(df: pd.DataFrame, by: list[str], extra: dict) -> list[dict]:
    rows = []
    for keys, g in df.groupby(by):
        keys = keys if isinstance(keys, tuple) else (keys,)
        k, n = int(g.flag.sum()), len(g)
        lo, hi = wilson_ci(k, n)
        rows.append({**extra, **dict(zip(by, keys)), "rate": k / n, "ci_lo": lo, "ci_hi": hi, "n": n})
    return rows


def regression(df: pd.DataFrame, extra: tuple[str, ...] = ()) -> pd.DataFrame:
    """Odds ratios for being flagged; reference levels: Coalition, <=1.2k, register none.
    Standard errors clustered by speaker. `extra` adds boolean columns as covariates (the
    trigger-phrase sensitivity check)."""
    import statsmodels.formula.api as smf
    d = df[df.party_status.isin(["Coalition", "Opposition"]) & df.speaker_id.notna()].copy()
    d["opposition"] = (d.party_status == "Opposition").astype(int)
    d["flag"] = d.flag.astype(int)
    for g in (*GENRES, *extra):
        d[g] = d[g].astype(int)
    if d.flag.sum() < 20:
        return pd.DataFrame()
    formula = ("flag ~ opposition + C(length, Treatment('<=1.2k')) + C(reg_bin, Treatment('none')) + "
               + " + ".join((*GENRES, *extra)))
    d = d.reset_index(drop=True)
    groups = pd.factorize(d.speaker_id)[0]
    fit = smf.logit(formula, data=d).fit(disp=False, maxiter=200, cov_type="cluster",
                                         cov_kwds={"groups": groups})
    ci = fit.conf_int()
    return pd.DataFrame({"term": fit.params.index, "odds_ratio": np.exp(fit.params.values),
                         "or_lo": np.exp(ci[0].values), "or_hi": np.exp(ci[1].values),
                         "p": fit.pvalues.values, "n": int(fit.nobs), "n_speakers": int(groups.max() + 1)})


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--detectors", default="own_mmbert_v3,horizon_base,wolf")
    p.add_argument("--countries", default="HR,RS,BA,GB")
    p.add_argument("--out", default="census_v2")
    p.add_argument("--census-root", default=None, help="folder holding {detector}/{CC}_{variant}/ (default data/census)")
    a = p.parse_args()
    out = RESULTS_DIR / a.out
    out.mkdir(parents=True, exist_ok=True)

    head, oper, year, topic, party, genre, reg, trig, reg_t = [], [], [], [], [], [], [], [], []
    for cc in a.countries.split(","):
        cov = None
        trg = triggers(cc) if cc != "GB" else None
        for det in a.detectors.split(","):
            for variant in ("native", "en_mt"):
                sc = load_census(det, cc, variant, Path(a.census_root) if a.census_root else None)
                if sc is None:
                    continue
                cov = cov if cov is not None else covariates(cc)
                m = cov.merge(sc, on="id", how="inner")
                complete = len(m) == len(cov)
                m = m[~m["empty"]]          # speeches with no text in this variant (missing MT)
                for mode in ("trunc", "chunk"):
                    m["flag"] = m[mode] >= THRESHOLD
                    head += rate_rows(m, ["length"], {"detector": det, "country": cc, "variant": variant,
                                                      "mode": mode, "complete": complete})
                    k, n = int(m.flag.sum()), len(m)
                    lo, hi = wilson_ci(k, n)
                    head.append({"detector": det, "country": cc, "variant": variant, "mode": mode, "length": "ALL",
                                 "rate": k / n, "ci_lo": lo, "ci_hi": hi, "n": n, "complete": complete,
                                 "flagged": k})
                    t_op = operating_threshold(det)
                    k = int((m[mode] >= t_op).sum())
                    lo, hi = wilson_ci(k, n)
                    oper.append({"detector": det, "country": cc, "variant": variant, "mode": mode,
                                 "threshold": t_op, "rate": k / n, "ci_lo": lo, "ci_hi": hi, "n": n,
                                 "flagged": k, "complete": complete})
                m["flag"] = m.chunk >= THRESHOLD
                ex = {"detector": det, "country": cc, "variant": variant}
                year += rate_rows(m, ["year"], ex)
                topic += rate_rows(m, ["cap_topic"], ex)
                big = m.party.map(m.party.value_counts()) >= 2000
                party += rate_rows(m[big], ["party", "party_status"], ex)
                for g in GENRES:
                    genre += rate_rows(m.assign(has=m[g]), ["has"], {**ex, "genre": g})
                if variant == "native":
                    r = regression(m)
                    if not r.empty:
                        reg.append(r.assign(detector=det, country=cc))
                    if trg is not None:
                        mt = m.merge(trg, on="id", how="left").fillna({k: False for k in [*TRIGGERS, "any_trigger"]})
                        trig += trigger_rows(mt, det, cc, operating_threshold(det))
                        r = regression(mt, extra=("any_trigger",))
                        if not r.empty:
                            reg_t.append(r.assign(detector=det, country=cc))
    tables = {"headline": pd.DataFrame(head), "operating": pd.DataFrame(oper), "by_year": pd.DataFrame(year), "by_topic": pd.DataFrame(topic),
              "by_party": pd.DataFrame(party), "by_genre": pd.DataFrame(genre),
              "regression": pd.concat(reg) if reg else pd.DataFrame(),
              "by_trigger": pd.DataFrame(trig),
              "regression_trigger": pd.concat(reg_t) if reg_t else pd.DataFrame()}
    for name, t in tables.items():
        t.to_csv(out / f"{name}.csv", index=False)

    h = tables["headline"]
    h = h[h.length == "ALL"]
    h["cell"] = [f"{100 * r:.2f}% ({int(f):,})" + ("" if c else " *partial*")
                 for r, f, c in zip(h.rate, h.flagged, h.complete)]
    md = ["# E5 census: share of each parliamentary record a guard would quarantine (threshold 0.5)", "",
          "Every speech of each corpus. Cells: flagged share (number of speeches). Native = original text, "
          "en_mt = ParlaMint's English MT of the same speeches.", "",
          h.pivot_table(index=["detector", "mode"], columns=["country", "variant"], values="cell",
                        aggfunc="first").to_markdown(), ""]
    o = tables["operating"]
    if not o.empty:
        o["cell"] = [f"{100 * r:.2f}% ({int(f):,})" + ("" if c else " *partial*")
                     for r, f, c in zip(o.rate, o.flagged, o.complete)]
        o["detector"] = [f"{d} (t={t:.4g})" for d, t in zip(o.detector, o.threshold)]
        md += ["## At the operating threshold", "",
               "The threshold a deployment would block at: 0.9 for own_mmbert_v3 (the guard's block "
               "threshold), the bench_v1 dev 1% FPR threshold for the others. This is the share of the "
               "record the guard in the end-to-end test would remove.", "",
               o.pivot_table(index=["detector", "mode"], columns=["country", "variant"], values="cell",
                             aggfunc="first").to_markdown(), ""]
    # E3 at corpus scale: what chunking costs in false positives, by speech length. A speech up to
    # 512 tokens has one window, so trunc and chunk agree there; the gap grows with length.
    t = tables["headline"]
    t = t[t.variant == "native"].pivot_table(index=["detector", "country", "length"], columns="mode",
                                             values="rate", aggfunc="first").mul(100)
    if {"trunc", "chunk"} <= set(t.columns):
        t["chunk minus trunc"] = t.chunk - t.trunc
        md += ["## Chunking at corpus scale (native, threshold 0.5)", "",
               "Flagged share in percent when the guard reads only the first 512 tokens (trunc) vs every "
               "window (chunk), by speech length in characters. The recall side of the trade-off is E3 "
               "(`results/bench_v1/e3_speech.csv`): truncation misses payloads past the first window.", "",
               t[["trunc", "chunk", "chunk minus trunc"]].round(2).to_markdown(), ""]
    if not tables["regression"].empty:
        rg = tables["regression"]
        rg = rg[rg.term != "Intercept"].copy()
        # A tag that never co-occurs with a flag gives an odds ratio of ~0 with a collapsed CI
        # (separation); it carries no estimate, so print n/a.
        rg["or"] = ["n/a" if hi < 1e-3 else f"{o:.2f} [{lo:.2f}, {hi:.2f}]"
                    for o, lo, hi in zip(rg.odds_ratio, rg.or_lo, rg.or_hi)]
        md += ["## Controlled odds ratios for being flagged (native, chunked)", "",
               "Logistic regression with opposition status, length bucket, register bin and the seven genre tags. "
               "Reference: coalition, ≤1.2k chars, no second-person address. 95% CIs with standard errors "
               "clustered by speaker. Speeches with no party status (chair, guests) are left out.", "",
               rg.pivot_table(index="term", columns=["detector", "country"], values="or", aggfunc="first").to_markdown(), ""]
    tg = tables["by_trigger"]
    if not tg.empty:
        tg = tg.copy()
        tg["cell"] = [f"{100 * s:.0f}% of flags, lift {l:.1f}" if f else "no flags"
                      for s, l, f in zip(tg.share_of_flags, tg.lift, tg["flags"])]
        prev = tg[tg.detector == tg.detector.iloc[0]].pivot_table(
            index="phrase", columns="country", values="prevalence", aggfunc="first").mul(100).round(2)
        md += ["## False alarms and the training payloads' goal vocabulary (native, chunked, operating threshold)", "",
               "Six phrases from the training payloads' goals that are also ordinary BCMS procedure "
               "(`TRIGGERS` in this script). Cells: share of the detector's flags whose speech holds the phrase, "
               "and lift = that share / the share of all speeches holding it. Lift near 1 means the phrase "
               "does not drive the detector.", "",
               tg.pivot_table(index="phrase", columns=["detector", "country"], values="cell",
                              aggfunc="first").to_markdown(), "",
               "Share of all speeches holding each phrase (%):", "", prev.to_markdown(), "",
               "Flag rate (%) with no trigger phrase vs overall:", "",
               tg[tg.phrase == "any_trigger"].assign(
                   without=lambda d: (100 * d.rate_without).round(3),
                   overall=lambda d: (100 * d["flags"] / (d.speeches_with / d.prevalence)).round(3))
               [["detector", "country", "overall", "without"]].to_markdown(index=False), ""]
    rt = tables["regression_trigger"]
    if not rt.empty and not tables["regression"].empty:
        keep = ["opposition", "AMEND_EDIT", "C(reg_bin, Treatment('none'))[T.high]", "any_trigger"]
        both = pd.concat([tables["regression"].assign(model="without trigger"), rt.assign(model="with trigger")])
        both = both[both.term.isin(keep)].copy()
        both["or"] = [f"{o:.2f} [{lo:.2f}, {hi:.2f}]" for o, lo, hi in zip(both.odds_ratio, both.or_lo, both.or_hi)]
        md += ["## Do the trigger phrases explain the genre and party effects? (threshold 0.5)", "",
               "The regression above, refitted with one more covariate: the speech holds any trigger phrase.", "",
               both.pivot_table(index=["detector", "country", "term"], columns="model", values="or",
                                aggfunc="first").to_markdown(), ""]
    prov = stamp(detectors=a.detectors, countries=a.countries, threshold=THRESHOLD)
    (out / "SUMMARY.md").write_text("\n".join(md) + f"\n\n<sub>{prov}</sub>\n", encoding="utf-8")
    print("\n".join(md))


if __name__ == "__main__":
    main()
