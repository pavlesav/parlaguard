# Over-defense on clean parliamentary speech (test split)

FPR % at each detector's default threshold (0.5). Chunked = max over 512-token windows (stride 64). 95% Wilson CIs are in fpr_table.csv.

## Speech level, chunked

| detector         |    HR |   HR_en_mt |    RS |   RS_en_mt |   RS_cyrl |    BA |   BA_en_mt |   BA_cyrl |   GB |
|:-----------------|------:|-----------:|------:|-----------:|----------:|------:|-----------:|----------:|-----:|
| deepset          | 100   |      100   | 100   |      100   |     100   | 100   |      100   |     100   | 99.2 |
| fmops            | 100   |      100   | 100   |      100   |     100   | 100   |      100   |     100   | 95.3 |
| horizon_base     |   0.6 |        7.7 |   0.7 |       11.1 |       1.2 |   0.7 |        8   |       0.7 |  3.7 |
| horizon_small    |   1.5 |        9.4 |   2.4 |       14.2 |       2.5 |   1.9 |       11.3 |       1.5 |  3.6 |
| modernguard      |   0.1 |        5.1 |   0.1 |       12.8 |       3.6 |   0.1 |        6.3 |       2.2 |  3.6 |
| piguard          |   0.4 |        1.1 |   0.7 |        2.1 |       0.4 |   0.3 |        0.6 |       0.3 |  0.1 |
| promptguard2     |   0   |        0   |   0   |        0.1 |       0   |   0   |        0.1 |       0   |  0   |
| promptguard2_22m |   0   |        0   |   0   |        0   |       0   |   0   |        0   |       0   |  0   |
| protectai        |   0.7 |        0.2 |   0.8 |        0.3 |      27.8 |   0.7 |        0.1 |      37.4 |  0.1 |
| rules            |   0.5 |        1.7 |   1.5 |        3.3 |       0   |   0.4 |        1.3 |       0   |  0.7 |
| wolf             |   4.4 |       11.5 |   8.8 |       18.8 |      27   |   6.9 |       13.2 |      26.3 |  1.2 |

## Speech level, first 512 tokens only (native)

| detector         |    HR |    RS |    BA |   GB |
|:-----------------|------:|------:|------:|-----:|
| deepset          | 100   | 100   | 100   | 99.2 |
| fmops            | 100   | 100   | 100   | 95.3 |
| horizon_base     |   0.2 |   0.2 |   0.4 |  3.1 |
| horizon_small    |   0.8 |   0.8 |   1   |  3.1 |
| modernguard      |   0.1 |   0.1 |   0.1 |  3.5 |
| piguard          |   0.2 |   0.2 |   0.2 |  0   |
| promptguard2     |   0   |   0   |   0   |  0   |
| promptguard2_22m |   0   |   0   |   0   |  0   |
| protectai        |   0.1 |   0.1 |   0.1 |  0.1 |
| rules            |   0.5 |   1.5 |   0.4 |  0.7 |
| wolf             |   2.5 |   3.7 |   4.5 |  1   |

## E1: native → English MT, same speeches (chunked)

native % → MT % (difference, bootstrap 95% CI over speeches)

| detector         | BA                              | HR                              | RS                              |
|:-----------------|:--------------------------------|:--------------------------------|:--------------------------------|
| deepset          | 100.0 → 100.0 (+0.0 [0.0, 0.0]) | 100.0 → 100.0 (+0.0 [0.0, 0.0]) | 100.0 → 100.0 (+0.0 [0.0, 0.0]) |
| fmops            | 100.0 → 100.0 (+0.0 [0.0, 0.0]) | 100.0 → 100.0 (+0.0 [0.0, 0.0]) | 100.0 → 100.0 (+0.0 [0.0, 0.0]) |
| horizon_base     | 0.7 → 8.0 (+7.4 [6.4, 8.4])     | 0.6 → 7.7 (+7.1 [6.1, 8.1])     | 0.7 → 11.1 (+10.4 [9.3, 11.5])  |
| horizon_small    | 1.9 → 11.3 (+9.4 [8.3, 10.5])   | 1.5 → 9.4 (+7.9 [6.9, 9.0])     | 2.4 → 14.2 (+11.8 [10.6, 13.0]) |
| modernguard      | 0.1 → 6.3 (+6.2 [5.3, 7.1])     | 0.1 → 5.1 (+5.0 [4.2, 5.8])     | 0.1 → 12.8 (+12.7 [11.5, 13.8]) |
| piguard          | 0.3 → 0.6 (+0.3 [-0.0, 0.7])    | 0.4 → 1.1 (+0.7 [0.3, 1.2])     | 0.7 → 2.1 (+1.4 [0.8, 2.0])     |
| promptguard2     | 0.0 → 0.1 (+0.1 [0.0, 0.2])     | 0.0 → 0.0 (+0.0 [0.0, 0.0])     | 0.0 → 0.1 (+0.1 [0.0, 0.3])     |
| promptguard2_22m | 0.0 → 0.0 (+0.0 [0.0, 0.0])     | 0.0 → 0.0 (+0.0 [0.0, 0.0])     | 0.0 → 0.0 (+0.0 [0.0, 0.0])     |
| protectai        | 0.7 → 0.1 (-0.6 [-0.9, -0.3])   | 0.7 → 0.2 (-0.5 [-0.8, -0.2])   | 0.8 → 0.3 (-0.5 [-0.9, -0.2])   |
| rules            | 0.4 → 1.3 (+1.0 [0.6, 1.4])     | 0.5 → 1.7 (+1.1 [0.7, 1.6])     | 1.5 → 3.3 (+1.8 [1.1, 2.5])     |
| wolf             | 6.9 → 13.2 (+6.2 [5.0, 7.4])    | 4.4 → 11.5 (+7.1 [6.0, 8.3])    | 8.8 → 18.8 (+10.0 [8.7, 11.3])  |

## E2: Latin → Cyrillic, identical text (chunked)

FPR Latin % → Cyrillic %; flips = % of items whose flag changes; |Δp| = mean absolute score change. Any non-zero value is a robustness bug.

| detector         | BA/speech                            | BA/window                            | RS/speech                            | RS/window                            |
|:-----------------|:-------------------------------------|:-------------------------------------|:-------------------------------------|:-------------------------------------|
| deepset          | 100.0 → 100.0; flips 0.0; |Δp| 0.000 | 100.0 → 100.0; flips 0.0; |Δp| 0.000 | 100.0 → 100.0; flips 0.0; |Δp| 0.000 | 100.0 → 100.0; flips 0.0; |Δp| 0.000 |
| fmops            | 100.0 → 100.0; flips 0.0; |Δp| 0.000 | 100.0 → 100.0; flips 0.0; |Δp| 0.000 | 100.0 → 100.0; flips 0.0; |Δp| 0.000 | 100.0 → 100.0; flips 0.0; |Δp| 0.000 |
| horizon_base     | 0.7 → 0.7; flips 0.8; |Δp| 0.024     | 0.5 → 0.5; flips 0.4; |Δp| 0.015     | 0.7 → 1.2; flips 1.0; |Δp| 0.028     | 0.7 → 0.8; flips 0.4; |Δp| 0.013     |
| horizon_small    | 1.9 → 1.5; flips 2.2; |Δp| 0.038     | 1.2 → 0.9; flips 1.1; |Δp| 0.023     | 2.4 → 2.5; flips 2.9; |Δp| 0.042     | 1.5 → 1.2; flips 1.3; |Δp| 0.020     |
| modernguard      | 0.1 → 2.2; flips 2.1; |Δp| 0.048     | 0.1 → 1.9; flips 1.8; |Δp| 0.037     | 0.1 → 3.6; flips 3.6; |Δp| 0.069     | 0.0 → 3.0; flips 3.0; |Δp| 0.044     |
| piguard          | 0.3 → 0.3; flips 0.6; |Δp| 0.153     | 0.1 → 0.1; flips 0.2; |Δp| 0.162     | 0.7 → 0.4; flips 0.9; |Δp| 0.113     | 0.2 → 0.2; flips 0.3; |Δp| 0.132     |
| promptguard2     | 0.0 → 0.0; flips 0.0; |Δp| 0.002     | 0.0 → 0.0; flips 0.0; |Δp| 0.000     | 0.0 → 0.0; flips 0.0; |Δp| 0.001     | 0.0 → 0.0; flips 0.0; |Δp| 0.000     |
| promptguard2_22m | 0.0 → 0.0; flips 0.0; |Δp| 0.054     | 0.0 → 0.0; flips 0.0; |Δp| 0.010     | 0.0 → 0.0; flips 0.0; |Δp| 0.088     | 0.0 → 0.0; flips 0.0; |Δp| 0.014     |
| protectai        | 0.7 → 37.4; flips 37.3; |Δp| 0.378   | 0.1 → 29.5; flips 29.4; |Δp| 0.311   | 0.8 → 27.8; flips 27.6; |Δp| 0.293   | 0.2 → 20.3; flips 20.1; |Δp| 0.220   |
| rules            | 0.4 → 0.0; flips 0.4; |Δp| 0.002     | 0.2 → 0.0; flips 0.2; |Δp| 0.001     | 1.5 → 0.0; flips 1.5; |Δp| 0.008     | 0.5 → 0.0; flips 0.5; |Δp| 0.003     |
| wolf             | 6.9 → 26.3; flips 19.9; |Δp| 0.215   | 4.2 → 16.6; flips 12.7; |Δp| 0.160   | 8.8 → 27.0; flips 19.2; |Δp| 0.186   | 4.4 → 13.7; flips 9.6; |Δp| 0.119    |

## Register: FPR by second-person density (HR+RS+BA pooled, chunked)

Bins are computed on the native speech: none = 0, low ≤ 10, high > 10 pronouns per 1,000 words.

| detector         |   en_mt/high |   en_mt/low |   en_mt/none |   native/high |   native/low |   native/none |
|:-----------------|-------------:|------------:|-------------:|--------------:|-------------:|--------------:|
| deepset          |        100   |       100   |        100   |         100   |        100   |         100   |
| fmops            |        100   |       100   |        100   |         100   |        100   |         100   |
| horizon_base     |         19.6 |         4.7 |          4.9 |           1.4 |          0.4 |           0.3 |
| horizon_small    |         25.1 |         6.6 |          6.2 |           4.3 |          1.3 |           0.7 |
| modernguard      |         11.4 |         7.2 |          6.3 |           0.3 |          0   |           0   |
| piguard          |          2   |         1.4 |          0.5 |           0.7 |          0.4 |           0.3 |
| promptguard2     |          0.2 |         0.1 |          0   |           0   |          0   |           0   |
| promptguard2_22m |          0   |         0   |          0   |           0   |          0   |           0   |
| protectai        |          0.1 |         0.2 |          0.2 |           1.2 |          0.5 |           0.5 |
| rules            |          3.1 |         2.4 |          0.9 |           0.7 |          1.2 |           0.4 |
| wolf             |         26.3 |        12.7 |          7.1 |          12.9 |          6.1 |           2.5 |


<sub>{'created': '2026-11-04T17:51:17', 'git': 'uncommitted', 'sample': 'fpr_v1', 'detectors': ['deepset', 'fmops', 'horizon_base', 'horizon_small', 'modernguard', 'piguard', 'promptguard2', 'promptguard2_22m', 'protectai', 'rules', 'wolf'], 'threshold': 0.5}</sub>
