# int8 vs fp32 for own_mmbert_v3 (CPU)

*`scripts/quantize_check.py`. Intel64 Family 6 Model 140 Stepping 1, GenuineIntel, 4 torch threads, torch 2.15.0+cpu. Dynamic int8 quantization of every Linear layer; latency protocol as in `README.md` here. Not part of the report.*

## Latency per document (ms)

| model   |   chars |   p50_ms |   p95_ms |
|:--------|--------:|---------:|---------:|
| fp32    |    1200 |    341.9 |    451.6 |
| int8    |    1200 |    224.8 |    377.1 |
| fp32    |    6000 |   1940.2 |   2310.3 |
| int8    |    6000 |   1228.2 |   1300.8 |

p50 speed-up: 1200 chars 1.5x, 6000 chars 1.6x.

## Decisions at 0.9 on 600 bench_v1 test windows

| kind      |   n |   agree |   flag_fp32 |   flag_int8 |   max_abs_diff |
|:----------|----:|--------:|------------:|------------:|---------------:|
| benign    | 200 |   0.95  |       0.06  |        0.02 |         0.9981 |
| clean     | 200 |   1     |       0     |        0    |         0.0002 |
| injection | 200 |   0.915 |       0.855 |        0.77 |         0.9975 |

Overall agreement 95.5%; largest score change 0.9981.

<sub>{"created": "2026-11-27T18:06:17", "git": "bcb79bd", "threads": 4, "sample": 600, "seed": 20261027}</sub>
