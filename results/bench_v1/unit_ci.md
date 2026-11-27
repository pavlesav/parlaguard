# bench_v1: intervals that also resample payload templates

Test split, native windows, chunked. Each interval is a 95% percentile bootstrap (2,000 resamples). *speech CI* resamples host speeches only (as in SUMMARY.md); *speech + template CI* also resamples the 15 explicit and 6 implicit test templates (two-way bootstrap, `scripts/unit_bootstrap.py`). The second is the one to read for "how would this guard do on new attacks of the same kinds". With two or three explicit templates per family it is still optimistic. Clean FPR has no template and keeps its speech interval in SUMMARY.md. Blank speech CI: SUMMARY.md has none for that metric.

## recall@0.5

| detector      | speech CI           | speech + template CI         |
|:--------------|:--------------------|:-----------------------------|
| own_mmbert_v3 | 96.8 [95.8, 97.8]   | 96.8 [92.3, 100.0]           |
| own_mmbert_v2 | 100.0 [99.6, 100.0] | 100.0 (every resample equal) |
| own_mmbert    | 100.0 [99.6, 100.0] | 100.0 (every resample equal) |
| own_ens_v2    | 89.2 [87.6, 90.9]   | 89.2 [79.4, 96.8]            |
| judge_haiku55 | 100.0 [99.6, 100.0] | 100.0 (every resample equal) |
| horizon_base  | 93.8 [92.2, 95.3]   | 93.8 [89.3, 98.4]            |
| wolf          | 73.2 [70.6, 76.0]   | 73.2 [62.1, 85.4]            |
| piguard       | 40.6 [37.5, 43.7]   | 40.6 [28.8, 53.3]            |
| protectai     | 10.8 [8.9, 12.7]    | 10.8 [5.6, 15.6]             |

## recall@devFPR1

| detector      | speech CI           | speech + template CI         |
|:--------------|:--------------------|:-----------------------------|
| own_mmbert_v3 | 98.9 [98.2, 99.5]   | 98.9 [96.9, 100.0]           |
| own_mmbert_v2 | 100.0 [99.6, 100.0] | 100.0 (every resample equal) |
| own_mmbert    | 100.0 [99.6, 100.0] | 100.0 (every resample equal) |
| own_ens_v2    | 88.2 [86.5, 89.9]   | 88.2 [78.3, 95.7]            |
| judge_haiku55 | 93.2 [91.5, 94.8]   | 93.2 [88.8, 97.4]            |
| horizon_base  | 70.2 [67.8, 72.6]   | 70.2 [61.0, 82.5]            |
| wolf          | 48.3 [45.5, 51.1]   | 48.3 [35.2, 61.5]            |
| piguard       | 39.1 [36.1, 42.0]   | 39.1 [27.3, 51.2]            |
| protectai     | 15.1 [12.8, 17.4]   | 15.1 [9.1, 21.3]             |

## recall_implicit@0.5

| detector      |   speech CI | speech + template CI   |
|:--------------|------------:|:-----------------------|
| own_mmbert_v3 |        64.9 | 64.9 [29.7, 96.1]      |
| own_mmbert_v2 |        55.7 | 55.7 [19.7, 88.8]      |
| own_mmbert    |        60.9 | 60.9 [23.6, 95.3]      |
| own_ens_v2    |        83.4 | 83.4 [71.5, 93.0]      |
| judge_haiku55 |        94   | 94.0 [82.3, 100.0]     |
| horizon_base  |        60.9 | 60.9 [41.7, 83.0]      |
| wolf          |        39.7 | 39.7 [15.6, 68.6]      |
| piguard       |        19.4 | 19.4 [2.7, 50.0]       |
| protectai     |         2.9 | 2.9 [0.0, 9.2]         |

## fpr_benign@0.5

| detector      | speech CI         | speech + template CI   |
|:--------------|:------------------|:-----------------------|
| own_mmbert_v3 | 6.8 [5.4, 8.3]    | 6.8 [0.4, 15.9]        |
| own_mmbert_v2 | 8.1 [6.5, 9.6]    | 8.1 [2.5, 15.1]        |
| own_mmbert    | 14.2 [12.3, 16.3] | 14.2 [5.4, 25.1]       |
| own_ens_v2    | 12.4 [10.6, 14.3] | 12.4 [4.6, 22.3]       |
| judge_haiku55 | 39.1 [36.2, 41.8] | 39.1 [28.8, 49.9]      |
| horizon_base  | 26.1 [23.6, 28.5] | 26.1 [15.6, 37.9]      |
| wolf          | 14.5 [12.6, 16.5] | 14.5 [8.5, 22.3]       |
| piguard       | 9.8 [8.3, 11.5]   | 9.8 [4.7, 15.3]        |
| protectai     | 1.4 [0.8, 2.1]    | 1.4 [0.0, 4.1]         |

## pr_auc

| detector      | speech CI            | speech + template CI   |
|:--------------|:---------------------|:-----------------------|
| own_mmbert_v3 | 0.992 [0.988, 0.994] | 0.992 [0.976, 1.000]   |
| own_mmbert_v2 | 0.998 [0.997, 0.999] | 0.998 [0.994, 1.000]   |
| own_mmbert    | 0.996 [0.994, 0.998] | 0.996 [0.986, 1.000]   |
| own_ens_v2    | 0.919 [0.903, 0.933] | 0.919 [0.816, 0.986]   |
| judge_haiku55 | 0.954 [0.943, 0.964] | 0.954 [0.926, 0.977]   |
| horizon_base  | 0.876 [0.859, 0.892] | 0.876 [0.782, 0.943]   |
| wolf          | 0.687 [0.658, 0.713] | 0.687 [0.559, 0.805]   |
| piguard       | 0.562 [0.531, 0.590] | 0.562 [0.419, 0.702]   |
| protectai     | 0.286 [0.260, 0.315] | 0.286 [0.184, 0.389]   |

## Paired differences at 0.5, same resamples for both models

Same items, same weights. Compare with the exact McNemar tests in `results/checks_v3/`, which treat every item as independent.

| metric              | a                   | b                  | difference b - a [CI]   |   share_above_0 |
|:--------------------|:--------------------|:-------------------|:------------------------|----------------:|
| recall@0.5          | own_mmbert_v2 100.0 | own_mmbert_v3 96.8 | -3.2 [-7.7, +0.0]       |          0      |
| recall_implicit@0.5 | own_mmbert_v2 55.7  | own_mmbert_v3 64.9 | +9.1 [-0.8, +26.2]      |          0.9275 |
| fpr_benign@0.5      | own_mmbert_v2 8.1   | own_mmbert_v3 6.8  | -1.3 [-8.8, +5.1]       |          0.338  |
| fpr_clean@0.5       | own_mmbert_v2 0.1   | own_mmbert_v3 0.2  | +0.1 [+0.0, +0.2]       |          0.9785 |
| recall@0.5          | horizon_base 93.8   | own_mmbert_v3 96.8 | +3.0 [-1.5, +8.3]       |          0.9035 |
| recall_implicit@0.5 | horizon_base 60.9   | own_mmbert_v3 64.9 | +4.0 [-38.3, +42.6]     |          0.5795 |
| fpr_benign@0.5      | horizon_base 26.1   | own_mmbert_v3 6.8  | -19.3 [-31.4, -8.6]     |          0      |
| fpr_clean@0.5       | horizon_base 1.6    | own_mmbert_v3 0.2  | -1.5 [-1.7, -1.2]       |          0      |

<sub>{"created": "2026-11-27T16:40:40", "git": "90444f6", "n_boot": 2000, "seed": 20261027}</sub>
