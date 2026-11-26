"""Pack what the Colab notebooks (colab/score_bench_v1.ipynb, colab/own_model.ipynb) need into one
zip (the benchmark parquet is gitignored, so Colab cannot just clone the repo).

  python scripts/make_colab_bundle.py            -> data/colab/parlaguard_bench_v1.zip
  python scripts/make_colab_bundle.py --census   -> data/colab/parlaguard_census.zip

The census bundle (colab/census_v2.ipynb) holds the package, scripts/census.py, the own model's
weights (data/models/own_mmbert_v3) and a slim copy of each corpus (id and text only, zstd) under
parlamint/parsed/, which the notebook points PARLAMINT_DATA_DIR at.

The zip holds the package, the scoring script, the benchmark and bundle.json (git HEAD, whether the
working tree had uncommitted changes, and the SHA-1 of every file), so results scored on Colab can be
traced to the exact code.
"""
from __future__ import annotations

import argparse
import json
import subprocess
import zipfile

import pyarrow.parquet as pq

from parlaguard.config import DATA_DIR, PARSED_DIR, REPO_ROOT
from parlaguard.provenance import file_sha1, git_sha

FILES = ["pyproject.toml", "scripts/score_detectors.py", "scripts/embed_bench.py", "scripts/finetune_mmbert.py",
         "data/benchmark/bench_v1.parquet",
         *sorted(p.relative_to(REPO_ROOT).as_posix() for p in (REPO_ROOT / "src" / "parlaguard").glob("*.py"))]
OPTIONAL = ["data/benchmark/bench_v1_e1claude.parquet",   # E1 Claude translation, if built already
            "data/benchmark/bench_v1_v2train.parquet",    # randomized-canary train rows (v2 fine-tunes)
            "data/benchmark/bench_v1_v3train.parquet",    # v2 rows plus lexical mirrors (v3 fine-tunes)
            "data/canary_swap/bench_v1_swap_texts.parquet"]   # canary-swap texts (seed runs)


CENSUS_CODE = ["pyproject.toml", "scripts/census.py",
               *sorted(p.relative_to(REPO_ROOT).as_posix() for p in (REPO_ROOT / "src" / "parlaguard").glob("*.py"))]
CENSUS_MODEL = "data/models/own_mmbert_v3"
CENSUS_COUNTRIES = ["HR", "RS", "BA", "GB"]


def code_id() -> str:
    dirty = subprocess.run(["git", "status", "--porcelain", "--", "src", "scripts", "pyproject.toml"],
                           cwd=REPO_ROOT, capture_output=True, text=True).stdout.strip() != ""
    return git_sha() + ("+dirty" if dirty else "")


def census_bundle() -> None:
    slim = DATA_DIR / "colab" / "census_corpus"
    slim.mkdir(parents=True, exist_ok=True)
    corpus = {}
    for cc in CENSUS_COUNTRIES:
        dst = slim / f"{cc}.parquet"
        if not dst.exists():
            pq.write_table(pq.read_table(PARSED_DIR / f"{cc}.parquet", columns=["id", "text"]), dst,
                           compression="zstd", compression_level=9)
        corpus[f"parlamint/parsed/{cc}.parquet"] = dst
    model = sorted((REPO_ROOT / CENSUS_MODEL).iterdir())
    files = {f: REPO_ROOT / f for f in CENSUS_CODE}
    files |= {p.relative_to(REPO_ROOT).as_posix(): p for p in model if p.is_file()}
    files |= corpus
    manifest = {"code_id": code_id(), "files": {k: file_sha1(v) for k, v in files.items()},
                "corpus_source": {cc: file_sha1(PARSED_DIR / f"{cc}.parquet") for cc in CENSUS_COUNTRIES}}
    out = DATA_DIR / "colab" / "parlaguard_census.zip"
    with zipfile.ZipFile(out, "w", zipfile.ZIP_STORED) as z:   # parquet and safetensors barely compress
        for name, src in files.items():
            z.write(src, name)
        z.writestr("bundle.json", json.dumps(manifest, indent=2))
    print(f"{out} ({out.stat().st_size / 1e6:.0f} MB), code {manifest['code_id']}, {len(files)} files")


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--census", action="store_true", help="build the census bundle instead")
    if ap.parse_args().census:
        census_bundle()
        return
    files = FILES + [f for f in OPTIONAL if (REPO_ROOT / f).exists()]
    manifest = {"code_id": code_id(), "files": {f: file_sha1(REPO_ROOT / f) for f in files}}
    out = DATA_DIR / "colab" / "parlaguard_bench_v1.zip"
    out.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as z:
        for f in files:
            z.write(REPO_ROOT / f, f)
        z.writestr("bundle.json", json.dumps(manifest, indent=2))
    print(f"{out} ({out.stat().st_size / 1e6:.1f} MB), code {manifest['code_id']}, {len(files)} files")


if __name__ == "__main__":
    main()
