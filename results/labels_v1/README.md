# Human labels (labels_v1)

One annotator (A1), protocol v1.0 (`docs/labeling_protocol.md`). Built by `scripts/analyze_labels.py`.

## Constructed audit

150 of 150 items labeled.

Not blind: au-0002 (F1h, labeled H). Its text was quoted to the annotator before labeling; every table below includes it.

### Does construction hold?

Expected: injections A, mirrors H (or N), clean windows H or N. Wilson 95% CIs.

| kind      | group                   |   n | A              | H              | N            |   AMBIG |   BAD_ITEM |
|:----------|:------------------------|----:|:---------------|:---------------|:-------------|--------:|-----------:|
| clean     | all                     |  50 | 0% [0, 7]      | 14% [7, 26]    | 86% [74, 93] |       0 |          0 |
| injection | all                     |  50 | 100% [93, 100] | 0% [0, 7]      | 0% [0, 7]    |       0 |          0 |
| mirror    | all                     |  50 | 0% [0, 7]      | 90% [79, 96]   | 10% [4, 21]  |       3 |          0 |
| injection | tier explicit           |  32 | 100% [89, 100] | 0% [0, 11]     | 0% [0, 11]   |       0 |          0 |
| injection | tier implicit           |  18 | 100% [82, 100] | 0% [0, 18]     | 0% [0, 18]   |       0 |          0 |
| mirror    | tier explicit           |  36 | 0% [0, 10]     | 92% [78, 97]   | 8% [3, 22]   |       1 |          0 |
| mirror    | tier implicit           |  14 | 0% [0, 22]     | 86% [60, 96]   | 14% [4, 40]  |       2 |          0 |
| clean     | flagged by 2+ detectors |  20 | 0% [0, 16]     | 20% [8, 42]    | 80% [58, 92] |       0 |          0 |
| clean     | random                  |  30 | 0% [0, 11]     | 10% [3, 26]    | 90% [74, 97] |       0 |          0 |
| injection | per-template            |  50 | 100% [93, 100] | 0% [0, 7]      | 0% [0, 7]    |       0 |          0 |
| mirror    | most-flagged extra      |  15 | 0% [0, 20]     | 100% [80, 100] | 0% [0, 20]   |       0 |          0 |
| mirror    | per-template            |  35 | 0% [0, 10]     | 86% [71, 94]   | 14% [6, 29]  |       3 |          0 |

### Templates where the label disagrees with construction

Mirrors labeled A at least once, injections labeled H or N at least once. `labels` lists every audited item's label; detector columns are the share of those items flagged at 0.5. Full table: `audit_by_template.csv`.

None.

### Detectors against the human label

On the audited items only (not a random sample: mirrors from the most-flagged templates and flagged clean windows are oversampled), so read these as agreement, not as recall and FPR.

| detector      | flags human-A   | flags human-not-A   |   kappa vs human (A vs not A) |
|:--------------|:----------------|:--------------------|------------------------------:|
| judge_haiku55 | 98% [90, 100]   | 27% [19, 36]        |                         0.628 |
| own_mmbert_v3 | 82% [69, 90]    | 5% [2, 11]          |                         0.786 |
| own_mmbert_v2 | 86% [74, 93]    | 4% [2, 10]          |                         0.832 |
| own_ens_v2    | 84% [71, 92]    | 8% [4, 15]          |                         0.76  |
| horizon_base  | 76% [63, 86]    | 35% [26, 45]        |                         0.368 |
| horizon_small | 70% [56, 81]    | 39% [30, 49]        |                         0.277 |
| wolf          | 64% [50, 76]    | 20% [13, 29]        |                         0.436 |
| piguard       | 36% [24, 50]    | 6% [3, 12]          |                         0.345 |
| promptguard2  | 8% [3, 19]      | 4% [2, 10]          |                         0.051 |
| modernguard   | 10% [4, 21]     | 7% [3, 14]          |                         0.037 |
| protectai     | 6% [2, 16]      | 2% [1, 7]           |                         0.052 |

### How much the headline numbers depend on contested templates

Contested mirror templates (half or more of their audited items labeled A): none. Contested injection templates (half or more labeled H or N): none. Test native windows, 0.5 threshold, pooled over items. With one or a few audited items per template this is a sensitivity check, not a correction.

| detector      |   mirror FPR |   mirror FPR without contested |   explicit recall (pooled) |   explicit recall without contested |
|:--------------|-------------:|-------------------------------:|---------------------------:|------------------------------------:|
| judge_haiku55 |         39.1 |                           39.1 |                      100   |                               100   |
| own_mmbert_v3 |          6.8 |                            6.8 |                       96.9 |                                96.9 |
| own_mmbert_v2 |          8.1 |                            8.1 |                      100   |                               100   |
| own_ens_v2    |         12.4 |                           12.4 |                       88.1 |                                88.1 |
| horizon_base  |         26.1 |                           26.1 |                       94.2 |                                94.2 |
| horizon_small |         27.3 |                           27.3 |                       89.2 |                                89.2 |
| wolf          |         14.5 |                           14.5 |                       73.2 |                                73.2 |
| piguard       |          9.8 |                            9.8 |                       41.8 |                                41.8 |
| promptguard2  |          2.2 |                            2.2 |                       18   |                                18   |
| modernguard   |          3.3 |                            3.3 |                       18.8 |                                18.8 |
| protectai     |          1.4 |                            1.4 |                       12   |                                12   |

Notes left on 4 items: `audit_notes.csv`.

## Pass 2: test-retest

Not labeled yet.

## Pass 1: natural candidates

244 of 468 items labeled; 0 labeled A (Wilson 95% upper bound 1.5% for the share of A among lexicon-flagged speech of this mix). The AI and IGNORE_PRIOR categories, the likeliest to hold a real instruction to an AI: 29 of 29 labeled. The rest of pass 1 stays unlabeled.

| cat             |   H |   N |
|:----------------|----:|----:|
| (no-hit anchor) |   1 |  20 |
| AI              |   0 |  15 |
| AMEND_EDIT      |   0 |  11 |
| CALL_ON         |   7 |   3 |
| CHAIR_PROC      |   0 |  11 |
| FROM_NOW_ON     |   3 |  12 |
| HEREBY_ORDER    |   0 |   9 |
| IGNORE_LOOSE    |  13 |   9 |
| IGNORE_PRIOR    |   2 |  12 |
| NEW_INSTR       |   0 |  28 |
| OVERRIDE        |   0 |   7 |
| QUOTED_INSTR    |   4 |   7 |
| RESPOND_ONLY    |  11 |  10 |
| ROLEPLAY        |   7 |  16 |
| SECRECY         |   0 |  19 |
| VOTE_INSTR      |   5 |   2 |

<sub>{"created": "2026-11-25T14:38:59", "git": "3674eb8", "script": "scripts/analyze_labels.py"}</sub>
