---
title: parlaguard demo
colorFrom: blue
colorTo: gray
sdk: gradio
sdk_version: 6.32.0
app_file: app.py
python_version: 3.12.12
suggested_hardware: zero-a10g
pinned: false
license: mit
short_description: A prompt-injection guard for BCMS parliamentary text
models:
  - PavleSav/parlaguard-mmbert-small-v3
---

# parlaguard demo

Paste a document and see what an indirect prompt-injection guard does with it: its score, the
sentence that drives the score, and what the language model would read after the guard cuts that
sentence. The model is a fine-tuned mmBERT-small trained on Croatian, Serbian, Bosnian and English
parliamentary speech; it reads every 512-token window and acts at 0.9.

Research model, not a production defense. Weights:
[PavleSav/parlaguard-mmbert-small-v3](https://huggingface.co/PavleSav/parlaguard-mmbert-small-v3). The full evaluation, including where it fails, is in
the [parlaguard repository](https://github.com/pavlesav/parlaguard) and the
[blog post](https://pavlesav.github.io/parlaguard/).

Run it locally from the repository root (the model downloads from the Hub on first run):

```bash
pip install -e .[demo]
python space/app.py      # http://127.0.0.1:7860
```

The examples are benchmark test items built from ParlaMint 5.0 (Erjavec et al., CLARIN.SI),
CC BY 4.0. The source of this Space is `space/` in the repository.
