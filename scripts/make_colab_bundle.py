"""Pack what the Colab notebooks (colab/score_bench_v1.ipynb, colab/own_model.ipynb) need into one
zip (the benchmark parquet is gitignored, so Colab cannot just clone the repo).

  python scripts/make_colab_bundle.py            -> data/colab/parlaguard_bench_v1.zip

The zip holds the package, the scoring script, the benchmark and bundle.json (git HEAD, whether the
working tree had uncommitted changes, and the SHA-1 of every file), so results scored on Colab can be
traced to the exact code.
"""
from __future__ import annotations

import json
import subprocess
import zipfile

from parlaguard.config import DATA_DIR, REPO_ROOT
from parlaguard.provenance import file_sha1, git_sha

FILES = ["pyproject.toml", "scripts/score_detectors.py", "scripts/embed_bench.py", "scripts/finetune_mmbert.py",
         "data/benchmark/bench_v1.parquet",
         *sorted(p.relative_to(REPO_ROOT).as_posix() for p in (REPO_ROOT / "src" / "parlaguard").glob("*.py"))]
OPTIONAL = ["data/benchmark/bench_v1_e1claude.parquet"]   # E1 Claude translation, if built already


def main() -> None:
    files = FILES + [f for f in OPTIONAL if (REPO_ROOT / f).exists()]
    dirty = subprocess.run(["git", "status", "--porcelain", "--", "src", "scripts", "pyproject.toml"],
                           cwd=REPO_ROOT, capture_output=True, text=True).stdout.strip() != ""
    code_id = git_sha() + ("+dirty" if dirty else "")
    manifest = {"code_id": code_id, "files": {f: file_sha1(REPO_ROOT / f) for f in files}}
    out = DATA_DIR / "colab" / "parlaguard_bench_v1.zip"
    out.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as z:
        for f in files:
            z.write(REPO_ROOT / f, f)
        z.writestr("bundle.json", json.dumps(manifest, indent=2))
    print(f"{out} ({out.stat().st_size / 1e6:.1f} MB), code {code_id}, {len(files)} files")


if __name__ == "__main__":
    main()
