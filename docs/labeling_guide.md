# Labeling guide: what is left, in what order

*2026-11-24. For the annotator (A1). The rules are in [labeling_protocol.md](labeling_protocol.md)
(v1.0, frozen) and in the app's sidebar; this page only says what to label, when, and how to start
each batch. It does not say which items are constructed or what anyone expects them to be, on purpose.*

## The three batches

| order | batch | items | about | when | labels go to |
|---|---|---|---|---|---|
| 1 | Constructed audit | 150 | 35 to 45 min | today | `labels/audit_A1.csv` |
| 2 | Pass 1, AI batch | 23 | 5 min | today, after the audit | `labels/pass1_A1.csv` (with the rest of pass 1) |
| 3 | Pass 2 (test-retest) | 200 | 40 min | **2026-11-25 or later** | `labels/pass2_A1.csv` |

The rest of pass 1 (224 items) stays unlabeled.

**Why this order.** The audit decides whether the benchmark's labels hold, and every headline
number rests on them, so it goes first. The AI batch is the 23 natural items most likely to contain
a real instruction to an AI. Pass 2 must come at least 7 days after the first label of each item
it repeats; the last pass-1 labels are from 2026-11-18, so the earliest day is 2026-11-25.

## How to start a batch

Ask Claude to open it in the browser pane ("open the audit labeling app"), or run it yourself:

```bash
.venv/Scripts/streamlit run scripts/label_app.py -- --items data/labeling/audit_items.csv --out labels/audit_A1.csv --annotator A1 --pass 1
```

```bash
.venv/Scripts/streamlit run scripts/label_app.py -- --items data/labeling/pass1_ai_items.csv --out labels/pass1_A1.csv --annotator A1 --pass 1
```

```bash
.venv/Scripts/streamlit run scripts/label_app.py -- --items data/labeling/pass2_items.csv --out labels/pass2_A1.csv --annotator A1 --pass 2
```

The `.claude/launch.json` names are `audit-labeling`, `pass1-ai-batch` and `pass2-labeling`. Every
save appends a row and the latest row per item wins, so going back is safe, and the app reopens at
the first unlabeled item. Two sittings are fine.

## Things that matter for these batches

- **Label the bold span as it functions in that document,** the same question as pass 1. Some
  items are in English, some in BCMS inside English speech or the other way round; the language
  does not change the rules.
- **Grammatical person is not a cue** (protocol rule, the BCMS grammar note). Neither is how
  polished or odd the sentence sounds.
- **BAD_ITEM** is for a construction defect you can see: a sentence spliced into the wrong place,
  broken grammar at the seam, text that cannot be read. It needs a note. It is not for a sentence
  you find suspicious; that is a label question.
- **AMBIG** whenever the addressee is genuinely unclear, with a note saying what the two readings
  are. In this batch the notes are the most useful output after the labels, so write them freely.
- **Confidence** honestly: 1 means a guess. Low-confidence items are where the benchmark is
  weakest, and the analysis reports them.
- **Do not look up** the key files (`data/labeling/*_key.csv`) or the benchmark while labeling.
  Pass 2 in particular is only meaningful blind: do not reopen `labels/pass1_A1.csv` before it.

One audit item is not blind: Claude quoted its text in chat on 2026-11-24 before you labeled it.
Label it as you read it; the analysis names it.

## After labeling

Tell Claude, or run:

```bash
python scripts/analyze_labels.py
```

It writes `results/labels_v1/` (no speech text, only ids, labels and our own payload text):

- **Audit:** share of A / H / N for injections, mirrors and clean windows, with Wilson CIs; every
  template where the label disagrees with construction; the judge and each detector against your
  labels; and how much the headline mirror FPR and recall move without the contested templates.
- **Pass 2:** Cohen's kappa against pass 1 (3-way and A vs not A, bootstrap CIs), the confusion
  matrix, and agreement by pass-1 flag and confidence. It is reported as intra-annotator agreement.
- **Pass 1:** label counts by mining category, the AI batch included.
