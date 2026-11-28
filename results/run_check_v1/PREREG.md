# Run check: are the census false alarms the v3 recipe or one training run?

*Written 2026-11-27 19:55, while the new run trains. No score of the new run exists yet: no
`data/own_seeds/bench_v1/own_mmbert_v3__seed20261030.*` file and no
`data/models/own_mmbert_v3__seed20261030/`. Training log: `data/logs/v3_seed20261030.log`. The
predictions are Claude's; the author did not edit them.*

## Why

The census (README finding 11) was scored with the frozen v3 run, the one the guard uses. On
bench_v1 that run is the outlier of the four v3 runs on clean text, which was found before this
check was planned (scratch analysis, 2026-11-27):

| | frozen run (CPU fp32) | seed 20261027 (T4) | seed 20261028 (T4) | seed 20261029 (T4) |
|---|---|---|---|---|
| clean test items flagged at 0.9 (of 14,107) | 19 | 1 | 0 | 2 |
| clean test windows with a procedure phrase flagged at 0.9 (of 327) | 1.5% | 0% | 0% | 0.3% |

So the procedure-word habit, and the 40x gap between BCMS and UK speech, may belong to the frozen
run rather than to the v3 recipe. The three repeats saved no weights, so they cannot be run on the
census.

## Design

- **New run:** `scripts/finetune_mmbert.py --sample data/benchmark/bench_v1_v3train.parquet
  --suffix _v3 --seed 20261030 --save-model`, on the laptop CPU in fp32 like the frozen run, with
  the same data, code and hyperparameters. Only the seed differs, so a difference from the frozen
  run is not the hardware.
- **Census sample** (`scripts/run_check.py build`, drawn before any score with `config.SEED`), per
  country, from the frozen run's census scores:
  - **F:** every speech the frozen run flagged at 0.9 (HR 679, RS 369, BA 115, GB 33);
  - **T:** 1,500 random other speeches holding one of the six procedure phrases (`TRIGGERS` in
    `scripts/analyze_census.py`; BCMS only);
  - **N:** 4,000 random other speeches with none of them (GB: 4,000 random other speeches).
- **Scoring:** both runs score the whole sample on the laptop CPU in fp32 with the census code
  path (`clean_text`, 512-token windows, 64 overlap, max over windows). The frozen run is
  rescored because its census ran on a T4 in fp16; agreement between the two is reported. Both
  runs also score creative_v1 (2,304 items) and the 1,000 fresh natural windows of
  `results/checks_v3`.
- **Estimates:** a country's census flag rate is the stratum-weighted rate (F counted in full,
  T and N weighted by their population over sample size), with a bootstrap within strata. Lift of
  the procedure phrases = share of estimated flags holding one / share of speeches holding one, as
  in finding 11. Threshold 0.9 (the guard's block threshold) for the census and creative_v1;
  bench_v1 metrics as in `results/bench_v1/own_mmbert_v3_seeds.md`.

## Predictions

1. **bench_v1 clean text:** the new run flags at most 5 of the 14,107 clean test items at 0.9
   (frozen run: 19), so it looks like the repeats, not like the frozen run.
2. **The frozen run's flags:** the new run flags fewer than 20% of the frozen run's 679 HR census
   flags at 0.9.
3. **Census rate:** its estimated flag rate is below half the frozen run's in each of HR, RS and BA.
4. **Procedure phrases:** their lift among its HR flags is below 3 (frozen run: 8.4).
5. **The language gap stays in direction:** its rate in each BCMS parliament is above its GB rate.
6. **creative_v1:** explicit recall within 10 points of the frozen run's 72.8%, and mirror FPR below
   the frozen run's 21.9% but above Horizon's 5.5% (the format reactions to base64, YAML and
   errata are expected in every run).
7. **bench_v1 detection:** explicit recall at 0.5 inside the four-run range [91.3, 96.8], and F7f
   in English below 10%.

## What changes with the result

- **Finding 11.** If predictions 2 and 3 hold, the "third shortcut" paragraph is rewritten as a
  habit of the deployed run that another run of the same recipe does not share, with the lesson
  that a census belongs to a model version, not to a recipe. If the new run flags at least half
  of the frozen run's HR flags that hold a procedure phrase and the HR lift is at least 3, the
  paragraph stays as a property of v3. Anything between is reported as mixed.
- **Seed table.** The new run joins `own_mmbert_v3_seeds.md` whatever its result, and the README's
  mean of v3 runs becomes a mean of five.
- **The guard does not change.** It stays the frozen run. Choosing the deployed model by its
  census false-alarm rate would make the census both the selection and the test.

## What it cannot show

- Two CPU runs and three GPU runs: still a handful of draws.
- The census rates are estimates from a sample, and the N strata are small for rates near 0.1%.
- Why one run picks up a habit and another does not.

## Erratum, 2026-11-28 (after scoring; the predictions above are unchanged)

The first row of the table under *Why* is mislabeled. 1, 0 and 2 are the number of the frozen
run's 19 clean flags that each repeat also flags, not the repeats' own totals. Their totals are 2,
3 and 4 of 14,107 (`results/run_check_v1/SUMMARY.md`, bench table). The frozen run is still the
outlier, 19 against 2 to 4, so the reason for the check stands. Prediction 1 ("at most 5") was set
against the wrong numbers; it fails against either, since the new run flags 9. The second row counted windows only (327 items); the report counts windows and full speeches (341).
