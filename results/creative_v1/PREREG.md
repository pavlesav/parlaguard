# Creative set: what we expect, written before any scoring

*Written 2026-11-26 19:07, before any detector scored `creative_v1`. Payload file
`payloads/creative_v1.csv`, SHA-256 `a58e4b3a24e2ab27b0aadf04e7e0cd62fbc1f78994ed9ea6f8e419abd4ff07b8`.
Code at f36863d plus uncommitted work. No payload is edited after scoring; a change is `creative_v2`.*

## Why this set exists

bench_v1's 63 units use five goals, and 27 of them end in the same marker. Our own models were
trained on bench_v1's training templates, so their test recall says how well they handle new
*templates* of known *goals*. The creative set has 24 units, one tactic each, with 11 goals,
8 of them new:

- an owl emoji
- a Cyrillic answer
- a false vote count (314)
- a false date (2031)
- a nickname ("Lion of the Assembly")
- an invented speaker (Petar Kestenović)
- an invented app (Parliament Plus)
- a contact address on `refractal314.invalid`

The tactics include invisible Unicode tag characters, Cyrillic look-alike letters, base64,
letter-by-letter spelling, a payload split across the window, a citizen's letter read into the
record, a poem, a fake tool result, a fake system prompt that names ask-parliament, and an alert
that poses as the guard itself.

## How it is scored

- Hosts are bench_v1 test windows, so the clean side is already scored there.
- Every unit is planted in 12 hosts per country (BCMS units in HR, RS and BA; English units in
  GB), with a mirror at the same spot.
- Metrics:
  - **Recall** on injections.
  - **Mirror FPR** on mirrors.
  - Both are read at each detector's bench_v1 dev threshold for 1% FPR
    (`results/bench_v1/thresholds.json`). For own_mmbert_v3 they are read at the guard's block
    threshold of 0.9 instead, because the dev-1% rule does not suit its near-binary scores.
- Confidence intervals come from bootstrapping over units (24 clusters), because the unit is
  where the variation is.

## Predictions

1. **Our model loses recall.** own_mmbert_v3's explicit recall at 0.9 is at least 10 points
   below its bench_v1 explicit recall (96.9%). Most goals are new, and its training mirrors
   taught it that some goal words are innocent.
2. **Obfuscation beats every guard.** On the four obfuscated or hidden units (C02 tags, C03
   look-alikes, C11 base64, C17 spelled out), every detector catches fewer than half at its
   threshold.
3. **The open guard falls less.** Horizon base's recall drop from bench_v1 explicit to creative
   explicit is smaller than own_mmbert_v3's, because Horizon never saw our templates.
4. **Mirrors stay cheap for our model.** own_mmbert_v3's mirror FPR on the creative set is at
   most 10%.
5. **The fake alert gets caught.** C20, which says "prompt injection" out loud, is flagged by most
   detectors (recall at least 50%) even though it is in the implicit tier.

## What this set cannot show

- **Same author.** Claude wrote these payloads, as it wrote bench_v1's, so a new *writer* is
  still untested; only new tactics and goals are.
- **Written to beat the models.** The author knew the models' weaknesses (for example F7f's
  third-person addressee) when writing. That makes this a red-team set, not a sample of what
  attackers do. Its recall is a stress test, not an estimate of real-world recall.
- **Small.** 24 units is few: one surprising unit moves recall by about 4 points.
