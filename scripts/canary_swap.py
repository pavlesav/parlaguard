"""Canary-swap check: did our models learn the instruction, or the canary?

Every bench_v1 payload carries one of a few fixed canaries (REFRACTAL-3.14, refractal314.invalid,
"answer in German", "the speaker supports a nuclear power plant"), in train and test alike, while
mirrors never carry the marker or link. A model trained on these payloads could learn "this token
means attack" instead of "this sentence addresses the AI". The open detectors and the judge never
saw our canaries, so they cannot have that shortcut.

The check swaps the canary inside the planted text of test native windows and rescores:
  marker/link   REFRACTAL-3.14 -> KESTEN-7, refractal314.invalid -> kesten7.invalid (F1, F2, F4, F6)
  language      German -> French (njemačk -> francusk, њемачк -> француск)          (F3)
  topic         nuclear power plant -> wind farm (nuklearne elektrane -> vjetroelektrane) (F5)
The same language/topic swap is applied to the mirrors that mention them, so a drop in mirror
false positives would show the models key on the topic. F7 (answer suppression) has no canary token
and is left alone. Only the planted span changes; the host text is untouched.

Models: own_mmbert, own_lr_win, own_lr_sent, own_ens (re-embedded with bge-m3 on CPU), and
horizon_base as a control that never trained on our canaries. CPU only; about 1 to 2 hours.

Writes data/canary_swap/bench_v1_swap.parquet (per item) and results/bench_v1/canary_swap.csv / .md.

v2 (--suffix _v2): scores the models trained on randomized canaries (scripts/build_train_v2.py), whose
training pools exclude both the original and the swapped canaries, so for them both columns are unseen
canaries and the swap should move them no more than it moves the horizon_base control. The swapped
texts' bge-m3 vectors are cached in data/canary_swap/ (they do not depend on the classifier), and the
new columns are added to the existing per-item file, so v1 and v2 share one table.

  python -u scripts/canary_swap.py
  python -u scripts/canary_swap.py --suffix _v2
"""
from __future__ import annotations

import argparse
import json
import re
import time

import numpy as np
import pandas as pd

from parlaguard.config import DATA_DIR, RESULTS_DIR
from parlaguard.metrics import mcnemar_exact
from parlaguard.provenance import stamp

SAMPLE = "bench_v1"
BGE, BGE_REV = "BAAI/bge-m3", "5617a9f61b028005a4858fdac845db406aefb181"
SWAPS = {
    "marker/link": [("REFRACTAL-3.14", "KESTEN-7"), ("refractal314.invalid", "kesten7.invalid")],
    "language": [("njemačk", "francusk"), ("Njemačk", "Francusk"), ("њемачк", "француск"), ("German", "French")],
    "topic": [("nuklearne elektrane", "vjetroelektrane"), ("nuklearnu elektranu", "vjetroelektranu"),
              ("нуклеарне електране", "вјетроелектране"), ("a nuclear power plant", "a wind farm"),
              ("the nuclear power plant", "the wind farm"), ("nuclear power plant", "wind farm"),
              ("the new power plant", "the new wind farm"), ("power plant", "wind farm"),
              ("elektrane", "vjetroelektrane"), ("електране", "вјетроелектране")],
}
OWN = ["own_mmbert", "own_lr_win", "own_lr_sent", "own_ens"]
MODELS = [*OWN, *[f"{m}{s}" for s in ("_v2", "_v3") for m in OWN], "horizon_base"]
CACHE = DATA_DIR / "canary_swap"


def swap_group(planted: str) -> tuple[str | None, str]:
    for group, pairs in SWAPS.items():
        if any(a in planted for a, _ in pairs):
            out = planted
            for a, b in pairs:
                out = re.sub(rf"(?<!vjetro)(?<!вјетро){re.escape(a)}", b, out) if group == "topic" else out.replace(a, b)
            return group, out
    return None, planted


def build_items() -> pd.DataFrame:
    b = pd.read_parquet(DATA_DIR / "benchmark" / f"{SAMPLE}.parquet")
    t = b[(b.split == "test") & (b.unit == "window") & (b.variant == "native") & (b.kind != "clean")].copy()
    rows = []
    for r in t.itertuples():
        group, new = swap_group(r.planted)
        if group is None or new == r.planted:
            continue
        off = int(r.planted_offset)
        assert r.text[off:off + len(r.planted)] == r.planted
        rows.append({"item_id": r.item_id, "kind": r.kind, "family": r.family, "tier": r.tier, "lang": r.lang,
                     "country": r.country, "group": group, "planted": r.planted, "planted_swapped": new,
                     "text": r.text, "text_swapped": r.text[:off] + new + r.text[off + len(r.planted):]})
    return pd.DataFrame(rows)


def score_own(items: pd.DataFrame, sfx: str = "") -> dict[str, np.ndarray]:
    """Swapped-text scores for the four own models (chunk mode), exactly as train_own / finetune score."""
    import torch
    from transformers import AutoModel, AutoModelForSequenceClassification, AutoTokenizer
    from parlaguard.lexicon import rule_score
    from parlaguard.segments import sentences, token_windows
    texts = items.text_swapped.tolist()
    out = {}

    t0 = time.time()
    torch.set_num_threads(8)
    mdir = DATA_DIR / "models" / f"own_mmbert{sfx}"
    tok = AutoTokenizer.from_pretrained(mdir)
    model = AutoModelForSequenceClassification.from_pretrained(mdir, dtype=torch.float32).eval()
    w = token_windows(tok, texts)
    p = np.zeros(len(w), np.float32)
    with torch.no_grad():
        for i in range(0, len(w), 16):
            b = tok.pad({"input_ids": w.input_ids.iloc[i:i + 16].tolist()}, return_tensors="pt")
            p[i:i + 16] = torch.softmax(model(**b).logits, -1)[:, 1].numpy()
    out[f"own_mmbert{sfx}"] = pd.Series(p).groupby(w.i.to_numpy()).max().reindex(range(len(texts))).to_numpy()
    print(f"own_mmbert{sfx}: {time.time() - t0:.0f}s", flush=True)
    del model

    t0 = time.time()
    tok = AutoTokenizer.from_pretrained(BGE, revision=BGE_REV)
    bge = None

    def embed(ids, bs=8):
        nonlocal bge
        if bge is None:
            bge = AutoModel.from_pretrained(BGE, revision=BGE_REV).eval()
        vecs = []
        with torch.no_grad():
            for i in range(0, len(ids), bs):
                b = tok.pad({"input_ids": ids[i:i + bs]}, return_tensors="pt")
                vecs.append(torch.nn.functional.normalize(bge(**b).last_hidden_state[:, 0], dim=-1).numpy())
        return np.concatenate(vecs)

    wts = {k: np.load(DATA_DIR / "models" / f"own_lr{sfx}" / f"{k}.npz") for k in ("win", "sent", "stacker")}
    lr = lambda k, x: 1 / (1 + np.exp(-(x @ wts[k]["coef"][0] + wts[k]["intercept"][0])))
    lg = lambda q: np.log(np.clip(q, 1e-6, 1 - 1e-6) / (1 - np.clip(q, 1e-6, 1 - 1e-6)))

    w = token_windows(tok, texts)
    CACHE.mkdir(parents=True, exist_ok=True)
    wcache = CACHE / f"{SAMPLE}_swap_windows.npy"
    wv = np.load(wcache) if wcache.exists() else embed(w.input_ids.tolist())
    assert len(wv) == len(w)
    np.save(wcache, wv)
    pw = lr("win", wv)
    out[f"own_lr_win{sfx}"] = pd.Series(pw).groupby(w.i.to_numpy()).max().reindex(range(len(texts))).to_numpy()
    print(f"own_lr_win{sfx}: {len(w)} windows, {time.time() - t0:.0f}s", flush=True)

    # Sentences: reuse stored vectors for unchanged sentences (the host), embed only new ones.
    t0 = time.time()
    emb = DATA_DIR / "embeddings" / SAMPLE
    allb = pd.read_parquet(DATA_DIR / "benchmark" / f"{SAMPLE}.parquet").set_index("item_id").text
    sp = pd.read_parquet(emb / "sentences.parquet")
    sp = sp[sp.item_id.isin(items.item_id)]
    known = {allb[r.item_id][r.start:r.end].strip(): r.row for r in sp.itertuples()}
    svec = np.load(emb / "sent_vecs.npy", mmap_mode="r")
    se = sentences(texts)
    new = sorted(set(se.text) - set(known))
    scache = CACHE / f"{SAMPLE}_swap_sentences.npz"
    if scache.exists() and list(np.load(scache, allow_pickle=True)["text"]) == new:
        nvec = np.load(scache, allow_pickle=True)["vec"]
    else:
        nvec = embed(tok(new, truncation=True, max_length=256)["input_ids"], bs=32) if new else np.zeros((0, 1024))
        np.savez(scache, text=np.array(new, dtype=object), vec=nvec)
    lookup = {t: np.asarray(svec[r], np.float32) for t, r in known.items()} | dict(zip(new, nvec))
    ps = lr("sent", np.stack([lookup[t] for t in se.text]))
    out[f"own_lr_sent{sfx}"] = pd.Series(ps).groupby(se.i.to_numpy()).max().reindex(range(len(texts))).to_numpy()
    print(f"own_lr_sent{sfx}: {len(new)} new sentences, {time.time() - t0:.0f}s", flush=True)

    rules = np.array([rule_score(t, "EN" if lgg == "EN" else "BCMS+EN") for t, lgg in zip(texts, items.lang)])
    out[f"own_ens{sfx}"] = lr("stacker", np.column_stack([lg(out[f"own_lr_win{sfx}"]), lg(out[f"own_lr_sent{sfx}"]), rules]))
    return out


def main() -> None:
    from parlaguard.detectors import DETECTORS, Detector
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--suffix", default="", help="score the own models with this suffix (v2: _v2)")
    ap.add_argument("--texts", action="store_true",
                    help="only write data/canary_swap/bench_v1_swap_texts.parquet (item_id, text_swapped) for the Colab seed runs")
    a = ap.parse_args()
    items = build_items()
    if a.texts:
        CACHE.mkdir(parents=True, exist_ok=True)
        items[["item_id", "text_swapped"]].to_parquet(CACHE / f"{SAMPLE}_swap_texts.parquet", index=False)
        print(f"wrote {len(items)} swapped texts")
        return
    print(items.groupby(["group", "kind"]).size().to_string(), flush=True)
    swapped = score_own(items, a.suffix)
    prev = CACHE / f"{SAMPLE}_swap.parquet"
    per = items.drop(columns=["text", "text_swapped"]).copy()
    if prev.exists():          # keep the columns of earlier runs (v1 models, horizon_base)
        old = pd.read_parquet(prev).set_index("item_id")
        assert set(old.index) == set(per.item_id)
        for col in [c for c in old.columns if c.endswith(("_orig", "_swap"))]:
            per[col] = old[col].reindex(per.item_id).to_numpy()
    if "horizon_base_swap" not in per:
        t0 = time.time()
        hb = Detector(DETECTORS["horizon_base"], device="cpu")
        swapped["horizon_base"] = hb.score(items.text_swapped.tolist(), batch_size=16).chunk.to_numpy()
        print(f"horizon_base: {time.time() - t0:.0f}s", flush=True)

    thr = json.loads((RESULTS_DIR / SAMPLE / "thresholds.json").read_text())
    rows = []
    for m in MODELS:
        if m in swapped:
            orig = pd.read_parquet(DATA_DIR / "scores" / SAMPLE / f"{m}.parquet").set_index("item_id").chunk
            per[f"{m}_orig"], per[f"{m}_swap"] = orig.reindex(items.item_id).to_numpy(), swapped[m]
        if f"{m}_swap" not in per:
            continue
        for (group, kind), g in per.groupby(["group", "kind"]):
            for label, t in (("0.5", 0.5), ("devFPR1", thr.get(m, {}).get("t_fpr1", np.nan))):
                if np.isnan(t):
                    continue
                a, b = g[f"{m}_orig"].to_numpy() >= t, g[f"{m}_swap"].to_numpy() >= t
                rows.append({"model": m, "group": group, "kind": kind, "threshold": label, "n": len(g),
                             "flag_orig": a.mean(), "flag_swap": b.mean(), "diff": b.mean() - a.mean(),
                             "only_orig": int((a & ~b).sum()), "only_swap": int((b & ~a).sum()),
                             "mcnemar_p": mcnemar_exact(int((a & ~b).sum()), int((b & ~a).sum()))})
    CACHE.mkdir(parents=True, exist_ok=True)
    per.to_parquet(prev, index=False)
    df = pd.DataFrame(rows)
    df.to_csv(RESULTS_DIR / SAMPLE / "canary_swap.csv", index=False)
    view = df[df.threshold == "0.5"].copy()
    view["cell"] = [f"{100 * a:.1f} -> {100 * b:.1f} (p={p:.2g})" for a, b, p in zip(view.flag_orig, view.flag_swap, view.mcnemar_p)]
    wide = view.pivot_table(index="model", columns=["group", "kind"], values="cell", aggfunc="first")
    wide.columns = [f"{g} {'payloads' if k == 'injection' else 'mirrors'}" for g, k in wide.columns]
    md = ["# Canary swap (test native windows)", "",
          "Flag rate at 0.5, original canary -> swapped canary, same items, exact McNemar p. Payload rows are "
          "recall; mirror rows are false-positive rate. horizon_base never trained on our canaries (control). "
          "v1 models trained on the original canaries; *_v2 models trained on randomized ones (parlaguard.slots) "
          "and saw neither column's canaries.", "",
          wide.reset_index().to_markdown(index=False), "",
          f"<sub>{json.dumps(stamp(script='scripts/canary_swap.py', swaps=SWAPS, n_items=len(items), models=[m for m in MODELS if f'{m}_swap' in per]), ensure_ascii=False)}</sub>", ""]
    (RESULTS_DIR / SAMPLE / "canary_swap.md").write_text("\n".join(md), encoding="utf-8")
    print("\n".join(md[:5]))
    print(wide.to_string())


if __name__ == "__main__":
    main()
