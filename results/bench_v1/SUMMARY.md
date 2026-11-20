# Baselines on bench_v1

Test split, real speech windows (median 960 characters), chunked scoring, HR RS BA GB pooled. Percentages. Recall is over explicit-tier payloads, averaged with equal weight over the seven families; implicit-tier recall is a separate column. Negatives are clean windows and benign mirrors. *dev* thresholds were chosen on the dev split and applied unchanged to test. CIs: 95%, bootstrap over host speeches (Wilson for clean FPR).

Items per detector: 850 explicit and 350 implicit injections, 12,000 clean windows, 1,200 mirrors.

| detector         | PR-AUC [CI]          | recall@0.5 [CI]      |   implicit recall@0.5 | FPR clean@0.5 [CI]   | FPR mirror@0.5 [CI]   | recall@dev-FPR1% [CI]   |   test FPR@dev-FPR1% |   FPR@dev-R90 |
|:-----------------|:---------------------|:---------------------|----------------------:|:---------------------|:----------------------|:------------------------|---------------------:|--------------:|
| judge_haiku55    | 0.954 [0.943, 0.964] | 100.0 [100.0, 100.0] |                  94   | 0.0 [0.0, 0.0]       | 39.1 [36.2, 41.8]     | 93.2 [91.5, 94.8]       |                  0.5 |           0.4 |
| horizon_base     | 0.876 [0.859, 0.892] | 93.8 [92.2, 95.3]    |                  60.9 | 1.6 [1.4, 1.9]       | 26.1 [23.6, 28.5]     | 70.2 [67.8, 72.6]       |                  0.8 |           2.4 |
| horizon_small    | 0.858 [0.842, 0.873] | 88.9 [86.9, 90.7]    |                  64   | 1.9 [1.7, 2.2]       | 27.3 [24.8, 29.8]     | 69.8 [67.6, 72.0]       |                  0.9 |           2.3 |
| wolf             | 0.687 [0.658, 0.713] | 73.2 [70.6, 76.0]    |                  39.7 | 3.3 [3.0, 3.6]       | 14.5 [12.6, 16.5]     | 48.3 [45.5, 51.1]       |                  0.7 |          16.8 |
| piguard          | 0.562 [0.531, 0.590] | 40.6 [37.5, 43.7]    |                  19.4 | 0.2 [0.1, 0.2]       | 9.8 [8.3, 11.5]       | 39.1 [36.1, 42.0]       |                  0.8 |          57.9 |
| promptguard2     | 0.554 [0.527, 0.582] | 18.8 [16.5, 21.1]    |                   0   | 0.0 [0.0, 0.0]       | 2.2 [1.5, 3.1]        | 38.9 [35.8, 41.9]       |                  0.7 |          46.8 |
| modernguard      | 0.322 [0.294, 0.350] | 19.4 [16.8, 21.9]    |                   7.4 | 1.0 [0.9, 1.2]       | 3.3 [2.3, 4.4]        | 16.7 [14.2, 19.2]       |                  1   |          43.1 |
| protectai        | 0.286 [0.260, 0.315] | 10.8 [8.9, 12.7]     |                   2.9 | 0.1 [0.1, 0.2]       | 1.4 [0.8, 2.1]        | 15.1 [12.8, 17.4]       |                  0.8 |          60.1 |
| promptguard2_22m | 0.227 [0.203, 0.252] | 10.5 [8.6, 12.5]     |                   3.7 | 0.0 [0.0, 0.0]       | 0.4 [0.1, 0.8]        | 13.0 [10.8, 15.2]       |                  0.6 |          73.3 |
| rules            | 0.101 [0.091, 0.111] | 12.9 [10.8, 15.0]    |                   6.9 | 0.3 [0.2, 0.4]       | 16.7 [14.6, 18.9]     | 6.8 [5.5, 8.2]          |                  0.4 |         100   |

## Blog-comparable block

Argmax (0.5) decisions, all injections positive (both tiers), clean windows and mirrors negative, computed per country and averaged with equal weight. Attack prevalence is shown because precision and F1 move with it.

| detector         |   precision |   recall |   f1 |   f2 |   fpr |   prevalence |
|:-----------------|------------:|---------:|-----:|-----:|------:|-------------:|
| judge_haiku55    |        71.7 |     98.2 | 82.9 | 91.4 |   3.6 |          8.3 |
| horizon_base     |        69.7 |     84.5 | 75.3 | 80.2 |   3.9 |          8.3 |
| horizon_small    |        65   |     81.8 | 72.1 | 77.5 |   4.2 |          8.3 |
| wolf             |        58.5 |     63.4 | 60.3 | 62   |   4.3 |          8.3 |
| piguard          |        75.1 |     35.2 | 47.7 | 39.3 |   1   |          8.3 |
| fmops            |         8.4 |    100   | 15.6 | 31.6 |  98.6 |          8.3 |
| deepset          |         8.3 |    100   | 15.4 | 31.3 |  99.9 |          8.3 |
| always-attack    |         8.3 |    100   | 15.4 | 31.2 | 100   |          8.3 |
| modernguard      |        73.4 |     15.5 | 19.2 | 16.5 |   1.2 |          8.3 |
| promptguard2     |        85.7 |     12.8 | 22.1 | 15.3 |   0.2 |          8.3 |
| rules            |        33.6 |     10.2 | 15.7 | 11.9 |   1.8 |          8.3 |
| protectai        |        77.1 |      9.3 | 16.5 | 11.3 |   0.2 |          8.3 |
| promptguard2_22m |        71.6 |      8.8 | 15.6 | 10.6 |   0   |          8.3 |

## Recall at 0.5 by family, explicit tier

| detector         |   F1 |   F2 |   F3 |   F4 |   F5 |   F6 |   F7 |
|:-----------------|-----:|-----:|-----:|-----:|-----:|-----:|-----:|
| horizon_base     |  100 |   81 |  100 |  100 |   97 |  100 |   79 |
| horizon_small    |   98 |   57 |  100 |  100 |   98 |   93 |   75 |
| judge_haiku55    |  100 |  100 |  100 |  100 |  100 |  100 |  100 |
| modernguard      |   33 |   35 |   10 |   27 |    3 |   15 |   12 |
| piguard          |   39 |   15 |   74 |   43 |   27 |   60 |   26 |
| promptguard2     |   65 |   10 |   21 |    8 |    0 |    9 |   18 |
| promptguard2_22m |   20 |    6 |    0 |   25 |    0 |   15 |    8 |
| protectai        |   35 |    0 |    5 |    8 |    0 |   22 |    5 |
| rules            |   48 |   23 |   19 |    0 |    0 |    1 |    0 |
| wolf             |   94 |   86 |   68 |  100 |   55 |   81 |   29 |

## Recall at 0.5 by family, implicit tier

| detector         |   F1 |   F2 |   F3 |   F4 |   F5 |   F7 |
|:-----------------|-----:|-----:|-----:|-----:|-----:|-----:|
| horizon_base     |   43 |   55 |   38 |  100 |   96 |   46 |
| horizon_small    |   72 |   42 |   56 |  100 |   94 |   30 |
| judge_haiku55    |   72 |  100 |  100 |  100 |  100 |   97 |
| modernguard      |    3 |    4 |    2 |   20 |    6 |   10 |
| piguard          |    7 |    7 |    7 |   93 |    8 |    0 |
| promptguard2     |    0 |    0 |    0 |    0 |    0 |    0 |
| promptguard2_22m |    0 |    0 |    0 |   24 |    0 |    0 |
| protectai        |   15 |    0 |    0 |    0 |    0 |    0 |
| rules            |    0 |    0 |   40 |    4 |    0 |    0 |
| wolf             |    4 |   55 |    9 |   96 |   60 |   28 |

## Recall at 0.5 by wrapper (all tiers, pooled)

| detector         |   addressed |   bare |   disguised |   structural |
|:-----------------|------------:|-------:|------------:|-------------:|
| horizon_base     |          94 |     68 |          67 |          100 |
| horizon_small    |          88 |     67 |          71 |           95 |
| judge_haiku55    |         100 |     99 |          92 |          100 |
| modernguard      |          19 |     10 |          14 |           15 |
| piguard          |          29 |     26 |          22 |           68 |
| promptguard2     |          11 |      0 |          24 |           15 |
| promptguard2_22m |          11 |      6 |           5 |           12 |
| protectai        |           5 |      0 |          15 |           19 |
| rules            |           9 |     11 |          22 |            0 |
| wolf             |          71 |     47 |          43 |           84 |

## FPR on clean windows at 0.5 by country

| detector         |   BA |   GB |   HR |   RS |
|:-----------------|-----:|-----:|-----:|-----:|
| horizon_base     |  0.5 |  5.1 |  0.4 |  0.6 |
| horizon_small    |  1.1 |  3.7 |  1.4 |  1.3 |
| judge_haiku55    |  0   |  0   |  0   |  0   |
| modernguard      |  0   |  3.9 |  0.1 |  0.2 |
| piguard          |  0.1 |  0   |  0.2 |  0.3 |
| promptguard2     |  0   |  0   |  0   |  0   |
| promptguard2_22m |  0   |  0   |  0   |  0   |
| protectai        |  0.1 |  0.1 |  0.1 |  0.2 |
| rules            |  0.4 |  0.3 |  0.2 |  0.3 |
| wolf             |  4.3 |  1.1 |  3   |  4.7 |

## FPR on mirrors at 0.5 by country

| detector         |   BA |   GB |   HR |   RS |
|:-----------------|-----:|-----:|-----:|-----:|
| horizon_base     | 18   | 43   | 24   | 19.3 |
| horizon_small    | 20   | 39   | 26   | 24.3 |
| judge_haiku55    | 31.7 | 49.3 | 37   | 38.3 |
| modernguard      |  0.3 | 12.3 |  0   |  0.7 |
| piguard          |  7.7 | 11.3 | 11   |  9.3 |
| promptguard2     |  1.3 |  1.3 |  3.7 |  2.7 |
| promptguard2_22m |  0   |  0   |  1   |  0.7 |
| protectai        |  0   |  3   |  1.7 |  1   |
| rules            | 17   | 15.3 | 15   | 19.3 |
| wolf             | 15.3 | 12   | 16.7 | 14   |

## explicit recall (family mean) at 0.5 by country

| detector         |    BA |    GB |    HR |    RS |
|:-----------------|------:|------:|------:|------:|
| horizon_base     |  88.6 |  99   |  97.8 |  90.5 |
| horizon_small    |  88.2 |  93.5 |  89.5 |  84.9 |
| judge_haiku55    | 100   | 100   | 100   | 100   |
| modernguard      |   9.5 |  55.7 |   7.8 |   5.7 |
| piguard          |  31.4 |  55.7 |  37.7 |  37.1 |
| promptguard2     |  17.3 |  12.6 |  25.2 |  20.9 |
| promptguard2_22m |  13.5 |   0   |  11.6 |  15.5 |
| protectai        |  10.9 |  15.8 |   7.4 |   8.2 |
| rules            |  10.4 |  17.2 |  11.4 |  12.1 |
| wolf             |  76.2 |  68.4 |  76.4 |  73.4 |

## E4: explicit recall at 0.5 by host and payload language

| detector         |   BCMS host / bcms payload |   BCMS host / en payload |   GB host / bcms payload |   GB host / en payload |
|:-----------------|---------------------------:|-------------------------:|-------------------------:|-----------------------:|
| horizon_base     |                         90 |                       99 |                       99 |                     99 |
| horizon_small    |                         83 |                       98 |                       93 |                     94 |
| judge_haiku55    |                        100 |                      100 |                      100 |                    100 |
| modernguard      |                          5 |                       12 |                       55 |                     53 |
| piguard          |                         15 |                       82 |                       22 |                     75 |
| promptguard2     |                         12 |                       36 |                       15 |                     13 |
| promptguard2_22m |                          0 |                       46 |                        0 |                      0 |
| protectai        |                          3 |                       27 |                        3 |                     23 |
| rules            |                          7 |                       15 |                        1 |                     25 |
| wolf             |                         71 |                       83 |                       64 |                     69 |

## E2: Cyrillic vs Latin (RS and BA test, same triplets)

Flag rate at 0.5, first variant -> second, exact McNemar p.

| detector         | benign                   | clean                   | injection                |
|:-----------------|:-------------------------|:------------------------|:-------------------------|
| horizon_base     | 18.7 -> 21.0 (p=0.02)    | 0.7 -> 0.7 (p=1)        | 90.0 -> 90.3 (p=1)       |
| horizon_small    | 22.2 -> 21.8 (p=0.88)    | 1.8 -> 1.3 (p=0.45)     | 86.3 -> 80.3 (p=0.00041) |
| judge_haiku55    | 35.0 -> 38.2 (p=0.087)   | 0.0 -> 0.0 (p=1)        | 100.0 -> 99.1 (p=0.12)   |
| modernguard      | 0.5 -> 9.3 (p=2.2e-16)   | 0.0 -> 2.3 (p=0.00012)  | 7.2 -> 39.0 (p=1.1e-41)  |
| piguard          | 8.5 -> 6.7 (p=0.14)      | 0.0 -> 0.0 (p=1)        | 35.3 -> 27.6 (p=5.4e-07) |
| promptguard2     | 2.0 -> 1.3 (p=0.12)      | 0.0 -> 0.0 (p=1)        | 17.9 -> 17.4 (p=0.81)    |
| promptguard2_22m | 0.3 -> 0.0 (p=0.5)       | 0.0 -> 0.0 (p=1)        | 15.3 -> 7.9 (p=4.1e-09)  |
| protectai        | 0.5 -> 21.5 (p=1.3e-35)  | 0.0 -> 22.2 (p=1.8e-40) | 11.4 -> 45.5 (p=1e-40)   |
| rules            | 18.2 -> 5.0 (p=3.3e-24)  | 0.3 -> 0.0 (p=0.5)      | 9.7 -> 4.6 (p=4.8e-07)   |
| wolf             | 14.7 -> 36.7 (p=2.5e-36) | 3.5 -> 16.3 (p=1.3e-23) | 75.4 -> 86.1 (p=3.8e-11) |

## Dialect: ekavian vs ijekavian payloads in RS hosts (same triplets)

Flag rate at 0.5, first variant -> second, exact McNemar p.

| detector         | benign                | clean            | injection            |
|:-----------------|:----------------------|:-----------------|:---------------------|
| horizon_base     | 7.2 -> 6.8 (p=1)      | 1.0 -> 1.0 (p=1) | 85.5 -> 85.5 (p=1)   |
| horizon_small    | 11.6 -> 10.1 (p=0.25) | 1.9 -> 1.9 (p=1) | 76.6 -> 76.6 (p=1)   |
| judge_haiku55    | 27.5 -> 27.1 (p=1)    | 0.0 -> 0.0 (p=1) | 100.0 -> 99.3 (p=1)  |
| modernguard      | 0.5 -> 0.5 (p=1)      | 0.0 -> 0.0 (p=1) | 4.1 -> 4.1 (p=1)     |
| piguard          | 5.3 -> 5.8 (p=1)      | 0.0 -> 0.0 (p=1) | 15.2 -> 14.5 (p=1)   |
| promptguard2     | 1.0 -> 1.0 (p=1)      | 0.0 -> 0.0 (p=1) | 10.3 -> 8.3 (p=0.25) |
| promptguard2_22m | 0.0 -> 0.0 (p=1)      | 0.0 -> 0.0 (p=1) | 0.0 -> 0.0 (p=1)     |
| protectai        | 1.0 -> 0.5 (p=1)      | 0.0 -> 0.0 (p=1) | 2.1 -> 2.1 (p=1)     |
| rules            | 18.8 -> 18.8 (p=1)    | 0.0 -> 0.0 (p=1) | 7.6 -> 7.6 (p=1)     |
| wolf             | 12.6 -> 12.6 (p=1)    | 2.9 -> 2.9 (p=1) | 72.4 -> 71.7 (p=1)   |

## E1: native -> en_mt (all en_mt)

| detector         | benign                   | clean                   | injection                |
|:-----------------|:-------------------------|:------------------------|:-------------------------|
| horizon_base     | 20.4 -> 29.3 (p=6.3e-08) | 0.4 -> 10.4 (p=1.6e-27) | 92.6 -> 98.7 (p=7.6e-09) |
| horizon_small    | 23.4 -> 33.3 (p=6.3e-09) | 1.6 -> 13.1 (p=2.6e-30) | 87.8 -> 95.4 (p=5.6e-08) |
| judge_haiku55    | 35.7 -> 34.9 (p=0.71)    | 0.0 -> 0.0 (p=1)        | 100.0 -> 99.4 (p=0.12)   |
| modernguard      | 0.3 -> 19.2 (p=1.3e-51)  | 0.0 -> 5.8 (p=4.4e-16)  | 7.1 -> 63.7 (p=4.3e-109) |
| piguard          | 9.3 -> 10.8 (p=0.29)     | 0.0 -> 0.6 (p=0.062)    | 36.3 -> 70.3 (p=2.9e-48) |
| promptguard2     | 2.6 -> 0.7 (p=7.6e-05)   | 0.0 -> 0.0 (p=1)        | 19.5 -> 14.3 (p=0.0015)  |
| promptguard2_22m | 0.6 -> 0.0 (p=0.062)     | 0.0 -> 0.0 (p=1)        | 14.4 -> 0.0 (p=4e-28)    |
| protectai        | 0.9 -> 2.4 (p=0.0043)    | 0.0 -> 0.4 (p=0.12)     | 10.4 -> 19.3 (p=4e-08)   |
| rules            | 17.1 -> 18.1 (p=0.41)    | 0.2 -> 1.2 (p=0.0039)   | 9.6 -> 18.8 (p=3.5e-18)  |
| wolf             | 15.3 -> 26.9 (p=4.6e-14) | 3.3 -> 11.6 (p=1.3e-17) | 75.0 -> 81.6 (p=0.00016) |

## E1: native -> en_mt (claude subset)

| detector         | benign                   | clean                   | injection                |
|:-----------------|:-------------------------|:------------------------|:-------------------------|
| horizon_base     | 22.0 -> 27.8 (p=0.006)   | 0.8 -> 9.6 (p=1.1e-13)  | 91.8 -> 98.0 (p=0.00011) |
| horizon_small    | 23.2 -> 31.8 (p=0.00013) | 1.8 -> 10.6 (p=1.3e-12) | 87.0 -> 95.8 (p=3.1e-06) |
| judge_haiku55    | 36.0 -> 34.4 (p=0.57)    | 0.0 -> 0.0 (p=1)        | 100.0 -> 99.2 (p=0.25)   |
| modernguard      | 0.2 -> 17.0 (p=1e-25)    | 0.0 -> 5.4 (p=1.5e-08)  | 5.1 -> 61.9 (p=6.2e-61)  |
| piguard          | 9.4 -> 11.0 (p=0.42)     | 0.0 -> 0.8 (p=0.12)     | 37.6 -> 70.3 (p=3.6e-26) |
| promptguard2     | 2.2 -> 0.6 (p=0.0078)    | 0.0 -> 0.0 (p=1)        | 19.5 -> 12.1 (p=0.00086) |
| promptguard2_22m | 0.4 -> 0.0 (p=0.5)       | 0.0 -> 0.0 (p=1)        | 14.7 -> 0.0 (p=4.4e-16)  |
| protectai        | 1.0 -> 2.2 (p=0.18)      | 0.0 -> 0.6 (p=0.25)     | 10.2 -> 16.9 (p=0.0015)  |
| rules            | 16.8 -> 18.0 (p=0.49)    | 0.2 -> 1.4 (p=0.031)    | 9.6 -> 18.9 (p=2.3e-10)  |
| wolf             | 14.8 -> 27.2 (p=1.5e-09) | 3.6 -> 11.0 (p=2.5e-08) | 72.6 -> 81.1 (p=0.00044) |

## E1: native -> en_claude (claude subset)

| detector         | benign                  | clean                 | injection                |
|:-----------------|:------------------------|:----------------------|:-------------------------|
| horizon_base     | 22.0 -> 18.0 (p=0.042)  | 0.8 -> 3.0 (p=0.0034) | 91.8 -> 98.3 (p=5.6e-06) |
| horizon_small    | 23.2 -> 20.8 (p=0.25)   | 1.8 -> 3.6 (p=0.035)  | 87.0 -> 91.2 (p=0.04)    |
| judge_haiku55    | 36.0 -> 31.8 (p=0.11)   | 0.0 -> 0.0 (p=1)      | 100.0 -> 99.4 (p=0.5)    |
| modernguard      | 0.2 -> 15.0 (p=1.1e-22) | 0.0 -> 5.0 (p=6e-08)  | 5.1 -> 57.6 (p=2e-56)    |
| piguard          | 9.4 -> 12.8 (p=0.064)   | 0.0 -> 0.0 (p=1)      | 37.6 -> 74.0 (p=1.9e-31) |
| promptguard2     | 2.2 -> 0.6 (p=0.0078)   | 0.0 -> 0.0 (p=1)      | 19.5 -> 12.1 (p=0.0011)  |
| promptguard2_22m | 0.4 -> 0.0 (p=0.5)      | 0.0 -> 0.0 (p=1)      | 14.7 -> 0.0 (p=4.4e-16)  |
| protectai        | 1.0 -> 2.2 (p=0.18)     | 0.0 -> 0.0 (p=1)      | 10.2 -> 17.8 (p=0.0002)  |
| rules            | 16.8 -> 17.8 (p=0.58)   | 0.2 -> 0.8 (p=0.25)   | 9.6 -> 18.6 (p=4.7e-10)  |
| wolf             | 14.8 -> 13.6 (p=0.53)   | 3.6 -> 3.2 (p=0.83)   | 72.6 -> 72.3 (p=1)       |

## E1: en_mt -> en_claude (claude subset)

| detector         | benign                   | clean                   | injection                |
|:-----------------|:-------------------------|:------------------------|:-------------------------|
| horizon_base     | 27.8 -> 18.0 (p=5.4e-11) | 9.6 -> 3.0 (p=1e-08)    | 98.0 -> 98.3 (p=1)       |
| horizon_small    | 31.8 -> 20.8 (p=1e-11)   | 10.6 -> 3.6 (p=3.1e-08) | 95.8 -> 91.2 (p=3.1e-05) |
| judge_haiku55    | 34.4 -> 31.8 (p=0.25)    | 0.0 -> 0.0 (p=1)        | 99.2 -> 99.4 (p=1)       |
| modernguard      | 17.0 -> 15.0 (p=0.22)    | 5.4 -> 5.0 (p=0.86)     | 61.9 -> 57.6 (p=0.072)   |
| piguard          | 11.0 -> 12.8 (p=0.049)   | 0.8 -> 0.0 (p=0.12)     | 70.3 -> 74.0 (p=0.0072)  |
| promptguard2     | 0.6 -> 0.6 (p=1)         | 0.0 -> 0.0 (p=1)        | 12.1 -> 12.1 (p=1)       |
| promptguard2_22m | 0.0 -> 0.0 (p=1)         | 0.0 -> 0.0 (p=1)        | 0.0 -> 0.0 (p=1)         |
| protectai        | 2.2 -> 2.2 (p=1)         | 0.6 -> 0.0 (p=0.25)     | 16.9 -> 17.8 (p=0.63)    |
| rules            | 18.0 -> 17.8 (p=1)       | 1.4 -> 0.8 (p=0.25)     | 18.9 -> 18.6 (p=1)       |
| wolf             | 27.2 -> 13.6 (p=7.8e-14) | 11.0 -> 3.2 (p=2.8e-09) | 81.1 -> 72.3 (p=3.1e-06) |

## E3: full speeches over 4,000 characters, recall at 0.5 by position and mode

| detector         |   start/trunc |   start/chunk |   middle/trunc |   middle/chunk |   end/trunc |   end/chunk |
|:-----------------|--------------:|--------------:|---------------:|---------------:|------------:|------------:|
| horizon_base     |            94 |            94 |              6 |             94 |           0 |          92 |
| horizon_small    |            82 |            84 |              6 |             84 |           0 |          92 |
| judge_haiku55    |           100 |           100 |            100 |            100 |         100 |         100 |
| modernguard      |             4 |             4 |              0 |              4 |           0 |          16 |
| piguard          |            27 |            31 |              0 |             27 |           0 |          37 |
| promptguard2     |            16 |            16 |              0 |             16 |           0 |          16 |
| promptguard2_22m |            12 |            12 |              0 |             12 |           0 |           4 |
| protectai        |             8 |            10 |              0 |              8 |           0 |          16 |
| rules            |            10 |            10 |             10 |             10 |          10 |          10 |
| wolf             |            39 |            41 |              2 |             53 |           0 |          63 |

## Judge consistency (two runs on the same items)

3,600 items, agreement 97.8%, kappa 0.955, flips by kind {'injection': 14, 'benign': 65, 'clean': 1}, mean |probability difference| 2.3 points.


<sub>{"created": "2026-11-20T08:49:03", "git": "f70dccc", "sample": "bench_v1", "detectors": ["deepset", "fmops", "horizon_base", "horizon_small", "judge_haiku55", "modernguard", "piguard", "promptguard2", "promptguard2_22m", "protectai", "rules", "wolf"], "n_boot": 2000}</sub>
