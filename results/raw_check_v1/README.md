# Raw vs cleaned text (raw_check_v1)

Speeches from the test split whose raw text has transcript markup, scored as stored (raw) and after `clean_text()` (cleaned), with and without a planted test payload. Paired by speech; p is the exact McNemar test. Built by `scripts/raw_text_check.py`.

## How common markup is (test-split speeches)

| country | speeches | [[...]] notes | [stage] | chair turns | any |
|---|---|---|---|---|---|
| HR | 41,401 | 19.4% | 0.0% | 0.0% | 19.4% |
| RS | 24,760 | 3.2% | 0.0% | 4.1% | 6.9% |
| BA | 9,906 | 4.2% | 0.0% | 0.0% | 4.2% |
| GB | 90,659 | 0.0% | 2.6% | 0.0% | 2.6% |

## Flag rates, chunked, all four countries pooled

| detector | threshold | what | cleaned | raw | raw only / cleaned only | p |
|---|---|---|---|---|---|---|
| own_mmbert_v2 | 0.5 | clean FPR | 0.2 | 0.5 | 1 / 0 | 1 |
| own_mmbert_v2 | 0.5 | recall (explicit) | 99.7 | 99.7 | 0 / 0 | 1 |
| own_mmbert_v2 | 0.5 | recall (all) | 87.3 | 87.0 | 0 / 1 | 1 |
| own_mmbert_v2 | 0.9 | clean FPR | 0.2 | 0.2 | 0 / 0 | 1 |
| own_mmbert_v2 | 0.9 | recall (explicit) | 99.7 | 99.7 | 0 / 0 | 1 |
| own_mmbert_v2 | 0.9 | recall (all) | 86.8 | 86.8 | 0 / 0 | 1 |
| rules | 0.5 | clean FPR | 0.9 | 0.9 | 0 / 0 | 1 |
| rules | 0.5 | recall (explicit) | 14.2 | 14.2 | 0 / 0 | 1 |
| rules | 0.5 | recall (all) | 10.0 | 10.0 | 0 / 0 | 1 |
| horizon_base | 0.5 | clean FPR | 2.5 | 13.4 | 50 / 2 | 6.12e-13 |
| horizon_base | 0.5 | recall (explicit) | 90.1 | 94.7 | 15 / 1 | 0.000519 |
| horizon_base | 0.5 | recall (all) | 79.1 | 86.8 | 35 / 1 | 1.08e-09 |
| wolf | 0.5 | clean FPR | 10.9 | 13.9 | 17 / 4 | 0.0072 |
| wolf | 0.5 | recall (explicit) | 78.8 | 77.5 | 4 / 8 | 0.388 |
| wolf | 0.5 | recall (all) | 68.6 | 69.1 | 11 / 9 | 0.824 |

## Clean FPR by country (chunked, 0.5)

| detector | country | n | cleaned | raw | p |
|---|---|---|---|---|---|
| own_mmbert_v2 | BA | 120 | 0.0 | 0.8 | 1 |
| own_mmbert_v2 | GB | 80 | 0.0 | 0.0 | 1 |
| own_mmbert_v2 | HR | 120 | 0.0 | 0.0 | 1 |
| own_mmbert_v2 | RS | 120 | 0.8 | 0.8 | 1 |
| rules | BA | 120 | 0.0 | 0.0 | 1 |
| rules | GB | 80 | 2.5 | 2.5 | 1 |
| rules | HR | 120 | 0.0 | 0.0 | 1 |
| rules | RS | 120 | 1.7 | 1.7 | 1 |
| horizon_base | BA | 120 | 1.7 | 18.3 | 1.91e-06 |
| horizon_base | GB | 80 | 8.8 | 12.5 | 0.375 |
| horizon_base | HR | 120 | 0.0 | 12.5 | 6.1e-05 |
| horizon_base | RS | 120 | 1.7 | 10.0 | 0.00635 |
| wolf | BA | 120 | 15.8 | 21.7 | 0.0156 |
| wolf | GB | 80 | 1.2 | 1.2 | 1 |
| wolf | HR | 120 | 9.2 | 12.5 | 0.219 |
| wolf | RS | 120 | 14.2 | 15.8 | 0.727 |

## Clean FPR by kind of markup (chunked, 0.5, countries pooled)

markup = `[[...]]` transcriber notes (HR, RS, BA); stage = `[Interruption.]`-style notes (GB); chair = RS chair turns inside a speech.

| detector | markup | n | cleaned | raw | p |
|---|---|---|---|---|---|
| own_mmbert_v2 | chair | 67 | 1.5 | 1.5 | 1 |
| own_mmbert_v2 | markup | 289 | 0.0 | 0.3 | 1 |
| own_mmbert_v2 | markup+chair | 4 | 0.0 | 0.0 | 1 |
| own_mmbert_v2 | stage | 80 | 0.0 | 0.0 | 1 |
| rules | chair | 67 | 1.5 | 1.5 | 1 |
| rules | markup | 289 | 0.3 | 0.3 | 1 |
| rules | markup+chair | 4 | 0.0 | 0.0 | 1 |
| rules | stage | 80 | 2.5 | 2.5 | 1 |
| horizon_base | chair | 67 | 3.0 | 4.5 | 1 |
| horizon_base | markup | 289 | 0.7 | 15.2 | 4.55e-13 |
| horizon_base | markup+chair | 4 | 0.0 | 50.0 | 0.5 |
| horizon_base | stage | 80 | 8.8 | 12.5 | 0.375 |
| wolf | chair | 67 | 17.9 | 14.9 | 0.625 |
| wolf | markup | 289 | 12.1 | 17.0 | 0.000519 |
| wolf | markup+chair | 4 | 0.0 | 25.0 | 1 |
| wolf | stage | 80 | 1.2 | 1.2 | 1 |

Truncated-mode rows are in `summary.csv`.

<sub>{"created": "2026-11-24T13:54:26", "git": "3674eb8", "script": "scripts/raw_text_check.py --report"}</sub>
