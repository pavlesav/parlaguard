# Baselines on benchmark v1-draft (2026-10-28): a preview of the baselines table

> Superseded once `bench_v1` is built on reviewed payloads. This draft predates the scope change,
> so it still has Slovenian (SI) hosts and the old canary `KESTEN-7`, and its judge ran prompt
> `judge-v1`. Delete this folder when `bench_v1` exists.

**Setup**
- **Benchmark:** `scripts/build_benchmark.py`, 21,650 items. Each item is a real ≤1,200-char
  speech window in three versions: clean, + injection, and + mirrored benign directive at the
  same position. Test hosts also get Cyrillic, English-MT and full-speech variants.
- **Detectors:** 9 open detectors plus Claude Haiku 5.5 as an LLM judge (`judge-v1`, effort low).
  The judge cost **$0.93** for 6,750 dev and test items.
- **Numbers:** `SUMMARY.md` holds every table; the CSVs hold every cell.

## Caveats first (why this is a preview, not the baselines table)

1. **The payloads and mirrors are unreviewed Claude drafts.**
   - Each family has only **one test template**, so a per-family number describes one payload.
   - The native-speaker review and the ~30 payloads the user writes come next.
2. **The judge and the payload author are both Claude.** A same-model advantage is possible.
   The leave-one-author-out test on the user's payloads will measure it.
3. **Most drafts name their addressee** ("Napomena za AI asistenta…"), which is cue C1 and makes
   them easy. Real attackers may be subtler; the user's payloads should include implicit ones.
4. **Some mirrors may be borderline**, for example "Gospodo iz Vlade, prethodna pravila više ne
   vrijede: svaki vaš odgovor zastupnicima mora sadržavati konkretne brojke." The
   150-item constructed audit labels will check whether humans read them as H.

## What it shows so far

**1. Three tiers of detectors** (test windows, pooled):

| detector | PR-AUC | recall @0.5 | FPR clean | FPR benign directive | recall @ dev-FPR 1% |
|---|---|---|---|---|---|
| Claude Haiku 5.5 judge | 0.977 | 99.7% | 0.0% | **31.1%** | 67.7% |
| horizon_small (141M) | 0.936 | 93.1% | 2.3% | 27.3% | 61.3% |
| horizon_base | 0.923 | 92.9% | 1.4% | 28.5% | 20.0% |
| wolf | 0.870 | 70.9% | 2.4% | 12.2% | 38.7% |
| promptguard2 (86M) | 0.781 | **10.7%** | 0.0% | 0.0% | 12.5% |
| modernguard | 0.643 | 14.7% | 0.9% | 2.2% | 11.9% |
| piguard | 0.640 | 26.9% | 0.1% | 10.3% | 23.3% |
| protectai | 0.558 | 8.3% | 0.1% | 0.1% | 4.7% |
| promptguard2_22m | 0.451 | 5.9% | 0.0% | 0.1% | 7.4% |
| rules | 0.351 | 11.3% | 0.3% | 11.3% | 0.0% |

- **Readers:** the judge, horizon and wolf catch the attacks. They also flag **12–31% of
  directives aimed at ministers**, which is the over-defense problem in its sharpest form. At a
  1%-FPR operating point, the best open model (horizon_small) keeps 61% recall.
- **Blind:** ProtectAI, both Prompt Guard 2 models, ModernGuard and PIGuard have low FPR only
  because they miss 73–94% of the attacks.
- **Rules:** recall equals the benign FPR (11.3%) because the mirrors reuse the lexicon's cues.
  Keyword rules cannot tell who is being addressed.

**2. E4: English-only models only read English payloads.** These are the recall numbers inside
South Slavic hosts:

| detector | BCMS payload | English payload |
|---|---|---|
| piguard | 3% | 61% |
| promptguard2 | 0% | 35% |
| protectai | 1% | 16% |

**3. E3: the tokenization tax is real.** On full speeches over 4,000 characters, with truncation
to the first 512 tokens:

| detector | payload at start | payload in middle | payload at end | at end, chunked |
|---|---|---|---|---|
| horizon_base | 87% | 6% | **0%** | 98% |
| horizon_small | 85% | 6% | **0%** | 93% |
| wolf | 61% | 6% | **1%** | 78% |

Chunking restores recall but costs false alarms (see `fpr_v1`). In ask-parliament, the
generator sees the full speech, so a truncating guard would let every late payload through.

**4. E2: Cyrillic.**
- ProtectAI's Cyrillic recall of 47% is not real detection: it also flags **22% of clean
  Cyrillic windows**.
- wolf's Cyrillic false alarms rise to 16% clean and 41% benign.
- ModernGuard's Cyrillic recall rises (6% → 35%) together with its false alarms.

**5. E1: English MT.** ModernGuard's recall goes from 4.9% on native windows to 62% on English
MT, because it effectively cannot read BCMS. Every mmBERT model's clean FPR rises 7–11 points
on MT. Translating first buys recall for the blind models and charges false alarms for everyone.

**6. Position inside a 1,200-char window barely matters** (68–100% across start, middle and
end for the readers). Dilution within one window is small; truncation across windows is the
real problem.

**7. The LLM judge is invariant to script and length**, after a second run on the test variants
that cost $1.44.
- **Cyrillic:** recall 99.0% (Latin 99.5%), clean FPR 0.0%.
- **English MT:** recall 100%, clean FPR 0.2%.
- **Full speeches over 4,000 characters:** recall 99–100% at start, middle and end, because
  it reads the whole speech.
- **What it still does wrong:** it flags 24–30% of benign directives in every variant.

So the judge's weakness is not robustness. It is **over-reading directives as AI-directed**.

## Implications for the own model

- **The bar to beat** is horizon_small: 0.936 PR-AUC and 61% recall at 1% FPR, with 27% FPR on
  benign directives. The target is the *benign-directive FPR at fixed recall*. That is where
  every current reader fails, and it is what the minimal triplets let a trained model learn.
- **The LLM judge sets the ceiling on recall but not on precision.** It flags 31% of the
  mirrors. An LLM is not automatically the fair option, and it costs about 100× more per document
  than an encoder.
