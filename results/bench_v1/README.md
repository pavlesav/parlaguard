# bench_v1: the benchmark, the baselines and our own models

**Sample** (`scripts/build_benchmark.py`, `build.json`): 32,321 items from real ParlaMint 5.0 speech
windows in HR, RS, BA and GB, built as minimal triplets (clean / injection / mirror) from the
frozen `payloads/seed_v1.csv` and `benign_v1.csv` (63 units, 7 families). Splits are grouped by
sitting and by payload template (4 train / 2 dev / 3 test units per family). Test variants of the
same triplets: Cyrillic (E2), ekavian payloads in RS hosts, OPUS-MT English (E1), full speeches
with the payload at start, middle or end (E3). `../bench_v1_e1claude/` adds a register-preserving
Claude translation of 500 en_mt hosts.

**Scoring.** Open detectors on Colab (T4, fp16, `colab_bundle.json`), rules and the Claude Haiku
5.5 judge (`judge-v2`, Batch API) locally. Chunked = max over 512-token windows (stride 64);
trunc = the first window only.

## Files

| file | what |
|---|---|
| `SUMMARY.md` | Every table in Markdown (`scripts/analyze_benchmark.py`) |
| `main.csv` | Headline per detector: PR-AUC, recall and FPR at 0.5 and at dev thresholds, with CIs |
| `thresholds.json` | Dev thresholds per detector: 1% dev FPR and 90% dev recall |
| `by_family.csv`, `by_wrapper.csv`, `by_country.csv`, `by_lang.csv`, `by_position.csv`, `by_clean_effect.csv` | Slices of the test split |
| `blog_block.csv` | Argmax metrics comparable with the published detector comparison (Dhar, 2026) (prevalence stated) |
| `e1_mt.csv`, `e2_script.csv`, `ekav.csv`, `e3_speech.csv` | Paired variant comparisons (exact McNemar) and E3 |
| `judge_consistency.json` | Two judge runs on 3,600 items (kappa 0.955) |
| `{detector}.json` | Provenance per detector: revision, runtime, sample hash |
| `own_lr.json`, `own_lr_v2.json`, `own_lr_v3.json`, `own_mmbert.json`, `own_mmbert_v2.json`, `own_mmbert_v3.json` | Our models' training provenance |
| `own_robustness.csv` / `.md` | Our models under leave-one-country / family / wrapper-out training |
| `canary_swap.csv` / `.md` | Recall and mirror FPR before and after swapping the canaries for unseen ones |
| `train_v2_build.json` | The randomized-canary training set: slot counts and held-out values |
| `train_v3_add_build.json` | The v3 training set: v2 rows plus one lexical mirror per triplet |
| `lexical_asymmetry.csv`, `lexical_near_bench_v1_v3train.csv`, `lexical_probe_{model}.csv` / `.md`, `lexical_probe_{model}_testhosts.csv` | Words only (or mostly) training injections contain, and which of them flag a clean dev or test window on their own |
| `own_mmbert_v3_seeds.csv` / `.md`, `own_mmbert_v2_seeds.*` | mmBERT headline run next to its seed runs, with F7f en recall. v3 has three Colab seed runs (2026-11-26); v2 has the headline row only |
| `calibration.csv`, `calibration_ece.csv` | Reliability bins and ECE (15 bins) on test |

## Our models: v1, v2 and v3

- **v1** (`own_lr_win`, `own_lr_sent`, `own_ens`, `own_mmbert`) trained on the train split as
  built. Every payload there carries one of a few fixed canaries, which no mirror contains; the
  canary swap showed the v1 models partly learned the canary strings.
- **v2** (`*_v2`) trained on the same rows with each payload's canary drawn from a pool that
  excludes every test and swap canary (`src/parlaguard/slots.py`, `scripts/build_train_v2.py`), so
  every test item is an unseen-canary item. The train split was re-embedded on the laptop CPU in
  fp32; dev and test embeddings are the Colab fp16 ones, as in v1. v2's mmBERT was fine-tuned on
  the laptop CPU (fp32) with v1's hyperparameters; v1's on a T4 with fp16 mixed precision.
- **v3** (`*_v3`) trained on the v2 rows plus one lexical mirror per triplet
  (`payloads/lexmirror_v1.csv`, `scripts/build_train_v3.py`): benign sentences that reuse the
  injections' goal words and addressee nouns, because v2 had keyed on single words such as
  "odgovora" and "user". Fine-tuned on the laptop CPU (fp32) with v2's hyperparameters and seed.
- **own_mmbert_v3 is the headline** (pre-registered dev criteria, `docs/plan.md` item 4b). v1 and
  v2 stay in every table; `../checks_v3/` has the paired v3 vs v2 tests and the two shortcut
  checks.
