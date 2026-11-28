# Run check: do the census flags hinge on one edge token?

*Added after the report, not pre-registered. `scripts/run_check.py edges`. For each run, up to 50 of its census flags per country (every flag when fewer; drawn with `config.SEED`): the top window is rescored without its first, middle or last text token. 'Edge token decides' = the score falls below 0.9 when the first or the last token is dropped; the middle token is the control. 'Full window' = the top window is a full 512 tokens, so it ends wherever the tokenizer cut the speech. Shares in %.*

| model                       | country   |   flags |   full_window |   edge_token_decides |   middle_token_decides |
|:----------------------------|:----------|--------:|--------------:|---------------------:|-----------------------:|
| own_mmbert_v3               | BA        |      50 |          34   |                 20   |                    4   |
| own_mmbert_v3               | GB        |      33 |          12.1 |                 51.5 |                    9.1 |
| own_mmbert_v3               | HR        |      50 |          42   |                 26   |                    0   |
| own_mmbert_v3               | RS        |      50 |          58   |                 26   |                    8   |
| own_mmbert_v3__seed20261030 | BA        |      10 |          60   |                 60   |                    0   |
| own_mmbert_v3__seed20261030 | GB        |      13 |           0   |                 38.5 |                    0   |
| own_mmbert_v3__seed20261030 | HR        |      29 |          65.5 |                 41.4 |                    6.9 |
| own_mmbert_v3__seed20261030 | RS        |      26 |          73.1 |                 42.3 |                    7.7 |
| own_mmbert_v3               | all       |     183 |          38.8 |                 29   |                    4.9 |
| own_mmbert_v3__seed20261030 | all       |      78 |          56.4 |                 43.6 |                    5.1 |

<sub>{"created": "2026-11-28T10:11:32", "git": "bcb79bd", "script": "scripts/run_check.py edges"}</sub>
