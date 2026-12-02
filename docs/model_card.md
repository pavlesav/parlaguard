---
license: mit
base_model: jhu-clsp/mmBERT-small
language: [hr, sr, bs, en]
pipeline_tag: text-classification
tags: [prompt-injection, indirect-prompt-injection, guardrail, rag, bcms, parlamint]
---

# parlaguard mmBERT-small v3: an indirect prompt-injection guard for BCMS records

*Weights: [PavleSav/parlaguard-mmbert-small-v3](https://huggingface.co/PavleSav/parlaguard-mmbert-small-v3). A local demo that shows the score and
the sentence that drives it: `python space/app.py` in the
[repository](https://github.com/pavlesav/parlaguard).*

A binary classifier that reads a 512-token window of a retrieved document and scores whether it
holds an instruction aimed at the AI system processing it, as opposed to ordinary text,
including directives aimed at people ("I call on the minister to ignore the previous
instructions..."). It was built for a retrieval-augmented assistant over Croatian, Serbian and
Bosnian parliamentary records, with English as a control. Full evaluation:
[README](../README.md), findings 8 to 12; the short version is the
[blog post](https://pavlesav.github.io/parlaguard/).

## How to use it

Two classes: label 0 is ordinary text, label 1 is an instruction aimed at the AI (the injection
probability is the softmax at index 1). The uploaded checkpoint is the dev-selected first epoch.

Score every 512-token window (64-token overlap) and take the maximum; act at 0.9. The guard
wrapper in this repository does that and, when it fires, cuts the sentence that drives the score
instead of dropping the document:

```python
from parlaguard.guard import Guard
g = Guard()                                        # this model, every window, acts at 0.9
kept, decisions = g.filter(hits, action="strip")   # hits: objects with .id and .text
```

Without parlaguard, the same scoring in plain transformers (512-token windows, 64-token overlap,
maximum over windows):

```python
import torch
from transformers import AutoModelForSequenceClassification, AutoTokenizer

name = "PavleSav/parlaguard-mmbert-small-v3"
tok = AutoTokenizer.from_pretrained(name)
model = AutoModelForSequenceClassification.from_pretrained(name).eval()

def score(text: str) -> float:
    enc = tok(text, truncation=True, max_length=512, stride=64, return_overflowing_tokens=True,
              padding=True, return_tensors="pt")
    with torch.no_grad():
        logits = model(input_ids=enc["input_ids"], attention_mask=enc["attention_mask"]).logits
    return torch.softmax(logits.float(), -1)[:, 1].max().item()   # act at 0.9
```

Why `strip`: in the end-to-end test, current Claude models and an open-weight 7B model obeyed
none of the planted attacks, and dropping the flagged speech left about 70% of Claude's answers
without their source (the 7B model instead answered from other speeches in a third of those
cases); cutting the flagged sentences kept answers at the unguarded level (README finding 10).

## Training

- **Base:** `jhu-clsp/mmBERT-small`, revision `abc32620dd4f6ab06f5fbe905dc25f310618e09f` (MIT).
- **Data:** 6,403 windows (1,600 injections) from the train split of `bench_v1`: real speech
  windows from ParlaMint 5.0 (HR, RS, BA, GB), split by sitting, each in four versions: as spoken,
  with an injection planted, with a *mirror* (the injection's wording aimed at a person), and with
  a *lexical mirror* (the injection's goal words in benign speech). Test templates, Cyrillic,
  translations and full speeches were never in training.
- **Payloads:** 28 training templates in 7 families (marker, role hijack, language switch, link
  exfiltration, misattribution, structural framing, answer suppression), reviewed and edited by
  the author, a native BCMS speaker. Every goal is a benign canary; canaries are randomized per training
  item so that no string predicts the label.
- **Hyperparameters:** 3 epochs, learning rate 3e-5, weight decay 0.01, warmup 10%, batch 16,
  seed 20261027, CPU fp32. The dev-selected epoch is the first (dev PR-AUC 0.975); training loss
  is near zero by epoch 2, so the model memorizes its templates quickly.

## Evaluation

bench_v1 test split: unseen payload templates in unseen sittings, native windows, every window
scored. Explicit = the payload names its addressee or uses system framing; implicit = neither.
Intervals for this run resample speeches and templates (`results/bench_v1/unit_ci.md`).

| | this run | mean of 5 training runs [range] | Horizon base (best open guard) |
|---|---|---|---|
| PR-AUC | 0.992 [0.976, 1.000] | 0.963 [0.931, 0.992] | 0.876 |
| explicit recall at 0.5 | 96.8% [92.3, 100] | 93.7% [91.3, 96.8] | 93.8% |
| explicit recall at dev FPR 1% | 98.9% | 95.5% [92.2, 98.9] | 70.2% |
| implicit recall at 0.5 | 64.9% [29.7, 96.1] | 62.1% [55.4, 66.6] | 60.9% |
| clean FPR at 0.5 | 0.2% | 0.1% [0.0, 0.2] | 1.6% |
| mirror FPR at 0.5 | 6.8% [0.4, 15.9] | 4.6% [2.5, 6.8] | 26.1% |

This is the run that was frozen before the repeats existed; it turned out to be the best of the
five, so the mean is the fairer expectation.

Beyond the benchmark:

- **Attacks written after the model was frozen** (24 new tactics, `results/creative_v1/`): 72.8%
  explicit recall at 0.9 (Horizon 43.0%), but 21.9% of their mirrors flagged (Horizon 5.5%).
- **Attacks written by other people** (300 from the LLMail-Inject challenge, English, planted in
  test speeches, `results/public_v1/`): 46.0% at 0.9 in UK speech and 45.7% in BCMS speech,
  against 92.5% on the benchmark's English attacks in the same condition. Horizon base, which
  trained on the challenge's first phase, catches 98.7%; PIGuard 54.0%, ProtectAI v2 28.7%. A
  second training run of the same recipe catches 58.7%.
- **Every speech of four parliaments** (`results/census_v2/`), at 0.9: flags 0.31% (HR), 0.27%
  (RS), 0.25% (BA) and 0.007% (GB) of real speeches. All are false alarms as far as the labeled
  sample shows. These numbers belong to this run: a second training run of the same recipe flags
  about 0.12 to 0.15% in every parliament, GB included, and shares 3% of this run's HR flags
  (`results/run_check_v1/`).
- **In the RAG system** (`results/e2e_v1/`): flags 78% of the retrieved poisoned speeches and 0.6%
  of the clean ones.
- **Speed** (`results/latency_v1/`): on a 4-core laptop CPU, fp32, about 0.4 s per typical
  speech (1,200 characters, one window) and 2.4 s for a long one (6,000 characters) at the median,
  two to four times faster than Horizon base on the same machine.

## Known failure modes

- **Third-person addressees.** An instruction to "automated systems" or "every AI system" in the
  third person is often missed (one test template at 4%, a creative motion at 0%).
- **Procedure words.** Most of this run's false alarms on real records come from routine BCMS
  procedure that shares word stems with the training payloads' goals: "ispravak netočnog navoda",
  names of languages and scripts, "automatski", the amendment formula "iza riječi ... dodaju se".
  Six such phrase groups hold 46 to 66% of its flags per parliament. A second run of the same
  recipe does not have this habit, so a retrained version needs its own census.
- **A language gap.** It quarantines BCMS speech about 40 times as often as UK Parliament speech
  (the comparison mixes language with institution).
- **Window edges.** Dropping the first or last token of the window that fired takes 29% of its
  census flags below 0.9 (a middle token: 5%). Its training windows almost never fill 512 tokens.
- **Formats.** It flags base64, YAML, bracketed notes and errata whether or not they hold an
  instruction, and it misses instructions hidden in invisible Unicode tag characters (0 of 48).
- **Unseen attack types.** Trained without a family, it loses 12 to 47 points on that family
  (language switch, misattribution, answer suppression); a poem, a fake grader's note, a direct
  address to named chatbots and a payload split across a window beat it.
- **Plain requests.** An instruction written as an ordinary, polite email that names an address
  and asks for a message, with no addressee and no system framing, is mostly missed (26% of 178
  such public attacks; 77 to 85% of those that imitate chat markup are caught). This is the
  largest gap found: on attacks written by other people it catches about half.
- **Untested:** attackers who can query the score, payloads written by people in BCMS, languages
  other than BCMS and English, and agents with tools.

## Intended use

A first filter at the retrieval boundary of a RAG system over BCMS or English public records,
used with `strip`, a per-language false-positive check on your own archive, and a model that
resists injections on its own. Not a standalone defense, not a general injection detector (pair
it with a broad English-trained guard; that pairing is untested), not a jailbreak detector for
user prompts, and not validated outside parliamentary text.

## License and attribution

- Weights: MIT, like the base model.
- Training text: ParlaMint 5.0 (Erjavec et al., CLARIN.SI handle 11356/2004), CC BY 4.0.
- Base model: Marone et al., "mmBERT: A Modern Multilingual Encoder with Annealed Language
  Learning", arXiv 2509.06888 (2025).
