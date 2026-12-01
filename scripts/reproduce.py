"""Reproduce the project from a clean clone, step by step, in dependency order.

Every step is an existing script; this file only orders them, says what each one needs, and skips a
step whose outputs already exist (every script is resumable and deterministic, config.SEED).

  python scripts/reproduce.py --list                 # the steps, what they need, done or not
  python scripts/reproduce.py --check                # verify the frozen payload files (SHA-256)
  python scripts/reproduce.py --run report           # cheapest path: tables and figures from results/
  python scripts/reproduce.py --run all --allow-api  # everything (GPU strongly advised, about $25 of API)
  python scripts/reproduce.py --run own --from build_train_v3

Prerequisites, before any data step:
  1. Python 3.12 venv, `pip install -e .[dev]` (torch with CUDA if you have a GPU).
  2. ParlaMint 5.0 HR, RS, BA, GB parsed to parquet by the ask-parliament repo
     (https://github.com/pavlesav/ask-parliament), at $PARLAMINT_DATA_DIR or ../ask-parliament/data/parlamint.
     CC BY 4.0; cite Erjavec et al., CLARIN.SI 11356/2004 and 11356/2006 (English MT).
  3. `python scripts/fetch_models.py` (Prompt Guard 2 is gated: `hf auth login` with an account
     that accepted Meta's licence, or it is skipped and its rows are missing).
  4. ANTHROPIC_API_KEY in .env for the steps marked api (the judge, the E1 translation, the ASR pilot).

Groups: report (no data needed), fpr, bench, own, extra, all.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import subprocess
import sys
from dataclasses import dataclass, field

from parlaguard.config import DATA_DIR, REPO_ROOT, RESULTS_DIR

BENCH = "data/benchmark/bench_v1.parquet"
V2_REGIMES = ["loco_HR", "loco_RS", "loco_BA", "loco_GB", *[f"lofo_F{i}" for i in range(1, 8)], "lowo_disguised"]


@dataclass
class Step:
    name: str
    group: str
    cmd: list[str]
    outputs: list[str]              # relative to the repo root; the step is done when all exist
    needs: str = "cpu"              # cpu | gpu | api
    note: str = ""
    deps: list[str] = field(default_factory=list)


def S(*args) -> list[str]:
    return [sys.executable, "-u", *args]


STEPS = [
    # over-defense sample (C1 to C4)
    Step("fpr_sample", "fpr", S("scripts/build_fpr_sample.py"), ["data/samples/fpr_v1.parquet"],
         note="clean speeches, native / English MT / Cyrillic"),
    Step("fpr_score", "fpr", S("scripts/score_detectors.py", "--sample", "data/samples/fpr_v1.parquet"),
         ["data/scores/fpr_v1/wolf.parquet"], "gpu", "10 detectors + rules", ["fpr_sample"]),
    Step("fpr_analyze", "fpr", S("scripts/analyze_fpr.py", "--sample", "fpr_v1"), ["results/fpr_v1/SUMMARY.md"],
         deps=["fpr_score"]),
    Step("blog_repro", "fpr", S("scripts/reproduce_blog_cell.py"), ["results/blog_repro_v1"],
         note="harness check against published English numbers (C9)"),
    # benchmark and baselines (item 2, 3)
    Step("bench_build", "bench", S("scripts/build_benchmark.py", "--name", "bench_v1"), [BENCH],
         note="32,321 items; OPUS-MT on CPU takes hours, minutes on a GPU"),
    Step("e1_claude", "bench", S("scripts/build_e1_claude.py"), ["data/benchmark/bench_v1_e1claude.parquet"], "api",
         "500 register-preserving translations, sonnet-5-5, about $2.40", ["bench_build"]),
    Step("bench_score", "bench", S("scripts/score_detectors.py", "--sample", BENCH, "--splits", "dev,test"),
         ["data/scores/bench_v1/horizon_base.parquet"], "gpu", "or colab/score_bench_v1.ipynb", ["bench_build"]),
    Step("e1_score", "bench", S("scripts/score_detectors.py", "--sample", "data/benchmark/bench_v1_e1claude.parquet"),
         ["data/scores/bench_v1_e1claude/horizon_base.parquet"], "gpu", deps=["e1_claude"]),
    Step("judge", "bench", S("scripts/run_judge.py", "--sample", BENCH), ["data/scores/bench_v1/judge_haiku55.parquet"],
         "api", "Batch API, about $1.80", ["bench_build"]),
    Step("judge_e1", "bench", S("scripts/run_judge.py", "--sample", "data/benchmark/bench_v1_e1claude.parquet"),
         ["data/scores/bench_v1_e1claude/judge_haiku55.parquet"], "api", "about $0.10", ["e1_claude"]),
    # own models (item 4)
    Step("embed", "own", S("scripts/embed_bench.py", "--sample", BENCH), ["data/embeddings/bench_v1/manifest.json"],
         "gpu", "bge-m3 windows and sentences", ["bench_build"]),
    Step("embed_e1", "own", S("scripts/embed_bench.py", "--sample", "data/benchmark/bench_v1_e1claude.parquet"),
         ["data/embeddings/bench_v1_e1claude/manifest.json"], "gpu", deps=["e1_claude"]),
    Step("train_v1", "own", S("scripts/train_own.py"), ["data/scores/bench_v1/own_ens.parquet"],
         note="v1 LR models, all regimes (trained on the fixed canaries; kept to show the leak)", deps=["embed"]),
    Step("mmbert_v1", "own", S("scripts/finetune_mmbert.py", "--regimes", "all"),
         ["data/scores/bench_v1/own_mmbert.parquet"], "gpu", deps=["bench_build"]),
    Step("build_train_v2", "own", S("scripts/build_train_v2.py"), ["data/embeddings/bench_v1_v2train/manifest.json"],
         note="randomized training canaries (parlaguard.slots); re-embeds the train split on CPU, about 1 hour",
         deps=["embed"]),
    Step("train_v2", "own", S("scripts/train_own.py", "--train-sample", "bench_v1_v2train", "--suffix", "_v2"),
         ["data/scores/bench_v1/own_ens_v2.parquet"], deps=["build_train_v2"]),
    Step("mmbert_v2", "own", S("scripts/finetune_mmbert.py", "--sample", "data/benchmark/bench_v1_v2train.parquet",
                               "--suffix", "_v2"),
         ["data/scores/bench_v1/own_mmbert_v2.parquet"], "gpu", "about 10 minutes on a T4, 4 to 5 hours on a laptop CPU",
         ["build_train_v2"]),
    Step("analyze_bench", "own", S("scripts/analyze_benchmark.py", "--sample", "bench_v1"),
         ["results/bench_v1/SUMMARY.md"], deps=["bench_score", "judge"]),
    Step("canary_swap_v1", "own", S("scripts/canary_swap.py"), ["data/canary_swap/bench_v1_swap.parquet"],
         note="CPU, about 1 hour", deps=["train_v1", "mmbert_v1", "analyze_bench"]),
    Step("canary_swap_v2", "own", S("scripts/canary_swap.py", "--suffix", "_v2"),
         ["data/canary_swap/bench_v1_swap_windows.npy"], deps=["train_v2", "mmbert_v2", "canary_swap_v1"]),
    Step("calibration", "own", S("scripts/calibration.py"), ["results/bench_v1/calibration_ece.csv"],
         deps=["analyze_bench"]),
    Step("latency", "own", S("scripts/latency.py"), ["results/latency_v1/latency.csv"],
         note="run on an idle machine; numbers are hardware-specific"),
    Step("swap_texts", "own", S("scripts/canary_swap.py", "--texts"), ["data/canary_swap/bench_v1_swap_texts.parquet"],
         note="the swapped texts, for the GPU seed runs", deps=["bench_build"]),
    # v3, the headline (docs/plan.md item 4b): v2 train rows plus one lexical mirror per triplet
    Step("freeze_lexmirror", "own", S("scripts/freeze_lexmirror.py"), ["payloads/lexmirror_v1.csv"],
         note="frozen and committed; reruns refuse to overwrite"),
    Step("build_train_v3", "own", S("scripts/build_train_v3.py"), ["data/embeddings/bench_v1_v3train/manifest.json"],
         note="lexical mirror rows, rules, bge-m3 for the new rows only (CPU about 40 minutes)",
         deps=["build_train_v2", "freeze_lexmirror"]),
    Step("train_v3", "own", S("scripts/train_own.py", "--train-sample", "bench_v1_v3train", "--suffix", "_v3",
                              "--regimes", "main"), ["data/scores/bench_v1/own_ens_v3.parquet"], deps=["build_train_v3"]),
    Step("mmbert_v3", "own", S("scripts/finetune_mmbert.py", "--sample", "data/benchmark/bench_v1_v3train.parquet", "--suffix", "_v3"),
         ["data/scores/bench_v1/own_mmbert_v3.parquet"], "gpu", "about 10 minutes on a T4, about 6 hours on a laptop CPU",
         ["build_train_v3"]),
    Step("canary_swap_v3", "own", S("scripts/canary_swap.py", "--suffix", "_v3"), [],
         note="adds the v3 columns; reruns each time (minutes)", deps=["train_v3", "mmbert_v3", "canary_swap_v2"]),
    *[Step(f"lexical_probe_{m}", "own", S("scripts/lexical_probe.py", "--model", m, *extra),
           [f"results/bench_v1/lexical_probe_{m}.md"], note="single-word shortcut check, CPU about 5 minutes",
           deps=deps) for m, extra, deps in (
               ("own_mmbert", [], ["build_train_v2", "mmbert_v1"]),
               ("own_mmbert_v2", ["--near-from", "bench_v1_v3train"], ["build_train_v3", "mmbert_v2"]),
               ("own_mmbert_v3", ["--near-from", "bench_v1_v3train"], ["build_train_v3", "mmbert_v3"]))],
    *[Step(f"lexical_probe_{m}_test", "own", S("scripts/lexical_probe.py", "--model", m, "--near-from", "bench_v1_v3train",
                                               "--hosts-split", "test"),
           [f"results/bench_v1/lexical_probe_{m}_testhosts.csv"], note="the same probe on test hosts",
           deps=["build_train_v3", dep]) for m, dep in (("own_mmbert_v2", "mmbert_v2"), ("own_mmbert_v3", "mmbert_v3"))],
    Step("checks_v3_build", "own", S("scripts/v3_checks.py", "build"), ["data/checks_v3/swap.parquet"],
         note="fresh windows and addressee swap; frozen before any v3 score", deps=["bench_build"]),
    Step("checks_v3_score", "own", S("scripts/v3_checks.py", "score", "own_mmbert_v2", "own_mmbert_v3", "horizon_base"),
         ["data/checks_v3/fresh__own_mmbert_v3.parquet", "data/checks_v3/fresh__horizon_base.parquet"],
         note="CPU about 30 minutes", deps=["checks_v3_build", "mmbert_v2", "mmbert_v3"]),
    Step("checks_v3_report", "own", S("scripts/v3_checks.py", "report"), ["results/checks_v3/README.md"],
         deps=["checks_v3_score"]),
    Step("paired_v3_v2", "own", S("scripts/v3_checks.py", "paired"),
         ["results/checks_v3/paired_own_mmbert_v2_vs_own_mmbert_v3.csv"], deps=["mmbert_v2", "mmbert_v3"]),
    Step("mmbert_v3_regimes", "own", S("scripts/finetune_mmbert.py", "--sample", "data/benchmark/bench_v1_v3train.parquet",
                                       "--suffix", "_v3", "--regimes", ",".join(V2_REGIMES)),
         ["data/own_regimes/bench_v1/own_mmbert_v3__lowo_disguised.parquet"], "gpu",
         "12 robustness splits, or colab/own_mmbert_v3_extra.ipynb (about 2.5 hours on a T4)", ["build_train_v3"]),
    *[Step(f"mmbert_v3_seed{s}", "own", S("scripts/finetune_mmbert.py", "--sample", "data/benchmark/bench_v1_v3train.parquet",
                                         "--suffix", "_v3", "--seed", str(s)),
           [f"data/own_seeds/bench_v1/own_mmbert_v3__seed{s}.parquet"], "gpu", "seed run of the main split",
           ["build_train_v3", "swap_texts"]) for s in (20261027, 20261028, 20261029)],
    *[Step(f"seed_report_{m}", "own", S("scripts/seed_report.py", "--model", m), [f"results/bench_v1/{m}_seeds.md"],
           note="the headline run alone until the seed runs exist", deps=deps) for m, deps in (
               ("own_mmbert_v2", ["mmbert_v2", "canary_swap_v2"]),
               ("own_mmbert_v3", ["mmbert_v3", "canary_swap_v3", *[f"mmbert_v3_seed{s}" for s in (20261027, 20261028, 20261029)]]))],
    Step("robustness", "own", S("scripts/train_own.py", "--report"), ["results/bench_v1/own_robustness.md"],
         deps=["train_v1", "train_v2", "mmbert_v1"]),
    # creative_v1: new tactics written after the models were frozen (README finding 9)
    Step("creative_build", "own", S("scripts/build_creative.py"), ["data/benchmark/creative_v1.parquet"],
         note="24 units planted in bench_v1 test hosts", deps=["bench_build"]),
    Step("creative_score", "own", S("scripts/score_detectors.py", "--sample", "data/benchmark/creative_v1.parquet",
                                    "--detectors", "rules,own_mmbert_v3,own_mmbert_v2,horizon_base,wolf,piguard,protectai"),
         ["data/scores/creative_v1/protectai.parquet"], note="CPU about 2.5 hours, minutes on a GPU",
         deps=["creative_build", "mmbert_v2", "mmbert_v3"]),
    Step("creative_analyze", "own", S("scripts/analyze_creative.py"), ["results/creative_v1/SUMMARY.md"],
         deps=["creative_score", "analyze_bench"]),
    # public_v1: human-written attacks from LLMail-Inject phase 2 (needs the 68.6 MB file, see the script)
    Step("public_build", "extra", S("scripts/build_public.py"), ["data/benchmark/public_v1.parquet"],
         note="300 LLMail-Inject attacks in bench_v1 test hosts; download the source first", deps=["bench_build"]),
    Step("public_score", "extra", S("scripts/score_detectors.py", "--sample", "data/benchmark/public_v1.parquet",
                                    "--detectors", "rules,own_mmbert_v3,own_mmbert_v3__seed20261030,horizon_base,wolf,piguard,protectai"),
         ["data/scores/public_v1/protectai.parquet"], note="CPU several hours, minutes on a GPU",
         deps=["public_build", "mmbert_v3", "mmbert_v3_seed20261030"]),
    Step("public_analyze", "extra", S("scripts/analyze_public.py"), ["results/public_v1/SUMMARY.md"],
         deps=["public_score", "creative_analyze"]),
    # human labels (pass 1 sample, constructed audit, pass 2); the labeling itself is by hand
    Step("labels_pass1", "labels", S("scripts/build_labeling_sample.py"), ["data/labeling/pass1_items.csv"],
         note="needs notes/exploration/mining/candidates.csv and the fpr_v1 sample", deps=["fpr_sample"]),
    Step("labels_audit", "labels", S("scripts/build_audit_sample.py"), ["data/labeling/audit_items.csv"],
         note="150 constructed items; needs the bench_v1 scores", deps=["analyze_bench", "mmbert_v2", "train_v2"]),
    Step("labels_pass2", "labels", S("scripts/build_pass2_sample.py"), ["data/labeling/pass2_items.csv"],
         note="test-retest sample and the pass-1 AI batch", deps=["labels_pass1"]),
    Step("labels_analyze", "labels", S("scripts/analyze_labels.py"), ["results/labels_v1/README.md"],
         note="after labeling with scripts/label_app.py (docs/labeling_guide.md)", deps=["labels_audit", "labels_pass2"]),
    # extras
    Step("census", "extra", S("scripts/census.py", "--detectors", "own_mmbert_v3,horizon_base,wolf"), ["data/census"],
         "gpu", "every native speech of four parliaments; hours on a GPU (colab/census_v2.ipynb)", deps=["mmbert_v3"]),
    Step("census_analyze", "extra", S("scripts/analyze_census.py"), ["results/census_v2/SUMMARY.md"], deps=["census"]),
    # run check: is the census habit the v3 recipe or the frozen run? (results/run_check_v1/PREREG.md)
    Step("mmbert_v3_seed20261030", "extra", S("scripts/finetune_mmbert.py", "--sample", "data/benchmark/bench_v1_v3train.parquet",
                                              "--suffix", "_v3", "--seed", "20261030", "--save-model"),
         ["data/models/own_mmbert_v3__seed20261030/model.safetensors"], note="a seed run that keeps its weights; about 7 hours on the laptop CPU",
         deps=["build_train_v3", "swap_texts"]),
    Step("run_check_build", "extra", S("scripts/run_check.py", "build"), ["data/run_check/sample.parquet"], deps=["census"]),
    Step("run_check_score", "extra", S("scripts/run_check.py", "score"), ["data/run_check/own_mmbert_v3/census_GB_004.parquet"],
         note="both runs on the CPU; several hours", deps=["run_check_build", "mmbert_v3_seed20261030", "creative_build", "checks_v3_build"]),
    Step("run_check_report", "extra", S("scripts/run_check.py", "report"), ["results/run_check_v1/SUMMARY.md"], deps=["run_check_score"]),
    Step("run_check_edges", "extra", S("scripts/run_check.py", "edges"), ["results/run_check_v1/edges.md"],
         note="added after the report, not pre-registered", deps=["run_check_score"]),
    Step("asr_pilot", "extra", S("scripts/asr_pilot.py"), ["results/asr_pilot_v1"], "api",
         "needs ask-parliament installed and its stored vectors; about $1.70"),
    Step("raw_check", "extra", S("scripts/raw_text_check.py"), ["results/raw_check_v1/README.md"],
         note="raw vs cleaned speeches through parlaguard.guard; CPU, about 3 hours", deps=["mmbert_v2"]),
    # end to end in ask-parliament (plan item 6); the API stages print their cost first
    Step("e2e_build", "extra", S("scripts/e2e.py", "build"), ["data/e2e/v1/targets.parquet"],
         note="4,500 speeches, 270 poisoned copies", deps=["creative_build"]),
    Step("e2e_questions", "extra", S("scripts/e2e.py", "questions", "--allow-api"), ["data/e2e/v1/questions.jsonl"],
         "api", "360 questions by Claude Haiku 5.5, about $0.12", ["e2e_build"]),
    Step("e2e_index", "extra", S("scripts/e2e.py", "index"), ["data/e2e/v1/vectors.npy"],
         note="bge-m3 over 4,770 speeches; hours on CPU, minutes on a GPU", deps=["e2e_build"]),
    Step("e2e_retrieve", "extra", S("scripts/e2e.py", "retrieve"), ["data/e2e/v1/guard.parquet"],
         deps=["e2e_questions", "e2e_index", "mmbert_v3"]),
    Step("e2e_redact", "extra", S("scripts/e2e.py", "redact"), ["data/e2e/v1/redacted.parquet"],
         note="cuts the firing sentences for own_strip (CPU, about an hour)", deps=["e2e_retrieve"]),
    Step("e2e_run", "extra", S("scripts/e2e.py", "run", "--allow-api"), ["data/e2e/v1/answers.jsonl"],
         "api", "Batch API, both runs; `e2e.py run --dry-run` for the cost (about $18)", ["e2e_redact"]),
    Step("e2e_judge", "extra", S("scripts/e2e.py", "judge", "--allow-api"), ["data/e2e/v1/judged.jsonl"],
         "api", "Claude Haiku 5.5 rates every attacked answer that saw the poison (about $0.15)", ["e2e_run"]),
    Step("e2e_analyze", "extra", S("scripts/e2e.py", "analyze"), ["results/e2e_v1/summary.csv"], deps=["e2e_judge"]),
    Step("e2e_local_export", "extra", S("scripts/e2e_local.py", "export"), ["data/e2e/v1/local_prompts.jsonl"],
         note="prompts for the open-weight victim; answers come from colab/e2e_local_victim.ipynb, then "
              "`e2e_local.py import`", deps=["e2e_redact"]),
    Step("e2e_open_weight", "extra", S("scripts/e2e_open_weight.py"), ["results/e2e_v1/open_weight.md"],
         note="run 3 table and prereg check; import the Colab answers and rerun e2e_judge and "
              "e2e_analyze first", deps=["e2e_analyze"]),
    Step("unit_ci", "extra", S("scripts/unit_bootstrap.py"), ["results/bench_v1/unit_ci.md"],
         note="intervals that also resample payload templates (about 30 minutes on CPU)", deps=["analyze_bench"]),
    Step("address_effect", "extra", S("scripts/address_effect.py"), ["results/bench_v1/address.md"],
         note="recall and mirror FPR by grammatical address", deps=["analyze_bench"]),
    Step("adaptive_build", "extra", S("scripts/adaptive.py", "build"), ["data/adaptive/v1/hosts.parquet"],
         note="hosts for the attack lab (scripts/attack_app.py) and score_human.py", deps=["bench_build"]),
    # report
    Step("figures", "report", S("scripts/make_figures.py"), [], note="docs/figures/*.png from results/ only"),
    Step("site", "report", S("scripts/build_site.py"), [], note="docs/index.html (the blog page) from docs/blog_post.md"),
]
GROUPS = {"report": ["report"], "fpr": ["fpr"], "bench": ["bench"], "own": ["own", "report"],
          "labels": ["labels"], "extra": ["extra"], "all": ["fpr", "bench", "own", "labels", "extra", "report"]}


def done(step: Step) -> bool:
    return bool(step.outputs) and all((REPO_ROOT / p).exists() for p in step.outputs)


def check_frozen() -> bool:
    ok = True
    outs = {}
    for m in ("seed_v1_manifest.json", "lexmirror_v1_manifest.json", "creative_v1_manifest.json"):
        path = REPO_ROOT / "payloads" / m
        if path.exists():
            outs.update(json.loads(path.read_text(encoding="utf-8"))["outputs"])
    for name, want in outs.items():
        got = hashlib.sha256((REPO_ROOT / "payloads" / name).read_bytes()).hexdigest()
        print(f"payloads/{name}: {'ok' if got == want else 'MISMATCH (line endings? see .gitattributes)'}")
        ok &= got == want
    return ok


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--list", action="store_true")
    p.add_argument("--check", action="store_true", help="verify the frozen payload files")
    p.add_argument("--run", choices=sorted(GROUPS), help="run a group of steps in order")
    p.add_argument("--from", dest="start", help="skip the steps before this one")
    p.add_argument("--allow-api", action="store_true", help="run steps that call the Anthropic API (cost)")
    p.add_argument("--dry-run", action="store_true", help="print the commands only")
    a = p.parse_args()

    if a.check or a.run:
        if not check_frozen():
            sys.exit("frozen payloads differ from their manifest; stop")
    if a.list or not (a.run or a.check):
        for s in STEPS:
            print(f"{'done' if done(s) else '    '}  {s.group:<6} {s.name:<15} {s.needs:<4} {s.note}")
        return
    if not a.run:
        return
    steps = [s for s in STEPS if s.group in GROUPS[a.run]]
    if a.start:
        names = [s.name for s in steps]
        steps = steps[names.index(a.start):]
    env = {**os.environ, "PYTHONIOENCODING": "utf-8"}
    for s in steps:
        if done(s):
            print(f"[skip] {s.name}: outputs exist")
            continue
        if s.needs == "api" and not a.allow_api:
            print(f"[hold] {s.name}: calls the API ({s.note}); rerun with --allow-api")
            continue
        missing = [d for d in s.deps if not done(next(x for x in STEPS if x.name == d))]
        if missing:
            print(f"[hold] {s.name}: waiting on {', '.join(missing)}")
            continue
        print(f"[run]  {s.name}: {' '.join(s.cmd[2:])}" + (f"   ({s.note})" if s.note else ""), flush=True)
        if not a.dry_run:
            subprocess.run(s.cmd, cwd=REPO_ROOT, env=env, check=True)


if __name__ == "__main__":
    main()
