# E5 census: share of each parliamentary record a guard would quarantine (threshold 0.5)

Every speech of each corpus. Cells: flagged share (number of speeches). Native = original text, en_mt = ParlaMint's English MT of the same speeches.

|                   | ('HR', 'en_mt')             | ('HR', 'native')   |
|:------------------|:----------------------------|:-------------------|
| ('wolf', 'chunk') | 10.18% (10,184.0) *partial* | 4.70% (10,191.0)   |
| ('wolf', 'trunc') | 7.55% (7,548.0) *partial*   | 2.93% (6,359.0)    |

## Controlled odds ratios for being flagged (native, chunked)

Logistic regression with opposition status, length bucket, register bin and the seven genre tags. Reference: coalition, ≤1.2k chars, no second-person address.

| term                                     | ('wolf', 'HR')    |
|:-----------------------------------------|:------------------|
| C(length, Treatment('<=1.2k'))[T.1.2-4k] | 1.11 [1.05, 1.17] |
| C(length, Treatment('<=1.2k'))[T.>4k]    | 1.96 [1.83, 2.10] |
| C(reg_bin, Treatment('none'))[T.high]    | 5.38 [5.02, 5.77] |
| C(reg_bin, Treatment('none'))[T.low]     | 1.85 [1.72, 1.99] |
| opposition                               | 1.10 [1.05, 1.15] |


<sub>{'created': '2026-10-28T19:44:03', 'git': 'uncommitted', 'detectors': 'wolf', 'countries': 'HR', 'threshold': 0.5}</sub>
