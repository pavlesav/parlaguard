"""Provenance stamp written into every results file."""
from __future__ import annotations

import hashlib
import os
import subprocess
import time
from pathlib import Path

from parlaguard.config import REPO_ROOT


def git_sha() -> str:
    """Short HEAD sha. Outside a clone (e.g. the Colab bundle) PARLAGUARD_GIT_SHA names the code."""
    if os.environ.get("PARLAGUARD_GIT_SHA"):
        return os.environ["PARLAGUARD_GIT_SHA"]
    try:
        out = subprocess.run(["git", "rev-parse", "--short", "HEAD"], cwd=REPO_ROOT,
                             capture_output=True, text=True, timeout=5)
        return out.stdout.strip() or "uncommitted"
    except Exception:
        return "unknown"


def file_sha1(path: Path) -> str:
    h = hashlib.sha1()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()[:12]


def stamp(**extra) -> dict:
    return {"created": time.strftime("%Y-%m-%dT%H:%M:%S"), "git": git_sha(), **extra}
