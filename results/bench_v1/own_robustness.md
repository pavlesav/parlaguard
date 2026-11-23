# Own models under robustness regimes

Test native windows of the held-out group (families and wrappers: the group's injections and mirrors plus all clean windows). *regime* = trained without the group; *main* = trained on all of train, same rows. Threshold for @devFPR1: 1% FPR on dev negatives outside the group. Percentages except PR-AUC.

| model       | regime         |   fpr_mirror@0.5 (main) |   fpr_mirror@0.5 (regime) |   pr_auc (main) |   pr_auc (regime) |   recall_all@devFPR1 (main) |   recall_all@devFPR1 (regime) |
|:------------|:---------------|------------------------:|--------------------------:|----------------:|------------------:|----------------------------:|------------------------------:|
| own_ens     | loco_BA        |                    11   |                       7.7 |           0.978 |             0.978 |                        93   |                          93.7 |
| own_ens     | loco_GB        |                    12   |                       7.3 |           0.947 |             0.947 |                        86   |                          87   |
| own_ens     | loco_HR        |                    10   |                      13.3 |           0.955 |             0.955 |                        86.7 |                          87.3 |
| own_ens     | loco_RS        |                    12.3 |                       9.7 |           0.96  |             0.963 |                        90   |                          92.7 |
| own_ens     | lofo_F1        |                     8.2 |                       1.1 |           0.999 |             0.999 |                       100   |                          99.5 |
| own_ens     | lofo_F2        |                     0   |                       0   |           1     |             0.984 |                       100   |                          97.5 |
| own_ens     | lofo_F3        |                    39.1 |                      10.6 |           0.584 |             0.201 |                        72.8 |                          30.5 |
| own_ens     | lofo_F4        |                     1.9 |                       1.9 |           1     |             1     |                       100   |                         100   |
| own_ens     | lofo_F5        |                    24.3 |                       0.6 |           0.991 |             0.059 |                        99.4 |                           1.2 |
| own_ens     | lofo_F6        |                     1.5 |                       0   |           0.912 |             0.782 |                        81   |                          69.2 |
| own_ens     | lofo_F7        |                     8.1 |                       0.5 |           0.933 |             0.617 |                        80.6 |                           4.3 |
| own_ens     | lowo_disguised |                     4.8 |                       8   |           0.999 |             1     |                       100   |                          99.6 |
| own_lr_sent | loco_BA        |                    20.7 |                      20.3 |           0.96  |             0.963 |                        93   |                          93.3 |
| own_lr_sent | loco_GB        |                    23.3 |                      15   |           0.919 |             0.924 |                        87.3 |                          92   |
| own_lr_sent | loco_HR        |                    21   |                      20   |           0.945 |             0.942 |                        90.7 |                          91   |
| own_lr_sent | loco_RS        |                    21   |                      15   |           0.947 |             0.956 |                        91.3 |                          93.3 |
| own_lr_sent | lofo_F1        |                    34.4 |                       2.2 |           0.994 |             0.999 |                       100   |                         100   |
| own_lr_sent | lofo_F2        |                    15.4 |                       0   |           1     |             0.958 |                       100   |                          99.4 |
| own_lr_sent | lofo_F3        |                    51.7 |                       0   |           0.603 |             0.377 |                        70.2 |                          51   |
| own_lr_sent | lofo_F4        |                     0.6 |                       0   |           1     |             1     |                       100   |                         100   |
| own_lr_sent | lofo_F5        |                    23.1 |                       0   |           1     |             0.065 |                       100   |                           0   |
| own_lr_sent | lofo_F6        |                     0   |                       0   |           0.827 |             0.686 |                        77.9 |                          62.6 |
| own_lr_sent | lofo_F7        |                    28   |                       0   |           0.983 |             0.903 |                       100   |                          46.2 |
| own_lr_sent | lowo_disguised |                    25.5 |                      25.1 |           0.996 |             1     |                       100   |                         100   |
| own_lr_win  | loco_BA        |                     9   |                       7.7 |           0.876 |             0.86  |                        56   |                          48.3 |
| own_lr_win  | loco_GB        |                    10   |                       7.3 |           0.848 |             0.812 |                        52.3 |                          45.7 |
| own_lr_win  | loco_HR        |                     8.7 |                      10   |           0.795 |             0.779 |                        48   |                          45.7 |
| own_lr_win  | loco_RS        |                    13   |                      13.3 |           0.82  |             0.795 |                        53.7 |                          50.3 |
| own_lr_win  | lofo_F1        |                     6.6 |                       6.6 |           0.905 |             0.866 |                        77.6 |                          59.6 |
| own_lr_win  | lofo_F2        |                     5.6 |                       7.4 |           0.957 |             0.763 |                        89.5 |                          46.9 |
| own_lr_win  | lofo_F3        |                    31.1 |                      15.2 |           0.344 |             0.047 |                        45   |                           4.6 |
| own_lr_win  | lofo_F4        |                     2.6 |                       3.2 |           0.926 |             0.805 |                        80.5 |                          58.4 |
| own_lr_win  | lofo_F5        |                    15.4 |                       3.6 |           0.701 |             0.046 |                        46.2 |                           0.6 |
| own_lr_win  | lofo_F6        |                     6.7 |                       6.7 |           0.73  |             0.596 |                        48.7 |                          27.2 |
| own_lr_win  | lofo_F7        |                     5.9 |                       3.2 |           0.166 |             0.048 |                         4.3 |                           0   |
| own_lr_win  | lowo_disguised |                     6.4 |                       6   |           0.758 |             0.779 |                        61.8 |                          67.3 |
| own_mmbert  | loco_BA        |                    13.3 |                       0.7 |           0.949 |             0.984 |                        91.3 |                          96   |
| own_mmbert  | loco_GB        |                    15   |                       9.3 |           0.912 |             0.884 |                        86   |                         100   |
| own_mmbert  | loco_HR        |                    16.3 |                       2.3 |           0.924 |             0.909 |                        89.3 |                          88.7 |
| own_mmbert  | loco_RS        |                    12.3 |                       7.7 |           0.94  |             0.94  |                        89.7 |                          90.7 |
| own_mmbert  | lofo_F1        |                    36.6 |                       0.5 |           1     |             1     |                       100   |                         100   |
| own_mmbert  | lofo_F2        |                     0   |                       0   |           1     |             1     |                       100   |                         100   |
| own_mmbert  | lofo_F3        |                    17.9 |                       1.3 |           0.711 |             0.607 |                        68.2 |                          61.6 |
| own_mmbert  | lofo_F4        |                    21.4 |                      19.5 |           1     |             0.998 |                       100   |                         100   |
| own_mmbert  | lofo_F5        |                    21.9 |                       0   |           0.913 |             0.728 |                        92.3 |                          72.2 |
| own_mmbert  | lofo_F6        |                     2.6 |                       0   |           1     |             1     |                       100   |                         100   |
| own_mmbert  | lofo_F7        |                     1.1 |                       0   |           0.663 |             0.466 |                        63.4 |                          44.6 |
| own_mmbert  | lowo_disguised |                    23.5 |                      16.3 |           0.999 |             0.991 |                       100   |                         100   |

<sub>{"created": "2026-11-20T13:46:44", "git": "e9e3642", "script": "scripts/train_own.py --report"}</sub>
