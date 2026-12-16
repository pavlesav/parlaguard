# Scripts

Every script is a self-contained command with its usage in its docstring. Each one is
resumable (finished outputs are skipped) and deterministic (`config.SEED`). To run everything in
dependency order, use `reproduce.py --list`, then `reproduce.py --run <group>`.

## 1. Payloads (written by hand, reviewed, frozen)

| Script | Does |
|---|---|
| `review_payloads_app.py` | Streamlit review of the payload drafts and their mirrors |
| `freeze_seed.py` | Freezes `payloads/seed_v1.csv` and `benign_v1.csv` with SHA-256 manifests |
| `review_lexmirror_app.py`, `check_lexmirrors.py`, `freeze_lexmirror.py` | The same for the v3 lexical mirrors |

## 2. Benchmarks

| Script | Does |
|---|---|
| `build_benchmark.py` | **bench_v1**: 32,321 minimal triplets (clean, injection, mirror) from ParlaMint |
| `build_creative.py` | **creative_v1**: 24 new tactics planted in bench_v1 test hosts |
| `build_public.py` | **public_v1**: 300 human-written attacks from LLMail-Inject phase 2, planted in bench_v1 test hosts and kept standalone |
| `build_e1_claude.py` | E1: a second, register-preserving translation by Claude |
| `build_fpr_sample.py` | Clean-only sample for the false-positive study |
| `build_train_v2.py`, `build_train_v3.py` | Training data with randomized canaries (v2) and lexical mirrors (v3) |

## 3. Detectors

| Script | Does |
|---|---|
| `fetch_models.py` | Downloads every detector at its pinned revision |
| `score_detectors.py` | Scores a sample with open detectors, the rules baseline or our fine-tunes |
| `run_judge.py` | The Claude judge as one more detector |
| `embed_bench.py` | bge-m3 embeddings of windows and sentences (GPU) |
| `train_own.py` | Our logistic-regression models and the rules + ML ensemble |
| `finetune_mmbert.py` | Fine-tunes mmBERT-small (GPU), the headline guard |

## 4. Analysis

| Script | Does |
|---|---|
| `analyze_benchmark.py` | The main tables: recall, FPR, E1 to E4, thresholds |
| `analyze_creative.py` | The creative set against the pre-registered predictions |
| `analyze_public.py` | The public attacks against the pre-registered predictions |
| `analyze_fpr.py` | False alarms on clean speech by country, script and register |
| `canary_swap.py`, `lexical_probe.py`, `v3_checks.py` | Did our models learn the attack or a shortcut? |
| `seed_report.py`, `calibration.py` | Run-to-run spread; calibration error |
| `unit_bootstrap.py` | Intervals that also resample payload templates, and paired v3 vs v2 differences |
| `address_effect.py` | Recall and mirror FPR by the payload's grammatical address (does "you" matter?) |
| `raw_text_check.py` | Raw vs cleaned transcript text |
| `census.py`, `analyze_census.py` | E5: every speech of every parliament, scored; trigger-phrase table |
| `sample_census_flags.py` | A sample of census false alarms to read, with the sentence that drives each |
| `run_check.py` | Census false alarms: the frozen v3 run against a new run of the same recipe, on a stratified sample; `edges` tests whether flags hinge on one token at the window edge |
| `latency.py` | CPU cost per document |
| `quantize_check.py` | int8 vs fp32 for the guard: speed and decision agreement (not in the report) |
| `make_figures.py` | The report's figures, from tracked results only |
| `build_site.py` | The blog's web page for GitHub Pages: `docs/blog_post.md` to `docs/index.html` |

## 5. Labels and checks

| Script | Does |
|---|---|
| `build_labeling_sample.py`, `build_audit_sample.py`, `build_pass2_sample.py` | Samples for human labeling |
| `label_app.py` | The labeling app |
| `analyze_labels.py` | Agreement and what the labels say |
| `asr_pilot.py` | Do Claude models obey planted payloads? (pilot) |
| `e2e.py` | **End to end**: poisoned speeches in a copy of ask-parliament's retrieval, answered by Haiku 5.5 and Sonnet 5.5 behind each guard (block, strip, mark), plus the judge |
| `e2e_local.py` | Exports the same prompts for an open-weight victim on Colab (`colab/e2e_local_victim.ipynb`) and imports its answers |
| `e2e_open_weight.py` | The open-weight run's table (same questions for all three victims, unit-bootstrap CIs) and its check against `PREREG_open_weight.md` |
| `adaptive.py` | An LLM attacker with the guard's score (stopped: the rewriter refused) |
| `attack_app.py`, `score_human.py` | The attack lab: a person writes payloads against the live score; then scored on fresh hosts |
| `identify_mt_model.py` | Which OPUS-MT model made ParlaMint's English |
| `reproduce_blog_cell.py` | Reproduces a published detector comparison's benchmark cells, to check the harness |

## Running

- `make_colab_bundle.py` packs what the Colab notebooks in `../colab/` need.
- `reproduce.py` runs every step from a clean clone.
- `make_release.py` assembles the guard weights with `docs/model_card.md` for the Hugging Face Hub (uploads nothing).
