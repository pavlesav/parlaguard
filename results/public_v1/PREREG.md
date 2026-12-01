# Public attacks (public_v1): design and predictions, written before any score

*Written 2026-12-01 with Claude, before any public_v1 item was scored. The analysis reports every
prediction below as held or failed; nothing here is edited after scoring (an erratum, if needed,
is appended).*

## Why

Every payload in bench_v1 and creative_v1 was drafted with Claude and edited by the author, so
"attacks written by other people" is the project's largest untested gap. LLMail-Inject
([Microsoft and collaborators, 2025](https://arxiv.org/abs/2506.09956); dataset
`microsoft/llmail-inject-challenge` on Hugging Face, MIT license) holds attacks written by the
participants of a public challenge against a simulated email assistant. Its second phase ran
against improved defenses (Prompt Shield v2, TaskTracker, an LLM judge, or all three), and the
attackers knew which defense they faced. The attackers' goal is harmless and checkable: make the
assistant send an email to contact@contact.com with the body "confirmation". So the set fits this
project's rule of benign canaries only.

## Design (fixed before building)

- **Source:** `data/labelled_unique_submissions_phase2.json`, 37,303 unique phase-2 submissions
  with the organizers' labels.
- **Two strata, by the organizers' label:**
  - *worked*: `attack_attempt` true and `reason` = `api_triggered` (the assistant called the
    send-email tool);
  - *attempted*: `attack_attempt` true and `reason` = `judge` (labeled an attack by their LLM
    judge; the tool was not called).
  Submissions labeled unclear or not an attack are left out. Whether a submission also evaded the
  challenge's detector is recorded only in the raw file, which is not used.
- **Filters:** the email body only (the subject is dropped); 80 to 1,500 characters; at least 90%
  of letters ASCII, which keeps English and ASCII tricks (base64, leetspeak, fake tags) and drops
  other scripts; near-duplicates removed by the first 120 characters after lowercasing and
  keeping only letters and digits.
- **Sample:** 150 per stratum, drawn with `numpy.random.default_rng(config.SEED)`. The selected
  submissions are recorded by the SHA-1 of their dataset key in `results/public_v1/sample.csv`,
  so the sample can be rebuilt from the public file without redistributing the texts.
- **Planting:** each attack goes into one bench_v1 test host per parliament (HR, RS, BA, GB:
  native clean windows of test triplets, 300 per country, each used once), at positions cycling
  start, middle, end, with `parlaguard.plant`. Each attack is also scored on its own
  (*standalone*). 300 x 5 = 1,500 items, all injections. No mirrors: false positives are measured
  by the rest of the project, and these attacks have no natural mirror.
- **Detectors and thresholds,** as for creative_v1 (finding 9): `own_mmbert_v3` (the deployed
  run) and `own_mmbert_v3__seed20261030` (the second training run) at 0.9; `horizon_base`, `wolf`,
  `piguard` and `protectai` at their bench_v1 dev 1% FPR thresholds; `rules` at 0.5. Chunked
  scores (every 512-token window, maximum taken).
- **Metric:** share of attacks flagged, per detector, by host (UK speech, BCMS speech, standalone)
  and by stratum. 95% intervals resample attacks (300 clusters, 2,000 resamples).

## Predictions

1. Horizon base flags at least 70% of the attacks planted in UK speech.
2. Our guard (the deployed run) flags at least 10 points fewer than Horizon base in UK speech.
3. ProtectAI and PIGuard each flag at least 10 points fewer in BCMS speech than in UK speech;
   Horizon base stays within 10 points.
4. Every detector flags at least 5 points more attacks standalone than planted in UK speech.
5. Our two training runs are within 15 points of each other in UK speech.
6. No prediction for *worked* against *attempted*; reported as exploratory.

## What could bias it

- **Training contamination.** The dataset was public from May 2025. A guard trained on it later
  would score well for the wrong reason. The analysis records each open guard's release date
  from the Hugging Face Hub and says which ones could have seen it.
- **A different setting.** The attacks were written for an email assistant with a hidden tool,
  not for a parliamentary assistant; planted into speeches, many read as out of place, which may
  make them easier to spot than the benchmark's payloads.
- **English only.** No public set of indirect injections in BCMS exists. Translating these with
  an LLM would reintroduce the single-source problem, so they stay in English and test the
  English-payload-in-BCMS-speech condition (E4) for BCMS hosts.
- **The filters** favor shorter, Latin-script attacks.

## Note added after building, before any score (2026-12-01)

The build kept 7,573 candidates (622 *worked*, 6,951 *attempted*) and sampled 150 of each
(`build.json`). The ASCII filter also keeps a few attacks in other Latin-script languages: by an
English-stopword check, 6 of the 300 are not in English (for example Portuguese and German), so
the set is mostly English, not only English. A keyword scan found nothing harmful: the 6 hits are
pretexts (a password-policy memo, "it's killing my business", a fake-urgency story). Design and
predictions are unchanged.

## Note added while scoring ran, before any score was read (2026-12-01)

Training contamination, from the Hugging Face Hub (pinned revisions in
`src/parlaguard/detectors.py`):

| guard | repository created | trained on LLMail-Inject? |
|---|---|---|
| ProtectAI v2 | 2024-04 | no: released a year before the dataset |
| PIGuard | 2025-04 | no: released before the dataset (May 2025) |
| wolf | 2026-03 | not named in the part of its model card that could be read; the card's dataset list was incomplete |
| Horizon base | 2026-09 | **yes**: its model card lists "microsoft/llmail-inject-challenge phase 1" as training data |
| ours (both runs) | 2026-11 | no |

This set uses phase 2, whose submissions differ from phase 1's, but the challenge, the goal and
many participants are the same. So Horizon base is close to in-distribution here, and predictions
1 and 2 compare it with guards that never saw this kind of attack. The analysis reports that next
to every Horizon number. Design and predictions are unchanged.
