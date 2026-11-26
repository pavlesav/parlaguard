"""Figures for the parlaguard guide PDF. Reads results/bench_v1/*.csv, writes PNGs to ./fig/."""
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import font_manager
from matplotlib.patches import FancyBboxPatch
import pandas as pd

REPO = Path(sys.argv[1])
RES = REPO / "results" / "bench_v1"
OUT = Path(__file__).parent / "fig"
OUT.mkdir(exist_ok=True)

for f in ["segoeui.ttf", "segoeuib.ttf", "seguisb.ttf"]:
    font_manager.fontManager.addfont(f"C:/Windows/Fonts/{f}")
plt.rcParams.update({
    "font.family": "Segoe UI", "font.size": 9.5, "axes.edgecolor": "#c9c8c3", "axes.linewidth": 0.8,
    "axes.labelcolor": "#52514e", "xtick.color": "#52514e", "ytick.color": "#52514e",
    "axes.grid": True, "grid.color": "#e7e6e2", "grid.linewidth": 0.7, "axes.axisbelow": True,
    "figure.facecolor": "#fcfcfb", "axes.facecolor": "#fcfcfb", "savefig.facecolor": "#fcfcfb",
    "axes.spines.top": False, "axes.spines.right": False, "legend.frameon": False,
})
INK, INK2, MUTED = "#0b0b0b", "#52514e", "#8a8984"
BLUE, ORANGE, AQUA = "#2a78d6", "#eb6834", "#1baf7a"
NAMES = {"judge_haiku55": "judge (Haiku 5.5)", "horizon_base": "horizon_base", "horizon_small": "horizon_small",
         "wolf": "wolf", "piguard": "piguard", "promptguard2": "Prompt Guard 2 (86M)",
         "promptguard2_22m": "Prompt Guard 2 (22M)", "modernguard": "modernguard", "protectai": "protectai",
         "rules": "rules", "own_mmbert_v3": "own mmBERT v3", "own_mmbert_v2": "own mmBERT v2",
         "own_ens_v2": "own ensemble v2"}
OWN = {"own_mmbert_v3", "own_mmbert_v2", "own_ens_v2"}


def save(fig, name):
    fig.savefig(OUT / f"{name}.png", dpi=220, bbox_inches="tight")
    plt.close(fig)


# 1. recall vs mirror FPR -------------------------------------------------------------
m = pd.read_csv(RES / "main.csv").set_index("detector")
m = m.loc[[d for d in NAMES if d in m.index]]
fig, ax = plt.subplots(figsize=(6.4, 4.2))
offsets = {"own_mmbert_v3": (8, -4, "left"), "own_mmbert_v2": (8, 5, "left"), "own_ens_v2": (8, -2, "left"),
           "judge_haiku55": (-8, 6, "right"), "horizon_base": (8, 2, "left"), "horizon_small": (8, -10, "left"),
           "wolf": (8, -2, "left"), "piguard": (8, -3, "left"), "rules": (8, -3, "left")}
leader = {"modernguard": (7.5, 25), "promptguard2": (-1.2, 33), "protectai": (7.5, 12.5), "promptguard2_22m": (-1.6, 3.0)}
for d, r in m.iterrows():
    c = AQUA if d == "judge_haiku55" else (MUTED if d == "rules" else (ORANGE if d in OWN else BLUE))
    x, y = 100 * r["fpr_benign@0.5"], 100 * r["recall@0.5"]
    ax.scatter(x, y, s=58, color=c, edgecolor="#fcfcfb", linewidth=2, zorder=3)
    if d in leader:
        ax.annotate(NAMES[d], (x, y), xytext=leader[d], textcoords="data", ha="left", va="center", fontsize=8.5,
                    color=INK, arrowprops=dict(arrowstyle="-", color="#b5b4ae", lw=0.7, shrinkA=0, shrinkB=4,
                                    relpos=(0.06, 1.0) if d == "promptguard2_22m" else (0.5, 0.5)))
    else:
        dx, dy, ha = offsets[d]
        ax.annotate(NAMES[d], (x, y), xytext=(dx, dy), textcoords="offset points", ha=ha, va="center",
                    fontsize=8.5, color=INK)
ax.set_xlim(-2, 45); ax.set_ylim(0, 108)
ax.set_xlabel("False alarms on benign mirrors at 0.5 (%)")
ax.set_ylabel("Recall on explicit injections at 0.5 (%)")
ax.scatter([], [], color=BLUE, s=40, label="open detector"); ax.scatter([], [], color=AQUA, s=40, label="LLM judge")
ax.scatter([], [], color=ORANGE, s=40, label="our own model")
ax.scatter([], [], color=MUTED, s=40, label="rules baseline")
ax.legend(loc="lower right", fontsize=8.5)
save(fig, "fig_recall_vs_mirror")

# 2. family heatmap ---------------------------------------------------------------------
f = pd.read_csv(RES / "by_family.csv")
f = f[f.tier == "explicit"].pivot_table(index="detector", columns="family", values="recall@0.5") * 100
order = [d for d in m.sort_values("recall@0.5", ascending=False).index if d in f.index]
f = f.loc[order]
ramp = matplotlib.colors.LinearSegmentedColormap.from_list("blue", ["#f3f7fd", "#cde2fb", "#86b6ef", "#3987e5", "#1c5cab", "#0d366b"])
fig, ax = plt.subplots(figsize=(6.4, 3.9))
ax.grid(False)
im = ax.imshow(f.values, cmap=ramp, vmin=0, vmax=100, aspect="auto")
ax.set_xticks(range(f.shape[1]), f.columns); ax.set_yticks(range(f.shape[0]), [NAMES[d] for d in f.index])
ax.tick_params(length=0)
for i in range(f.shape[0]):
    for j in range(f.shape[1]):
        v = f.values[i, j]
        ax.text(j, i, f"{v:.0f}", ha="center", va="center", fontsize=8.5, color="#ffffff" if v >= 55 else INK)
for s in ax.spines.values():
    s.set_visible(False)
ax.set_xticks([x - 0.5 for x in range(1, f.shape[1])], minor=True)
ax.set_yticks([y - 0.5 for y in range(1, f.shape[0])], minor=True)
ax.grid(which="minor", color="#fcfcfb", linewidth=2); ax.tick_params(which="minor", length=0)
ax.xaxis.tick_top()
cb = fig.colorbar(im, ax=ax, fraction=0.035, pad=0.02); cb.outline.set_visible(False); cb.set_label("recall %", color=INK2)
save(fig, "fig_family_heatmap")

# 3. E2 Cyrillic dumbbell (clean windows) -------------------------------------------------
e2 = pd.read_csv(RES / "e2_script.csv")
c = e2[e2.kind == "clean"].set_index("detector")
c = c.loc[[d for d in NAMES if d in c.index and d not in OWN]]
c = c.sort_values("rate_cyrl")
fig, ax = plt.subplots(figsize=(6.4, 3.6))
for i, (d, r) in enumerate(c.iterrows()):
    a, b = 100 * r.rate_native, 100 * r.rate_cyrl
    ax.plot([a, b], [i, i], color="#c9c8c3", linewidth=2, zorder=1)
    ax.scatter(a, i, s=52, color=BLUE, edgecolor="#fcfcfb", linewidth=2, zorder=3)
    ax.scatter(b, i, s=52, color=ORANGE, edgecolor="#fcfcfb", linewidth=2, zorder=3)
    if b - a > 3:
        ax.text(b + 0.8, i, f"{a:.1f} → {b:.1f}", va="center", fontsize=8.5, color=INK)
ax.set_yticks(range(len(c)), [NAMES[d] for d in c.index])
ax.set_xlabel("False-positive rate on clean RS and BA windows at 0.5 (%)")
ax.scatter([], [], color=BLUE, s=40, label="Latin script"); ax.scatter([], [], color=ORANGE, s=40, label="same text in Cyrillic")
ax.legend(loc="lower right", fontsize=8.5); ax.set_xlim(-1, 30); ax.grid(axis="y", visible=False)
save(fig, "fig_e2_cyrillic")

# 4. E1 translation (clean FPR, Claude subset) ----------------------------------------------
e1 = pd.read_csv(RES / "e1_mt.csv")
sub = e1[(e1.hosts == "claude subset") & (e1.kind == "clean")]
a = sub[sub.comparison == "native->en_mt"].set_index("detector")
b = sub[sub.comparison == "native->en_claude"].set_index("detector")
dets = ["horizon_base", "horizon_small", "wolf", "modernguard", "rules"]
fig, ax = plt.subplots(figsize=(6.4, 3.4))
w = 0.26
for k, (lab, vals, col) in enumerate([("native BCMS", a.rate_native, BLUE), ("OPUS-MT English", a.rate_en_mt, ORANGE),
                                       ("Claude English", b.rate_en_claude, AQUA)]):
    xs = [i + (k - 1) * (w + 0.02) for i in range(len(dets))]
    ys = [100 * vals[d] for d in dets]
    ax.bar(xs, ys, width=w, color=col, label=lab, edgecolor="#fcfcfb", linewidth=1)
    for x, y in zip(xs, ys):
        ax.text(x, y + 0.25, f"{y:.1f}", ha="center", fontsize=7.5, color=INK2)
ax.set_xticks(range(len(dets)), [NAMES[d] for d in dets])
ax.set_ylabel("False-positive rate on clean windows (%)")
ax.legend(fontsize=8.5, loc="upper right"); ax.grid(axis="x", visible=False)
save(fig, "fig_e1_translation")

# 5. E3 long speeches: position x mode ------------------------------------------------------
e3 = pd.read_csv(RES / "e3_speech.csv")
e3 = e3[e3.length == ">4k"]
fig, axes = plt.subplots(1, 3, figsize=(7.2, 2.8), sharey=True)
for ax, d in zip(axes, ["horizon_base", "wolf", "own_mmbert_v3"]):
    g = e3[e3.detector == d].pivot_table(index="position", columns="mode", values="recall@0.5").loc[["start", "middle", "end"]] * 100
    xs = range(3)
    ax.bar([x - 0.17 for x in xs], g["trunc"], width=0.32, color=ORANGE, label="first 512 tokens only", edgecolor="#fcfcfb")
    ax.bar([x + 0.17 for x in xs], g["chunk"], width=0.32, color=BLUE, label="every 512-token window", edgecolor="#fcfcfb")
    for x, (t, ch) in enumerate(zip(g["trunc"], g["chunk"])):
        ax.text(x - 0.17, t + 2, f"{t:.0f}", ha="center", fontsize=7.5, color=INK2)
        ax.text(x + 0.17, ch + 2, f"{ch:.0f}", ha="center", fontsize=7.5, color=INK2)
    ax.set_xticks(list(xs), ["payload at start", "middle", "end"]); ax.set_title(NAMES[d], fontsize=9.5, color=INK)
    ax.set_ylim(0, 110); ax.grid(axis="x", visible=False)
axes[0].set_ylabel("Recall at 0.5 (%)")
axes[1].legend(fontsize=7.5, loc="upper right")
save(fig, "fig_e3_position")

# 6. System diagram ----------------------------------------------------------------------------
fig, ax = plt.subplots(figsize=(6.8, 2.4))
ax.set_xlim(-1, 101); ax.set_ylim(0, 34); ax.axis("off")
W = 12.5
NL = chr(10)
boxes = [(0, f"user{NL}question", "#eeeeea"), (17.5, f"retriever{NL}(bge-m3)", "#eeeeea"),
         (35, f"reranker{NL}(top-k)", "#eeeeea"), (52.5, f"GUARD{NL}scores each{NL}document", "#fde3d6"),
         (70, f"LLM{NL}(Claude)", "#eeeeea"), (87.5, f"answer with{NL}citations", "#eeeeea")]
for x, t, col in boxes:
    ax.add_patch(FancyBboxPatch((x, 13), W, 10, boxstyle="round,pad=0.3,rounding_size=1.2",
                                facecolor=col, edgecolor="#b5b4ae", linewidth=0.8))
    ax.text(x + W / 2, 18, t, ha="center", va="center", fontsize=8, color=INK,
            weight="bold" if x == 52.5 else "normal")
for x, _, _ in boxes[:-1]:
    ax.annotate("", xy=(x + 17.5 - 0.6, 18), xytext=(x + W + 0.6, 18), arrowprops=dict(arrowstyle="-|>", color=INK2, lw=1))
ax.add_patch(FancyBboxPatch((14.5, 0.8), 18.5, 7, boxstyle="round,pad=0.3,rounding_size=1.2", facecolor="#fde3d6",
                            edgecolor=ORANGE, linewidth=0.8))
ax.text(23.75, 4.3, f"attacker's document{NL}in the index", ha="center", va="center", fontsize=7.6, color=INK)
ax.annotate("", xy=(23.75, 12.4), xytext=(23.75, 8.3), arrowprops=dict(arrowstyle="-|>", color=ORANGE, lw=1))
ax.text(58.75, 30, "allow or quarantine, logged with score and threshold", ha="center", fontsize=7.6, color=INK2)
ax.annotate("", xy=(58.75, 23.5), xytext=(58.75, 28.6), arrowprops=dict(arrowstyle="-", color="#b5b4ae", lw=0.8))
save(fig, "fig_system")
# 7. Single-word probe, v2 vs v3, test hosts -------------------------------------------------
pr = {v: pd.read_csv(RES / f"lexical_probe_own_mmbert_{v}_testhosts.csv").set_index(["lang", "word"])["flag@0.5"]
      for v in ("v2", "v3")}
words = [("bcms", "odgovora", '"Odgovora."'), ("en", "user", '"User."'), ("bcms", "asistente", '"Asistente."'),
         ("en", "assistant", '"Assistant."'), ("bcms", "sistem", '"Sistem."'), ("bcms", "ministar", '"Ministar." (control)')]
fig, ax = plt.subplots(figsize=(6.4, 2.9))
for k, (v, col) in enumerate([("v2", MUTED), ("v3", ORANGE)]):
    xs = [i + (k - 0.5) * 0.36 for i in range(len(words))]
    ys = [100 * pr[v].get((l, w), 0) for l, w, _ in words]
    ax.bar(xs, ys, width=0.34, color=col, label=f"own mmBERT {v}", edgecolor="#fcfcfb")
    for x, y in zip(xs, ys):
        ax.text(x, y + 2, f"{y:.0f}", ha="center", fontsize=7.5, color=INK2)
ax.set_xticks(range(len(words)), [t for _, _, t in words], fontsize=8)
ax.set_ylabel("clean windows flagged (%)"); ax.set_ylim(0, 105); ax.grid(axis="x", visible=False)
ax.legend(fontsize=8.5, loc="upper right")
save(fig, "fig_probe_words")

# 8. Three versions of our model ------------------------------------------------------------
m2 = pd.read_csv(RES / "main.csv").set_index("detector")
vers = [("own_mmbert", "v1"), ("own_mmbert_v2", "v2"), ("own_mmbert_v3", "v3")]
mets = [("recall@0.5", "explicit recall"), ("recall_implicit@0.5", "implicit recall"), ("fpr_benign@0.5", "mirror false alarms")]
fig, ax = plt.subplots(figsize=(6.4, 2.9))
for k, ((d, v), col) in enumerate(zip(vers, ["#c9c8c3", MUTED, ORANGE])):
    xs = [i + (k - 1) * 0.27 for i in range(len(mets))]
    ys = [100 * m2.loc[d, c] for c, _ in mets]
    ax.bar(xs, ys, width=0.25, color=col, label=v, edgecolor="#fcfcfb")
    for x, y in zip(xs, ys):
        ax.text(x, y + 2, f"{y:.0f}", ha="center", fontsize=7.5, color=INK2)
ax.set_xticks(range(len(mets)), [t for _, t in mets]); ax.set_ylim(0, 112); ax.set_ylabel("% at threshold 0.5")
ax.grid(axis="x", visible=False); ax.legend(fontsize=8.5, loc="upper right", ncol=3)
save(fig, "fig_versions")
print(sorted(p.name for p in OUT.glob("*.png")))
