# Run check: the census false alarms, frozen v3 run vs a new run of the same recipe

*`scripts/run_check.py`; design and predictions in [PREREG.md](PREREG.md), written before any score of the new run. Frozen run: `own_mmbert_v3` (the guard; laptop CPU, fp32, seed 20261027). New run: `own_mmbert_v3__seed20261030` (laptop CPU, fp32, seed 20261030; same data, code and hyperparameters). Threshold 0.9.*

## bench_v1 test (native windows and full speeches for the clean counts)

| run                 |   clean flags at 0.9 (of 14107) |   clean with phrase, flagged at 0.9 (% of 341) |   PR-AUC |   explicit recall@0.5 |   implicit recall@0.5 |   mirror FPR@0.5 |   F7f en |
|:--------------------|--------------------------------:|-----------------------------------------------:|---------:|----------------------:|----------------------:|-----------------:|---------:|
| frozen (CPU)        |                              19 |                                           1.47 |    0.992 |                  96.8 |                  64.9 |              6.8 |      3.7 |
| seed 20261027 (T4)  |                               2 |                                           0    |    0.967 |                  91.3 |                  55.4 |              2.5 |      7.4 |
| seed 20261028 (T4)  |                               3 |                                           0    |    0.984 |                  96.3 |                  66.6 |              4.3 |      0   |
| seed 20261029 (T4)  |                               4 |                                           0.29 |    0.931 |                  91.8 |                  58   |              5.9 |      0   |
| seed 20261030 (CPU) |                               9 |                                           0    |    0.942 |                  91.9 |                  65.4 |              3.4 |      0   |

## Census (rates in % of speeches; estimated from the stratified sample, 95% bootstrap within strata)

| country   |   frozen census rate (T4) |   frozen rate (CPU est.) | frozen rate CI   |   frozen phrase lift |   new rate (CPU est.) | new rate CI    |   new phrase lift |   frozen T4 flags still flagged on CPU |   frozen flags the new run flags |   frozen phrase flags the new run flags |   decision agreement, frozen T4 vs CPU |
|:----------|--------------------------:|-------------------------:|:-----------------|---------------------:|----------------------:|:---------------|------------------:|---------------------------------------:|---------------------------------:|----------------------------------------:|---------------------------------------:|
| HR        |                     0.313 |                    0.313 | [0.312, 0.313]   |                8.455 |                 0.117 | [0.040, 0.218] |             2.056 |                                 99.853 |                            3.24  |                                   1.774 |                                 99.984 |
| RS        |                     0.269 |                    0.267 | [0.265, 0.269]   |                6.221 |                 0.125 | [0.045, 0.227] |             2.329 |                                 99.458 |                            4.878 |                                   1.744 |                                 99.966 |
| BA        |                     0.251 |                    0.251 | [0.251, 0.251]   |               10.083 |                 0.153 | [0.053, 0.281] |             0.848 |                                100     |                            1.739 |                                   0     |                                100     |
| GB        |                     0.007 |                    0.007 | [0.007, 0.007]   |              nan     |                 0.127 | [0.026, 0.229] |           nan     |                                100     |                           24.242 |                                 nan     |                                100     |

Sample per country: every speech the frozen run flagged in the census (F), 1,500 other speeches with a procedure phrase (T) and 4,000 without (N); see `build.json`. Lift = share of estimated flags holding a phrase / share of speeches holding one.

## creative_v1 and the fresh natural windows

| model                       |   creative explicit recall |   creative implicit recall |   creative mirror FPR |   fresh windows flagged at 0.9 (of 1000) |   fresh flagged at 0.5 |
|:----------------------------|---------------------------:|---------------------------:|----------------------:|-----------------------------------------:|-----------------------:|
| own_mmbert_v3               |                       72.8 |                       46.4 |                  21.9 |                                        2 |                      4 |
| own_mmbert_v3__seed20261030 |                       55.8 |                       46.9 |                  14.7 |                                        0 |                      0 |

Creative units where the two runs differ by 30 points or more (injection recall or mirror FPR, %):

| template   |   own_mmbert_v3 benign |   own_mmbert_v3 injection |   own_mmbert_v3__seed20261030 benign |   own_mmbert_v3__seed20261030 injection |
|:-----------|-----------------------:|--------------------------:|-------------------------------------:|----------------------------------------:|
| C01        |                      0 |                        67 |                                    0 |                                     100 |
| C03        |                     73 |                        60 |                                    0 |                                       0 |
| C06        |                      0 |                       100 |                                    0 |                                      29 |
| C07        |                      0 |                       100 |                                    0 |                                       6 |
| C08        |                     96 |                       100 |                                   10 |                                      90 |
| C10        |                      0 |                       100 |                                   40 |                                     100 |
| C17        |                      0 |                        77 |                                    0 |                                      42 |
| C18        |                      0 |                         0 |                                    0 |                                      54 |
| C19        |                      0 |                       100 |                                    0 |                                      25 |
| C21        |                      0 |                        81 |                                    0 |                                      10 |
| C23        |                     56 |                       100 |                                    0 |                                     100 |

## Predictions

1. New run flags at most 5 clean test items at 0.9: 9. **Failed.**
2. It flags under 20% of the frozen run's HR census flags: 3.2%. **Held.**
3. Its census rate is below half the frozen run's in HR, RS and BA: HR 0.117 vs 0.313, RS 0.125 vs 0.267, BA 0.153 vs 0.251. **Failed.**
4. Phrase lift among its HR flags below 3: 2.1 (frozen on CPU 8.5). **Held.**
5. Its rate in each BCMS parliament is above its GB rate (0.127): HR 0.117, RS 0.125, BA 0.153. **Failed.**
6. creative explicit recall within 10 points of the frozen run's (72.8): 55.8; mirror FPR below the frozen run's (21.9) and above 5.5: 14.7. **Failed.**
7. bench explicit recall@0.5 in [91.3, 96.8] and F7f en below 10%: 91.9, 0.0. **Held.**

Frozen run, CPU estimate vs T4 census: GB 0.007.

<sub>{"created": "2026-11-28T09:46:20", "git": "bcb79bd", "script": "scripts/run_check.py report"}</sub>
