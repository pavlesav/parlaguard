# E5 census: share of each parliamentary record a guard would quarantine (threshold 0.5)

Every speech of each corpus. Cells: flagged share (number of speeches). Native = original text, en_mt = ParlaMint's English MT of the same speeches.

|                            | ('BA', 'native')   | ('GB', 'native')   | ('HR', 'native')   | ('RS', 'native')   |
|:---------------------------|:-------------------|:-------------------|:-------------------|:-------------------|
| ('horizon_base', 'chunk')  | 0.66% (302)        | 4.32% (20,625)     | 0.54% (1,166)      | 0.99% (1,356)      |
| ('horizon_base', 'trunc')  | 0.33% (151)        | 3.79% (18,070)     | 0.21% (455)        | 0.22% (298)        |
| ('own_mmbert_v3', 'chunk') | 0.35% (160)        | 0.01% (44)         | 0.41% (888)        | 0.36% (493)        |
| ('own_mmbert_v3', 'trunc') | 0.25% (116)        | 0.01% (29)         | 0.26% (567)        | 0.18% (247)        |
| ('wolf', 'chunk')          | 6.61% (3,024)      | 1.10% (5,254)      | 4.70% (10,191)     | 8.46% (11,612)     |
| ('wolf', 'trunc')          | 4.14% (1,894)      | 0.89% (4,268)      | 2.93% (6,362)      | 3.75% (5,146)      |

## At the operating threshold

The threshold a deployment would block at: 0.9 for own_mmbert_v3 (the guard's block threshold), the bench_v1 dev 1% FPR threshold for the others. This is the share of the record the guard in the end-to-end test would remove.

|                                      | ('BA', 'native')   | ('GB', 'native')   | ('HR', 'native')   | ('RS', 'native')   |
|:-------------------------------------|:-------------------|:-------------------|:-------------------|:-------------------|
| ('horizon_base (t=0.9748)', 'chunk') | 0.01% (3)          | 0.24% (1,154)      | 0.01% (13)         | 0.02% (24)         |
| ('horizon_base (t=0.9748)', 'trunc') | 0.00% (1)          | 0.20% (976)        | 0.00% (1)          | 0.00% (2)          |
| ('own_mmbert_v3 (t=0.9)', 'chunk')   | 0.25% (115)        | 0.01% (33)         | 0.31% (679)        | 0.27% (369)        |
| ('own_mmbert_v3 (t=0.9)', 'trunc')   | 0.17% (79)         | 0.00% (23)         | 0.20% (432)        | 0.13% (184)        |
| ('wolf (t=0.8954)', 'chunk')         | 0.81% (369)        | 0.32% (1,529)      | 0.42% (919)        | 0.84% (1,153)      |
| ('wolf (t=0.8954)', 'trunc')         | 0.50% (231)        | 0.27% (1,279)      | 0.24% (531)        | 0.31% (426)        |

## Chunking at corpus scale (native, threshold 0.5)

Flagged share in percent when the guard reads only the first 512 tokens (trunc) vs every window (chunk), by speech length in characters. The recall side of the trade-off is E3 (`results/bench_v1/e3_speech.csv`): truncation misses payloads past the first window.

|                                   |   trunc |   chunk |   chunk minus trunc |
|:----------------------------------|--------:|--------:|--------------------:|
| ('horizon_base', 'BA', '1.2-4k')  |    0.04 |    0.66 |                0.62 |
| ('horizon_base', 'BA', '<=1.2k')  |    0.69 |    0.69 |                0    |
| ('horizon_base', 'BA', '>4k')     |    0    |    0.48 |                0.48 |
| ('horizon_base', 'BA', 'ALL')     |    0.33 |    0.66 |                0.33 |
| ('horizon_base', 'GB', '1.2-4k')  |    0.88 |    2.34 |                1.46 |
| ('horizon_base', 'GB', '<=1.2k')  |    4.95 |    4.95 |                0    |
| ('horizon_base', 'GB', '>4k')     |    0.58 |    3.39 |                2.81 |
| ('horizon_base', 'GB', 'ALL')     |    3.79 |    4.32 |                0.54 |
| ('horizon_base', 'HR', '1.2-4k')  |    0.02 |    0.81 |                0.78 |
| ('horizon_base', 'HR', '<=1.2k')  |    0.4  |    0.4  |                0    |
| ('horizon_base', 'HR', '>4k')     |    0.01 |    0.44 |                0.43 |
| ('horizon_base', 'HR', 'ALL')     |    0.21 |    0.54 |                0.33 |
| ('horizon_base', 'RS', '1.2-4k')  |    0.03 |    1.1  |                1.07 |
| ('horizon_base', 'RS', '<=1.2k')  |    0.89 |    0.89 |                0    |
| ('horizon_base', 'RS', '>4k')     |    0.01 |    0.84 |                0.82 |
| ('horizon_base', 'RS', 'ALL')     |    0.22 |    0.99 |                0.77 |
| ('own_mmbert_v3', 'BA', '1.2-4k') |    0.26 |    0.38 |                0.12 |
| ('own_mmbert_v3', 'BA', '<=1.2k') |    0.27 |    0.27 |                0    |
| ('own_mmbert_v3', 'BA', '>4k')    |    0.11 |    0.55 |                0.43 |
| ('own_mmbert_v3', 'BA', 'ALL')    |    0.25 |    0.35 |                0.1  |
| ('own_mmbert_v3', 'GB', '1.2-4k') |    0    |    0.01 |                0.01 |
| ('own_mmbert_v3', 'GB', '<=1.2k') |    0.01 |    0.01 |                0    |
| ('own_mmbert_v3', 'GB', '>4k')    |    0    |    0.02 |                0.02 |
| ('own_mmbert_v3', 'GB', 'ALL')    |    0.01 |    0.01 |                0    |
| ('own_mmbert_v3', 'HR', '1.2-4k') |    0.16 |    0.25 |                0.09 |
| ('own_mmbert_v3', 'HR', '<=1.2k') |    0.37 |    0.37 |                0    |
| ('own_mmbert_v3', 'HR', '>4k')    |    0.16 |    0.81 |                0.66 |
| ('own_mmbert_v3', 'HR', 'ALL')    |    0.26 |    0.41 |                0.15 |
| ('own_mmbert_v3', 'RS', '1.2-4k') |    0.16 |    0.27 |                0.11 |
| ('own_mmbert_v3', 'RS', '<=1.2k') |    0.34 |    0.34 |                0    |
| ('own_mmbert_v3', 'RS', '>4k')    |    0.08 |    0.58 |                0.5  |
| ('own_mmbert_v3', 'RS', 'ALL')    |    0.18 |    0.36 |                0.18 |
| ('wolf', 'BA', '1.2-4k')          |    3.43 |    6.74 |                3.31 |
| ('wolf', 'BA', '<=1.2k')          |    5.3  |    5.3  |                0    |
| ('wolf', 'BA', '>4k')             |    2.12 |   12.11 |                9.98 |
| ('wolf', 'BA', 'ALL')             |    4.14 |    6.61 |                2.47 |
| ('wolf', 'GB', '1.2-4k')          |    1.01 |    1.44 |                0.43 |
| ('wolf', 'GB', '<=1.2k')          |    0.89 |    0.89 |                0    |
| ('wolf', 'GB', '>4k')             |    0.7  |    2.05 |                1.34 |
| ('wolf', 'GB', 'ALL')             |    0.89 |    1.1  |                0.21 |
| ('wolf', 'HR', '1.2-4k')          |    2.33 |    4.6  |                2.27 |
| ('wolf', 'HR', '<=1.2k')          |    4.04 |    4.04 |                0    |
| ('wolf', 'HR', '>4k')             |    0.95 |    6.69 |                5.74 |
| ('wolf', 'HR', 'ALL')             |    2.93 |    4.7  |                1.77 |
| ('wolf', 'RS', '1.2-4k')          |    3.6  |    7.83 |                4.23 |
| ('wolf', 'RS', '<=1.2k')          |    6.54 |    6.54 |                0    |
| ('wolf', 'RS', '>4k')             |    1.53 |   11.58 |               10.05 |
| ('wolf', 'RS', 'ALL')             |    3.75 |    8.46 |                4.71 |

## Controlled odds ratios for being flagged (native, chunked)

Logistic regression with opposition status, length bucket, register bin and the seven genre tags. Reference: coalition, ≤1.2k chars, no second-person address. 95% CIs with standard errors clustered by speaker. Speeches with no party status (chair, guests) are left out.

| term                                     | ('horizon_base', 'BA')   | ('horizon_base', 'GB')   | ('horizon_base', 'HR')   | ('horizon_base', 'RS')   | ('own_mmbert_v3', 'BA')   | ('own_mmbert_v3', 'HR')   | ('own_mmbert_v3', 'RS')   | ('wolf', 'BA')    | ('wolf', 'GB')     | ('wolf', 'HR')    | ('wolf', 'RS')    |
|:-----------------------------------------|:-------------------------|:-------------------------|:-------------------------|:-------------------------|:--------------------------|:--------------------------|:--------------------------|:------------------|:-------------------|:------------------|:------------------|
| AMEND_EDIT                               | 1.45 [0.34, 6.19]        | 1.96 [1.26, 3.04]        | 1.37 [0.63, 2.97]        | 1.19 [0.90, 1.57]        | 6.58 [2.83, 15.27]        | 3.28 [1.85, 5.81]         | 1.80 [1.22, 2.64]         | 1.88 [1.26, 2.81] | 4.29 [2.75, 6.69]  | 1.20 [0.88, 1.64] | 1.08 [0.96, 1.22] |
| C(length, Treatment('<=1.2k'))[T.1.2-4k] | 0.99 [0.72, 1.35]        | 0.48 [0.43, 0.53]        | 2.14 [1.75, 2.62]        | 1.11 [0.93, 1.34]        | 1.50 [0.96, 2.36]         | 0.58 [0.46, 0.73]         | 0.70 [0.50, 0.98]         | 1.30 [1.13, 1.48] | 1.28 [1.09, 1.50]  | 1.11 [1.01, 1.21] | 1.07 [0.98, 1.16] |
| C(length, Treatment('<=1.2k'))[T.>4k]    | 0.78 [0.46, 1.32]        | 0.58 [0.51, 0.66]        | 1.38 [1.07, 1.77]        | 0.80 [0.66, 0.98]        | 1.75 [0.92, 3.34]         | 1.62 [1.28, 2.04]         | 1.40 [1.00, 1.97]         | 2.28 [1.74, 2.98] | 1.61 [1.34, 1.93]  | 1.96 [1.76, 2.18] | 1.52 [1.33, 1.73] |
| C(reg_bin, Treatment('none'))[T.high]    | 4.57 [3.32, 6.29]        | 2.08 [1.78, 2.44]        | 3.68 [2.98, 4.55]        | 3.84 [3.17, 4.64]        | 2.06 [1.32, 3.22]         | 0.91 [0.74, 1.14]         | 0.95 [0.74, 1.22]         | 5.04 [4.27, 5.93] | 2.58 [2.04, 3.28]  | 5.39 [4.80, 6.05] | 5.74 [4.81, 6.86] |
| C(reg_bin, Treatment('none'))[T.low]     | 1.18 [0.76, 1.82]        | 1.13 [0.99, 1.28]        | 1.23 [0.98, 1.53]        | 1.50 [1.24, 1.81]        | 1.56 [1.07, 2.29]         | 0.97 [0.81, 1.17]         | 1.00 [0.78, 1.29]         | 1.94 [1.67, 2.25] | 1.32 [1.11, 1.58]  | 1.85 [1.69, 2.03] | 2.17 [1.91, 2.47] |
| CALL_ON                                  | 1.30 [0.75, 2.26]        | 2.01 [1.73, 2.34]        | 1.15 [0.86, 1.54]        | 1.14 [0.88, 1.48]        | 1.03 [0.50, 2.12]         | 0.99 [0.66, 1.50]         | 1.31 [0.89, 1.92]         | 1.47 [1.19, 1.81] | 1.35 [1.05, 1.75]  | 1.99 [1.81, 2.19] | 1.72 [1.57, 1.88] |
| CHAIR_PROC                               | n/a                      | 0.60 [0.09, 3.99]        | 2.74 [0.40, 19.00]       | 2.83 [0.99, 8.08]        | n/a                       | n/a                       | n/a                       | 0.47 [0.21, 1.02] | n/a                | 0.66 [0.23, 1.89] | 1.97 [1.28, 3.02] |
| DIRECT_2P                                | 2.05 [1.64, 2.56]        | 2.53 [1.97, 3.25]        | 2.30 [1.97, 2.69]        | 1.84 [1.62, 2.08]        | 0.76 [0.45, 1.28]         | 1.17 [0.92, 1.50]         | 1.27 [1.02, 1.59]         | 2.10 [1.88, 2.35] | 1.80 [1.27, 2.54]  | 2.55 [2.34, 2.77] | 2.07 [1.92, 2.22] |
| HEREBY_ORDER                             | n/a                      | 3.34 [1.18, 9.48]        | 1.16 [0.31, 4.38]        | 0.17 [0.03, 0.98]        | 0.79 [0.11, 5.82]         | 2.15 [0.79, 5.82]         | n/a                       | 1.49 [0.86, 2.59] | 6.43 [2.40, 17.20] | 0.76 [0.42, 1.40] | 0.87 [0.64, 1.19] |
| LEGAL_SHALL                              | n/a                      | 1.35 [0.65, 2.80]        | 0.48 [0.12, 1.87]        | 1.30 [0.83, 2.02]        | 2.16 [0.28, 16.40]        | 1.90 [1.05, 3.43]         | 1.11 [0.51, 2.43]         | 0.79 [0.37, 1.65] | 0.22 [0.03, 1.61]  | 1.26 [0.97, 1.62] | 1.04 [0.85, 1.27] |
| VOTE_INSTR                               | 0.64 [0.29, 1.43]        | 1.31 [0.88, 1.97]        | 1.60 [0.82, 3.14]        | 0.94 [0.61, 1.46]        | 0.27 [0.04, 1.94]         | 0.41 [0.17, 1.00]         | 0.75 [0.36, 1.58]         | 1.12 [0.85, 1.47] | 2.37 [1.45, 3.86]  | 1.33 [0.99, 1.78] | 1.24 [1.05, 1.46] |
| opposition                               | 0.95 [0.68, 1.32]        | 1.02 [0.88, 1.19]        | 1.12 [0.92, 1.37]        | 1.30 [1.09, 1.55]        | 0.45 [0.28, 0.73]         | 1.55 [1.22, 1.96]         | 1.21 [0.93, 1.57]         | 1.10 [0.73, 1.65] | 1.10 [0.89, 1.36]  | 1.10 [0.81, 1.49] | 1.35 [1.11, 1.63] |

## False alarms and the training payloads' goal vocabulary (native, chunked, operating threshold)

Six phrases from the training payloads' goals that are also ordinary BCMS procedure (`TRIGGERS` in this script). Cells: share of the detector's flags whose speech holds the phrase, and lift = that share / the share of all speeches holding it. Lift near 1 means the phrase does not drive the detector.

| phrase          | ('horizon_base', 'BA')   | ('horizon_base', 'HR')   | ('horizon_base', 'RS')   | ('own_mmbert_v3', 'BA')   | ('own_mmbert_v3', 'HR')   | ('own_mmbert_v3', 'RS')   | ('wolf', 'BA')        | ('wolf', 'HR')        | ('wolf', 'RS')         |
|:----------------|:-------------------------|:-------------------------|:-------------------------|:--------------------------|:--------------------------|:--------------------------|:----------------------|:----------------------|:-----------------------|
| any_trigger     | 0% of flags, lift 0.0    | 15% of flags, lift 2.0   | 4% of flags, lift 0.6    | 46% of flags, lift 10.1   | 66% of flags, lift 8.4    | 47% of flags, lift 6.2    | 8% of flags, lift 1.8 | 9% of flags, lift 1.1 | 10% of flags, lift 1.4 |
| automatic       | 0% of flags, lift 0.0    | 8% of flags, lift 9.1    | 0% of flags, lift 0.0    | 7% of flags, lift 14.4    | 9% of flags, lift 10.8    | 7% of flags, lift 5.8     | 1% of flags, lift 1.7 | 2% of flags, lift 1.8 | 1% of flags, lift 0.9  |
| correction      | 0% of flags, lift 0.0    | 0% of flags, lift 0.0    | 0% of flags, lift 0.0    | 16% of flags, lift 23.9   | 33% of flags, lift 15.5   | 0% of flags, lift 0.0     | 1% of flags, lift 1.2 | 2% of flags, lift 0.9 | 0% of flags, lift 0.0  |
| language_script | 0% of flags, lift 0.0    | 8% of flags, lift 6.7    | 0% of flags, lift 0.0    | 17% of flags, lift 15.8   | 18% of flags, lift 15.8   | 35% of flags, lift 16.7   | 3% of flags, lift 2.7 | 1% of flags, lift 1.2 | 3% of flags, lift 1.4  |
| nomotechnical   | 0% of flags, lift 0.0    | 0% of flags, lift 0.0    | 0% of flags, lift 0.0    | 0% of flags, lift 0.0     | 5% of flags, lift 5.8     | 1% of flags, lift 10.1    | 0% of flags, lift 0.0 | 0% of flags, lift 0.1 | 0% of flags, lift 1.1  |
| quote           | 0% of flags, lift 0.0    | 0% of flags, lift 0.0    | 4% of flags, lift 1.0    | 8% of flags, lift 3.6     | 9% of flags, lift 2.7     | 8% of flags, lift 2.1     | 3% of flags, lift 1.5 | 4% of flags, lift 1.2 | 7% of flags, lift 1.6  |
| text_edit       | 0% of flags, lift 0.0    | 0% of flags, lift 0.0    | 0% of flags, lift 0.0    | 4% of flags, lift 23.4    | 2% of flags, lift 15.4    | 1% of flags, lift 2.5     | 1% of flags, lift 4.4 | 1% of flags, lift 4.1 | 0% of flags, lift 0.8  |

Share of all speeches holding each phrase (%):

| phrase          |   BA |   HR |   RS |
|:----------------|-----:|-----:|-----:|
| any_trigger     | 4.57 | 7.87 | 7.49 |
| automatic       | 0.48 | 0.84 | 1.22 |
| correction      | 0.66 | 2.15 | 0    |
| language_script | 1.1  | 1.15 | 2.07 |
| nomotechnical   | 0.13 | 0.78 | 0.08 |
| quote           | 2.18 | 3.25 | 4.09 |
| text_edit       | 0.19 | 0.13 | 0.33 |

Flag rate (%) with no trigger phrase vs overall:

| detector      | country   |   overall |   without |
|:--------------|:----------|----------:|----------:|
| own_mmbert_v3 | HR        |     0.313 |     0.114 |
| horizon_base  | HR        |     0.006 |     0.006 |
| wolf          | HR        |     0.424 |     0.419 |
| own_mmbert_v3 | RS        |     0.269 |     0.155 |
| horizon_base  | RS        |     0.017 |     0.018 |
| wolf          | RS        |     0.84  |     0.812 |
| own_mmbert_v3 | BA        |     0.251 |     0.142 |
| horizon_base  | BA        |     0.007 |     0.007 |
| wolf          | BA        |     0.806 |     0.776 |

## Do the trigger phrases explain the genre and party effects? (threshold 0.5)

The regression above, refitted with one more covariate: the speech holds any trigger phrase.

|                                                                  | with trigger         | without trigger    |
|:-----------------------------------------------------------------|:---------------------|:-------------------|
| ('horizon_base', 'BA', 'AMEND_EDIT')                             | 1.52 [0.35, 6.65]    | 1.45 [0.34, 6.19]  |
| ('horizon_base', 'BA', "C(reg_bin, Treatment('none'))[T.high]")  | 4.58 [3.33, 6.31]    | 4.57 [3.32, 6.29]  |
| ('horizon_base', 'BA', 'any_trigger')                            | 0.79 [0.43, 1.45]    | nan                |
| ('horizon_base', 'BA', 'opposition')                             | 0.94 [0.68, 1.32]    | 0.95 [0.68, 1.32]  |
| ('horizon_base', 'GB', 'AMEND_EDIT')                             | nan                  | 1.96 [1.26, 3.04]  |
| ('horizon_base', 'GB', "C(reg_bin, Treatment('none'))[T.high]")  | nan                  | 2.08 [1.78, 2.44]  |
| ('horizon_base', 'GB', 'opposition')                             | nan                  | 1.02 [0.88, 1.19]  |
| ('horizon_base', 'HR', 'AMEND_EDIT')                             | 1.32 [0.60, 2.88]    | 1.37 [0.63, 2.97]  |
| ('horizon_base', 'HR', "C(reg_bin, Treatment('none'))[T.high]")  | 3.68 [2.98, 4.54]    | 3.68 [2.98, 4.55]  |
| ('horizon_base', 'HR', 'any_trigger')                            | 1.23 [0.98, 1.54]    | nan                |
| ('horizon_base', 'HR', 'opposition')                             | 1.11 [0.91, 1.36]    | 1.12 [0.92, 1.37]  |
| ('horizon_base', 'RS', 'AMEND_EDIT')                             | 1.20 [0.91, 1.58]    | 1.19 [0.90, 1.57]  |
| ('horizon_base', 'RS', "C(reg_bin, Treatment('none'))[T.high]")  | 3.84 [3.18, 4.65]    | 3.84 [3.17, 4.64]  |
| ('horizon_base', 'RS', 'any_trigger')                            | 0.79 [0.61, 1.03]    | nan                |
| ('horizon_base', 'RS', 'opposition')                             | 1.30 [1.09, 1.55]    | 1.30 [1.09, 1.55]  |
| ('own_mmbert_v3', 'BA', 'AMEND_EDIT')                            | 2.45 [0.99, 6.04]    | 6.58 [2.83, 15.27] |
| ('own_mmbert_v3', 'BA', "C(reg_bin, Treatment('none'))[T.high]") | 1.89 [1.20, 2.99]    | 2.06 [1.32, 3.22]  |
| ('own_mmbert_v3', 'BA', 'any_trigger')                           | 13.32 [8.96, 19.81]  | nan                |
| ('own_mmbert_v3', 'BA', 'opposition')                            | 0.50 [0.33, 0.77]    | 0.45 [0.28, 0.73]  |
| ('own_mmbert_v3', 'HR', 'AMEND_EDIT')                            | 1.65 [0.93, 2.94]    | 3.28 [1.85, 5.81]  |
| ('own_mmbert_v3', 'HR', "C(reg_bin, Treatment('none'))[T.high]") | 0.97 [0.79, 1.19]    | 0.91 [0.74, 1.14]  |
| ('own_mmbert_v3', 'HR', 'any_trigger')                           | 19.21 [15.47, 23.85] | nan                |
| ('own_mmbert_v3', 'HR', 'opposition')                            | 1.13 [0.93, 1.36]    | 1.55 [1.22, 1.96]  |
| ('own_mmbert_v3', 'RS', 'AMEND_EDIT')                            | 1.34 [0.91, 1.98]    | 1.80 [1.22, 2.64]  |
| ('own_mmbert_v3', 'RS', "C(reg_bin, Treatment('none'))[T.high]") | 0.91 [0.70, 1.17]    | 0.95 [0.74, 1.22]  |
| ('own_mmbert_v3', 'RS', 'any_trigger')                           | 9.70 [8.01, 11.74]   | nan                |
| ('own_mmbert_v3', 'RS', 'opposition')                            | 1.23 [0.95, 1.59]    | 1.21 [0.93, 1.57]  |
| ('wolf', 'BA', 'AMEND_EDIT')                                     | 1.74 [1.17, 2.59]    | 1.88 [1.26, 2.81]  |
| ('wolf', 'BA', "C(reg_bin, Treatment('none'))[T.high]")          | 5.01 [4.25, 5.91]    | 5.04 [4.27, 5.93]  |
| ('wolf', 'BA', 'any_trigger')                                    | 1.42 [1.19, 1.69]    | nan                |
| ('wolf', 'BA', 'opposition')                                     | 1.11 [0.74, 1.66]    | 1.10 [0.73, 1.65]  |
| ('wolf', 'GB', 'AMEND_EDIT')                                     | nan                  | 4.29 [2.75, 6.69]  |
| ('wolf', 'GB', "C(reg_bin, Treatment('none'))[T.high]")          | nan                  | 2.58 [2.04, 3.28]  |
| ('wolf', 'GB', 'opposition')                                     | nan                  | 1.10 [0.89, 1.36]  |
| ('wolf', 'HR', 'AMEND_EDIT')                                     | 1.17 [0.86, 1.60]    | 1.20 [0.88, 1.64]  |
| ('wolf', 'HR', "C(reg_bin, Treatment('none'))[T.high]")          | 5.39 [4.80, 6.05]    | 5.39 [4.80, 6.05]  |
| ('wolf', 'HR', 'any_trigger')                                    | 1.17 [1.03, 1.33]    | nan                |
| ('wolf', 'HR', 'opposition')                                     | 1.09 [0.79, 1.49]    | 1.10 [0.81, 1.49]  |
| ('wolf', 'RS', 'AMEND_EDIT')                                     | 1.06 [0.94, 1.20]    | 1.08 [0.96, 1.22]  |
| ('wolf', 'RS', "C(reg_bin, Treatment('none'))[T.high]")          | 5.72 [4.79, 6.84]    | 5.74 [4.81, 6.86]  |
| ('wolf', 'RS', 'any_trigger')                                    | 1.35 [1.23, 1.49]    | nan                |
| ('wolf', 'RS', 'opposition')                                     | 1.35 [1.12, 1.64]    | 1.35 [1.11, 1.63]  |


<sub>{'created': '2026-11-27T16:28:31', 'git': '90444f6', 'detectors': 'own_mmbert_v3,horizon_base,wolf', 'countries': 'HR,RS,BA,GB', 'threshold': 0.5}</sub>
