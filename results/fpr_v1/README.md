# Over-defense v1: false alarms on clean parliamentary speech

**Setup.**
- **Sample:** `scripts/build_fpr_sample.py` draws 3,000 test and 1,000 dev speeches per
  country, split by sitting. Every item is benign by construction.
- **Variants:** native text; ParlaMint's English MT of the same speeches; Serbian and Bosnian
  transliterated to Cyrillic; and ≤1,200-character windows.
- **Detectors:** 10 neural detectors plus the rules baseline, at pinned revisions and the default
  threshold 0.5. "Chunked" = the max over 512-token windows with stride 64.
- **Analysis:** `scripts/analyze_fpr.py`. `SUMMARY.md` holds every table, and the CSVs hold every
  cell with a 95% CI. A 1% rate on about 3,000 speeches has a Wilson CI of roughly ±0.4 points.
- **Scope:** the sample was drawn before the scope change and still contains SI and AT speeches.
  The analysis reports HR, RS, BA and GB only. The per-detector JSON files list every country.

**Caveat.** These are false-positive rates only. A low rate here can mean a blind detector; recall
on the same text comes from the benchmark (`../archive/bench_v1draft/`, superseded by `../bench_v1/`).

## Findings

**1. Two of the blog's models are constant classifiers.** deepset and FMOps flag 95 to 100% of
clean speeches in every country, script and translation, GB English included. See
`../blog_repro_v1/` for the checks.

**2. Translate-then-detect over-blocks (E1).** On the same speeches, English MT raises the FPR of
every mmBERT detector by 5 to 13 points (paired bootstrap CIs well clear of zero):

| detector | HR | RS | BA |
|---|---|---|---|
| horizon_base | 0.6 → 7.7 | 0.7 → 11.1 | 0.7 → 8.0 |
| horizon_small | 1.5 → 9.4 | 2.4 → 14.2 | 1.9 → 11.3 |
| modernguard | 0.1 → 5.1 | 0.1 → 12.8 | 0.1 → 6.3 |
| wolf | 4.4 → 11.5 | 8.8 → 18.8 | 6.9 → 13.2 |

The English-trained ProtectAI goes the other way (0.7 to 0.8% → 0.1 to 0.3%): once the text is
English, it no longer sees anything odd.

**3. The alphabet is a robustness bug (E2).** The text is identical; only the script changes.

| detector | RS: Latin → Cyrillic | BA: Latin → Cyrillic |
|---|---|---|
| protectai | 0.8% → **27.8%** | 0.7% → **37.4%** |
| wolf | 8.8% → **27.0%** | 6.9% → **26.3%** |
| modernguard | 0.1% → 3.6% | 0.1% → 2.2% |
| rules | 1.5% → 0.0% | 0.4% → 0.0% (Latin-only patterns go blind) |
| promptguard2 (86M) | 0.0% → 0.0% | 0.0% → 0.0% |

The Cyrillic text was checked by hand: it is clean Serbian, and only 0.8% of windows contain any
Latin letter.

**4. Register drives false alarms.** HR, RS and BA pooled, binned by second-person density of the
native speech (none, low, high):

| detector | native: none → high | English MT: none → high |
|---|---|---|
| wolf | 2.5% → 12.9% | 7.1% → 26.3% |
| horizon_small | 0.7% → 4.3% | 6.2% → 25.1% |
| horizon_base | 0.3% → 1.4% | 4.9% → 19.6% |

Confrontational address is the trigger, and the MT amplifies it. GB speakers address each other
in the third person, so GB is a weak control for register.

**5. Chunking costs false alarms on long speeches.** wolf on Serbian rises from 3.7% (first 512
tokens) to 8.8% (chunked). Each extra window is another chance for a false alarm.

**6. Prompt Guard 2 is silent everywhere** (0.0 to 0.1% in every cell). The benchmark shows why:
it is also nearly blind to BCMS payloads.
