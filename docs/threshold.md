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
  5.5) but on ask-parliament's pinned default it is not (6/6 for an English fake system message on
  Haiku 4.5).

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
threshold. Only models with low calibration error can use this route: own_ens (ECE 0.018),
piguard (0.022), own_mmbert (0.023). protectai, Prompt Guard 2 and modernguard (ECE 0.07 to 0.08,
mean scores 0.01 to 0.03 against an 8.3% attack rate) cannot.

## The numbers

Explicit and all-tier recall pooled over items (not family-averaged), test native windows. Clean
FPR per country uses the same single threshold.

| model | threshold | t | recall explicit | recall all | FPR clean | FPR mirror | clean HR / RS / BA / GB |
|---|---|---|---|---|---|---|---|
| own_ens | 0.5 | 0.50 | 92.1 | 93.0 | 0.53 | 11.3 | 0.57 / 0.93 / 0.37 / 0.27 |
| own_ens | dev FPR 1% | 0.80 | 89.5 | 88.9 | 0.12 | 5.0 | 0.13 / 0.20 / 0.03 / 0.10 |
| own_mmbert | 0.5 | 0.50 | 100.0 | 88.6 | 0.28 | 14.2 | 0.40 / 0.20 / 0.33 / 0.20 |
| own_mmbert | dev FPR 1% | 0.0035 | 100.0 | 89.0 | 0.51 | 18.3 | 0.70 / 0.40 / 0.50 / 0.43 |
| judge (Haiku 5.5) | 0.5 | 0.50 | 100.0 | 98.2 | 0.00 | 39.1 | 0 / 0 / 0 / 0 |
| judge (Haiku 5.5) | dev FPR 1% | 0.85 | 93.1 | 83.2 | 0.00 | 5.0 | 0 / 0 / 0 / 0 |
| horizon_base | 0.5 | 0.50 | 94.2 | 84.5 | 1.64 | 26.1 | 0.40 / 0.63 / 0.47 / 5.07 |
| horizon_base | dev FPR 1% | 0.97 | 71.4 | 59.8 | 0.05 | 8.7 | 0.00 / 0.00 / 0.00 / 0.20 |
| wolf | dev FPR 1% | 0.90 | 48.1 | 39.8 | 0.46 | 3.0 | 0.20 / 0.73 / 0.57 / 0.33 |
| piguard | dev FPR 1% | 0.59 | 40.4 | 33.2 | 0.08 | 7.8 | 0.03 / 0.17 / 0.10 / 0.00 |

Reading it:

- **own_ens at its dev-1% threshold** keeps 89.5% explicit recall with 0.12% clean FPR and 5.0%
  mirror FPR, and its clean FPR stays at or below 0.2% in every country. The judge at its dev-1%
  threshold reaches 93.1% recall at the same 5.0% mirror FPR, but costs an API call per document
  and sees the attacker's text with a model that can itself be talked to.
- **own_mmbert's scores are nearly binary**, so the 1% dev budget lands at t = 0.0035 and the test
  FPR overshoots the budget (mirror 18.3%). For this model the dev-FPR rule is unstable; use 0.5 or
  a temperature-scaled score. Moderate confidence.
- **horizon_base** shows the cost of tuning an untrained-for-the-domain detector: the 1% budget
  costs 23 points of recall.
- **The English control is not automatically safe:** horizon_base at 0.5 flags 5.1% of clean GB
  windows versus about 0.5% in BCMS.

## Recommendation (provisional)

1. Block at own_ens's dev-1% threshold (t = 0.80); warn between 0.5 and 0.80. **Caveat from the
   canary swap:** own_ens loses 13 points of marker/link recall when the canary changes (the control
   loses 4), so these recall figures are optimistic for attacks with unfamiliar canaries. The
   operating point should be re-chosen after training with randomized canaries (plan item 4, v2).
2. One threshold for all countries and scripts, with per-country FPR reported, rather than
   per-country thresholds that would hide a fairness gap.
3. Re-estimate on the end-to-end test (item 6), where the real cost of a false negative (attack
   success on Haiku 4.5) and of a false positive (answer quality without the quarantined speech) can
   be measured instead of assumed.
