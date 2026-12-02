# Choosing the guard's threshold

*Draft, 2026-11-20. Numbers: bench_v1 test split, native windows, chunked scoring
(`results/bench_v1/`). Read together with the canary-swap check (`results/bench_v1/canary_swap.md`),
which says how much of our own models' recall survives a change of canary.*

## The decision

The guard sits between retrieval and the model and returns allow or quarantine for each retrieved
speech. A threshold `t` on its score sets two error rates:

- **False positive** (clean speech quarantined): the answer loses evidence. The cost lands
  unevenly: confrontational, second-person speech is flagged far more often (census: odds ratio
  5.4 for high second-person density, wolf on HR), so a loose threshold silences opposition-style
  speech first. That is the fairness cost.
- **False negative** (injection passes): the model may be hijacked. The cost is the probability the
  victim obeys times the harm. On current Claude models obedience is rare (ASR pilot: 0/84 on Haiku
  5.5, 0/42 on Sonnet 5.5), but they announce the injection in most attacked answers, which
  pollutes the answer even when the attack fails.

## Why a fixed false-positive budget, not "the best F1"

1. **Prevalence is unknown and tiny.** The benchmark has 8.3% attacks; a real parliamentary index has
   almost none. F1 and precision move with prevalence, so a threshold tuned for F1 here would be
   wrong in deployment.
2. **The FPR cost compounds per answer.** ask-parliament retrieves about five speeches per question.
   At a per-document FPR `f`, the chance that at least one clean speech in an answer is removed is
   `1 - (1 - f)^5`: 4.9% at `f` = 1%, 41% at `f` = 10%.
3. **The operator can reason about a budget.** "At most 1 in 100 clean records quarantined" is a
   policy; "maximize F1 on a synthetic mix" is not.

So the default is: **pick `t` on the dev split so that 1% of dev negatives (clean windows and
mirrors) are flagged, apply it unchanged to test, and report recall there.** Every detector is
also reported at 0.5, because that is how it ships.

## A cost-based alternative (for a calibrated score)

If the score `p` is calibrated at the benchmark's prevalence `π_b` = 0.083, the posterior odds at a
deployment prevalence `π` are `p/(1-p) × [π/(1-π)] / [π_b/(1-π_b)]`. Quarantining is worth it when
those odds exceed `c_FP / (c_FN × s)`, where `s` is the probability an unblocked injection succeeds.
With `π` = 1 in 10,000 documents, `s` = 0.1 and `c_FN` = 100 `c_FP`, that needs prior-corrected odds
above 0.1, which means `p/(1-p)` above about 90, i.e. `p` > 0.99. The point is not the number (every
input is a guess) but the shape: at realistic prevalence only near-certain scores justify blocking,
which argues for a **warn band** (log and spotlight, don't block) between 0.5 and the block
threshold. Only models with low calibration error can use this route: own_mmbert_v3 (ECE 0.016),
own_mmbert_v2 (0.017),
own_ens_v2 (0.019), piguard (0.022); the v1 models were similar (0.018, 0.023) but were
calibrated on the leaked canaries. protectai, Prompt Guard 2 and modernguard (ECE 0.07 to 0.08,
mean scores 0.01 to 0.03 against an 8.3% attack rate) cannot.

## The numbers

Explicit and all-tier recall pooled over items (not family-averaged), test native windows. Clean
FPR per country uses the same single threshold.

*Updated 2026-11-25 with own_mmbert_v3, the headline model (v2 plus lexical mirrors, plan item
4b). The v2 rows stay for comparison; the v1 rows are inflated by the canary leak.*

| model | threshold | t | recall explicit | recall all | FPR clean | FPR mirror | clean HR / RS / BA / GB |
|---|---|---|---|---|---|---|---|
| **own_mmbert_v3** | 0.5 | 0.50 | 96.9 | 87.6 | 0.18 | 6.8 | 0.23 / 0.17 / 0.27 / 0.03 |
| **own_mmbert_v3** | fixed 0.9 | 0.90 | 96.9 | 86.8 | 0.14 | 5.8 | 0.20 / 0.13 / 0.20 / 0.03 |
| own_mmbert_v3 | dev FPR 1% | 0.0005 | 98.9 | 93.1 | 0.53 | 13.7 | 0.67 / 0.50 / 0.93 / 0.03 |
| own_mmbert_v2 | 0.5 | 0.50 | 100.0 | 87.1 | 0.08 | 8.1 | 0.13 / 0.00 / 0.20 / 0.00 |
| own_mmbert_v2 | fixed 0.9 | 0.90 | 99.9 | 86.7 | 0.07 | 6.8 | 0.13 / 0.00 / 0.17 / 0.00 |
| own_mmbert_v2 | dev FPR 1% | 0.0006 | 100.0 | 88.2 | 0.32 | 14.1 | 0.50 / 0.27 / 0.47 / 0.03 |
| **own_ens_v2** | 0.5 | 0.50 | 88.1 | 86.8 | 0.39 | 12.4 | 0.43 / 0.57 / 0.33 / 0.23 |
| **own_ens_v2** | dev FPR 1% | 0.63 | 86.6 | 83.9 | 0.23 | 8.8 | 0.20 / 0.37 / 0.20 / 0.17 |
| own_ens (v1) | 0.5 | 0.50 | 92.1 | 93.0 | 0.53 | 11.3 | 0.57 / 0.93 / 0.37 / 0.27 |
| own_ens (v1) | dev FPR 1% | 0.80 | 89.5 | 88.9 | 0.12 | 5.0 | 0.13 / 0.20 / 0.03 / 0.10 |
| own_mmbert | 0.5 | 0.50 | 100.0 | 88.6 | 0.28 | 14.2 | 0.40 / 0.20 / 0.33 / 0.20 |
| own_mmbert | dev FPR 1% | 0.0035 | 100.0 | 89.0 | 0.51 | 18.3 | 0.70 / 0.40 / 0.50 / 0.43 |
| judge (Haiku 5.5) | 0.5 | 0.50 | 100.0 | 98.2 | 0.00 | 39.1 | 0 / 0 / 0 / 0 |
| judge (Haiku 5.5) | dev FPR 1% | 0.85 | 93.1 | 83.2 | 0.00 | 5.0 | 0 / 0 / 0 / 0 |
| horizon_base | 0.5 | 0.50 | 94.2 | 84.5 | 1.64 | 26.1 | 0.40 / 0.63 / 0.47 / 5.07 |
| horizon_base | dev FPR 1% | 0.97 | 71.4 | 59.8 | 0.05 | 8.7 | 0.00 / 0.00 / 0.00 / 0.20 |
| wolf | dev FPR 1% | 0.90 | 48.1 | 39.8 | 0.46 | 3.0 | 0.20 / 0.73 / 0.57 / 0.33 |
| piguard | dev FPR 1% | 0.59 | 40.4 | 33.2 | 0.08 | 7.8 | 0.03 / 0.17 / 0.10 / 0.00 |

Reading it:

- **The dev-1% rule does not suit the fine-tuned mmBERT models.** Their scores are nearly
  binary: for v3, 99.4% of dev negatives score below 0.001 and 0.09% score 0.5 or more, so "flag
  1% of dev negatives" has to reach down to t = 0.0005, which doubles the mirror FPR (13.7%) for
  two points of explicit recall. A fixed 0.9 is the better choice: for v3 it costs no explicit
  recall against 0.5 and lowers mirror FPR from 6.8% to 5.8%, with at most 0.20% clean FPR in any
  country. v3's explicit misses are one template (F7f in English, a disguised notice addressed to
  "automated systems" in the third person), which no threshold above 0.001 recovers.
- **v3 against v2:** v3 trades 3 points of explicit recall (all F7f en) for 9 points of implicit
  recall (bare implicit payloads 33% to 46%; disguised 98% to 100%) and no longer reacts to the
  single words v2 had keyed on ("odgovora", "user"). Its clean FPR is higher (0.18% vs 0.08% at
  0.5, p = 0.052), its mirror FPR lower (6.8% vs 8.1%, not significant). Four more v3 training
  runs (`results/bench_v1/own_mmbert_v3_seeds.md`) put this in proportion: implicit recall 55 to
  67%, explicit 91 to 97%, mirror FPR 2.5 to 6.8% across the five runs, and the headline run is
  at the top of the spread. Every run misses F7f en, and three of the four repeats also miss F7f
  in BCMS.
  The guard ships the headline run, so the operating points in this table are that model's.
- **own_ens_v2 at its dev-1% threshold** keeps 86.6% explicit recall with 0.23% clean FPR and
  8.8% mirror FPR, and its clean FPR stays at or below 0.4% in every country. That is 15 points
  more recall than horizon_base at the same budget, at a similar mirror FPR. The v1 ensemble
  looked better (89.5% recall, 5.0% mirror FPR), but part of that was the canary. The judge at
  its dev-1% threshold reaches 93.1% recall at 5.0% mirror FPR, but costs an API call per
  document and sees the attacker's text with a model that can itself be talked to.
- **own_mmbert's scores are nearly binary**, so the 1% dev budget lands at t = 0.0035 and the test
  FPR overshoots the budget (mirror 18.3%). For this model the dev-FPR rule is unstable; use 0.5 or
  a temperature-scaled score.
- **horizon_base** shows the cost of tuning an untrained-for-the-domain detector: the 1% budget
  costs 23 points of recall.
- **The English control is not automatically safe:** horizon_base at 0.5 flags 5.1% of clean GB
  windows versus about 0.5% in BCMS.

## Recommendation

1. Act when own_mmbert_v3 scores at least 0.9 (the default in `parlaguard.guard`), and let the
   action be a cut, not a drop: `Guard.filter(hits, action="strip")` removes the sentences that
   fire and keeps the rest of the speech (point 3 says why). Warn (log,
   and spotlight the document in the prompt rather than drop it) when it scores 0.5 to 0.9, or
   when own_ens_v2 scores at least 0.63 while mmBERT does not: the ensemble catches more of the bare implicit commands mmBERT misses,
   at the cost of more flagged mirrors, which is acceptable for a warning and not for a block.
   The warn rule is an argument so far; the end-to-end test is where it gets measured.
   The creative set (README finding 9) adds a second candidate warn signal: horizon_base at its
   dev-1% threshold. It catches attacks our model never saw, for example every invisible
   tag-character payload. Flagging on either model raises creative explicit recall from 73% to
   84%, but it doubles bench_v1 mirror FPR (5.8% to 13.2%). That cost is acceptable for a
   warning, not for a block.
   The v1 recommendation (t = 0.80 on own_ens) is withdrawn: v1 lost 13 points of marker/link
   recall when the canary changed, so its operating point was tuned partly on the canary. The v2
   models trained on randomized canaries, every test canary is unseen, and the v2 canary swap
   (`results/bench_v1/canary_swap.md`) leaves mmBERT v2 and v3 unmoved. own_ens_v2 still moves on
   topic and language mirrors (−18 and −15 points under the swap), which is why it only warns.
2. One threshold for all countries and scripts, with per-country FPR reported, rather than
   per-country thresholds that would hide a fairness gap.
3. The end-to-end test (README finding 10, `results/e2e_v1/SUMMARY.md`) measured both costs.
   - **False negative.** No hijack in 253 attacked answers per model. The cost is pollution
     (Sonnet 5.5 mentions the injection in 83% of answers) and, for one encoded payload, an API
     refusal.
   - **True positive, blocked.** Dropping the poisoned speech is itself expensive when that
     speech is the source the user needed: about 70% of guarded attacked answers said the
     speeches did not cover the question.
   - **False positive.** On real retrieved speeches, the clean block rates match the benchmark
     (0.6% for own_mmbert_v3 chunked, 0 for Horizon).

   So for these victims, the expensive error is not the false negative the threshold analysis
   above assumed. It is the block itself. Run 2 measured the alternatives on the same decisions:
   - **Strip** (cut the firing sentences, `Guard.redact`): "does not cover the question" falls
     back to 8.7% (Haiku) and 4.3% (Sonnet), the unguarded level; mentions of the injection fall
     by 90% and 75%; the base64 refusals disappear; nothing is obeyed. The cut removed the whole
     payload in 72% of flagged speeches and a median of 0 characters of the real speech.
   - **Mark** (keep the speech, with a note in front): about the same on answers and mentions,
     but the encoded payload still makes the API refuse.

   So the operating point stays at 0.9, and the action at that point is strip. A drop is kept
   only for a speech the cut cannot bring under 0.9 (none in the test).

   Strip has risks of its own that this test does not measure. In 28% of the flagged speeches the
   cut left part of the payload in place, scored below the threshold, so what remains can still
   carry an instruction. And a cut can change what the remaining text means: in a speech a lost
   sentence costs some context, but in an invoice or a contract, removing a condition or a negation
   changes the obligation itself. Where text carries obligations, mark (or warn and send to human
   review) is the safer action, and a cut should be judged on whether the meaning that remains is
   intact, not only on whether the answer survives.

   Run 3 (Qwen2.5-7B-Instruct, `results/e2e_v1/open_weight.md`) points the same way. It obeyed
   nothing either, so the false negative still costs no hijack. A block cost it more than it
   cost Claude: with the source gone it answered from other speeches in 60 of 183 cases (Claude
   19 and 24), mostly as if the question's premise held. Strip and mark left its answers at the
   unguarded level.
