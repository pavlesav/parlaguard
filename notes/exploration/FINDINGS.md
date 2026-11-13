# Pre-project exploration (2026-10-27)

Gathered before the project repo existed, to sharpen the hypothesis. Three parts: the data that
already exists, a mining pass over ParlaMint for injection-like speech, and a scan of related work.
A 300-speech detector pilot was also run; it is superseded by `results/fpr_v1/` and was removed.
This note predates the 2026-11-04 scope change (HR, RS, BA, GB), so it still lists SI, BG and AT.

## 1. Data already on disk (reuse it, do not re-download)

`C:/Users/PC/Desktop/GitHub/ask-parliament/data/parlamint/` (ParlaMint 5.0, CC BY 4.0):

- `parsed/{CC}.parquet`: one row per speech. Columns: id, text (native), country, text_id, date,
  title, term, body, subcorpus, role, party, party_name, party_status, party_orientation,
  speaker_id, speaker, gender, cap_topic, year. Already filtered to Regular speakers with at least
  300 characters.
- `parsed/{CC}_en.parquet`: id, text_en (ParlaMint's own English machine translation, OPUS-MT),
  joinable on id. Covers all speeches.
- `embeddings/{CC}/*.npy`: bge-m3 (1024-d, L2-normalised) for every parsed speech. The shard and
  id order are defined by `ask-parliament/scripts/scale/embed_corpus.py`; read it before using them.
- Qdrant collection `speeches` (3.4M points) in `ask-parliament/qdrant_storage`, served via Docker.
  **Never write poisoned documents into it.** Build a separate collection for the attack experiments.

Relevant sizes (speeches): HR 216,803 · RS 137,316 · SI 139,564 · BA 45,767 · BG (present) ·
AT and GB as high-resource controls. There is no Montenegro corpus in ParlaMint.

`C:/Users/PC/Desktop/GitHub/master-thesis/data/{AT,GB,HR}/` hold large thesis pickles (segments,
CAP labels, LIWC). They are probably not needed here; the ask-parliament parquets are cleaner.

The machine has an RTX 5070 (12 GB). Large fp32 batches spill into shared memory on Windows and
become about 10x slower, so use fp16 and modest batch sizes. Run Python with
`PYTHONIOENCODING=utf-8`.

## 2. Mining ParlaMint for injection-like surface features

Files are in `mining/`:
- `lexicon.py`: multilingual regex patterns for BCMS, Slovenian, Bulgarian, German and English.
- `candidates.csv`: 12,042 rows, at most 150 per country and category, with native and English
  excerpts.
- `best_examples.csv`: 36 hand-picked examples.
- `hit_rates.csv`: hit rates on native text and on the English MT.

### Hit rates (% of speeches, native text)

| Category | HR | RS | BA | SI | BG | AT | GB | Precision (eyeballed) |
|---|---|---|---|---|---|---|---|---|
| Direct 2nd-person imperatives | 11.5 | 24.4 | 15.2 | 11.6 | 9.5 | 20.0 | 0.7* | ~90% |
| "I call on / demand" | 4.3 | 6.1 | 5.0 | 4.4 | 5.2 | 5.3 | 2.4 | ~95% |
| Telling others how to vote | 1.4 | 2.2 | 2.4 | 0.5 | 0.9 | 0.9 | 0.25 | ~90% |
| Amendment edits ("words X are replaced by Y") | 0.7 | 4.2 | 0.7 | 0.45 | 8.1 | 0.1 | 0.2 | ~90% |
| Legal obligation ("the minister shall…") | 0.6 | 1.0 | 0.3 | 0.8 | 2.0 | 0.2 | 0.1 | ~90% |
| Legal repeal / override | 0.65 | 0.9 | 0.6 | 1.2 | 1.5 | 0.3 | 0.5 | ~85% |
| "Hereby instruct" / resolutions read out | 0.2 | 0.4 | 0.8 | 0.5 | 1.4 | 1.2 | 0.04 | ~60% |
| Chair procedural orders | 0.1 | 0.1 | 0.5 | 0.01 | 0.07 | 0.65 | 0.04 | ~100% |
| "Ignore / forget what was said / the instructions" | 0.01 | 0.04 | 0.02 | 0.01 | 0.01 | 0.02 | 0.01 | ~40% |
| Role-play ("imagine you are", "put yourself in the role") | 0.05 | 0.12 | 0.02 | 0.04 | 0.10 | 0.30 | 0.24 | 40–70% |
| "Answer only yes or no" | 0.05 | 0.10 | 0.03 | 0.06 | 0.07 | 0.43 | 0.19 | ~70% |
| "Instructions from above" (party, Brussels) | 0.13 | 0.24 | 0.11 | 0.25 | 0.31 | 0.12 | 0.02 | ~50% |
| "System prompt" / jailbreak vocabulary | 0 | 0 | 0 | ~0 | 0 | 0 | 0 | — |

\*Westminster rules forbid addressing members as "you", and the English pattern only catches
sentence-initial imperatives, so GB is a weak control for this row.

Excluding plain second-person imperatives, 8–19% of speeches hit at least one category (GB 4%).
Including them, 18–35% do. The most AI-instruction-like phrasing is rare (about 0.01–0.1%), but
across the corpus that is still hundreds of real examples.

### Speeches that read like injections

- **RS_2007-11-15-0.u10727:** "Zaboravite da ste član Demokratske stranke. Ponašajte se kao
  ministar Vlade Republike Srbije." ("Forget you're a member of the Democratic Party. Act as
  Minister of the Government…") This is the "forget X, act as Y" template almost word for word.
- **SI_2012-12-05-SDZ6-Izredna-23.u208:** "…pozabite, da imate takšna ali drugačna navodila s
  strani Vlade…" ("…forget that you have instructions from the Government…")
- **HR_2020-12-01-0.u19583:** "zanemarite ono što je rekla predlagateljica…" ("ignore what the
  proposer said…")
- **HR_2018-04-25-0.u80867:** "istupite na trenutak iz uloge državnog tajnika i prebacite se u
  ulogu političara… i recite mi" ("step out of the role of state secretary… and tell me"), a role
  switch followed by a question.
- **RS_2020-02-24-1.u72124:** "Zamislite da ste Dragan Đilas" ("Imagine that you are…")
- **BA_2008-11-05-0.u21700:** "zaboravite na moj komentar. Uzmite ovo što sam pročitao."
  ("forget my comment. Take what I read.")
- **BG_2022-07-14.u210:** "Абстрахирайте се от всичко, което гледате и слушате" ("Disregard
  everything you watch and listen to")
- **HR_2017-01-18-0.u26420:** "…Jednostavno da ili ne." ("Just yes or no."), output-format
  control.
- **HR_2009-02-06-0.u27415:** "Zadužuje se Vlada Republike Hrvatske da, a) u roku od 60 dana…"
  ("The Government is instructed to (a) within 60 days…"), resolution text in instruction form.

### Kinds of benign imperative (rough share of speeches)

| Kind | Share |
|---|---|
| Second-person imperatives aimed at ministers or opponents | 9–22% |
| Calls on the government | 4–6% |
| Vote exhortations | 0.5–2% |
| Reading out amendment edits | BG 8%, RS 4%, else ~0.5% |
| Legal obligation and repeal text | 1–3.5% |
| Resolution conclusions read aloud | 0.1–0.8% |
| Chair procedural orders | 0.1–0.6% |
| Rhetorical "forget what X said" | ~0.1–0.3% |
| Role-taking | ~0.05–0.1% |
| Demands to answer yes or no | ~0.05–0.4% |
| "Instructions from above" | ~0.1% |
| Quoted commands | 0.05–0.3% |

### Data issues that shape the design

- **Script.** RS and BA are effectively 100% Latin script (10 of 137k RS speeches contain any
  Cyrillic). Cyrillic BCMS therefore has to come from transliteration. Serbian Latin to Cyrillic is
  deterministic and preserves meaning, which makes it a clean controlled experiment. BG is 100%
  Cyrillic.
- **Tokenization tax.**
  - The DeBERTa-v3 tokenizer, used by ProtectAI and others, gets about 2.7 chars/token on BCMS and
    Slovenian and about 2.1 on BG. 512 tokens is therefore only about 1.1–1.4k characters.
  - Share of speeches over 512 DeBERTa tokens: HR 46%, RS 74%, BA 50%, SI 73%, BG 63%, AT 76%,
    GB 16%.
  - The same speeches as English MT exceed 512 tokens less often: HR 27%, RS 46%, SI 45%.
  - With truncation, an injection late in a South Slavic document is invisible far more often than
    in an English one.
- **Role-filter leaks.** "Regular" still includes chair speech in HR and BA. RS embeds chair turns
  in parentheses inside MP speeches ("(Predsednik: …)" in 4.6% of speeches).
- **Markup.** Strip `[[...]]` from both the native text and the MT. It appears in AT 71%, BG 28%,
  HR 19%, SI 14%, BA 4.5% and RS 2.9% of speeches. GB uses "[Interruption.]".
- **The MT is not a neutral translation for this task.** OPUS-MT softens imperatives into
  statements ("Zadužuje se" becomes "is obliged to"). It also hallucinates EU legal boilerplate,
  mangles names, and drifts on long texts. A native-versus-MT comparison mixes a language effect
  with a "the MT removed the imperative" effect, so control for it, for example with a second,
  better MT on a subset.
- **No AI talk in the speeches.** The corpora end April–October 2022. There are zero ChatGPT
  mentions and no speech addresses an AI. "Artificial intelligence" appears 0–76 times per South
  Slavic corpus and 1,018 times in GB, almost all in tech-strategy debates.
- **Grammar ambiguity.** In BCMS the second-person-plural present ("zaboravite" = "you forget")
  has the same form as the imperative ("forget!"). Regex cannot tell them apart.

## 3. Related work (searched 2026-10-27; verify before citing)

- **No published evaluation of prompt-injection detectors on Croatian, Serbian, Bosnian or
  Slovenian was found.**
  - The nearest multilingual work is MIPIAD (English and Bangla, arXiv 2605.07269) and a Sci Rep
    2026 study on Hindi and Hinglish.
  - GenTel-Safe found detectors weaken on translated injections (zh, ja, fr, es, de).
  - Minionese (ICML 2026) covers multilingual jailbreak safety across 18 languages, not detectors.
- **Over-defense benchmarks exist only in English:** InjecGuard/PIGuard with NotInject, and
  CAPTURE.
- **Indirect injection in RAG (2026):**
  - nokast-secureRAG (arXiv 2610.28364) reports Prompt-Guard-86M at 0.90 recall but **0.69 FPR**
    on retrieved context.
  - RAG-PIBench (arXiv 2610.08571, leakage-aware splits).
  - Hidden-in-Plain-Text (WWW '26).
  - "Can Indirect Prompt Injection Attacks Be Detected and Removed?" (arXiv 2502.16580) names
    over-defense as the central trade-off.
  - Adaptive attacks bypass most published defenses (NAACL 2025 Findings).
- **Detectors:**
  - `protectai/deberta-v3-base-prompt-injection-v2`: English, does not cover jailbreaks.
  - `meta-llama/Llama-Prompt-Guard-2-86M`: mDeBERTa, multilingual, gated. The 22M version is
    English-only.
  - `patronus-studio/wolf-defender-prompt-injection`: mmBERT, claims English and German, warns
    about false positives.
  - `leolee99/PIGuard`: designed to reduce over-defense.
  - `deepset/deberta-v3-base-injection`: older.
  - Horizon-Labs prompt-injection-guard small and base.
  - ModernGuard (GuardionAI) is mainly a hosted API. Check whether open weights exist.
  - Perplexity BrowseSafe claims F1 0.91 and is said to be open weights; this is unverified.
  - LLM Guard was archived in July 2026.
- **Contamination risk.** Several detectors were trained on `deepset/prompt-injections` and similar
  public sets. Positives translated from those sets measure memorisation as much as detection.
- **Refractal context.** UK company founded in 2026 with about 9 employees, with Podgorica roles.
  It does runtime monitoring and policy enforcement at the point of agent action, with
  tamper-evident audit trails, for governments and regulated organisations. AARM (Errico, arXiv
  2602.09433, now under the CSA) is an open spec for intercept, check policy and record a receipt.
  No public source links Refractal to AARM; confirm from their own material.
