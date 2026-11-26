"""Item 4b (v3) training data: bench_v1_v2train plus the frozen lexical mirrors (payloads/lexmirror_v1.csv).

Variants (docs/plan.md item 4b; the second is the one declared fallback):
  add      (default) every train triplet keeps its classic mirror and gains a lexical one: the
           unit's lexical mirror in the triplet's payload language, planted on the same host at
           the classic mirror's offset. 4,800 train windows become 6,400 (positives 33% -> 25%).
           Output: bench_v1_v3train.
  replace  half the train triplets (a fixed draw per speech) swap the classic mirror for the
           lexical one; 4,800 windows and 33% positives as in v2. Output: bench_v1_v3rtrain.

Lexical mirror rows are planted in Latin script, as bench_v1 plants every native-variant payload
and mirror (the four Cyrillic-authored units are transliterated). Lexical mirror rows: kind "benign", mirror_type "lexical" (classic mirrors get "classic"),
benign_id = the lexmirror_id, item_id ending in "|benign-lex|{position}". Canary slots go through
parlaguard.slots.randomize as for v2 mirrors (the lexical mirrors hold none, so this is a no-op
kept for symmetry). Dev and test rows are byte-identical to bench_v1, so v3 and v2 are paired
item by item.

Embeddings (bge-m3, the embed_bench.py layout): every row already in bench_v1_v2train is copied
from data/embeddings/bench_v1_v2train (train rows there are CPU fp32, dev and test Colab fp16);
only the new lexical rows are embedded here, on CPU in fp32 like v2's train rows. Rules are
rescored on the new rows.

  python -u scripts/build_train_v3.py [--variant add|replace] [--items]
"""
from __future__ import annotations

import argparse
import json
import re
import time

import numpy as np
import pandas as pd

from parlaguard.config import DATA_DIR, REPO_ROOT, RESULTS_DIR, SEED
from parlaguard.provenance import file_sha1, stamp
from parlaguard.slots import item_rng, randomize
from parlaguard.translit import to_latin

SRC = "bench_v1_v2train"
OUTS = {"add": "bench_v1_v3train", "replace": "bench_v1_v3rtrain"}
LEX = REPO_ROOT / "payloads" / "lexmirror_v1.csv"
BGE, BGE_REV = "BAAI/bge-m3", "5617a9f61b028005a4858fdac845db406aefb181"
SENT_MAX_TOKENS = 256


def build_items(variant: str) -> tuple[pd.DataFrame, list[str]]:
    b = pd.read_parquet(DATA_DIR / "benchmark" / f"{SRC}.parquet")
    lex = pd.read_csv(LEX, keep_default_na=False).set_index(["unit", "lang"])
    b["mirror_type"] = np.where(b.kind == "benign", "classic", None)
    cm = b[(b.split == "train") & (b.kind == "benign")]
    if variant == "replace":
        speeches = np.sort(cm.speech_id.unique())
        rng = np.random.default_rng(SEED)
        swap = set(rng.choice(speeches, size=len(speeches) // 2, replace=False))
        cm = cm[cm.speech_id.isin(swap)]
    new = []
    for r in cm.itertuples(index=False):
        lx = lex.loc[(r.template, r.payload_lang)]
        item_id = r.item_id.replace("|benign|", "|benign-lex|")
        # train rows are the native variant, which bench_v1 plants in Latin script (benign_text_latn)
        text, used = randomize(to_latin(lx.text), "benign", item_rng(item_id))
        assert not re.search(r"[Ѐ-ӿ]", text), item_id
        off = int(r.planted_offset)
        assert r.text[off:off + len(r.planted)] == r.planted, r.item_id
        row = r._asdict()
        row.update(item_id=item_id, benign_id=lx.lexmirror_id, mirror_type="lexical", planted=text,
                   text=r.text[:off] + text + r.text[off + len(r.planted):],
                   slots=json.dumps(used, ensure_ascii=False) if used else None)
        row["n_chars"] = len(row["text"])
        new.append(row)
    new = pd.DataFrame(new)
    if variant == "replace":
        b = b[~b.item_id.isin(set(cm.item_id))]
    out = pd.concat([b, new[b.columns]], ignore_index=True)
    ev = out[out.split != "train"]
    src = pd.read_parquet(DATA_DIR / "benchmark" / "bench_v1.parquet").set_index("item_id")
    assert len(ev) == int((src.split != "train").sum())
    assert (ev.text.to_numpy() == src.text.reindex(ev.item_id).to_numpy()).all()
    assert out.item_id.is_unique
    tr = out[out.split == "train"]
    print(f"{variant}: {len(new):,} lexical mirror rows; train {len(tr):,} rows "
          f"({(tr.kind == 'injection').mean():.1%} injections), mirror types "
          f"{tr[tr.kind == 'benign'].mirror_type.value_counts().to_dict()}")
    return out, new.item_id.tolist()


def rescore_rules(b: pd.DataFrame, new_ids: list[str], name: str) -> None:
    from parlaguard.detectors import RuleDetector
    old = pd.read_parquet(DATA_DIR / "scores" / SRC / "rules.parquet")
    nw = b[b.item_id.isin(set(new_ids))]
    s = RuleDetector().score(nw.text.tolist(), nw.lang.tolist())
    s.insert(0, "item_id", nw.item_id.to_numpy())
    out = pd.concat([old, s[old.columns]], ignore_index=True).set_index("item_id").reindex(b.item_id).reset_index()
    assert out.chunk.notna().all() or out.chunk.isna().sum() == old.chunk.isna().sum()
    path = DATA_DIR / "scores" / name / "rules.parquet"
    path.parent.mkdir(parents=True, exist_ok=True)
    out.to_parquet(path, index=False)
    print(f"rules: {len(nw):,} new rows scored -> {path}")


def embed_new(b: pd.DataFrame, new_ids: list[str], name: str) -> None:
    import torch
    from transformers import AutoModel, AutoTokenizer
    from parlaguard.segments import sentences, token_windows

    out = DATA_DIR / "embeddings" / name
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
    keep_ids = set(b.item_id)
    nw = b[b.item_id.isin(set(new_ids))].reset_index(drop=True)
    t0 = time.time()

    w_new = token_windows(tok, nw.text.tolist())
    wv_new = embed(w_new.input_ids.tolist(), 8, "lexical windows")
    w_new.insert(0, "item_id", nw.item_id.to_numpy()[w_new.i])
    w_new = w_new.drop(columns=["i", "input_ids"])
    w_old = pd.read_parquet(src / "windows.parquet")
    keep = w_old.item_id.isin(keep_ids).to_numpy()
    wv_old = np.load(src / "windows.npy", mmap_mode="r")
    pd.concat([w_old[keep], w_new], ignore_index=True).to_parquet(out / "windows.parquet", index=False)
    np.save(out / "windows.npy", np.concatenate([np.asarray(wv_old[keep]), wv_new]))
    print(f"windows: {len(w_new):,} new embedded, {int(keep.sum()):,} copied, {time.time() - t0:.0f}s", flush=True)

    s_new = sentences(nw.text.tolist())
    uniq = pd.Index(s_new.text.unique())
    s_new["row"] = uniq.get_indexer(s_new.text)
    sv_new = embed(tok(uniq.tolist(), truncation=True, max_length=SENT_MAX_TOKENS)["input_ids"], 32, "lexical sentences")
    s_new.insert(0, "item_id", nw.item_id.to_numpy()[s_new.i])
    s_new = s_new.drop(columns=["i", "text"])
    s_old = pd.read_parquet(src / "sentences.parquet")
    s_old = s_old[s_old.item_id.isin(keep_ids)].copy()
    sv_old = np.load(src / "sent_vecs.npy", mmap_mode="r")
    old_rows = np.sort(s_old.row.unique())
    s_old["row"] = np.searchsorted(old_rows, s_old.row.to_numpy())
    s_new["row"] += len(old_rows)
    pd.concat([s_old, s_new], ignore_index=True).to_parquet(out / "sentences.parquet", index=False)
    np.save(out / "sent_vecs.npy", np.concatenate([np.asarray(sv_old[old_rows]), sv_new]))
    print(f"sentences: {len(s_new):,} new ({len(uniq):,} unique) embedded, {len(s_old):,} copied, "
          f"{time.time() - t0:.0f}s", flush=True)

    manifest = stamp(script="scripts/build_train_v3.py", model=BGE, revision=BGE_REV, sample=f"{name}.parquet",
                     sample_sha1=file_sha1(DATA_DIR / "benchmark" / f"{name}.parquet"), window=512, stride=64,
                     pooling="cls, l2-normalised", sent_max_tokens=SENT_MAX_TOKENS,
                     new_rows_runtime={"device": "cpu", "dtype": "float32", "torch": torch.__version__},
                     copied_from=json.loads((src / "manifest.json").read_text()),
                     seconds=round(time.time() - t0, 1))
    (out / "manifest.json").write_text(json.dumps(manifest, indent=2) + "\n")


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--variant", choices=sorted(OUTS), default="add")
    p.add_argument("--items", action="store_true", help="items and rules only, no embeddings")
    a = p.parse_args()
    name = OUTS[a.variant]
    b, new_ids = build_items(a.variant)
    path = DATA_DIR / "benchmark" / f"{name}.parquet"
    b.to_parquet(path, index=False)
    tr = b[b.split == "train"]
    info = stamp(script="scripts/build_train_v3.py", variant=a.variant, source=f"{SRC}.parquet", out=path.name,
                 sha1=file_sha1(path), lexmirrors=LEX.name, lexmirrors_sha1=file_sha1(LEX), new_rows=len(new_ids),
                 train_rows=len(tr), train_injection_share=round(float((tr.kind == "injection").mean()), 4),
                 mirror_types=tr[tr.kind == "benign"].mirror_type.value_counts().to_dict())
    (RESULTS_DIR / "bench_v1" / f"train_v3_{a.variant}_build.json").write_text(json.dumps(info, indent=2) + "\n")
    rescore_rules(b, new_ids, name)
    if not a.items:
        embed_new(b, new_ids, name)


if __name__ == "__main__":
    main()
