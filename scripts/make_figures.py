"""Figures for the README report, from the tracked results CSVs only (no data/ needed).

  python scripts/make_figures.py            # writes docs/figures/*.png

Every figure reads results/bench_v1/*.csv (scripts/analyze_benchmark.py).
Own models: the headline mmBERT (v3, else v2, else v1) and the v2 ensemble (the v3 ensemble was not
a candidate), and the label says which. deepset and fmops are left out (constant classifiers, C9).
"""
from __future__ import annotations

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


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    for f in (fig_blindness, fig_script_mt, fig_position, fig_addressee, fig_e2e):
        f()
        print(f"{f.__name__}: ok")


if __name__ == "__main__":
    main()
