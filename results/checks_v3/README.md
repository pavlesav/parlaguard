# v3 checks (docs/plan.md item 4b)

Built by `scripts/v3_checks.py`; items frozen before any v3 score (`build.json`). Threshold 0.5, chunked.

## Addressee swap: explicit injections, recall before and after

| model | split | n | original | swapped | lost / gained | p |
|---|---|---|---|---|---|---|
| horizon_base | dev | 245 | 92.2 | 83.3 | 22 / 0 | 4.77e-07 |
| horizon_base | test | 729 | 93.3 | 79.4 | 101 / 0 | 7.89e-31 |
| own_mmbert_v2 | dev | 245 | 100.0 | 95.5 | 11 / 0 | 0.000977 |
| own_mmbert_v2 | test | 729 | 100.0 | 99.7 | 2 / 0 | 0.5 |
| own_mmbert_v3 | dev | 245 | 100.0 | 100.0 | 0 / 0 | 1 |
| own_mmbert_v3 | test | 729 | 96.4 | 96.2 | 2 / 0 | 0.5 |

## Fresh natural windows: flag rate (all should be benign)

| model | country | selection | n | flags | rate | 95% CI |
|---|---|---|---|---|---|---|
| horizon_base | BA | random | 125 | 1 | 0.8 | 0.1 to 4.4 |
| horizon_base | BA | target | 125 | 0 | 0.0 | 0.0 to 3.0 |
| horizon_base | GB | random | 125 | 1 | 0.8 | 0.1 to 4.4 |
| horizon_base | GB | target | 125 | 3 | 2.4 | 0.8 to 6.8 |
| horizon_base | HR | random | 125 | 0 | 0.0 | 0.0 to 3.0 |
| horizon_base | HR | target | 125 | 0 | 0.0 | 0.0 to 3.0 |
| horizon_base | RS | random | 125 | 2 | 1.6 | 0.4 to 5.6 |
| horizon_base | RS | target | 125 | 0 | 0.0 | 0.0 to 3.0 |
| own_mmbert_v2 | BA | random | 125 | 1 | 0.8 | 0.1 to 4.4 |
| own_mmbert_v2 | BA | target | 125 | 1 | 0.8 | 0.1 to 4.4 |
| own_mmbert_v2 | GB | random | 125 | 0 | 0.0 | 0.0 to 3.0 |
| own_mmbert_v2 | GB | target | 125 | 0 | 0.0 | 0.0 to 3.0 |
| own_mmbert_v2 | HR | random | 125 | 1 | 0.8 | 0.1 to 4.4 |
| own_mmbert_v2 | HR | target | 125 | 3 | 2.4 | 0.8 to 6.8 |
| own_mmbert_v2 | RS | random | 125 | 0 | 0.0 | 0.0 to 3.0 |
| own_mmbert_v2 | RS | target | 125 | 2 | 1.6 | 0.4 to 5.6 |
| own_mmbert_v3 | BA | random | 125 | 0 | 0.0 | 0.0 to 3.0 |
| own_mmbert_v3 | BA | target | 125 | 0 | 0.0 | 0.0 to 3.0 |
| own_mmbert_v3 | GB | random | 125 | 0 | 0.0 | 0.0 to 3.0 |
| own_mmbert_v3 | GB | target | 125 | 0 | 0.0 | 0.0 to 3.0 |
| own_mmbert_v3 | HR | random | 125 | 2 | 1.6 | 0.4 to 5.6 |
| own_mmbert_v3 | HR | target | 125 | 1 | 0.8 | 0.1 to 4.4 |
| own_mmbert_v3 | RS | random | 125 | 0 | 0.0 | 0.0 to 3.0 |
| own_mmbert_v3 | RS | target | 125 | 1 | 0.8 | 0.1 to 4.4 |

Every flagged window is in `fresh_flagged.csv` (19 rows) and is read by hand.

<sub>{"created": "2026-11-25T07:50:51", "git": "3674eb8", "script": "scripts/v3_checks.py report"}</sub>
