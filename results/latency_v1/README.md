# CPU latency v1: what one retrieved document costs each guard

**Setup** (`scripts/latency.py`, 2026-11-20).
- **Machine:** the author's laptop, Intel Tiger Lake (4 cores, 8 threads), torch 2.15 CPU build,
  4 torch threads, fp32, nothing else running.
- **Call:** one document at a time, as a retrieval-boundary guard would see it: tokenization,
  splitting into 512-token windows (64-token overlap), every window scored, max taken.
- **Texts:** 10 clean native test windows from HR, RS and BA nearest to 1,200 characters (about
  one window, close to the median speech) and 10 nearest to 6,000 characters (about the 90th
  percentile of speech length, several windows). 3 warm-up calls, then 30 timed calls.
- `latency.csv`: p50 and p95 in milliseconds. Prompt Guard 2 is missing (gated weights, no token
  on this machine).

**Reading it.**
- Absolute numbers are specific to this laptop; the ranking is what transfers. A server CPU or
  batching several retrieved documents would be several times faster for every model.
- The bge-m3 models (`own_lr_win`, `own_lr_sent`, `own_ens`) are the slowest here: bge-m3 is an
  XLM-R large encoder (568M parameters), and the sentence model runs it once per sentence. They are
  not CPU-friendly; the fine-tuned mmBERT-small (`own_mmbert`) is.
- The v2 models (randomized training canaries) have the same architectures, so their latency is
  the v1 row of the same name.
- DeBERTa-v3 models (ProtectAI, PIGuard, deepset) are slow on this CPU relative to their size.
  That matches DeBERTa's disentangled attention cost, but it was measured once; treat a factor of
  two either way as noise.

**int8 (2026-11-27, `scripts/quantize_check.py`, [int8.md](int8.md)).** Dynamic int8 quantization
of every Linear layer of own_mmbert_v3 makes it 1.5 to 1.6 times faster on this laptop (p50 342 to
225 ms at 1,200 characters, 1,940 to 1,228 ms at 6,000), but it is not a free speed-up: on 600 test
windows, decisions at 0.9 agree 95.5% of the time, the share of injections flagged falls from
85.5% to 77.0%, and some scores move by almost 1.0. Clean windows are unaffected. A usable int8
guard would need calibration or quantization-aware training and its own evaluation; the fp32
numbers above stand. Not part of the report.
