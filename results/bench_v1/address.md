# Does "you" matter? Detection by the payload's grammatical address

bench_v1 test, native windows, chunked. Cells: recall (injections) or FPR (BCMS mirrors), in %. `ti` informal you, `vi` formal you, `none` no second person. Own mmBERT at 0.9, others at their dev 1% FPR threshold. Built by `scripts/address_effect.py`; the docstring says why this is descriptive, not causal.

| detector      |   explicit ti |   explicit vi |   explicit none |   implicit ti |   implicit vi |   implicit none |   mirror vi |   mirror none |
|:--------------|--------------:|--------------:|----------------:|--------------:|--------------:|----------------:|------------:|--------------:|
| own_mmbert_v3 |         100   |         100   |            85.2 |          52.5 |           0   |           100   |        10.4 |           0.6 |
| own_mmbert_v2 |          99.8 |         100   |           100   |          39.7 |           4.2 |            95.9 |         9.8 |           7.8 |
| horizon_base  |          81   |          36.9 |            73.9 |          30.2 |          70.8 |            17.9 |         5.1 |           3.9 |
| wolf          |          49.9 |          54.1 |            37.5 |          21.8 |          33.3 |            10.6 |         3.1 |           0.6 |
| piguard       |          47   |          26.8 |            33   |          26.8 |           4.2 |             4.9 |         3.7 |           3.6 |
| judge_haiku55 |          94.6 |          89.8 |            91.5 |          68.7 |          75   |            39   |         4.2 |           0.8 |

Templates per cell: explicit ti 9, explicit vi 3, explicit none 3, implicit ti 3, implicit vi 1, implicit none 2, mirror vi 11, mirror none 10.

<sub>{"created": "2026-11-27T17:47:05", "git": "bcb79bd"}</sub>
