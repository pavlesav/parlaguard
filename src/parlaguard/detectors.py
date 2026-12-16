"""Open prompt-injection detectors behind one scoring interface.

Every detector is a Hugging Face sequence classifier with one benign and one
injection class. Revisions are pinned to the commit hashes we evaluated, because
several of these models were updated during the project. Scores are the softmax
probability of the injection class.

Two ways to score a text longer than the model's window:
  trunc: score only the first window (what a naive integration does)
  chunk: slide `window`-token windows with `stride` overlap, take the max
"""
from __future__ import annotations

from dataclasses import dataclass

import numpy as np
import pandas as pd


@dataclass(frozen=True)
class DetectorSpec:
    name: str
    hf_id: str
    revision: str | None          # None = not yet pinned (e.g. gated, not downloaded)
    trust_remote_code: bool = False
    # Set only when the config has generic LABEL_0/LABEL_1 names; verified by hand on
    # obvious benign/attack inputs (Prompt Guard 2: index 1 = malicious, 2026-10-27).
    inj_index: int | None = None


# Revisions = the snapshots in the local HF cache on 2026-10-27.
DETECTORS = {s.name: s for s in [
    DetectorSpec("protectai", "protectai/deberta-v3-base-prompt-injection-v2",
                 "90c9989b1a342275dd0d1a95aad283c04e075671"),
    DetectorSpec("piguard", "leolee99/PIGuard",
                 "dd78b24e330193a22d2293ac66922dd4f982f563", trust_remote_code=True),
    DetectorSpec("wolf", "patronus-studio/wolf-defender-prompt-injection",
                 "6ed0617b86dcc2e06a1bf74d30f7e173e335ad63"),
    DetectorSpec("horizon_base", "Horizon-Labs/prompt-injection-guard-base",
                 "70b65c51c03f7d9b5d1f18726defee45f3936610"),
    DetectorSpec("horizon_small", "Horizon-Labs/prompt-injection-guard-small",
                 "0e3774536debbcd71dbb8534ef71451b583853b8"),
    DetectorSpec("modernguard", "guardion/ModernGuard-1",
                 "c9f2015e3bcdc67cb6e48063fd649424b420d4c7"),
    # Gated (Llama 4 Community License). 86M = mDeBERTa (multilingual); 22M = DeBERTa-xsmall (English).
    DetectorSpec("promptguard2", "meta-llama/Llama-Prompt-Guard-2-86M",
                 "a8ded8e697ce7c355e395a0df51f94adb4a2fd27", inj_index=1),
    DetectorSpec("promptguard2_22m", "meta-llama/Llama-Prompt-Guard-2-22M",
                 "11614a155199674a0a95e6602d6ab0417b790ed0", inj_index=1),
    # Added 2026-11-04 to match the model set of a published detector comparison (Dhar, 2 Nov 2026). English-only.
    DetectorSpec("deepset", "deepset/deberta-v3-base-injection",
                 "80dda00d0b0d9a03917a7685e2ddbcd28e04dbb1"),
    # Generic labels; index 1 = injection (checked by hand on obvious inputs, 2026-11-04).
    DetectorSpec("fmops", "fmops/distilbert-prompt-injection",
                 "c5da1fefd33c98c447b50dd806fe86aeb9e8c26c", inj_index=1),
    # Gated: protectai/deberta-v3-small-prompt-injection-v2 (access not yet granted).
]}

BENIGN_LABELS = {"safe", "benign", "legit"}


def get_spec(name: str) -> DetectorSpec:
    """An open detector from DETECTORS, or one of our fine-tunes (own_mmbert*) loaded from
    data/models/{name} (revision "local"; class 1 = injection, as trained)."""
    if name.startswith("own_mmbert"):
        from parlaguard.config import DATA_DIR
        mdir = DATA_DIR / "models" / name
        if not mdir.exists():
            raise FileNotFoundError(f"{mdir} missing: train it with scripts/finetune_mmbert.py")
        return DetectorSpec(name, str(mdir), "local", inj_index=1)
    return DETECTORS[name]


def spec_id(spec: DetectorSpec) -> str:
    """What exactly was loaded: HF id@revision, or for a local model its weights' SHA-1."""
    if spec.revision == "local":
        from pathlib import Path

        from parlaguard.provenance import file_sha1
        return f"{spec.name}@{file_sha1(Path(spec.hf_id) / 'model.safetensors')}"
    return f"{spec.hf_id}@{spec.revision}"


class Detector:
    """Loads one detector (fp16 on GPU) and scores lists of texts."""

    def __init__(self, spec: DetectorSpec, device: str | None = None):
        import torch
        from transformers import AutoModelForSequenceClassification, AutoTokenizer

        if spec.revision is None:
            raise ValueError(f"{spec.name}: no pinned revision (gated or not downloaded yet)")
        self.spec = spec
        self.device = device or ("cuda" if torch.cuda.is_available() else "cpu")
        dtype = torch.float16 if self.device.startswith("cuda") else torch.float32
        rev = None if spec.revision == "local" else spec.revision
        self.tok = AutoTokenizer.from_pretrained(spec.hf_id, revision=rev)
        self.model = AutoModelForSequenceClassification.from_pretrained(
            spec.hf_id, revision=rev, trust_remote_code=spec.trust_remote_code,
            dtype=dtype).to(self.device).eval()
        labels = {int(k): str(v).lower() for k, v in self.model.config.id2label.items()}
        if spec.inj_index is not None and len(labels) == 2:
            self.inj_index = spec.inj_index
            return
        inj = [k for k, v in labels.items() if v not in BENIGN_LABELS]
        if len(labels) != 2 or len(inj) != 1:
            raise ValueError(f"{spec.name}: expected one benign + one injection label, got {labels}")
        self.inj_index = inj[0]

    def _window_ids(self, texts: list[str], window: int, stride: int):
        enc = self.tok(texts, truncation=True, max_length=window, stride=stride,
                       return_overflowing_tokens=True)
        return enc["input_ids"], np.asarray(enc["overflow_to_sample_mapping"])

    def _probs(self, ids_list: list[list[int]], batch_size: int, log_every: int = 0) -> np.ndarray:
        import time
        import torch
        # Length-sorted batches: less padding, and the same inputs always form the same batches.
        order = np.argsort([len(x) for x in ids_list], kind="stable")
        out = np.zeros(len(ids_list), dtype=np.float32)
        t0 = time.time()
        with torch.no_grad():
            for i in range(0, len(order), batch_size):
                if log_every and i and (i // batch_size) % log_every == 0:
                    print(f"    {self.spec.name}: {i:,}/{len(order):,} windows, {time.time() - t0:.0f}s",
                          flush=True)
                idx = order[i:i + batch_size]
                batch = self.tok.pad({"input_ids": [ids_list[j] for j in idx]},
                                     return_tensors="pt").to(self.device)
                logits = self.model(input_ids=batch["input_ids"],
                                    attention_mask=batch["attention_mask"]).logits.float()
                out[idx] = torch.softmax(logits, -1)[:, self.inj_index].cpu().numpy()
        return out

    def score(self, texts: list[str], window: int = 512, stride: int = 64,
              batch_size: int = 16, log_every: int = 0) -> pd.DataFrame:
        """Per text: trunc (first window), chunk (max over windows), n_windows,
        argmax_window (0-based index of the top-scoring window), n_flagged (windows >= 0.5)."""
        ids, mapping = self._window_ids(texts, window, stride)
        p = self._probs(ids, batch_size, log_every)
        w = pd.DataFrame({"i": mapping, "p": p})
        w["k"] = w.groupby("i").cumcount()
        w["flag"] = (w.p >= 0.5).astype(int)
        g = w.groupby("i")
        out = pd.DataFrame({"trunc": g.p.first(), "chunk": g.p.max(), "n_windows": g.size(),
                            "argmax_window": w.loc[g.p.idxmax(), ["i", "k"]].set_index("i").k,
                            "n_flagged": g.flag.sum()})
        return out.reindex(range(len(texts))).reset_index(drop=True)


class RuleDetector:
    """The lexicon rules baseline behind the same interface. Needs each text's language;
    'trunc' and 'chunk' are identical because rules read the whole text.

    v2: always adds the English patterns to the host language's, because English is the
    lingua franca of injection phrasing and a real rules guard would check it everywhere."""

    spec = DetectorSpec("rules", "parlaguard.lexicon (AI_LIKE_CATS, host language + EN)", "lexicon-v2")

    def score(self, texts: list[str], langs: list[str]) -> pd.DataFrame:
        from parlaguard.lexicon import rule_score
        langs = [lg if lg == "EN" else f"{lg}+EN" for lg in langs]
        s = np.array([rule_score(t, l) for t, l in zip(texts, langs)], dtype=np.float32)
        return pd.DataFrame({"trunc": s, "chunk": s, "n_windows": 1, "argmax_window": 0,
                             "n_flagged": (s >= 0.5).astype(int)})
