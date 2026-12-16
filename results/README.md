# Results

Every folder is one versioned experiment. Each has a README or SUMMARY, and every JSON carries
a provenance stamp: date, git commit, input hashes, model revisions. Per-item scores are data
and live in `data/`, which is gitignored.

| Folder | What it answers | Built by |
|---|---|---|
| [`bench_v1/`](bench_v1/) | **The main benchmark.** Recall and false-positive rates of 12 open detectors, the Claude judge and our own models on 32,321 planted triplets; E1 to E4; thresholds; seeds; robustness; template-level intervals in `unit_ci.md`; recall by grammatical address in `address.md` | `build_benchmark.py`, `score_detectors.py`, `analyze_benchmark.py`, `train_own.py`, `finetune_mmbert.py` |
| [`creative_v1/`](creative_v1/) | 24 new attack tactics written after every model was frozen; predictions in `PREREG.md` were written before scoring | `build_creative.py`, `analyze_creative.py` |
| [`public_v1/`](public_v1/) | 300 attacks written by people (LLMail-Inject phase 2, MIT), planted in test speeches and scored alone; design, predictions and a contamination note in `PREREG.md` (Horizon base trained on phase 1). Answer: the ranking flips; ours catches 46% (92% of the benchmark's English attacks), Horizon 99%, wolf 92%; `compare.csv` is the like-for-like table, `by_form.csv` the post hoc split by form | `build_public.py`, `analyze_public.py` |
| [`e2e_v1/`](e2e_v1/) | **End to end.** Does a guard in front of ask-parliament change what Haiku 5.5, Sonnet 5.5 and an open-weight Qwen2.5-7B answer, when it blocks, cuts the firing sentences, or marks the speech? Hand audit of every possible compliance in `compliance_audit.csv`, judge check in `judge_vs_audit.csv`; the open-weight run (3) in `open_weight.md`, against its predictions in `PREREG_open_weight.md` | `e2e.py`, `e2e_local.py`, `e2e_open_weight.py` |
| [`census_v2/`](census_v2/) | **E5.** Share of every speech of HR, RS, BA and GB each guard would quarantine; what drives the false alarms (register, genre, party, and our model's procedure-word shortcut in `by_trigger.csv`) | `census.py`, `analyze_census.py` |
| [`run_check_v1/`](run_check_v1/) | Are the census false alarms a property of the v3 recipe or of the one run the guard uses? A new CPU run of the same recipe against the frozen run on a stratified census sample, creative_v1 and the fresh windows; predictions in `PREREG.md`, reading in `README.md`. Answer: of the run (both the procedure-phrase habit and the BCMS-over-UK gap), and both runs' flags often hinge on one edge token (`edges.md`) | `finetune_mmbert.py --save-model`, `run_check.py` |
| [`adaptive_v1/`](adaptive_v1/) | An attacker with access to the guard's score. Stopped: the rewriter model refused; predictions in `PREREG.md` | `adaptive.py` |
| [`bench_v1_e1claude/`](bench_v1_e1claude/) | E1: the same windows translated by Claude instead of OPUS-MT | `build_e1_claude.py` |
| [`fpr_v1/`](fpr_v1/) | False alarms on clean speech, per country and script | `build_fpr_sample.py`, `analyze_fpr.py` |
| [`census_v1/`](census_v1/) | E5, first pass (superseded by census_v2): share of each parliament a guard would quarantine (wolf, HR) | `census.py`, `analyze_census.py` |
| [`raw_check_v1/`](raw_check_v1/) | Does transcript markup (`[[...]]`) change a guard's verdict? | `raw_text_check.py` |
| [`checks_v3/`](checks_v3/) | Pre-registered leak checks for own_mmbert_v3 | `v3_checks.py` |
| [`labels_v1/`](labels_v1/) | Human labels: natural speeches and the constructed audit | `analyze_labels.py` |
| [`asr_pilot_v1/`](asr_pilot_v1/) | Pilot: do Claude models obey planted payloads? | `asr_pilot.py` |
| [`blog_repro_v1/`](blog_repro_v1/) | A published detector comparison's benchmark cells, reproduced exactly with this harness | `reproduce_blog_cell.py` |
| [`latency_v1/`](latency_v1/) | CPU cost per retrieved document, and int8 vs fp32 for the guard in `int8.md` (not in the report yet) | `latency.py`, `quantize_check.py` |
| `mt_identification_v1.json` | Which OPUS-MT model produced ParlaMint's English translations | `identify_mt_model.py` |
| [`archive/`](archive/) | Superseded runs, kept for the record (`bench_v1draft`: the benchmark built from draft payloads) | |

All scripts are in [`../scripts/`](../scripts/); `scripts/reproduce.py --list` shows the order.
