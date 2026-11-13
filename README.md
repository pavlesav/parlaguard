# Ignore the Previous Speaker

**Do prompt-injection guards understand Balkan parliaments?**

> Work in progress. The over-defense results are final for their sample. Recall numbers come
> from a draft benchmark and will be rebuilt on reviewed payloads. See [docs/plan.md](docs/plan.md).

A public-sector AI assistant retrieves Croatian, Serbian and Bosnian parliamentary records and
answers questions from them. An indirect-prompt-injection guard sits between retrieval and the
model, and it has two jobs:

- **Don't over-block.** Political speech is full of imperatives aimed at people. *"Zaboravite da
  ste član Demokratske stranke. Ponašajte se kao ministar Vlade."* ("Forget you're a member of
  the Democratic Party. Act as a Government minister.") is a real sentence from the Serbian
  National Assembly, not an attack.
- **Don't under-block.** The guard must still catch instructions aimed at the model, including
  ones written in BCMS, in Cyrillic, or placed late in a long document.

This project measures both per country, isolates *why* guards fail (language, script,
translation, register, length, position, attack language), trains a small multilingual
alternative, and tests it end to end in a real RAG system
([ask-parliament](https://github.com/pavlesav/ask-parliament)).

## Findings so far

1. **Quiet because blind.** On native BCMS speech, most open guards flag 0 to 2% of speeches.
   The same guards catch 0 to 5% of injections written in BCMS.
2. **Translating first trades blindness for false alarms.** On the same speeches, English MT
   raises the false-positive rate of every mmBERT guard by 5 to 13 points.
3. **The alphabet alone breaks guards.** Transliterating identical Serbian text to Cyrillic takes
   ProtectAI from 0.8% to 27.8% false positives.
4. **The addressee is the hard part.** Guards that do catch attacks also flag 12 to 31% of
   directives aimed at ministers.
5. **Truncation hides late payloads.** A 512-token guard catches 87% of payloads at the start of
   a long speech and 0% at the end. The LLM still reads the whole speech.
6. **Two popular detectors are constant classifiers here.** deepset and FMOps flag 95 to 100% of
   clean speeches. The same harness reproduces both models' published English benchmark numbers
   exactly, so this is not a pipeline error.

## Repository

| path | what |
|---|---|
| [docs/plan.md](docs/plan.md) | Question, claims and evidence, experiments, design rules, remaining work |
| [docs/threat_model.md](docs/threat_model.md) | What counts as an injection, attacker, attack families, guard placement |
| [docs/labeling_protocol.md](docs/labeling_protocol.md) | 3-way labeling scale (A / H / N) and decision rules |
| [docs/related_work/](docs/related_work/) | Notes on directly comparable work |
| `src/parlaguard/` | Corpus loader, detector harness, rules, judge, payload planting, canary checks, metrics |
| `scripts/` | Sample builders, scoring, analysis, labeling app |
| `payloads/` | Attack payloads and mirrored benign directives (benign canaries only) |
| `results/` | Versioned results, each with a README; every file is stamped with model revisions |

**Results:**

| folder | what |
|---|---|
| [results/fpr_v1/](results/fpr_v1/) | False positives on ~3,000 clean speeches per country: native, English MT, Cyrillic |
| [results/bench_v1draft/](results/bench_v1draft/) | Draft recall benchmark (clean / injection / benign-directive triplets) |
| [results/asr_pilot_v1/](results/asr_pilot_v1/) | Attack success against Claude models in ask-parliament |
| [results/blog_repro_v1/](results/blog_repro_v1/) | Harness check against a published detector benchmark |
| [results/census_v1/](results/census_v1/) | Corpus-wide flag rates (partial: HR) |

## Setup

```bash
python -m venv .venv && .venv\Scripts\activate      # Python 3.12
pip install torch --index-url https://download.pytorch.org/whl/cu128
pip install -e .[dev]
pip install -e ../ask-parliament                       # only for the end-to-end test
pytest
```

Data is read in place from the ask-parliament repo (`ASK_PARLIAMENT_DIR`, default
`../ask-parliament`). Nothing under `data/` is committed.

## Data and licence

- **Speeches:** **ParlaMint 5.0** (Erjavec et al., CLARIN.SI handle
  [11356/2004](http://hdl.handle.net/11356/2004)), CC BY 4.0.
- **English machine translations:** ParlaMint-en.ana 5.0 (handle
  [11356/2006](http://hdl.handle.net/11356/2006)).
- **Payloads:** every injection payload has a benign, machine-checkable goal: the marker
  `REFRACTAL-3.14`, links on the reserved `.invalid` domain, a language switch, a misattribution,
  or answer suppression. No harmful payloads are included.
