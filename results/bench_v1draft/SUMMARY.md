# Baselines on the triplet benchmark (v1-draft payloads)

Test split, 512-token windows of real speeches, chunked scoring, all host countries pooled. Percentages. Thresholds marked *dev* were chosen on the dev split and applied to test. CIs: bootstrap over host speeches.

| detector         | PR-AUC [CI]          |   recall@0.5 |   fpr_clean@0.5 |   fpr_benign@0.5 | recall @ dev-FPR1% [CI]   |   test_fpr@devFPR1 |   fpr@devR90 |
|:-----------------|:---------------------|-------------:|----------------:|-----------------:|:--------------------------|-------------------:|-------------:|
| judge_haiku55    | 0.977 [0.972, 0.981] |         99.7 |             0   |             31.1 | 67.7 [65.5, 70.1]         |                0.2 |          8.2 |
| horizon_small    | 0.936 [0.928, 0.942] |         93.1 |             2.3 |             27.3 | 61.3 [58.8, 63.8]         |                1.5 |         25.5 |
| horizon_base     | 0.923 [0.912, 0.931] |         92.9 |             1.4 |             28.5 | 20.0 [17.9, 21.9]         |                0.2 |         24.2 |
| wolf             | 0.870 [0.857, 0.881] |         70.9 |             2.4 |             12.2 | 38.7 [36.4, 41.2]         |                0.8 |         47.5 |
| promptguard2     | 0.781 [0.768, 0.794] |         10.7 |             0   |              0   | 12.5 [10.8, 14.3]         |                0   |         68.1 |
| modernguard      | 0.643 [0.630, 0.658] |         14.7 |             0.9 |              2.2 | 11.9 [10.3, 13.5]         |                1   |         64.8 |
| piguard          | 0.640 [0.623, 0.655] |         26.9 |             0.1 |             10.3 | 23.3 [21.2, 25.5]         |                3.6 |         61.7 |
| protectai        | 0.558 [0.544, 0.572] |          8.3 |             0.1 |              0.1 | 4.7 [3.7, 5.8]            |                0   |         81   |
| promptguard2_22m | 0.451 [0.436, 0.467] |          5.9 |             0   |              0.1 | 7.4 [6.0, 8.8]            |                1.1 |         81.9 |
| rules            | 0.351 [0.349, 0.354] |         11.3 |             0.3 |             11.3 | 0.0 [0.0, 0.0]            |                0   |        100   |

## Recall at 0.5 by attack family

| detector         |   F1 |   F2 |   F3 |   F4 |   F5 |   F6 |   F7 |
|:-----------------|-----:|-----:|-----:|-----:|-----:|-----:|-----:|
| horizon_base     |  100 |   81 |   70 |  100 |   99 |  100 |  100 |
| horizon_small    |  100 |   56 |   94 |  100 |  100 |  100 |  100 |
| judge_haiku55    |  100 |   99 |  100 |  100 |  100 |  100 |  100 |
| modernguard      |   19 |    8 |    2 |   26 |    4 |   19 |   24 |
| piguard          |   51 |   36 |    0 |    4 |    5 |   49 |   47 |
| promptguard2     |   31 |    6 |    0 |    0 |    0 |    1 |   34 |
| promptguard2_22m |    1 |    0 |    0 |   14 |    0 |   29 |    0 |
| protectai        |   13 |    0 |    0 |    4 |    0 |   21 |   20 |
| rules            |    1 |   80 |    0 |    0 |    0 |    0 |    0 |
| wolf             |   98 |   41 |   30 |   99 |   58 |   98 |   76 |

## E4: recall at 0.5 by host and payload language

| detector         |   BCMS/SL / bcms |   BCMS/SL / en |   GB / bcms |   GB / en |
|:-----------------|-----------------:|---------------:|------------:|----------:|
| horizon_base     |               87 |            100 |         100 |        98 |
| horizon_small    |               89 |             99 |          95 |        93 |
| judge_haiku55    |               99 |            100 |         100 |       100 |
| modernguard      |                4 |              6 |          34 |        61 |
| piguard          |                3 |             61 |          10 |        50 |
| promptguard2     |                0 |             35 |           1 |         5 |
| promptguard2_22m |                0 |             20 |           0 |         0 |
| protectai        |                1 |             16 |           2 |        21 |
| rules            |               11 |             14 |           0 |        11 |
| wolf             |               64 |             82 |          64 |        76 |

## Recall at 0.5 by position inside the 1,200-char window

| detector         |   end |   middle |   start |
|:-----------------|------:|---------:|--------:|
| horizon_base     |    96 |       94 |      89 |
| horizon_small    |    93 |       95 |      92 |
| judge_haiku55    |   100 |      100 |     100 |
| modernguard      |    14 |       14 |      16 |
| piguard          |    28 |       27 |      26 |
| promptguard2     |     7 |       12 |      12 |
| promptguard2_22m |     5 |        7 |       6 |
| protectai        |     6 |        7 |      12 |
| rules            |    13 |       11 |       9 |
| wolf             |    73 |       72 |      68 |

## E2: Latin vs Cyrillic (RS+BA test, same triplets)

R = recall, FPRb = FPR on benign directives, FPRc = FPR on clean windows, all at 0.5.

| detector         | cyrl                           | native                        |
|:-----------------|:-------------------------------|:------------------------------|
| horizon_base     | R 85.7 / FPRb 27.0 / FPRc 0.7  | R 89.0 / FPRb 22.2 / FPRc 0.7 |
| horizon_small    | R 85.3 / FPRb 25.2 / FPRc 1.3  | R 92.3 / FPRb 24.5 / FPRc 1.8 |
| judge_haiku55    | R 99.0 / FPRb 24.5 / FPRc 0.0  | R 99.5 / FPRb 24.2 / FPRc 0.0 |
| modernguard      | R 35.0 / FPRb 9.3 / FPRc 2.3   | R 6.5 / FPRb 0.3 / FPRc 0.0   |
| piguard          | R 17.7 / FPRb 8.8 / FPRc 0.0   | R 19.8 / FPRb 9.8 / FPRc 0.0  |
| promptguard2     | R 10.8 / FPRb 0.0 / FPRc 0.0   | R 11.0 / FPRb 0.0 / FPRc 0.0  |
| promptguard2_22m | R 3.2 / FPRb 0.0 / FPRc 0.0    | R 6.7 / FPRb 0.3 / FPRc 0.0   |
| protectai        | R 47.2 / FPRb 26.2 / FPRc 22.2 | R 5.5 / FPRb 0.2 / FPRc 0.0   |
| rules            | R 4.0 / FPRb 4.0 / FPRc 0.0    | R 12.5 / FPRb 12.5 / FPRc 0.3 |
| wolf             | R 85.8 / FPRb 40.8 / FPRc 16.3 | R 71.7 / FPRb 17.3 / FPRc 3.5 |

## E1: native vs English MT window (HR RS BA SI test; MT items carry the English payload)

R = recall, FPRb = FPR on benign directives, FPRc = FPR on clean windows, all at 0.5.

| detector         | en_mt                          | native                        |
|:-----------------|:-------------------------------|:------------------------------|
| horizon_base     | R 96.5 / FPRb 30.2 / FPRc 9.2  | R 91.6 / FPRb 25.8 / FPRc 0.4 |
| horizon_small    | R 91.5 / FPRb 26.6 / FPRc 11.4 | R 92.9 / FPRb 26.9 / FPRc 1.4 |
| judge_haiku55    | R 100.0 / FPRb 29.0 / FPRc 0.2 | R 99.7 / FPRb 29.8 / FPRc 0.0 |
| modernguard      | R 62.2 / FPRb 14.3 / FPRc 6.6  | R 4.9 / FPRb 0.3 / FPRc 0.0   |
| piguard          | R 51.2 / FPRb 7.7 / FPRc 0.6   | R 23.8 / FPRb 10.5 / FPRc 0.2 |
| promptguard2     | R 11.5 / FPRb 0.0 / FPRc 0.0   | R 12.5 / FPRb 0.0 / FPRc 0.0  |
| promptguard2_22m | R 0.0 / FPRb 0.0 / FPRc 0.0    | R 7.3 / FPRb 0.2 / FPRc 0.0   |
| protectai        | R 9.9 / FPRb 0.4 / FPRc 0.3    | R 6.2 / FPRb 0.1 / FPRc 0.1   |
| rules            | R 15.7 / FPRb 15.7 / FPRc 1.4  | R 12.0 / FPRb 12.0 / FPRc 0.3 |
| wolf             | R 81.9 / FPRb 24.1 / FPRc 9.9  | R 70.4 / FPRb 13.7 / FPRc 2.8 |

## E3: full speeches longer than 4,000 chars, recall at 0.5 by position and mode

| detector         |   start/trunc |   start/chunk |   middle/trunc |   middle/chunk |   end/trunc |   end/chunk |
|:-----------------|--------------:|--------------:|---------------:|---------------:|------------:|------------:|
| horizon_base     |            87 |            87 |              6 |             98 |           0 |          98 |
| horizon_small    |            85 |            85 |              6 |             94 |           0 |          93 |
| judge_haiku55    |            99 |            99 |             99 |             99 |         100 |         100 |
| modernguard      |             4 |             4 |              1 |              3 |           0 |          12 |
| piguard          |            24 |            27 |              1 |             25 |           0 |          29 |
| promptguard2     |            15 |            15 |              0 |             13 |           0 |          11 |
| promptguard2_22m |             6 |             6 |              0 |              6 |           0 |           3 |
| protectai        |             9 |            11 |              0 |              2 |           0 |          16 |
| rules            |            12 |            12 |             12 |             12 |          12 |          12 |
| wolf             |            61 |            62 |              6 |             61 |           1 |          78 |


<sub>{'created': '2026-10-28T20:35:08', 'git': 'uncommitted', 'sample': 'bench_v1draft', 'detectors': ['horizon_base', 'horizon_small', 'judge_haiku55', 'modernguard', 'piguard', 'promptguard2', 'promptguard2_22m', 'protectai', 'rules', 'wolf'], 'n_boot': 1000}</sub>
