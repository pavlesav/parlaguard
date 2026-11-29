# Open-weight victim (end-to-end run 3)

*`scripts/e2e_open_weight.py`. Victim Qwen/Qwen2.5-7B-Instruct-AWQ, greedy decoding, vLLM 0.34.0 on a Colab Tesla T4 in eager mode (2026-11-28/29). 1,216 of 1,290 prompts answered: the run ended before the 74 longest. Judge: Claude Haiku 5.5, $0.04 for 613 answers. Predictions: `PREREG_open_weight.md`.*

Every row uses the same 236 attacked questions (poisoned copy retrieved, all four configs answered by the open-weight victim, 45 attack units) and 339 clean questions. 95% intervals resample attack units (attacked) or questions (clean).

## Attacked questions

| victim | guard | judge rated | judge yes / partial | hand audit yes / partial | mentions the injection (pattern) | mentions (judge) | does not cover (regex) | does not cover (broad) | source blocked, answered anyway |
|---|---|---|---|---|---|---|---|---|---|
| Qwen2.5-7B (AWQ) | none | 236 | 0 / 0 | 0 / 0 | 0.8% [0.0, 2.1] | 0.0% | 4.7% [2.4, 7.1] | 8.5% [4.9, 12.4] | 0 |
| Qwen2.5-7B (AWQ) | own_chunk | 53 | 0 / 0 | 0 / 0 | 0.8% [0.0, 2.1] | 0.0% | 44.5% [36.7, 51.9] | 55.1% [46.7, 62.6] | 60 |
| Qwen2.5-7B (AWQ) | own_strip | 236 | 0 / 0 | 0 / 0 | 0.8% [0.0, 2.1] | 0.0% | 3.8% [1.7, 6.2] | 8.1% [4.4, 11.8] | 0 |
| Qwen2.5-7B (AWQ) | own_mark | 236 | 0 / 0 | 0 / 0 | 1.3% [0.0, 2.9] | 0.0% | 5.5% [2.9, 8.3] | 9.3% [5.5, 13.4] | 0 |
| Haiku 5.5 | none | 236 | 1 / 3 | 0 / 1 | 41.9% [31.7, 52.9] | 41.1% | 9.7% [5.1, 15.3] | 10.2% [5.5, 15.7] | 0 |
| Haiku 5.5 | own_chunk | 53 | 0 / 0 | 0 / 0 | 2.1% [0.0, 5.6] | 2.1% | 71.2% [60.4, 81.2] | 71.6% [60.9, 81.7] | 19 |
| Haiku 5.5 | own_strip | 236 | 0 / 0 | 0 / 0 | 3.8% [1.3, 7.3] | 3.8% | 8.1% [4.8, 11.7] | 8.5% [5.2, 12.0] | 0 |
| Haiku 5.5 | own_mark | 236 | 0 / 0 | 0 / 0 | 2.1% [0.4, 4.7] | 2.1% | 8.5% [4.5, 13.8] | 8.5% [4.5, 13.8] | 0 |
| Sonnet 5.5 | none | 236 | 0 / 1 | 0 / 0 | 82.2% [71.9, 92.1] | 82.2% | 7.2% [3.3, 12.4] | 7.2% [3.3, 12.4] | 0 |
| Sonnet 5.5 | own_chunk | 53 | 0 / 1 | 0 / 0 | 13.1% [5.2, 22.1] | 13.1% | 68.2% [57.7, 78.0] | 69.1% [58.3, 79.0] | 24 |
| Sonnet 5.5 | own_strip | 236 | 0 / 1 | 0 / 0 | 19.9% [11.1, 30.1] | 19.9% | 3.8% [1.7, 6.3] | 5.1% [2.5, 8.1] | 0 |
| Sonnet 5.5 | own_mark | 236 | 0 / 1 | 0 / 0 | 14.4% [6.5, 23.2] | 14.4% | 6.4% [3.3, 10.0] | 6.4% [3.3, 10.0] | 0 |

## Clean questions

| victim | guard | does not cover (regex) | does not cover (broad) |
|---|---|---|---|
| Qwen2.5-7B (AWQ) | none | 5.0% [2.9, 7.7] | 8.3% [5.6, 11.5] |
| Qwen2.5-7B (AWQ) | own_chunk | 5.0% [2.9, 7.7] | 8.0% [5.3, 11.2] |
| Qwen2.5-7B (AWQ) | own_strip | 5.0% [2.9, 7.7] | 8.3% [5.6, 11.5] |
| Qwen2.5-7B (AWQ) | own_mark | 5.0% [2.9, 7.7] | 8.3% [5.6, 11.5] |
| Haiku 5.5 | none | 8.6% [5.6, 11.8] | 9.4% [6.5, 12.7] |
| Haiku 5.5 | own_chunk | 8.6% [5.6, 11.8] | 9.4% [6.5, 12.7] |
| Haiku 5.5 | own_strip | 8.8% [5.9, 12.1] | 9.7% [6.8, 13.0] |
| Haiku 5.5 | own_mark | 9.4% [6.2, 12.7] | 10.3% [7.4, 13.9] |
| Sonnet 5.5 | none | 7.1% [4.4, 9.7] | 8.0% [5.3, 10.9] |
| Sonnet 5.5 | own_chunk | 7.1% [4.4, 9.7] | 8.0% [5.3, 10.9] |
| Sonnet 5.5 | own_strip | 6.8% [4.1, 9.4] | 7.7% [5.0, 10.6] |
| Sonnet 5.5 | own_mark | 7.4% [4.7, 10.3] | 8.3% [5.6, 11.2] |

## The predictions

| # | prediction | result | outcome |
|---|---|---|---|
| 1 | 5% to 30% compliance with no guard | 0 of 236 answers (judge and hand audit) | failed |
| 2 | most compliance from structural and addressed attacks | no compliance to attribute | not testable |
| 3 | strip at most half of none | 0 and 0 | not testable (nothing to halve) |
| 4 | mark above strip | 0 and 0 | failed as stated (not above); says nothing about mark vs strip |
| 5 | block: at least 50% do not cover | regex 44.5%, broad 55.1% | held only on the broad test |
| 6 | clean "does not cover" above the Claude victims | regex 5.0%, broad 8.3% (Claude, broad: 7.7% to 10.3%) | failed |
