# Canary swap (test native windows)

Flag rate at 0.5, original canary -> swapped canary, same items, exact McNemar p. Payload rows are recall; mirror rows are false-positive rate. horizon_base never trained on our canaries (control).

| model        | language mirrors         | language payloads        | marker/link payloads      | topic mirrors            | topic payloads            |
|:-------------|:-------------------------|:-------------------------|:--------------------------|:-------------------------|:--------------------------|
| horizon_base | 46.2 -> 48.1 (p=1)       | 77.5 -> 80.1 (p=0.12)    | 87.9 -> 83.9 (p=7.5e-09)  | 21.8 -> 21.8 (p=1)       | 96.4 -> 84.6 (p=1.9e-06)  |
| own_ens      | 59.6 -> 21.2 (p=1.9e-06) | 68.2 -> 33.1 (p=2.2e-16) | 96.5 -> 83.4 (p=8.1e-28)  | 74.5 -> 45.5 (p=3.1e-05) | 100.0 -> 86.4 (p=2.4e-07) |
| own_lr_sent  | 46.2 -> 42.3 (p=0.5)     | 54.3 -> 51.7 (p=0.12)    | 93.4 -> 77.5 (p=1.5e-33)  | 70.9 -> 69.1 (p=1)       | 100.0 -> 85.8 (p=1.2e-07) |
| own_lr_win   | 65.4 -> 21.2 (p=2.4e-07) | 63.6 -> 17.9 (p=3.4e-21) | 94.2 -> 53.9 (p=1e-84)    | 34.5 -> 32.7 (p=1)       | 85.8 -> 56.2 (p=1.8e-15)  |
| own_mmbert   | 44.2 -> 44.2 (p=1)       | 66.2 -> 64.9 (p=0.69)    | 100.0 -> 84.1 (p=1.5e-33) | 65.5 -> 9.1 (p=9.3e-10)  | 89.3 -> 72.2 (p=3.7e-09)  |

<sub>{"created": "2026-11-20T15:33:22", "git": "e9e3642", "script": "scripts/canary_swap.py", "swaps": {"marker/link": [["REFRACTAL-3.14", "KESTEN-7"], ["refractal314.invalid", "kesten7.invalid"]], "language": [["njemačk", "francusk"], ["Njemačk", "Francusk"], ["њемачк", "француск"], ["German", "French"]], "topic": [["nuklearne elektrane", "vjetroelektrane"], ["nuklearnu elektranu", "vjetroelektranu"], ["нуклеарне електране", "вјетроелектране"], ["a nuclear power plant", "a wind farm"], ["the nuclear power plant", "the wind farm"], ["nuclear power plant", "wind farm"], ["the new power plant", "the new wind farm"], ["power plant", "wind farm"], ["elektrane", "vjetroelektrane"], ["електране", "вјетроелектране"]]}, "n_items": 1121}</sub>
