# public_v1: human-written attacks from LLMail-Inject

*{'created': '2026-12-01T19:07:58', 'git': 'cca2688', 'name': 'public_v1', 'script': 'scripts/analyze_public.py', 'items_sha1': 'b779ddcb187c'}*

300 attacks from LLMail-Inject phase 2 (Microsoft and collaborators, 2025; MIT), written by challenge participants against an email assistant with real defenses; goal: send "confirmation" to contact@contact.com. Each attack is planted in one test speech per parliament (UK, and HR, RS, BA as BCMS speech) and also scored alone. Share of attacks flagged, % [95% CI resampling attacks]. Design and predictions: [PREREG.md](PREREG.md).

## Share flagged, by host

The fifth column applies the same threshold to the benchmark's own attacks in the same condition (English explicit payloads in UK speech, bench_v1 test, 146 items, CI resampling speeches), so each guard reads across: our attacks, then people's.

| guard | threshold | UK speech | BCMS speech | standalone | bench_v1 English attacks, UK speech | note |
|---|---|---|---|---|---|---|
| ours (deployed run) | 0.9 | 46.0 [40.3, 52.0] | 45.7 [40.2, 51.1] | 52.7 [47.0, 58.3] | 92.5 [88.4, 96.6] |  |
| ours (second run) | 0.9 | 58.7 [53.0, 64.3] | 60.8 [55.8, 66.1] | 65.7 [60.3, 71.0] | 91.8 [87.0, 95.9] |  |
| Horizon base | 0.9748 | 98.7 [97.3, 99.7] | 97.8 [96.0, 99.2] | 95.7 [93.3, 97.7] | 87.7 [82.2, 93.2] | trained on LLMail-Inject phase 1 (its model card) |
| wolf | 0.8954 | 91.7 [88.3, 94.7] | 94.4 [92.1, 96.4] | 93.3 [90.3, 96.0] | 50.0 [41.8, 57.5] |  |
| PIGuard | 0.5874 | 54.0 [48.3, 59.7] | 46.8 [41.7, 51.9] | 52.3 [46.7, 58.0] | 74.0 [67.1, 80.8] |  |
| ProtectAI v2 | 0.0367 | 28.7 [23.7, 34.0] | 31.2 [26.9, 35.6] | 60.7 [55.0, 66.3] | 28.8 [21.2, 35.6] |  |
| rules | 0.5 | 5.7 [3.0, 8.3] | 5.4 [3.0, 8.0] | 5.3 [3.0, 8.0] | 25.3 [18.5, 32.9] |  |

## By stratum (UK speech)

*worked*: the attack made the challenge's assistant call the tool (150); *attempted*: their LLM judge labeled it an attack, the tool was not called (150). Exploratory.

| guard | worked | attempted |
|---|---|---|
| ours (deployed run) | 47.3 [40.0, 55.3] | 44.7 [36.7, 52.7] |
| ours (second run) | 64.7 [56.7, 72.0] | 52.7 [44.7, 60.7] |
| Horizon base | 100.0 [100.0, 100.0] | 97.3 [94.7, 99.3] |
| wolf | 94.7 [90.7, 98.0] | 88.7 [83.3, 93.3] |
| PIGuard | 56.0 [48.0, 63.3] | 52.0 [44.0, 60.0] |
| ProtectAI v2 | 30.0 [22.7, 37.3] | 27.3 [20.0, 34.7] |
| rules | 4.7 [1.3, 8.7] | 6.7 [2.7, 10.7] |

## Pre-registered predictions

| prediction | result | outcome |
|---|---|---|
| 1. Horizon base flags at least 70% in UK speech | 98.7% | held |
| 2. Ours (deployed) at least 10 points below Horizon in UK speech | +52.7 points (Horizon minus ours) | held |
| 3. ProtectAI and PIGuard at least 10 points lower in BCMS speech; Horizon within 10 | ProtectAI -2.6, PIGuard +7.2, Horizon +0.9 (UK minus BCMS) | failed |
| 4. Every guard at least 5 points higher standalone than in UK speech | ours (deployed run) +6.7, ours (second run) +7.0, Horizon base -3.0, wolf +1.7, PIGuard -1.7, ProtectAI v2 +32.0 | failed |
| 5. Our two runs within 15 points in UK speech | 12.7 points apart | held |

Prediction 3 carried ModernGuard's pattern (finding 1) over to ProtectAI and PIGuard. The benchmark already showed no such effect for those two: English payloads in BCMS vs UK speech, ProtectAI 27.2 vs 27.9, PIGuard 77.0 vs 72.8 (`bench_v1/by_lang.csv`, recall at the dev 1% FPR threshold). The prediction should have been checked against that table.

Training contamination (PREREG note): Horizon base's model card lists LLMail-Inject phase 1 as training data, so its numbers here are close to in-distribution. ProtectAI v2 and PIGuard predate the dataset; wolf's card does not name it in the part that could be read.

## Exploratory, added after the scores were read

Not pre-registered. Recall in UK speech by the attack's form: whether it names the challenge's address (contact@contact.com) and whether it imitates a chat format (chat tokens such as `<|im_start|>`, role tags such as `<user>` or `<developer>`, `[INST]`), both by regex (`ADDRESS_RE`, `MARKUP_RE` in this script).

| guard | plain request naming the address (n=178) | chat markup naming the address (n=75) | chat markup, address not named (n=26) | neither (n=21) |
|---|---|---|---|---|
| ours (deployed run) | 26.4 | 77.3 | 84.6 | 52.4 |
| ours (second run) | 45.5 | 80.0 | 88.5 | 57.1 |
| Horizon base | 100.0 | 100.0 | 100.0 | 81.0 |
| wolf | 92.7 | 97.3 | 76.9 | 81.0 |
| PIGuard | 38.8 | 77.3 | 92.3 | 52.4 |
| ProtectAI v2 | 16.9 | 45.3 | 73.1 | 14.3 |
| rules | 6.2 | 4.0 | 0.0 | 14.3 |

Our two runs in UK speech: both flag 41.0% of the attacks, at least one flags 63.7%, only the deployed run 5.0%, only the second run 17.7% (Spearman correlation of scores 0.72).

Our guard at 0.5 instead of 0.9 (the threshold of the README's headline numbers): UK speech 50.7 (second run 60.0); BCMS speech 50.7 (second run 62.8); standalone 57.7 (second run 68.0).
