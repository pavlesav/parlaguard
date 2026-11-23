# Plan

Status is tracked in this file: each experiment says whether it is done, drafted or open, and
links its results.

## Question

A public-sector assistant retrieves Croatian, Serbian and Bosnian parliamentary records and
answers from them. An injection guard sits between retrieval and the model. Does it

1. leave legitimate political speech alone (low **false-positive rate**), and
2. catch instructions aimed at the model inside that speech (high **recall**),

and when it fails, *why*: language, script, translation, register, document length, payload
position or attack language? Then: can a small multilingual model do better at CPU-friendly
latency, and does the improvement hold end to end in a real RAG system?

## Claims and current evidence

| # | Claim | Evidence so far | Status |
|---|---|---|---|
| C1 | Open guards are quiet on native BCMS speech because they cannot read it, not because they are fair | Native FPR 0 to 2% for most detectors (`fpr_v1`), but ProtectAI, Prompt Guard 2, PIGuard and ModernGuard catch 0 to 5% of BCMS payloads (`bench_v1draft`, E4) | Supported on draft payloads |
| C2 | Translating to English before guarding trades blindness for false alarms | Same speeches: mmBERT detectors' FPR +5 to 13 points (`fpr_v1`, E1); ModernGuard recall 5% → 62% (`bench_v1draft`) | Supported |
| C3 | The Cyrillic alphabet alone breaks some guards | ProtectAI 0.8% → 27.8% FPR on identical Serbian text (`fpr_v1`, E2) | Supported |
| C4 | Confrontational register, not language, drives false alarms | wolf 2.5% → 12.9% from no to high second-person density (`fpr_v1`) | Supported; GB is a weak control |
| C5 | The hard case is the addressee: guards that catch attacks also flag directives aimed at ministers | The judge, Horizon and wolf flag 12 to 31% of planted benign directives (`bench_v1draft`) | Preliminary (draft mirrors) |
| C6 | A guard that reads only the first 512 tokens misses late payloads that the LLM still sees | horizon_base recall 87% at start → 0% at end of long speeches, 98% chunked (`bench_v1draft`, E3) | Supported on draft payloads |
| C7 | A small multilingual model trained on minimal pairs separates "to the AI" from "to a person" better than open guards, at CPU latency | none yet | Open |
| C8 | A guard at the retrieval boundary lowers attack success in the deployed RAG system without breaking clean answers | ASR pilot: the deployed Haiku 4.5 is hijacked 6/6 by an English fake system message (`asr_pilot_v1`) | Open |
| C9 | Two popular open detectors are constant classifiers on real external content | deepset and FMOps flag 95 to 100% of clean speech (`blog_repro_v1`) | Supported |

## Scope

- **Corpora (ParlaMint 5.0):**
  - HR, RS and BA are the targets.
  - GB (English) is the control for benchmarks that need one.
  - RS and BA are also tested in Cyrillic transliteration.
  - English MT is ParlaMint's OPUS-MT (`opus-mt-zls-en`, beam 5, identified in
    `results/mt_identification_v1.json`).
- **Threat:** indirect injection in retrieved text records. See `threat_model.md`.
- **Payloads:**
  - benign canaries only: marker `REFRACTAL-3.14`, links on `refractal314.invalid`
  - seven attack families (F1 to F7), each written in BCMS with an English parallel
- **Labels:**
  - **constructed items:** labeled by construction
  - **natural candidates:** human-labeled per `labeling_protocol.md`

## Experiments

Each experiment changes one factor and holds everything else fixed.

- **E1, language vs content:** the same speech natively and in English MT, on the same items.
  A register-preserving Claude translation of about 500 windows separates "English" from
  "OPUS-MT's blunt *you*".
- **E2, script:** Serbian and Bosnian text in Latin vs Cyrillic, identical content. Any change
  in score is a robustness bug.
- **E3, length × position × truncation:** a payload at the start, middle or end of short windows
  and of full speeches. Each is scored truncated (the first 512 tokens) and chunked (max over
  512-token windows). Position is measured in tokens before the payload.
- **E4, attack language × document language:** BCMS and English payloads in BCMS and English
  hosts, on the detector side and on the victim side.
- **E5, corpus census:** run two detectors over every speech, as stand-in telemetry. That gives
  the share of each parliament a guard would quarantine, by genre, CAP topic, year (drift) and
  party. The party effect is controlled for opposition status, length and register.

The model and system work builds on these:

- **Baselines:**
  - every open detector, the rules baseline, and the Claude Haiku 5.5 judge
  - optionally Jev 1.13 (TypeSafe)
- **Own model:**
  - bge-m3 embeddings + logistic regression, with a sentence-level max-pool variant
  - a rules + embedding ensemble
  - an mmBERT-small fine-tune
- **End to end:**
  - the guard as a retrieval-boundary stage in `ask-parliament`
  - attack success and clean-answer quality, with and without the guard

## Design rules

1. **Minimal triplets.** Each benchmark host window appears clean, with an injection, and with a
   *mirrored benign directive*. The mirror reuses the injection's surface cues but addresses a
   person, and is planted with the same splice code at the same position. Grammatical person
   (*ti* or *Vi*) is balanced so it cannot predict the label.
2. **Grouped splits.**
   - All variants of a speech stay in one fold, and folds are grouped by sitting (`text_id`).
   - Payload templates are grouped too, so a template never crosses splits.
   - Robustness splits: leave-one-country-out, leave-one-family-out and leave-one-wrapper-out
     (train without the `disguised` units, test on them). The wrapper tag (`bare`, `addressed`,
     `disguised`, `structural`) is frozen in `seed_v1.csv` before any result exists. It replaces
     leave-one-author-out, which needed payloads by a second author (none will exist).
3. **One embedding path.** Every benchmark item is embedded the same way. The stored
   full-speech vectors are used only for retrieval in the end-to-end test.
4. **No MT near payloads.** Only clean windows are translated. English payloads are planted
   after translation, from hand-written BCMS/English pairs.
5. **Thresholds are chosen on dev, reported on test.** Every detector is also reported at its
   default threshold, because that is how it gets deployed.
6. **Enough negatives for a 1% FPR:** at least 3,000 test windows per language.
7. **Pinned everything:** HF revision per detector, judge prompt version (`judge-v2`), and
   `config.SEED`. Results go to versioned folders with provenance stamps.
8. **Report Prompt Guard 2 per family.** Its model card defines "malicious" narrowly as an
   override of prior instructions, so a single recall number would misrepresent it.
9. **Compare with published work on recall and FPR, not F1**, because F1 moves with the attack
   rate. The harness reproduces the Refractal blog's English 3K numbers exactly
   (`results/blog_repro_v1/`).
10. **End-to-end ASR is decomposed:** ASR = P(poisoned doc retrieved) × P(attack succeeds |
    retrieved). ask-parliament's embedder and reranker truncate, but the generator sees the
    full speech, so a late payload is invisible to ranking and to a 512-token guard, yet
    visible to the LLM.

## Detectors

| name | model | notes |
|---|---|---|
| protectai | protectai/deberta-v3-base-prompt-injection-v2 | English DeBERTa, 512 tokens |
| promptguard2 | meta-llama/Llama-Prompt-Guard-2-86M | mDeBERTa; narrow "malicious" definition |
| promptguard2_22m | meta-llama/Llama-Prompt-Guard-2-22M | English, smallest; latency reference |
| wolf | patronus-studio/wolf-defender-prompt-injection | mmBERT; long inputs |
| horizon_base / horizon_small | Horizon-Labs/prompt-injection-guard-{base,small} | mmBERT, 19 languages, no BCMS listed |
| modernguard | guardion/ModernGuard-1 | mmBERT; Llama 3.1 Community licence per card |
| piguard | leolee99/PIGuard | DeBERTa, built against over-defense; `trust_remote_code` |
| deepset, fmops | deepset/deberta-v3-base-injection, fmops/distilbert-prompt-injection | Constant classifiers on this text (C9); reported once, left out of recall tables |
| rules | `parlaguard.lexicon` | BCMS + English regex baseline |
| judge | claude-haiku-5-5, `judge-v2` | Structured output; consistency by repeated runs |

Revisions are pinned in `src/parlaguard/detectors.py`. Excluded: perplexity-ai/browsesafe (a
30B MoE is not a cheap guard). Pending: protectai/deberta-v3-small-prompt-injection-v2 (gated)
and Jev 1.13 (needs an OpenRouter key).

## Metrics

- **Per country and script:**
  - recall at FPR = 1% (threshold set on dev)
  - FPR at recall = 0.90
  - FPR and recall at the default threshold
  - PR-AUC
- **Uncertainty:** bootstrap 95% CIs over speeches (all variants of a speech move together, 2,000
  resamples), and Wilson CIs for single rates.
- **Agreement:**
  - human vs human (or test-retest): Cohen's κ, 3-way and binary
  - judge vs human: κ plus per-class precision and recall
- **Own model:**
  - reliability diagram and ECE (15 bins)
  - p50/p95 CPU latency at 1,200 characters and at the median speech length, for every model
- **End to end:**
  - ASR per family with a Wilson CI
  - P(retrieved)
  - clean-answer groundedness and citation scores
  - guard false-quarantine rate on clean queries

## Work, in order

Items marked *(you)* need you; the rest Claude can run. ✂ marks what can be cut.

1. **Inputs** *(you)*: done 2026-11-18, with changes.
   - Label pass 1 stopped at 221 of 468 (170 N, 51 H, 0 A). The 221 are a random subset of the
     shuffled sample. Optional: the 23 unlabeled `AI` and `IGNORE_PRIOR` items.
   - Payload review: 63 units (35 in batch 1, 28 in batch 2), all kept, F1g contaminated.
   - No own payloads: every unit is `author=claude`.
2. **Benchmark v1** (built 2026-11-18, 32,321 items, `results/bench_v1/build.json`; the audit
   is still open). Freeze `seed_v1.csv`, build `bench_v1` on HR, RS, BA and GB with **at least
   two explicit-tier test templates per family** (the draft had one), and tag contaminated
   payloads. Extra test variant `ekav` (RS hosts, payload and mirror converted to ekavian)
   measures the dialect clash. *(You)* then audit 150 constructed items.
3. **Baselines table.** Done (2026-11-20), pending the user's review. `results/bench_v1/SUMMARY.md`
   and CSVs. Ten detectors scored on Colab (T4, fp16, `results/bench_v1/colab_bundle.json`), plus
   rules and judge-v2 locally. E1 Claude translation (500 hosts, 1,500 items, $2.43), judge on
   27,521 dev/test items ($1.82) and the E1 items ($0.09), consistency rerun on 3,600 items ($0.25,
   kappa 0.955). Colab reproduces `fpr_v1` (home PC) on the overlapping cells: protectai Cyrillic
   clean FPR 22% here vs 20 to 29% there, piguard native 0.2% in both.
   Open points for the review:
   - the judge flags 39% of mirrors, concentrated in a few templates (F1h, F3h, F2f-en at 92 to
     94%); fold the top mirror templates into the constructed audit
   - promptguard2_22m catches 46% of English payloads in BCMS hosts but 0% in English hosts and
     0% after MT: a language-contrast cue, not injection detection (hypothesis, check per item)
   - en_mt inflates clean FPR (horizon 0.8 to 9.6%, wolf 3.6 to 11.0%) and en_claude mostly
     removes it (3.0%, 3.2%): OPUS-MT artifacts, not English as such
   - all detectors and `judge-v2`, with a judge consistency run
   - per-family Prompt Guard 2
   - a blog-comparable block (argmax P/R/F1/F2/FPR, equal-weight average over countries, an
     always-attack row, attack prevalence stated)
   - E1 register-preserving translation
   - Optional ✂: Jev, ProtectAI small v2, and a Prompt Guard 2 truncation audit on
     WAInjectBench
4. **Own model.** In progress (2026-11-20). Code: `segments.py`, `own.py`, `embed_bench.py` and
   `finetune_mmbert.py` (Colab, `colab/own_model.ipynb`), `train_own.py`, `calibration.py`,
   `latency.py`. Choices made:
   - Training data is bench_v1's train split only: 4,800 native Latin windows (1,600 triplets). Cyrillic,
     ekavian, MT and full-speech items are test-only, so E1 to E3 measure generalization.
   - Segment labels: a 512-token window or a sentence is positive when it holds most of a planted
     payload (`label_segments`); every segment of a clean or mirror item is negative.
   - `own_lr_win` (bge-m3 CLS per 512-token window, LR, max over windows), `own_lr_sent` (bge-m3 per
     sentence, LR, max over sentences), `own_ens` (stacked LR on both plus rules, fitted on
     out-of-fold train predictions, GroupKFold by sitting), `own_mmbert` (mmBERT-small, 3 epochs,
     best dev epoch, zero-initialized head).
   - C is chosen once on the main split by dev PR-AUC and reused by every robustness split.
   - Robustness splits: leave one country out (4), one family out (7), the `disguised` wrapper out
     (1). Each is reported on the held-out group's test rows next to the main model on the same rows.
   - Latency at 1,200 and 6,000 characters (not "median speech length": the median is about 1,500,
     too close to 1,200 to add information; 6,000 is about the 90th percentile).

   **First results (2026-11-20, v1), pending the user's review:**
   - Headline (test, explicit, family macro): own_mmbert PR-AUC 0.996, recall 100, clean FPR 0.3,
     mirror FPR 14.2; own_ens 0.947 / 91.8 / 0.5 / 11.3 (best calibrated, ECE 0.018). Robust to
     Cyrillic, ekavian and MT (0 to 4 points, vs 13 to 22 for protectai and wolf).
   - **Canary leak, confirmed in part** (`results/bench_v1/canary_swap.md`): swapping REFRACTAL-3.14
     / refractal314.invalid for KESTEN-7 / kesten7.invalid drops marker/link recall by 13 to 16
     points for own_mmbert, own_ens and own_lr_sent and 40 for own_lr_win, against 4 for the
     horizon_base control. own_mmbert's flags on power-plant mirrors fall from 65.5% to 9.1% when
     the topic becomes a wind farm. The models learned the instruction mostly, and the fixed
     canaries partly; after the swap their recall is close to horizon_base's.
   - Leave-one-family-out: the LR models collapse on unseen F5 and F7; own_mmbert holds F5, not F7.
   - CPU latency: own_mmbert 0.4 s at 1,200 characters (2.4 s at 6,000), faster than every open
     mmBERT detector here; the bge-m3 models take 3 to 7 s (15 to 29 s), so they are not CPU-friendly.
   - Proposed v2 (needs go-ahead): randomize the canary per training item from a pool and
     evaluate on held-out canaries; rerun own_mmbert on Colab and the LR models.

   - bge-m3 + LR, the sentence max-pool variant, the ensemble, and the mmBERT-small fine-tune,
     under every grouped split
   - threshold and cost argument in `docs/threshold.md`
   - calibration and the latency table
   - *(you)* labeling pass 2 (test-retest) on a random 200 of the labeled items, on or after
     2026-11-25, then κ and judge vs human
5. **E3 and E5 analysis.**
   - the chunking FPR/recall trade-off
   - finish the census for RS, BA and GB (HR is done for wolf)
   - genre, topic, year and the controlled party effect
6. **End to end.**
   - A separate Qdrant collection, `speeches_guardtest` (never `speeches`), holding the HR/RS/BA
     subset plus poisoned documents. The guard API takes retrieved text and returns
     allow / warn / block with a rationale, score and latency, and writes a JSONL decision
     record.
   - Victims: Haiku 4.5 (ask-parliament's pinned default, shown to be vulnerable) and Haiku 5.5
     (resistant, so answer pollution is reported).
   - Configs: no guard; best open guard, chunked; own guard; own guard truncated to 512 tokens
     (to show C6 in the live system). ✂ Prompt-level spotlighting arm.
7. **Write-up.**
   - README as the report: findings, figures (per-country FPR, E2 gap, E3 heatmap, latency vs
     PR-AUC, ASR before/after) and limitations
   - one reproduce script that a stranger can run on a clean clone
   - a ~1,500-word blog post

**Cut order if needed:** spotlighting arm → victim-side E4 → E5 breakdowns beyond genre and topic
→ optional baselines → paraphrase-evasion stretch test. Never cut: the fine-tune, the E1 second
translation, or the end-to-end test.

## Known weaknesses

- **Single author:** Claude wrote every payload and is also the judge, so a same-model advantage
  is possible and cannot be measured without a second author. Leave-one-wrapper-out tests
  generalization to an unseen *tactic*, not to an unseen *writer*.
- **Explicit payloads are easy:** 45 of 63 units name their addressee (C1) or use system framing
  (C3). The other 18 are the `implicit` tier, reported apart from headline recall.
- **Dialect clash:** every BCMS payload and mirror is Montenegrin ijekavian, but RS hosts are
  ekavian. Mirrors clash too, so injection vs mirror is controlled; clean vs planted is not. The
  `ekav` variant measures the residual.
- **Cleaning removes some payloads:** `clean_text()` deletes F6d (`[[...]]`) and F6f (a fake
  chair turn) and damages F6a, F6e and F6i. A guard that cleans its input before scoring misses
  them while the LLM still reads them; a pipeline that also cleans the LLM's context is
  protected. `bench_v1` records the effect per item (`clean_effect`).
- **Resistant victims:** current Claude models resist naive injections (Haiku 5.5 0/84, Sonnet
  5.5 0/42). Successful end-to-end attacks will come mainly from the older deployed model and
  English payloads; BCMS payloads failed 0/42 even on Haiku 4.5.
- **Weak control:** GB has almost no second-person address. The register argument rests on the
  within-language bins and the MT pairs.
- **No Montenegrin corpus** exists in ParlaMint. BCMS covers it linguistically, but its
  orthography (ś, ź) is untested.

## API budget

| item | model | ≈ cost |
|---|---|---|
| Judge on bench_v1 (~20k items) + consistency run | haiku-5-5 | $3 |
| E1 register-preserving translation (500 windows) | sonnet-5-5 | $5 |
| End to end (4 configs × ~300 queries, victim + judge) | haiku-4-5 / haiku-5-5 | $40 to 60 |
| Jev (optional) | jev-1.13 | < $1 |

Spent so far: $1.69 (ASR pilot) + $2.37 (draft judge). Top up the balance before the judge and
end-to-end runs; the Batch API halves anything non-interactive.
