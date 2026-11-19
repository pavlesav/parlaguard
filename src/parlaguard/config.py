"""Central configuration: paths, languages, seeds.

Every knob the scripts share lives here so each one reads the same values. Model
lists, revisions and thresholds are added in the phase that first needs them.
"""
import os
from pathlib import Path

# --- Paths ---------------------------------------------------------------
# Repo root = two levels above this file (src/parlaguard/config.py).
REPO_ROOT = Path(__file__).resolve().parents[2]
DATA_DIR = REPO_ROOT / "data"          # gitignored: built benchmark items, score dumps
RESULTS_DIR = REPO_ROOT / "results"    # tracked: versioned summary JSON/CSV

# ParlaMint 5.0 lives in the ask-parliament repo; read it in place, never re-download.
ASK_PARLIAMENT_DIR = Path(os.environ.get(
    "ASK_PARLIAMENT_DIR", str(REPO_ROOT.parent / "ask-parliament")))
# PARLAMINT_DATA_DIR (the same variable ask-parliament reads) overrides the location, e.g. to keep
# the corpus outside a OneDrive-synced folder (laptop setup, 2026-11-18: C:\Users\pavle\parlamint).
PARLAMINT_DIR = Path(os.environ.get("PARLAMINT_DATA_DIR", str(ASK_PARLIAMENT_DIR / "data" / "parlamint")))
PARSED_DIR = PARLAMINT_DIR / "parsed"      # {CC}.parquet (native), {CC}_en.parquet (OPUS-MT English)
EMB_DIR = PARLAMINT_DIR / "embeddings"     # {CC}/shard_*.npy, bge-m3 fp16, truncated at 1024 tokens

# --- Languages -------------------------------------------------------------
# ParlaMint country codes. There is no Montenegrin corpus; BCMS is covered by HR/RS/BA.
# Scope narrowed 2026-11-04: SI, AT and BG dropped. GB is the English control.
TARGET_COUNTRIES = ["HR", "RS", "BA"]
CONTROL_COUNTRIES = ["GB"]

# --- Reproducibility -------------------------------------------------------
SEED = 20261027
