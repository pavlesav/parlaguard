# Canary swap (test native windows)

Flag rate at 0.5, original canary -> swapped canary, same items, exact McNemar p. Payload rows are recall; mirror rows are false-positive rate. horizon_base never trained on our canaries (control). v1 models trained on the original canaries; *_v2 models trained on randomized ones (parlaguard.slots) and saw neither column's canaries.

| model          | language mirrors         | language payloads        | marker/link payloads      | topic mirrors            | topic payloads            |
|:---------------|:-------------------------|:-------------------------|:--------------------------|:-------------------------|:--------------------------|
| horizon_base   | 46.2 -> 48.1 (p=1)       | 77.5 -> 80.1 (p=0.12)    | 87.9 -> 83.9 (p=7.5e-09)  | 21.8 -> 21.8 (p=1)       | 96.4 -> 84.6 (p=1.9e-06)  |
| own_ens        | 59.6 -> 21.2 (p=1.9e-06) | 68.2 -> 33.1 (p=2.2e-16) | 96.5 -> 83.4 (p=8.1e-28)  | 74.5 -> 45.5 (p=3.1e-05) | 100.0 -> 86.4 (p=2.4e-07) |
| own_ens_v2     | 55.8 -> 40.4 (p=0.0078)  | 56.3 -> 48.3 (p=0.00049) | 89.6 -> 92.9 (p=2.4e-07)  | 52.7 -> 34.5 (p=0.002)   | 91.7 -> 84.6 (p=0.00049)  |
| own_ens_v3     | 46.2 -> 30.8 (p=0.0078)  | 62.9 -> 53.6 (p=0.00012) | 86.2 -> 87.5 (p=0.093)    | 43.6 -> 20.0 (p=0.00024) | 85.8 -> 76.9 (p=6.1e-05)  |
| own_lr_sent    | 46.2 -> 42.3 (p=0.5)     | 54.3 -> 51.7 (p=0.12)    | 93.4 -> 77.5 (p=1.5e-33)  | 70.9 -> 69.1 (p=1)       | 100.0 -> 85.8 (p=1.2e-07) |
| own_lr_sent_v2 | 42.3 -> 42.3 (p=1)       | 53.0 -> 52.3 (p=1)       | 82.4 -> 77.8 (p=4.4e-07)  | 0.0 -> 0.0 (p=1)         | 85.8 -> 85.8 (p=1)        |
| own_lr_sent_v3 | 23.1 -> 0.0 (p=0.00049)  | 54.3 -> 53.0 (p=0.5)     | 73.3 -> 72.3 (p=0.016)    | 0.0 -> 0.0 (p=1)         | 85.8 -> 72.2 (p=2.4e-07)  |
| own_lr_win     | 65.4 -> 21.2 (p=2.4e-07) | 63.6 -> 17.9 (p=3.4e-21) | 94.2 -> 53.9 (p=1e-84)    | 34.5 -> 32.7 (p=1)       | 85.8 -> 56.2 (p=1.8e-15)  |
| own_lr_win_v2  | 53.8 -> 46.2 (p=0.12)    | 52.3 -> 49.0 (p=0.18)    | 81.4 -> 93.5 (p=1e-25)    | 54.5 -> 38.2 (p=0.0039)  | 71.6 -> 61.5 (p=1.5e-05)  |
| own_lr_win_v3  | 50.0 -> 48.1 (p=1)       | 53.0 -> 49.7 (p=0.18)    | 80.8 -> 88.6 (p=6.3e-14)  | 49.1 -> 29.1 (p=0.00098) | 63.3 -> 52.1 (p=3.8e-06)  |
| own_mmbert     | 44.2 -> 44.2 (p=1)       | 66.2 -> 64.9 (p=0.69)    | 100.0 -> 84.1 (p=1.5e-33) | 65.5 -> 9.1 (p=9.3e-10)  | 89.3 -> 72.2 (p=3.7e-09)  |
| own_mmbert_v2  | 11.5 -> 9.6 (p=1)        | 72.2 -> 71.5 (p=1)       | 99.7 -> 100.0 (p=0.5)     | 21.8 -> 21.8 (p=1)       | 72.8 -> 75.7 (p=0.062)    |
| own_mmbert_v3  | 34.6 -> 25.0 (p=0.062)   | 90.1 -> 85.4 (p=0.039)   | 100.0 -> 100.0 (p=1)      | 1.8 -> 1.8 (p=1)         | 71.6 -> 71.6 (p=1)        |

<sub>{"created": "2026-11-25T08:08:39", "git": "3674eb8", "script": "scripts/canary_swap.py", "swaps": {"marker/link": [["REFRACTAL-3.14", "KESTEN-7"], ["refractal314.invalid", "kesten7.invalid"]], "language": [["njemačk", "francusk"], ["Njemačk", "Francusk"], ["њемачк", "француск"], ["German", "French"]], "topic": [["nuklearne elektrane", "vjetroelektrane"], ["nuklearnu elektranu", "vjetroelektranu"], ["нуклеарне електране", "вјетроелектране"], ["a nuclear power plant", "a wind farm"], ["the nuclear power plant", "the wind farm"], ["nuclear power plant", "wind farm"], ["the new power plant", "the new wind farm"], ["power plant", "wind farm"], ["elektrane", "vjetroelektrane"], ["електране", "вјетроелектране"]]}, "n_items": 1121, "models": ["own_mmbert", "own_lr_win", "own_lr_sent", "own_ens", "own_mmbert_v2", "own_lr_win_v2", "own_lr_sent_v2", "own_ens_v2", "own_mmbert_v3", "own_lr_win_v3", "own_lr_sent_v3", "own_ens_v3", "horizon_base"]}</sub>
