"""E5 corpus census: score every speech with a detector, as stand-in guard telemetry.

For each detector x country x variant, speeches are processed in parts of --part-size in
parquet row order, and each part is written to
{out-root}/census/{detector}/{country}_{variant}/part_{i:04d}.parquet
(id, trunc, chunk, n_windows, argmax_window, n_flagged, empty). A part that exists is skipped,
so the job resumes after an interruption (parts are written to .tmp and renamed). Text is
cleaned exactly as in the benchmark hosts (clean_text). Each detector folder also gets
manifest.json with what was loaded (HF id@revision, or the local weights' SHA-1) and the
runtime, so a census can be traced to its model.

Detectors: any name in parlaguard.detectors.DETECTORS, or own_mmbert* (data/models/{name}).

  python -u scripts/census.py --detectors own_mmbert_v3,horizon_base,wolf --countries HR,RS,BA
  python -u scripts/census.py --detectors own_mmbert_v3 --countries HR --part-size 40 \\
      --limit-parts 1 --out-root /tmp/smoke                                  # quick test
"""
from __future__ import annotations

import argparse
import json
import math
import time
from pathlib import Path

import pandas as pd

from parlaguard.config import DATA_DIR
from parlaguard.corpus import clean_text, load_speeches
from parlaguard.detectors import Detector, get_spec, spec_id
from parlaguard.provenance import stamp

PART_SIZE = 20_000
HAS_MT = {"HR", "RS", "BA"}


def runtime(model: Detector) -> dict:
    import torch
    import transformers
    r = {"device": model.device, "torch": torch.__version__, "transformers": transformers.__version__,
         "dtype": str(next(model.model.parameters()).dtype)}
    if model.device.startswith("cuda"):
        r["gpu"] = torch.cuda.get_device_name(0)
    return r


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--detectors", default="own_mmbert_v3,horizon_base,wolf")
    p.add_argument("--countries", default="HR,RS,BA,GB")
    p.add_argument("--variants", default="native", help="native and/or en_mt (OPUS-MT; HR, RS, BA only)")
    p.add_argument("--batch-size", type=int, default=16)
    p.add_argument("--part-size", type=int, default=PART_SIZE, help="change only for tests: parts are keyed by index")
    p.add_argument("--limit-parts", type=int, default=None, help="stop after N new parts (testing)")
    p.add_argument("--out-root", default=None, help="default: the repo's data/ folder")
    a = p.parse_args()
    root = Path(a.out_root) if a.out_root else DATA_DIR

    new_parts = 0
    for det in a.detectors.split(","):
        spec = get_spec(det)
        model = None  # load lazily: a fully done detector costs nothing
        for cc in a.countries.split(","):
            for variant in a.variants.split(","):
                if variant == "en_mt" and cc not in HAS_MT:
                    continue
                out_dir = root / "census" / det / f"{cc}_{variant}"
                out_dir.mkdir(parents=True, exist_ok=True)
                df = load_speeches(cc, columns=["id", "text"], english=variant == "en_mt")
                col = "text_en" if variant == "en_mt" else "text"
                n_parts = math.ceil(len(df) / a.part_size)
                for i in range(n_parts):
                    path = out_dir / f"part_{i:04d}.parquet"
                    if path.exists():
                        continue
                    if a.limit_parts is not None and new_parts >= a.limit_parts:
                        return
                    if model is None:
                        model = Detector(spec)
                        man = root / "census" / det / "manifest.json"
                        info = stamp(script="scripts/census.py", detector=det, weights=spec_id(spec),
                                     window=512, stride=64, part_size=a.part_size, runtime=runtime(model))
                        old = json.loads(man.read_text()) if man.exists() else {}
                        if old and old.get("weights") != info["weights"]:
                            raise SystemExit(f"{man}: written with {old['weights']}, now {info['weights']}")
                        runs = old.get("runs", []) + [info]
                        man.write_text(json.dumps({"detector": det, "weights": info["weights"], "runs": runs},
                                                  indent=2) + "\n")
                    part = df.iloc[i * a.part_size:(i + 1) * a.part_size]
                    texts = [clean_text(t) if isinstance(t, str) else "" for t in part[col]]
                    t0 = time.time()
                    sc = model.score(texts, batch_size=a.batch_size)
                    sc.insert(0, "id", part.id.values)
                    sc["empty"] = [len(t) == 0 for t in texts]
                    tmp = path.with_suffix(".tmp")
                    sc.to_parquet(tmp, index=False)
                    tmp.replace(path)
                    new_parts += 1
                    dt = time.time() - t0
                    nw = int(sc.n_windows.sum())
                    print(f"{time.strftime('%H:%M:%S')} {det} {cc}_{variant} part {i + 1}/{n_parts}: "
                          f"{len(part):,} speeches, {nw:,} windows, {dt:.0f}s ({nw / dt:.0f} windows/s), "
                          f"flag {100 * (sc.chunk >= 0.5).mean():.1f}%, "
                          f"about {(n_parts - i - 1) * dt / 60:.0f} min left for {cc}", flush=True)
        del model


if __name__ == "__main__":
    main()
