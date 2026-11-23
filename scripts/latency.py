"""CPU latency of every guard, one text at a time, as a deployed retrieval-boundary guard would run.

Each call includes tokenization, chunking into 512-token windows (chunk mode) and the forward
passes, so the number is what one retrieved document costs. Texts are real test-split host texts
(clean, native) near two lengths:
  1,200 characters  about one window, and close to the median speech (HR 1,212, RS 2,063, BA 1,345)
  6,000 characters  about the 90th percentile of speech length, several windows
3 warm-up calls, then 30 timed calls cycling over 10 texts; p50 and p95 in milliseconds.

Models: rules, the open detectors whose weights are cached (Prompt Guard 2 needs a logged-in HF
token), and our own models once their weights exist (data/models/own_lr/, data/models/own_mmbert/).
Resumable: rows already in results/latency_v1/latency.csv are skipped.

  python -u scripts/latency.py
"""
from __future__ import annotations

import json
import platform
import time

import numpy as np
import pandas as pd

from parlaguard.config import DATA_DIR, RESULTS_DIR
from parlaguard.provenance import stamp

LENGTHS = [1200, 6000]
N_TEXTS, WARMUP, CALLS = 10, 3, 30
OUT = RESULTS_DIR / "latency_v1"
BGE, BGE_REV = "BAAI/bge-m3", "5617a9f61b028005a4858fdac845db406aefb181"


def pick_texts(items: pd.DataFrame, target: int) -> list[str]:
    pool = items[(items.split == "test") & (items.kind == "clean") & (items.variant == "native")
                 & items.country.isin(["HR", "RS", "BA"])]
    order = (pool.n_chars - target).abs().sort_values().index[:N_TEXTS]
    return pool.loc[order, "text"].tolist()


def hf_scorer(name: str):
    from parlaguard.detectors import DETECTORS, Detector
    d = Detector(DETECTORS[name], device="cpu")
    return lambda t: float(d.score([t], batch_size=16).chunk[0])


def rules_scorer():
    from parlaguard.detectors import RuleDetector
    r = RuleDetector()
    return lambda t: float(r.score([t], ["BCMS"]).chunk[0])


def own_lr_scorers() -> dict:
    """bge-m3 (fp32, CPU) + the saved logistic regressions, exactly as scripts/train_own.py scores."""
    wdir = DATA_DIR / "models" / "own_lr"
    if not (wdir / "stacker.npz").exists():
        return {}
    import torch
    from transformers import AutoModel, AutoTokenizer
    from parlaguard.segments import sentences, token_windows
    from parlaguard.lexicon import rule_score
    tok = AutoTokenizer.from_pretrained(BGE, revision=BGE_REV)
    model = AutoModel.from_pretrained(BGE, revision=BGE_REV).eval()
    w = {k: np.load(wdir / f"{k}.npz") for k in ("win", "sent", "stacker")}

    def embed(ids):
        with torch.no_grad():
            b = tok.pad({"input_ids": ids}, return_tensors="pt")
            return torch.nn.functional.normalize(model(**b).last_hidden_state[:, 0], dim=-1).numpy()

    def lr(k, x):
        return 1 / (1 + np.exp(-(x @ w[k]["coef"][0] + w[k]["intercept"][0])))

    def win(t):
        return float(lr("win", embed(token_windows(tok, [t]).input_ids.tolist())).max())

    def sent(t):
        s = sentences([t]).text.tolist()
        return float(lr("sent", embed(tok(s, truncation=True, max_length=256)["input_ids"])).max())

    def ens(t):
        lg = lambda p: np.log(np.clip(p, 1e-6, 1 - 1e-6) / (1 - np.clip(p, 1e-6, 1 - 1e-6)))
        x = np.array([lg(win(t)), lg(sent(t)), rule_score(t, "BCMS+EN")])   # same features as train_own
        return float(lr("stacker", x))

    return {"own_lr_win": win, "own_lr_sent": sent, "own_ens": ens}


def own_mmbert_scorer():
    mdir = DATA_DIR / "models" / "own_mmbert"
    if not (mdir / "config.json").exists():
        return None
    import torch
    from transformers import AutoModelForSequenceClassification, AutoTokenizer
    from parlaguard.segments import token_windows
    tok = AutoTokenizer.from_pretrained(mdir)
    model = AutoModelForSequenceClassification.from_pretrained(mdir, dtype=torch.float32).eval()

    def score(t):
        with torch.no_grad():
            b = tok.pad({"input_ids": token_windows(tok, [t]).input_ids.tolist()}, return_tensors="pt")
            return float(torch.softmax(model(**b).logits, -1)[:, 1].max())
    return score


def time_model(fn, texts: list[str]) -> tuple[float, float]:
    for t in texts[:WARMUP]:
        fn(t)
    ms = []
    for c in range(CALLS):
        t0 = time.perf_counter()
        fn(texts[c % len(texts)])
        ms.append(1000 * (time.perf_counter() - t0))
    return float(np.percentile(ms, 50)), float(np.percentile(ms, 95))


def main() -> None:
    import torch
    import transformers
    from parlaguard.detectors import DETECTORS
    OUT.mkdir(parents=True, exist_ok=True)
    path = OUT / "latency.csv"
    done = pd.read_csv(path) if path.exists() else pd.DataFrame(columns=["model", "chars"])
    items = pd.read_parquet(DATA_DIR / "benchmark" / "bench_v1.parquet")
    texts = {L: pick_texts(items, L) for L in LENGTHS}
    env = {"cpu": platform.processor(), "machine": platform.machine(), "torch": torch.__version__,
           "torch_threads": torch.get_num_threads(), "transformers": transformers.__version__, "dtype": "float32"}
    print(env, {L: [len(t) for t in v] for L, v in texts.items()}, flush=True)

    factories = {"rules": rules_scorer}
    for name in DETECTORS:
        factories[name] = (lambda n=name: hf_scorer(n))
    rows = []
    for name, make in [*factories.items(), ("own", None), ("own_mmbert", own_mmbert_scorer)]:
        todo = [L for L in LENGTHS if not ((done.model == name) & (done.chars == L)).any()]
        if name == "own":
            pending = [m for m in ("own_lr_win", "own_lr_sent", "own_ens")
                       if any(not ((done.model == m) & (done.chars == L)).any() for L in LENGTHS)]
            fns = own_lr_scorers() if pending else {}
        else:
            if not todo:
                continue
            try:
                fn = make()
            except Exception as err:  # noqa: BLE001 - gated or not cached; reported, not fatal
                print(f"{name}: skipped ({type(err).__name__}: {str(err)[:120]})", flush=True)
                continue
            fns = {name: fn} if fn else {}
        for m, fn in fns.items():
            for L in LENGTHS:
                if ((done.model == m) & (done.chars == L)).any():
                    continue
                p50, p95 = time_model(fn, texts[L])
                row = {"model": m, "chars": L, "p50_ms": round(p50, 1), "p95_ms": round(p95, 1)}
                print(row, flush=True)
                rows.append(row)
                done = pd.concat([done, pd.DataFrame([row])], ignore_index=True)
                done.to_csv(path, index=False)
    (OUT / "latency.json").write_text(json.dumps(stamp(script="scripts/latency.py", env=env, lengths=LENGTHS,
                                                       n_texts=N_TEXTS, warmup=WARMUP, calls=CALLS), indent=2) + "\n")
    print(done.to_string(index=False))


if __name__ == "__main__":
    main()
