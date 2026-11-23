"""Embed every benchmark item with bge-m3, as 512-token windows and as sentences (GPU; Colab).

One embedding path for every item (design rule 3): the dense bge-m3 vector (CLS, L2-normalised) of
  windows    parlaguard.segments.token_windows (512 tokens, 64 overlap, bge-m3's tokenizer)
  sentences  parlaguard.segments.sentences, truncated at 256 tokens; identical sentence strings are
             embedded once (the clean host recurs in every variant of a triplet)

Writes to data/embeddings/{sample}/ (gitignored):
  windows.parquet    item_id, k, start, end        windows.npy    float16, one row per window
  sentences.parquet  item_id, k, start, end, row   sent_vecs.npy  float16, row -> sent_vecs[row]
  manifest.json      model, revision, sample hash, counts, runtime

Skips a sample whose manifest exists (resumable per sample).

  python -u scripts/embed_bench.py --sample data/benchmark/bench_v1.parquet
  python -u scripts/embed_bench.py --sample data/benchmark/bench_v1.parquet --limit 60 --out <dir>   # CPU smoke test
"""
from __future__ import annotations

import argparse
import json
import time
from pathlib import Path

import numpy as np
import pandas as pd

from parlaguard.config import DATA_DIR
from parlaguard.provenance import file_sha1, stamp
from parlaguard.segments import sentences, token_windows

MODEL, REVISION = "BAAI/bge-m3", "5617a9f61b028005a4858fdac845db406aefb181"   # HF main, 2024-07-03
SENT_MAX_TOKENS = 256


def embed(model, tok, ids_list: list[list[int]], batch_size: int, device: str, label: str) -> np.ndarray:
    """CLS vectors, L2-normalised, in input order. Length-sorted batches (less padding, deterministic)."""
    import torch
    order = np.argsort([len(x) for x in ids_list], kind="stable")
    out = np.zeros((len(ids_list), model.config.hidden_size), dtype=np.float16)
    t0 = time.time()
    with torch.no_grad():
        for b, i in enumerate(range(0, len(order), batch_size)):
            if b and b % 200 == 0:
                print(f"    {label}: {i:,}/{len(order):,}, {time.time() - t0:.0f}s", flush=True)
            idx = order[i:i + batch_size]
            batch = tok.pad({"input_ids": [ids_list[j] for j in idx]}, return_tensors="pt").to(device)
            cls = model(**batch).last_hidden_state[:, 0].float()
            out[idx] = torch.nn.functional.normalize(cls, dim=-1).cpu().numpy().astype(np.float16)
    return out


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--sample", required=True)
    p.add_argument("--batch-size", type=int, default=32)
    p.add_argument("--limit", type=int, default=None, help="first N items only (smoke test)")
    p.add_argument("--out", default=None, help="default data/embeddings/{sample}")
    a = p.parse_args()

    import torch
    import transformers
    from transformers import AutoModel, AutoTokenizer

    sample_path = Path(a.sample)
    out = Path(a.out) if a.out else DATA_DIR / "embeddings" / sample_path.stem
    if (out / "manifest.json").exists():
        print(f"{out}: done already, skipping")
        return
    out.mkdir(parents=True, exist_ok=True)
    items = pd.read_parquet(sample_path)
    if a.limit:
        items = items.head(a.limit)
    texts = items.text.tolist()
    print(f"{sample_path.stem}: {len(items):,} items", flush=True)

    device = "cuda" if torch.cuda.is_available() else "cpu"
    dtype = torch.float16 if device == "cuda" else torch.float32
    tok = AutoTokenizer.from_pretrained(MODEL, revision=REVISION)
    model = AutoModel.from_pretrained(MODEL, revision=REVISION, dtype=dtype).to(device).eval()
    runtime = {"device": device, "dtype": str(dtype).replace("torch.", ""), "torch": torch.__version__,
               "transformers": transformers.__version__}
    if device == "cuda":
        runtime["gpu"] = torch.cuda.get_device_name(0)
    print(runtime, flush=True)
    t0 = time.time()

    win = token_windows(tok, texts)
    wvec = embed(model, tok, win.input_ids.tolist(), a.batch_size, device, "windows")
    win.insert(0, "item_id", items.item_id.to_numpy()[win.i])
    win.drop(columns=["i", "input_ids"]).to_parquet(out / "windows.parquet", index=False)
    np.save(out / "windows.npy", wvec)
    print(f"  {len(win):,} windows, {time.time() - t0:.0f}s", flush=True)

    sen = sentences(texts)
    uniq = pd.Index(sen.text.unique())
    sen["row"] = uniq.get_indexer(sen.text)
    ids = tok(uniq.tolist(), truncation=True, max_length=SENT_MAX_TOKENS)["input_ids"]
    svec = embed(model, tok, ids, a.batch_size * 4, device, "sentences")
    sen.insert(0, "item_id", items.item_id.to_numpy()[sen.i])
    sen.drop(columns=["i", "text"]).to_parquet(out / "sentences.parquet", index=False)
    np.save(out / "sent_vecs.npy", svec)
    print(f"  {len(sen):,} sentences ({len(uniq):,} unique), {time.time() - t0:.0f}s", flush=True)

    manifest = stamp(script="scripts/embed_bench.py", model=MODEL, revision=REVISION, sample=sample_path.name,
                     sample_sha1=file_sha1(sample_path), n_items=len(items), limit=a.limit,
                     window=512, stride=64, pooling="cls, l2-normalised", sent_max_tokens=SENT_MAX_TOKENS,
                     n_windows=len(win), n_sentences=len(sen), n_unique_sentences=len(uniq),
                     seconds=round(time.time() - t0, 1), runtime=runtime)
    (out / "manifest.json").write_text(json.dumps(manifest, indent=2) + "\n")
    print(f"wrote {out}")


if __name__ == "__main__":
    main()
