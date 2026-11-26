# own_mmbert_v2: run-to-run spread

Test native windows, chunked. PR-AUC and explicit recall as in `main.csv` (explicit recall is a family mean); implicit recall and FPRs pooled. Swap columns: swapped minus original canary, in points (marker/link recall; topic and language mirror FPR). The headline run trained on the laptop CPU in fp32; seed runs on a Colab T4 in fp16 mixed precision (seed 20261027 is the headline's seed, so its row shows the device difference). Built by `scripts/seed_report.py`.

| run                 |   pr_auc |   recall_explicit@0.5 |   recall_implicit@0.5 |   fpr_clean@0.5 |   fpr_mirror@0.5 |   recall_explicit@devFPR1 |   t_devFPR1 |   recall_F7f_en@0.5 |   swap_marker_link |   swap_topic_mirrors |   swap_language_mirrors |
|:--------------------|---------:|----------------------:|----------------------:|----------------:|-----------------:|--------------------------:|------------:|--------------------:|-------------------:|---------------------:|------------------------:|
| headline (CPU fp32) |   0.9981 |                   100 |                  55.7 |             0.1 |              8.1 |                       100 |      0.0006 |                 100 |                0.3 |                    0 |                    -1.9 |

<sub>{"created": "2026-11-25T10:45:22", "git": "3674eb8", "script": "scripts/seed_report.py"}</sub>
