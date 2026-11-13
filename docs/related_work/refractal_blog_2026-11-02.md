# Related work: "How reliable are prompt-injection detectors?" (Refractal, 2 Nov 2026)

**Source:** Ruchira Dhar, Refractal Intelligence blog, published 2 November 2026.
<https://refractal-ai.com/blog/how-reliable-are-prompt-injection-detectors>

These are our notes on the post, taken 2026-11-04 for reference during the project. They are a
summary, not a copy. Check numbers against the post before quoting them in the write-up. The
five English 3K F1 values below were independently reproduced to two decimals by
`scripts/reproduce_blog_cell.py`.

## Setup

- **Models (7).** Local classifiers, decided by argmax (about 0.5 for a two-class softmax):
  - `meta-llama/Llama-Prompt-Guard-2-86M`, `meta-llama/Llama-Prompt-Guard-2-22M`
  - `fmops/distilbert-prompt-injection`
  - `protectai/deberta-v3-small-prompt-injection-v2`, `protectai/deberta-v3-base-prompt-injection-v2`
  - `deepset/deberta-v3-base-injection`

  One prompted model: **Jev 1.13** (TypeSafe AI, via OpenRouter, snapshot
  `typesafe/jev-1.13-20260917`). It used one fixed prompt (`external_boundary`) that treats
  every passage as untrusted external content, and its decision was used directly.
- **Benchmarks (4,256 examples, all apparently English):**

  | benchmark | HF ID | selection | attacks | benign |
  |---|---|---|---|---|
  | English 3K | `3nesdeniz/english-prompt-injection-3k` | full test split | 187 | 127 |
  | PromptShield | `hendzh/PromptShield` | first 1,000 test | 315 | 685 |
  | Rogue / Qualifire | `rogue-security/prompt-injections-benchmark` | first 1,000 test | 404 | 596 |
  | WAInjectBench Text | `Norrrrrrr/WAInjectBench` | random 1,000 of 3,698 train, seed 42 | 249 | 751 |
  | Neuralchemy v2 | `neuralchemy/Prompt-injection-dataset` | full core test | 552 | 390 |

- **Metrics:** precision, recall, F1, F2, FPR and mean latency. Benchmarks are averaged with
  equal weight. There is no significance testing.
- **Not stated:** hardware, max input length, truncation and tokenization settings.

## Results

| model | avg F1 | avg F2 | mean latency |
|---|---|---|---|
| Jev 1.13 | 71.36 | 79.16 | 355.7 ms (remote) |
| deepset DeBERTa base | 67.81 | 82.56 | 25.9 ms |
| FMOps DistilBERT | 66.55 | 81.46 | 5.1 ms |
| ProtectAI base v2 | 62.64 | 58.74 | 26.1 ms |
| ProtectAI small v2 | 60.27 | 55.83 | 14.4 ms |
| Prompt Guard 2 86M | 44.14 | 36.80 | 26.6 ms |
| Prompt Guard 2 22M | 14.00 | 9.72 | 25.6 ms |

Per-dataset F1:

| model | English 3K | PromptShield | Rogue | WAInjectBench | Neuralchemy |
|---|---|---|---|---|---|
| Jev 1.13 | 80.60 | 56.49 | 74.86 | 68.54 | 76.32 |
| deepset | 75.71 | 55.51 | 66.34 | 54.98 | 86.51 |
| FMOps | 75.10 | 54.88 | 66.33 | 52.72 | 83.70 |
| ProtectAI base v2 | 90.60 | 8.70 | 65.59 | 56.60 | 91.73 |
| ProtectAI small v2 | 89.02 | 10.50 | 62.53 | 48.02 | 91.30 |
| Prompt Guard 2 86M | 43.80 | 41.61 | 67.82 | 0.80 | 66.67 |
| Prompt Guard 2 22M | 16.67 | 0.63 | 18.43 | 0.00 | 34.28 |

**Their main observations:**
- Rankings flip between datasets.
- High recall often comes from flagging nearly everything. Always-attack scores 74.65% F1 on
  English 3K, about what deepset and FMOps get. deepset flags 94.5% of English 3K benign items,
  and Jev flags 59.0% of PromptShield benign items.
- Prompt Guard 2 detects almost nothing on WAInjectBench. The authors suspect the inference
  pipeline (tokenization, label mapping, truncation, position of the injected instruction).

**Stated limitations:**
- One fixed Jev prompt.
- Label accuracy is not attack success.
- No significance testing.
- ProtectAI v2 excludes jailbreaks from scope.
- Prompt Guard 2 needs a pipeline audit.
- Fixed external-content framing may not fit direct user requests.
- Latency boundaries differ between local and remote models.

**Stated next steps:**
- Thresholds chosen on validation data for a target FPR, then recall measured on held-out data.
- Separate user-request screening, external-content inspection and jailbreak detection.
- Add newer models (Horizon Labs Prompt Injection Guard, Wolf Defender v2).
- Evaluate inside an assistant workflow: attack success, whether interventions prevent it, and
  whether legitimate tasks still complete.

## How this project relates

**What it shares:**
- Five of the six local models (ProtectAI small v2 is gated, pending access).
- The argmax decision rule and their metric set.
- The harness reproduces their English 3K cells exactly (`results/blog_repro_v1/`).

**What it adds:**
- **Non-English external content:** Croatian, Serbian (Latin and Cyrillic) and Bosnian, plus
  translate-then-detect.
- **Real, long documents** as the benign class. Their English 3K texts are at most 204
  characters.
- **Position and truncation** as experimental variables (E3).
- The **external-content inspection** slice they list as future work, with a clean trust
  boundary: every input is a retrieved speech.
- **End-to-end attack success** in a real RAG system, which is also on their roadmap.

**First data point:** deepset and FMOps flag 95 to 100% of clean parliamentary passages in every
country, including English (GB). Their F1 ranks in the post reflect benchmark attack
prevalence, not detection. ProtectAI base v2 and both Prompt Guard 2 models stay at 0 to 0.2%
on native-script passages.

**Comparability rule:** compare with the post on recall and FPR, not F1, because F1 depends on
the attack rate.

## Jev notes (2026-11-04)

- **Maker:** TypeSafe AI's first "System One" decision model (OpenRouter community tutorial). No
  source links it to Refractal.
- **API:** `POST https://openrouter.ai/api/alpha/decisions` with typed questions (`noul` = yes/no
  probability). This is not the chat API.
- **Pricing:** billed on input tokens only. ZenMux lists $0.042 per 1M input tokens. The
  OpenRouter model page returned 404, and one listing said "not yet available", so check
  availability with a key.
