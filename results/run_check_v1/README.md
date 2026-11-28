# Run check v1: are the census false alarms the v3 recipe or one training run?

Design and predictions: [PREREG.md](PREREG.md), written before any score of the new run (with an
erratum added after scoring). Numbers: [SUMMARY.md](SUMMARY.md) (`run_check.py report`) and
[edges.md](edges.md) (`run_check.py edges`, added after the report, not pre-registered). Per-row
data: `census.csv`, `bench.csv`, `other.csv`, `edges.csv`.

## What was compared

The guard's v3 run (frozen 2026-11-25, laptop CPU, fp32, seed 20261027) against a new run of the
same recipe trained for this check (laptop CPU, fp32, seed 20261030; same data, code and
hyperparameters). Both scored a stratified sample of each census (every speech the frozen run
flags, 1,500 other speeches with a procedure phrase, 4,000 without), creative_v1 and the 1,000
fresh natural windows. Rates are stratum-weighted estimates with a bootstrap within strata.

## Outcome against the decision rule

| | prediction | result |
|---|---|---|
| 1 | the new run flags at most 5 clean bench_v1 test items at 0.9 | 9: failed |
| 2 | it flags under 20% of the frozen run's 679 HR census flags | 3.2%: held |
| 3 | its census rate is under half the frozen run's in HR, RS and BA | HR 37%, RS 47%, BA 61% of it: failed in BA |
| 4 | phrase lift among its HR flags under 3 | 2.1 (frozen 8.5): held |
| 5 | its rate in each BCMS parliament is above its GB rate | HR 0.117%, RS 0.125%, BA 0.153% vs GB 0.127%: failed |
| 6 | creative explicit recall within 10 points of 72.8; mirror FPR between 5.5 and 21.9 | 55.8 and 14.7: failed on recall |
| 7 | bench explicit recall in [91.3, 96.8]; F7f en under 10% | 91.9 and 0.0: held |

The rule in PREREG.md says the procedure-phrase paragraph of finding 11 becomes "a habit of the
deployed run" if predictions 2 and 3 both hold, stays if the new run shares at least half of the
frozen run's phrase flags with a lift of at least 3, and is "mixed" otherwise. Prediction 3 failed
in BA, so the formal outcome is **mixed**. The parts separate cleanly, though:

- **The procedure-phrase habit is the deployed run's.** The new run flags 22 of the frozen run's
  679 HR flags (3.2%; RS 4.9%, BA 1.7%) and 1.8% of those holding a phrase. Among its own flags the
  phrases have a lift of 2.1 (HR), 2.3 (RS) and 0.8 (BA), against 8.5, 6.2 and 10.1 for the frozen
  run rescored on the same CPU.
- **So is the gap between BCMS and UK speech.** The new run flags about 1 in 800 speeches in every
  parliament: 0.117% [0.040, 0.218] HR, 0.125% [0.045, 0.227] RS, 0.153% [0.053, 0.281] BA and
  0.127% [0.026, 0.229] GB. Those rest on few flags in the sampled strata (2 to 6 per stratum), so
  they are equal only within wide intervals. What the sample does rule out is the frozen run's UK
  rate for this run: it flags 5 of 4,000 random UK speeches the frozen run passes, where about 0.3
  would be expected at 0.007%.
- **The overall rate does not halve.** In HR and RS the new run's rate is under half the frozen
  run's; in BA it is 61%. Both runs false-alarm on real speech at rates of the same order (0.1 to
  0.3% of BCMS speech), on almost entirely different speeches.
- **The new run is not simply better.** It catches 55.8% of creative_v1 explicit attacks at 0.9
  (frozen 72.8%), flags 14.7% of their mirrors (21.9%), and on bench_v1 has PR-AUC 0.942 (0.992)
  and flags 9 clean test items at 0.9 (19; the T4 repeats 2 to 4).

## Added after the report: one token at the window's edge

Reading the new run's flags by deleting text showed that many hinge on the window's first or last
token: in a full 512-token window that cut a word in half, dropping the cut fragment takes the
score from about 1.0 to 0. `run_check.py edges` measures that for both runs ([edges.md](edges.md)):
up to 50 flags per country per run, the top window rescored without its first, middle or last
text token.

| run | flags read | top window is a full 512 tokens | dropping an edge token takes it below 0.9 | dropping the middle token |
|---|---|---|---|---|
| frozen (the guard) | 183 | 39% | 29% | 5% |
| new run | 78 | 56% | 44% | 5% |

So the fragility is not one run's: a third to a half of both runs' census flags sit on a single
token at the boundary, against about 1 in 20 for a token in the middle. Training windows are
items of 256 to 295 tokens on average, and 0.1% of them fill a whole 512-token window, so a full
window that ends mid-word is something neither run saw in training. This is consistent with the
two runs disagreeing on which speeches to flag (a flag that rests on one boundary token is a
property of the particular weights), but the check was designed after seeing the flags, so it is a
description, not a test.

## What it changes

- **README finding 11** says the BCMS-over-UK gap and the procedure-phrase shortcut belong to the
  deployed run, and that a census belongs to a model version, not to a recipe. The genre and party
  effects it explains are still the deployed run's.
- **The guard does not change.** It stays the frozen run. Choosing the run by its census rate would
  make the census both the selection and the test, and the new run is worse on later attacks.
- **The seed table** has five v3 runs (`results/bench_v1/own_mmbert_v3_seeds.md`).

## What it rests on

Two CPU runs and three T4 runs are a handful of draws. The new run's census rates come from 5,500
sampled speeches per BCMS country (4,000 in GB) besides the frozen flags, with 2 to 6 flags in
each random stratum. Why one run picks up a habit and another does not is not answered here. The edge test reads flags only; it does not say how
often the same edge sensitivity sits just under the threshold in unflagged speech.
