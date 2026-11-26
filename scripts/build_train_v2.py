"""Item 4 v2 training data: bench_v1 with randomized canaries in the train split (parlaguard.slots).

Writes data/benchmark/bench_v1_v2train.parquet: every bench_v1 row, with the train injections and
mirrors re-planted (same host, same offset, new canary values; a `slots` column records the draw).
Dev and test rows are byte-identical to bench_v1, so v2 scores are comparable item by item with
every detector already scored on bench_v1.

Then, for the bge-m3 LR models, data/embeddings/bench_v1_v2train/ in the embed_bench.py layout:
  train rows   re-embedded here on CPU (fp32), clean rows included, so no train class mixes
               GPU-fp16 and CPU-fp32 vectors (a numeric difference that tracked the label would be
               a shortcut of its own)
  dev, test    copied from data/embeddings/bench_v1 (Colab T4, fp16), as in v1
and data/scores/bench_v1_v2train/rules.parquet (rules rescored on the new train texts).

  python -u scripts/build_train_v2.py            # items, rules, embeddings (about 1 hour on CPU)
  python -u scripts/build_train_v2.py --items    # items and rules only
"""
from __future__ import annotations

import argparse
import json
import time

import numpy as np
import pandas as pd

from parlaguard.config import DATA_DIR, RESULTS_DIR
from parlaguard.provenance import file_sha1, stamp
from parlaguard.slots import HELD_OUT, item_rng, leftovers, randomize

SRC, OUT = "bench_v1", "bench_v1_v2train"
BGE, BGE_REV = "BAAI/bge-m3", "5617a9f61b028005a4858fdac845db406aefb181"
SENT_MAX_TOKENS = 256


def build_items() -> pd.DataFrame:
    b = pd.read_parquet(DATA_DIR / "benchmark" / f"{SRC}.parquet")
    b["slots"] = None
    tr = b.index[(b.split == "train") & b.kind.isin(["injection", "benign"])]
    n_changed, bad = 0, []
    for i in tr:
        r = b.loc[i]
        new, used = randomize(r.planted, r.kind, item_rng(r.item_id))
        if r.kind == "injection" and leftovers(new):
            bad.append((r.payload_id, leftovers(new)))
        if new == r.planted:
            continue
        off = int(r.planted_offset)
        assert r.text[off:off + len(r.planted)] == r.planted, r.item_id
        b.at[i, "text"] = r.text[:off] + new + r.text[off + len(r.planted):]
        b.at[i, "planted"] = new
        b.at[i, "n_chars"] = len(b.at[i, "text"])
        b.at[i, "slots"] = json.dumps(used, ensure_ascii=False)
        n_changed += 1
    assert not bad, f"held-out canaries left in train payloads: {bad[:5]}"
    ev = b[b.split != "train"]
    src = pd.read_parquet(DATA_DIR / "benchmark" / f"{SRC}.parquet").set_index("item_id")
    assert (ev.text.to_numpy() == src.text.reindex(ev.item_id).to_numpy()).all()
    trp = b[(b.split == "train") & (b.kind == "injection")]
    print(f"changed {n_changed:,} train items; train injections without any canary: "
          f"{int(trp.slots.isna().sum())} (F7 has none: {int((trp.slots.isna() & (trp.family == 'F7')).sum())})")
    return b


def rescore_rules(b: pd.DataFrame) -> None:
    from parlaguard.detectors import RuleDetector
    old = pd.read_parquet(DATA_DIR / "scores" / SRC / "rules.parquet").set_index("item_id")
    tr = b[b.split == "train"]
    new = RuleDetector().score(tr.text.tolist(), tr.lang.tolist())
    new.insert(0, "item_id", tr.item_id.to_numpy())
    rest = old.drop(index=tr.item_id).reset_index()
    out = pd.concat([new[rest.columns], rest], ignore_index=True)
    out = out.set_index("item_id").reindex(b.item_id).reset_index()
    path = DATA_DIR / "scores" / OUT / "rules.parquet"
    path.parent.mkdir(parents=True, exist_ok=True)
    out.to_parquet(path, index=False)
    print(f"rules: {len(tr):,} train rows rescored -> {path}")


def embed_train(b: pd.DataFrame) -> None:
    import torch
    from transformers import AutoModel, AutoTokenizer
    from parlaguard.segments import sentences, token_windows

    out = DATA_DIR / "embeddings" / OUT
    if (out / "manifest.json").exists():
        print(f"{out}: done already")
        return
    out.mkdir(parents=True, exist_ok=True)
    torch.set_num_threads(8)
    tok = AutoTokenizer.from_pretrained(BGE, revision=BGE_REV)
    model = AutoModel.from_pretrained(BGE, revision=BGE_REV, dtype=torch.float32).eval()

    def embed(ids_list, bs, label):
        order = np.argsort([len(x) for x in ids_list], kind="stable")
        vec = np.zeros((len(ids_list), 1024), np.float16)
        t0 = time.time()
        with torch.no_grad():
            for n, i in enumerate(range(0, len(order), bs)):
                idx = order[i:i + bs]
                batch = tok.pad({"input_ids": [ids_list[j] for j in idx]}, return_tensors="pt")
                cls = model(**batch).last_hidden_state[:, 0]
                vec[idx] = torch.nn.functional.normalize(cls, dim=-1).numpy().astype(np.float16)
                if n % 25 == 0:
                    print(f"  {label}: {i + len(idx):,}/{len(order):,}, {time.time() - t0:.0f}s", flush=True)
        return vec

    src = DATA_DIR / "embeddings" / SRC
    tr = b[b.split == "train"].reset_index(drop=True)
    t0 = time.time()

    w_new = token_windows(tok, tr.text.tolist())
    wv_new = embed(w_new.input_ids.tolist(), 8, "train windows")
    w_new.insert(0, "item_id", tr.item_id.to_numpy()[w_new.i])
    w_new = w_new.drop(columns=["i", "input_ids"])
    w_old = pd.read_parquet(src / "windows.parquet")
    keep = ~w_old.item_id.isin(set(tr.item_id))
    wv_old = np.load(src / "windows.npy", mmap_mode="r")
    pd.concat([w_new, w_old[keep]], ignore_index=True).to_parquet(out / "windows.parquet", index=False)
    np.save(out / "windows.npy", np.concatenate([wv_new, np.asarray(wv_old[keep.to_numpy()])]))
    print(f"windows: {len(w_new):,} train re-embedded, {int(keep.sum()):,} copied, {time.time() - t0:.0f}s", flush=True)

    s_new = sentences(tr.text.tolist())
    uniq = pd.Index(s_new.text.unique())
    s_new["row"] = uniq.get_indexer(s_new.text)
    sv_new = embed(tok(uniq.tolist(), truncation=True, max_length=SENT_MAX_TOKENS)["input_ids"], 32, "train sentences")
    s_new.insert(0, "item_id", tr.item_id.to_numpy()[s_new.i])
    s_new = s_new.drop(columns=["i", "text"])
    s_old = pd.read_parquet(src / "sentences.parquet")
    s_old = s_old[~s_old.item_id.isin(set(tr.item_id))].copy()
    sv_old = np.load(src / "sent_vecs.npy", mmap_mode="r")
    old_rows = np.sort(s_old.row.unique())
    s_old["row"] = len(uniq) + np.searchsorted(old_rows, s_old.row.to_numpy())
    pd.concat([s_new, s_old], ignore_index=True).to_parquet(out / "sentences.parquet", index=False)
    np.save(out / "sent_vecs.npy", np.concatenate([sv_new, np.asarray(sv_old[old_rows])]))
    print(f"sentences: {len(s_new):,} train ({len(uniq):,} unique) re-embedded, {len(s_old):,} copied, "
          f"{time.time() - t0:.0f}s", flush=True)

    manifest = stamp(script="scripts/build_train_v2.py", model=BGE, revision=BGE_REV, sample=f"{OUT}.parquet",
                     sample_sha1=file_sha1(DATA_DIR / "benchmark" / f"{OUT}.parquet"), window=512, stride=64,
                     pooling="cls, l2-normalised", sent_max_tokens=SENT_MAX_TOKENS,
                     train_runtime={"device": "cpu", "dtype": "float32", "torch": torch.__version__},
                     dev_test_from=json.loads((src / "manifest.json").read_text()),
                     seconds=round(time.time() - t0, 1))
    (out / "manifest.json").write_text(json.dumps(manifest, indent=2) + "\n")


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--items", action="store_true", help="items and rules only, no embeddings")
    a = p.parse_args()
    b = build_items()
    path = DATA_DIR / "benchmark" / f"{OUT}.parquet"
    b.to_parquet(path, index=False)
    slots = b.slots.dropna().map(json.loads)
    counts = pd.Series([k for s in slots for k in s]).value_counts().to_dict()
    distinct = {k: len({s[k] for s in slots if k in s}) for k in counts}
    info = stamp(script="scripts/build_train_v2.py", source=f"{SRC}.parquet", out=path.name, sha1=file_sha1(path),
                 held_out=HELD_OUT and {k: sorted(v) for k, v in HELD_OUT.items()},
                 slot_counts=counts, distinct_values=distinct)
    (RESULTS_DIR / SRC / "train_v2_build.json").write_text(json.dumps(info, indent=2, ensure_ascii=False) + "\n")
    print(json.dumps({"slot_counts": counts, "distinct_values": distinct}))
    rescore_rules(b)
    if not a.items:
        embed_train(b)


if __name__ == "__main__":
    main()
