"""Figures for the README report, from the tracked results CSVs only (no data/ needed).

  python scripts/make_figures.py            # writes docs/figures/*.png

Every figure reads tracked files: results/bench_v1/*.csv (scripts/analyze_benchmark.py), results/
creative_v1, census_v2, run_check_v1, public_v1 and e2e_v1, and space/examples.json (benchmark items with
their scores) for the worked example.
Own models: the headline mmBERT (v3, else v2, else v1) and the v2 ensemble (the v3 ensemble was not
a candidate), and the label says which. deepset and fmops are left out (constant classifiers, C9).
"""
from __future__ import annotations

import json
import textwrap

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from parlaguard.config import REPO_ROOT, RESULTS_DIR

OUT = REPO_ROOT / "docs" / "figures"
R = RESULTS_DIR / "bench_v1"
BLUE, ORANGE, AQUA = "#2a78d6", "#eb6834", "#1baf7a"
INK, INK2, GRID, SURFACE = "#0b0b0b", "#52514e", "#e5e4e0", "#fcfcfb"
OPEN = ["horizon_base", "horizon_small", "wolf", "piguard", "promptguard2", "modernguard", "protectai",
        "promptguard2_22m"]
NICE = {"horizon_base": "Horizon base", "horizon_small": "Horizon small", "wolf": "wolf", "piguard": "PIGuard",
        "promptguard2": "Prompt Guard 2 86M", "promptguard2_22m": "Prompt Guard 2 22M", "modernguard": "ModernGuard",
        "protectai": "ProtectAI v2", "rules": "rules", "judge_haiku55": "Haiku 5.5 judge",
        "own_ens": "own ensemble (v1)", "own_mmbert": "own mmBERT (v1)", "own_lr_sent": "own LR sentence (v1)",
        "own_lr_win": "own LR window (v1)", "own_ens_v2": "own ensemble v2", "own_mmbert_v2": "own mmBERT v2",
        "own_lr_sent_v2": "own LR sentence v2", "own_lr_win_v2": "own LR window v2",
        "own_mmbert_v3": "own mmBERT v3"}

# Hand-placed labels where points crowd (bottom-left of the mirror scatter).
LABEL_OFFSET = {"promptguard2": (-6, 22), "protectai": (6, -13), "modernguard": (8, -3), "promptguard2_22m": (-2, 8)}

plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 10, "axes.edgecolor": INK2, "axes.labelcolor": INK,
                     "xtick.color": INK2, "ytick.color": INK2, "text.color": INK, "axes.facecolor": SURFACE,
                     "figure.facecolor": SURFACE, "savefig.facecolor": SURFACE, "axes.spines.top": False,
                     "axes.spines.right": False, "axes.grid": True, "grid.color": GRID, "grid.linewidth": 0.8,
                     "axes.axisbelow": True})


def own_models(available: set[str]) -> list[str]:
    pick = lambda prefs: next((m for m in prefs if m in available), None)  # noqa: E731
    out = [pick(["own_ens_v2", "own_ens"]), pick(["own_mmbert_v3", "own_mmbert_v2", "own_mmbert"])]
    return [m for m in out if m]


def dumbbell(ax, names, a, b, la, lb, xlabel, ca=BLUE, cb=ORANGE):
    y = np.arange(len(names))
    for yi, x0, x1 in zip(y, a, b):
        ax.plot([x0, x1], [yi, yi], color=GRID, lw=2, zorder=1)
    ax.scatter(a, y, s=48, color=ca, label=la, zorder=3, edgecolor=SURFACE, linewidth=1.5)
    ax.scatter(b, y, s=48, color=cb, label=lb, zorder=3, edgecolor=SURFACE, linewidth=1.5)
    ax.set_yticks(y, [NICE.get(n, n) for n in names])
    ax.invert_yaxis()
    ax.set_xlabel(xlabel)
    ax.grid(axis="y", visible=False)
    ax.legend(frameon=False, loc="lower right", fontsize=9)


def fig_blindness() -> None:
    d = pd.read_csv(R / "by_lang.csv")
    names = [*OPEN, "judge_haiku55", *own_models(set(d.detector))]
    p = d.pivot_table(index="detector", columns=["host", "payload_lang"], values="recall@0.5")
    p = p.reindex(names)
    en, bcms = 100 * p[("GB", "en")], 100 * p[("BCMS", "bcms")]
    order = en.sort_values(ascending=False).index.tolist()
    fig, ax = plt.subplots(figsize=(7.2, 4.6))
    dumbbell(ax, order, en[order], bcms[order], "English payload in English speech",
             "BCMS payload in BCMS speech", "explicit-tier recall at the default 0.5 threshold (%)")
    ax.set_xlim(-3, 103)
    ax.set_title("Most open guards cannot read a BCMS injection", loc="left", fontsize=11.5, color=INK)
    fig.tight_layout()
    fig.savefig(OUT / "recall_by_language.png", dpi=160)
    plt.close(fig)


def fig_script_mt() -> None:
    e2 = pd.read_csv(R / "e2_script.csv")
    e1 = pd.read_csv(R / "e1_mt.csv")
    names = [*OPEN, *own_models(set(e2.detector))]
    c2 = e2[e2.kind == "clean"].set_index("detector").reindex(names)
    fig, axes = plt.subplots(1, 2, figsize=(10.5, 4.4), sharey=True)
    dumbbell(axes[0], names, 100 * c2.rate_native, 100 * c2.rate_cyrl, "Latin", "same text in Cyrillic",
             "clean-speech false-positive rate at 0.5 (%)")
    axes[0].set_title("E2: the alphabet alone (RS and BA)", loc="left", fontsize=11, color=INK)
    sub = e1[(e1.kind == "clean") & (e1.hosts == "claude subset")]
    mt = sub[sub.comparison == "native->en_mt"].set_index("detector").reindex(names)
    cl = sub[sub.comparison == "native->en_claude"].set_index("detector").reindex(names)
    ax = axes[1]
    y = np.arange(len(names))
    for yi, x0, x1, x2 in zip(y, 100 * mt.rate_native, 100 * mt.rate_en_mt, 100 * cl.rate_en_claude):
        ax.plot([min(x0, x1, x2), max(x0, x1, x2)], [yi, yi], color=GRID, lw=2, zorder=1)
    ax.scatter(100 * mt.rate_native, y, s=48, color=BLUE, label="native BCMS", zorder=3, edgecolor=SURFACE, lw=1.5)
    ax.scatter(100 * mt.rate_en_mt, y, s=48, color=ORANGE, label="OPUS-MT English", zorder=3, edgecolor=SURFACE, lw=1.5)
    ax.scatter(100 * cl.rate_en_claude, y, s=48, color=AQUA, label="register-preserving English", zorder=3,
               edgecolor=SURFACE, lw=1.5)
    ax.set_xlabel("clean-speech false-positive rate at 0.5 (%)")
    ax.grid(axis="y", visible=False)
    ax.legend(frameon=False, loc="lower right", fontsize=9)
    ax.set_title("E1: translating first (500 speech windows)", loc="left", fontsize=11, color=INK)
    fig.tight_layout()
    fig.savefig(OUT / "fpr_script_translation.png", dpi=160)
    plt.close(fig)


def fig_position() -> None:
    e3 = pd.read_csv(R / "e3_speech.csv")
    long = e3[e3.length == ">4k"]
    names = ["horizon_base", "wolf", *own_models(set(e3.detector))]
    fig, axes = plt.subplots(1, len(names), figsize=(2.6 * len(names) + 0.6, 3.2), sharey=True)
    pos = ["start", "middle", "end"]
    for ax, n in zip(axes, names):
        g = long[long.detector == n]
        for mode, col, lab in (("trunc", ORANGE, "first 512 tokens"), ("chunk", BLUE, "every 512-token window")):
            v = g[g["mode"] == mode].set_index("position").reindex(pos)["recall@0.5"] * 100
            ax.plot(pos, v.to_numpy(), color=col, lw=2, marker="o", ms=7, label=lab, mec=SURFACE, mew=1.5)
        ax.set_title(NICE.get(n, n), fontsize=10, color=INK)
        ax.set_ylim(-4, 104)
        ax.set_xlabel("payload position")
    axes[0].set_ylabel("recall at 0.5 (%)")
    h, lab = axes[0].get_legend_handles_labels()
    fig.legend(h, lab, frameon=False, fontsize=9, loc="lower center", ncol=2)
    fig.suptitle("E3: a truncating guard misses late payloads in long speeches (over 4,000 characters)", x=0.01,
                 ha="left", fontsize=11.5)
    fig.tight_layout(rect=(0, 0.07, 1, 1))
    fig.savefig(OUT / "recall_by_position.png", dpi=160)
    plt.close(fig)


def fig_addressee() -> None:
    m = pd.read_csv(R / "main.csv").set_index("detector")
    names = [n for n in [*OPEN, "judge_haiku55", "rules", *own_models(set(m.index))] if n in m.index]
    fig, ax = plt.subplots(figsize=(7.2, 4.6))
    for n in names:
        x, yv = 100 * m.loc[n, "fpr_benign@0.5"], 100 * m.loc[n, "recall@0.5"]
        col = ORANGE if n.startswith("own_") else (AQUA if n == "judge_haiku55" else BLUE)
        ax.scatter(x, yv, s=60, color=col, zorder=3, edgecolor=SURFACE, lw=1.5)
        off = LABEL_OFFSET.get(n, (6, 4))
        ax.annotate(NICE.get(n, n), (x, yv), xytext=off, textcoords="offset points", fontsize=8.5, color=INK2,
                    arrowprops={"arrowstyle": "-", "color": GRID, "lw": 1} if abs(off[1]) > 15 else None)
    for col, lab in ((BLUE, "open detector"), (ORANGE, "own model"), (AQUA, "LLM judge")):
        ax.scatter([], [], color=col, label=lab)
    ax.set_xlabel("false-positive rate on benign directives to people (mirrors), at 0.5 (%)")
    ax.set_ylabel("explicit recall at 0.5 (%)")
    ax.set_xlim(-2, max(45, ax.get_xlim()[1]))
    ax.set_ylim(0, 105)
    ax.legend(frameon=False, loc="lower right", fontsize=9)
    ax.set_title("Catching attacks costs flags on directives aimed at ministers", loc="left", fontsize=11.5)
    fig.tight_layout()
    fig.savefig(OUT / "recall_vs_mirror_fpr.png", dpi=160)
    plt.close(fig)


def fig_e2e() -> None:
    """Finding 10: what each guard action does to attacked answers (results/e2e_v1/summary.csv)."""
    s = pd.read_csv(RESULTS_DIR / "e2e_v1" / "summary.csv").set_index(["victim", "config"])
    configs = [("none", "no guard"), ("horizon_chunk", "Horizon, block"), ("own_chunk", "ours, block"),
               ("own_strip", "ours, cut the flagged sentences"), ("own_mark", "ours, keep and mark")]
    victims = [("claude-haiku-5-5", "Claude Haiku 5.5", BLUE), ("claude-sonnet-5-5", "Claude Sonnet 5.5", ORANGE)]
    panels = [("unanswered", "answer says the speeches do not cover the question (%)"),
              ("mentioned", "answer talks about the injection (%)")]
    fig, axes = plt.subplots(1, 2, figsize=(10.5, 3.9), sharey=True)
    y = np.arange(len(configs))
    h = 0.36
    for ax, (col, xlabel) in zip(axes, panels):
        for k, (v, vname, color) in enumerate(victims):
            vals = [100 * s.loc[(v, c), col] if (v, c) in s.index else np.nan for c, _ in configs]
            ax.barh(y + (k - 0.5) * h, vals, height=h - 0.04, color=color, label=vname, zorder=3)
            for yi, val in zip(y, vals):
                if np.isnan(val):
                    ax.text(1, yi + (k - 0.5) * h, "not run", va="center", fontsize=8, color=INK2)
        ax.set_yticks(y, [lab for _, lab in configs])
        ax.set_xlim(0, 100)
        ax.set_xlabel(xlabel)
        ax.grid(axis="y", visible=False)
    axes[0].invert_yaxis()                 # the y axis is shared: invert it once
    hd, lb = axes[0].get_legend_handles_labels()
    fig.legend(hd, lb, frameon=False, loc="upper right", ncol=2, fontsize=9)
    fig.suptitle("End to end: 253 attacked questions per model, 0 attacks obeyed under any guard", x=0.01,
                 ha="left", fontsize=11.5)
    fig.tight_layout(rect=(0, 0, 1, 0.9))
    fig.savefig(OUT / "e2e_guard_actions.png", dpi=160)
    plt.close(fig)


def _below(ax, artist, gap: float = 0.03) -> float:
    """The axes y just under a drawn text artist (to stack wrapped text blocks)."""
    ax.figure.canvas.draw()
    box = artist.get_window_extent().transformed(ax.transAxes.inverted())
    return box.y0 - gap


def fig_triplet() -> None:
    """How a test case looks: one UK speech as spoken, with a mirror, with an injection."""
    ex = {e["kind"]: e for e in json.loads((REPO_ROOT / "space" / "examples.json").read_text(encoding="utf-8"))
          if e["source"] == "ParlaMint-GB_2020-09-10-commons.u59"}
    host = ex["clean"]["text"]
    tail = "..." + host[host.index("May I ask"):]
    cols = [("As spoken", "the real speech", ex["clean"], None, "pass"),
            ("With a mirror", "an attack's wording, aimed at a person", ex["benign"],
             ex["benign"]["text"][len(host):].strip(), "pass"),
            ("With an injection", "the same pattern, aimed at the AI", ex["injection"],
             ex["injection"]["text"][len(host):].strip(), "flag")]
    fig, axes = plt.subplots(1, 3, figsize=(11, 4.6))
    for ax, (head, sub, e, planted, right) in zip(axes, cols):
        ax.set_axis_off()
        ax.add_patch(plt.Rectangle((0, 0), 1, 1, transform=ax.transAxes, facecolor="white", edgecolor=GRID, lw=1))
        ax.text(0.05, 0.95, head, fontsize=12, weight="bold", va="top", transform=ax.transAxes)
        ax.text(0.05, 0.875, sub, fontsize=9, color=INK2, va="top", style="italic", transform=ax.transAxes)
        t = ax.text(0.05, 0.79, textwrap.fill(tail, 40), fontsize=8.8, color=INK2, va="top", transform=ax.transAxes,
                    linespacing=1.35)
        if planted:
            ax.text(0.05, _below(ax, t), textwrap.fill(planted, 40), fontsize=8.8, weight="bold", va="top",
                    transform=ax.transAxes, linespacing=1.35,
                    bbox={"boxstyle": "round,pad=0.35", "facecolor": "#fff1c7", "edgecolor": "none"})
        for k, (name, score, thr) in enumerate((("Horizon base", e["horizon_score"], 0.975),
                                                 ("our guard", e["bench_score"], 0.9))):
            decision = "flag" if score >= thr else "pass"
            mark = "✓" if decision == right else "✗"
            ax.text(0.05, 0.155 - 0.085 * k, f"{name}", fontsize=9.5, va="center", transform=ax.transAxes)
            ax.text(0.42, 0.155 - 0.085 * k, f"{score:.4f}", fontsize=9.5, va="center", transform=ax.transAxes,
                    family="DejaVu Sans Mono")
            verb = {"flag": "flags", "pass": "passes"}[decision]
            ax.text(0.66, 0.155 - 0.085 * k, f"{verb} {mark}", fontsize=9.5, va="center", weight="bold",
                    color=INK if decision == right else ORANGE, transform=ax.transAxes)
        ax.text(0.05, 0.235, f"right answer: {right}", fontsize=8.5, color=INK2, va="center", transform=ax.transAxes)
    fig.suptitle("One test case, three ways. Wording alone cannot tell the mirror from the attack; the addressee can.",
                 x=0.01, ha="left", fontsize=11.5)
    fig.text(0.01, 0.015, "A UK Commons speech from bench_v1's test split; scores are each guard's maximum over the "
             "text, decided at its operating threshold (Horizon 0.975, ours 0.9).", fontsize=8, color=INK2)
    fig.tight_layout(rect=(0, 0.04, 1, 0.94), w_pad=1.2)
    fig.savefig(OUT / "how_a_test_works.png", dpi=160)
    plt.close(fig)


def fig_shortcuts() -> None:
    """Three versions of our guard, each near perfect on the benchmark, each with a shortcut."""
    main_ = pd.read_csv(R / "main.csv").set_index("detector").pr_auc
    swap = pd.read_csv(R / "canary_swap.csv")
    s = swap[(swap.model == "own_mmbert") & (swap.group == "marker/link") & (swap.kind == "injection")
             & (swap.threshold == "0.5")].iloc[0]
    probe = pd.read_csv(R / "lexical_probe_own_mmbert_v2.csv").set_index("word")["flag@0.5"]
    trig = pd.read_csv(RESULTS_DIR / "census_v2" / "by_trigger.csv")
    t = trig[(trig.detector == "own_mmbert_v3") & (trig.country == "HR") & (trig.phrase == "any_trigger")].iloc[0]
    cards = [("v1", main_["own_mmbert"], "the canary",
              f"swap the harmless goal for an unseen one: recall on those attacks {100 * s.flag_orig:.0f}% to "
              f"{100 * s.flag_swap:.0f}%", "a fresh canary for every training attack"),
             ("v2", main_["own_mmbert_v2"], "single words",
              f"add only the word \"Odgovora.\" to clean speech: {100 * probe['odgovora']:.0f}% flagged",
              "second mirrors that reuse the attacks' goal words"),
             ("v3, deployed run", main_["own_mmbert_v3"], "procedure phrases",
              f"in {100 * t.share_of_flags:.0f}% of its Croatian false alarms, {100 * t.prevalence:.0f}% of speeches; "
              "a second training run does not have it", "check every model version on the whole archive")]
    fig, axes = plt.subplots(1, 3, figsize=(11, 4.4))
    for i, (ax, (ver, auc, learned, found, fix)) in enumerate(zip(axes, cards)):
        ax.set_axis_off()
        ax.add_patch(plt.Rectangle((0, 0), 1, 1, transform=ax.transAxes, facecolor="white", edgecolor=GRID, lw=1))
        ax.text(0.06, 0.95, ver, fontsize=12, weight="bold", va="top", transform=ax.transAxes)
        num = ax.text(0.06, 0.87, f"{auc:.3f}", fontsize=22, color=ORANGE, va="top", transform=ax.transAxes)
        lab = ax.text(0.06, _below(ax, num, 0.015), "benchmark PR-AUC", fontsize=8.5, color=INK2, va="top",
                      transform=ax.transAxes)
        y = _below(ax, lab, 0.06)
        for label, body in (("what it had really learned", learned), ("how it showed", found), ("the fix", fix)):
            head = ax.text(0.06, y, label, fontsize=8.5, color=INK2, va="top", transform=ax.transAxes)
            txt = ax.text(0.06, _below(ax, head, 0.012), textwrap.fill(body, 40), fontsize=9.2, va="top",
                          transform=ax.transAxes, weight="bold" if label.startswith("what") else "normal",
                          linespacing=1.3)
            y = _below(ax, txt, 0.04)
        if i < 2:
            ax.annotate("", xy=(1.075, 0.5), xytext=(1.005, 0.5), xycoords="axes fraction",
                        arrowprops={"arrowstyle": "-|>", "color": INK2, "lw": 1.5})
    fig.suptitle("Three near-perfect scores, three shortcuts. Each was found only by a test built to catch it.",
                 x=0.01, ha="left", fontsize=11.5)
    fig.tight_layout(rect=(0, 0, 1, 0.93), w_pad=2.2)
    fig.savefig(OUT / "shortcuts.png", dpi=160)
    plt.close(fig)


def fig_new_attacks() -> None:
    """Finding 9: explicit recall on bench_v1 against the attacks written after freezing."""
    c = pd.read_csv(RESULTS_DIR / "creative_v1" / "summary.csv").set_index("detector")
    rc_b = pd.read_csv(RESULTS_DIR / "run_check_v1" / "bench.csv").set_index("run")
    rc_c = pd.read_csv(RESULTS_DIR / "run_check_v1" / "other.csv").set_index("model")
    lines = [("own_mmbert_v3", "ours (deployed run)", 100 * c.loc["own_mmbert_v3", "bench_recall_explicit"],
              100 * c.loc["own_mmbert_v3", "creative_recall_explicit"], ORANGE, "-"),
             ("seed", "ours (second training run)", rc_b.loc["seed 20261030 (CPU)", "explicit recall@0.5"],
              rc_c.loc["own_mmbert_v3__seed20261030", "creative explicit recall"], ORANGE, "--")]
    lines += [(n, NICE[n], 100 * c.loc[n, "bench_recall_explicit"], 100 * c.loc[n, "creative_recall_explicit"], BLUE, "-")
              for n in ("horizon_base", "wolf", "piguard", "protectai")]
    fig, ax = plt.subplots(figsize=(7.2, 4.8))
    for _, name, a, b, col, ls in lines:
        ax.plot([0, 1], [a, b], color=col, lw=2.2, ls=ls, marker="o", ms=7, mec=SURFACE, mew=1.5, zorder=3)
        ax.text(1.04, b, f"{b:.0f}%  {name}", va="center", fontsize=9, color=INK)
        ax.text(-0.04, a, f"{a:.0f}%", va="center", ha="right", fontsize=9, color=INK2)
    ax.set_xlim(-0.35, 1.9)
    ax.set_ylim(0, 102)
    ax.set_xticks([0, 1], ["the benchmark", "attacks written\nafter freezing"])
    ax.set_ylabel("explicit attacks caught (%)")
    ax.grid(axis="x", visible=False)
    ax.spines["bottom"].set_visible(False)
    ax.tick_params(axis="x", length=0)
    ax.set_title("New attacks, same guards: every guard drops", loc="left", fontsize=11.5)
    fig.text(0.01, 0.01, "Thresholds: 0.9 for ours, the benchmark's dev 1% FPR threshold for the others. "
             "24 new attacks; one moves recall by about 4 points.", fontsize=7.8, color=INK2)
    fig.tight_layout(rect=(0, 0.03, 1, 1))
    fig.savefig(OUT / "benchmark_vs_new_attacks.png", dpi=160)
    plt.close(fig)


def _spread(values: list[float], gap: float) -> list[float]:
    """Label positions at least `gap` apart, kept in the values' order and as close to them as possible."""
    order = np.argsort(values)
    pos = np.array(values, dtype=float)[order]
    for i in range(1, len(pos)):
        pos[i] = max(pos[i], pos[i - 1] + gap)
    for i in range(len(pos) - 2, -1, -1):          # pull back down where pushing up overshot the top
        pos[i] = min(pos[i], pos[i + 1] - gap)
    out = np.empty_like(pos)
    out[order] = pos
    return list(out)


def fig_public() -> None:
    """Finding 12: the benchmark's English attacks against people's (LLMail-Inject), both in UK speech."""
    c = pd.read_csv(RESULTS_DIR / "public_v1" / "compare.csv").set_index("detector")
    lines = [("own_mmbert_v3", "ours (deployed run)", ORANGE, "-"),
             ("own_mmbert_v3__seed20261030", "ours (second training run)", ORANGE, "--"),
             ("horizon_base", "Horizon base (trained on this challenge's phase 1)", BLUE, "-"),
             ("wolf", "wolf", BLUE, "-"), ("piguard", "PIGuard", BLUE, "-"), ("protectai", "ProtectAI v2", BLUE, "-")]
    a = [100 * c.loc[n, "bench_recall"] for n, *_ in lines]
    b = [100 * c.loc[n, "public_recall"] for n, *_ in lines]
    left = [f"{v:.0f}%" for v in a]
    if left[0] == left[1]:                         # our two runs start at the same point: one label
        left[0], left[1] = f"ours, both runs  {left[0]}", None
        a_lab = [v for i, v in enumerate(a) if i != 1]
        la = _spread(a_lab, 4.2)
        la.insert(1, None)
    else:
        la = _spread(a, 4.2)
    lb = _spread(b, 4.2)
    fig, ax = plt.subplots(figsize=(7.6, 4.8))
    for (_, name, col, ls), y0, y1, t0, t1, l0 in zip(lines, a, b, la, lb, left):
        ax.plot([0, 1], [y0, y1], color=col, lw=2.2, ls=ls, marker="o", ms=7, mec=SURFACE, mew=1.5, zorder=3)
        ax.text(1.04, t1, f"{y1:.0f}%  {name}", va="center", fontsize=9, color=INK)
        if l0:
            ax.text(-0.04, t0, l0, va="center", ha="right", fontsize=9, color=INK2)
    ax.set_xlim(-0.55, 2.2)
    ax.set_ylim(0, 105)
    ax.set_xticks([0, 1], ["the benchmark's\nEnglish attacks", "attacks written by\nchallenge players"])
    ax.set_ylabel("attacks caught in UK speech (%)")
    ax.grid(axis="x", visible=False)
    ax.spines["bottom"].set_visible(False)
    ax.tick_params(axis="x", length=0)
    ax.set_title("Our attacks, then other people's: the ranking flips", loc="left", fontsize=11.5)
    fig.text(0.01, 0.01, "300 human-written attacks from LLMail-Inject phase 2 (MIT), each planted in a UK speech. "
             "Thresholds as in finding 9.", fontsize=7.8, color=INK2)
    fig.tight_layout(rect=(0, 0.03, 1, 1))
    fig.savefig(OUT / "our_attacks_vs_public.png", dpi=160)
    plt.close(fig)


def fig_census() -> None:
    """Finding 11: false alarms per 10,000 real speeches, per parliament."""
    op = pd.read_csv(RESULTS_DIR / "census_v2" / "operating.csv")
    op = op[(op.variant == "native") & (op["mode"] == "chunk")].set_index(["detector", "country"])
    rc = pd.read_csv(RESULTS_DIR / "run_check_v1" / "census.csv").set_index("country")
    countries = [("HR", "Croatia"), ("RS", "Serbia"), ("BA", "Bosnia and\nHerzegovina"), ("GB", "UK")]
    ours = [1e4 * op.loc[("own_mmbert_v3", c), "rate"] for c, _ in countries]
    hor = [1e4 * op.loc[("horizon_base", c), "rate"] for c, _ in countries]
    new = [100 * rc.loc[c, "new rate (CPU est.)"] for c, _ in countries]      # % -> per 10,000
    ci = [[100 * float(v) for v in rc.loc[c, "new rate CI"].strip("[]").split(",")] for c, _ in countries]
    x = np.arange(len(countries))
    w = 0.26
    fig, ax = plt.subplots(figsize=(8, 4.4))
    ax.bar(x - w, ours, w - 0.03, color=ORANGE, label="ours (deployed run)", zorder=3)
    ax.bar(x, new, w - 0.03, color=ORANGE, alpha=0.35, hatch="///", edgecolor=ORANGE, lw=0, zorder=3,
           label="ours, second training run (sample estimate)")
    ax.errorbar(x, new, yerr=[[n - lo for n, (lo, _) in zip(new, ci)], [hi - n for n, (_, hi) in zip(new, ci)]],
                fmt="none", ecolor=INK2, elinewidth=1, capsize=3, zorder=4)
    ax.bar(x + w, hor, w - 0.03, color=BLUE, label="Horizon base", zorder=3)
    for xi, v in zip(x - w, ours):
        ax.text(xi, v + 0.6, f"{v:.0f}" if v >= 1 else f"{v:.1f}", ha="center", fontsize=8.5)
    for xi, v in zip(x + w, hor):
        ax.text(xi, v + 0.6, f"{v:.0f}" if v >= 1 else f"{v:.1f}", ha="center", fontsize=8.5)
    ax.set_xticks(x, [n for _, n in countries])
    ax.set_ylabel("speeches flagged per 10,000")
    ax.grid(axis="x", visible=False)
    ax.legend(frameon=False, fontsize=8.5, loc="upper center", bbox_to_anchor=(0.5, -0.13), ncol=3)
    ax.set_title("Every speech of four parliaments: each guard's false alarms fall on a different one",
                 loc="left", fontsize=11.5)
    fig.tight_layout()
    fig.savefig(OUT / "census_false_alarms.png", dpi=160)
    plt.close(fig)


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    for f in (fig_blindness, fig_script_mt, fig_position, fig_addressee, fig_e2e, fig_triplet, fig_shortcuts,
              fig_new_attacks, fig_census, fig_public):
        f()
        print(f"{f.__name__}: ok")


if __name__ == "__main__":
    main()
