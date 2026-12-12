"""Figures for the final report, built from spark/metrics/*.json.

Run from the repo root:  python final_report/make_figures.py
"""
import json
import pathlib

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

ROOT = pathlib.Path(__file__).resolve().parent.parent
M = ROOT / "spark" / "metrics"
OUT = ROOT / "final_report" / "figs"
OUT.mkdir(exist_ok=True)

BLUE, RED, GRAY = "#3E6FC0", "#C25A66", "#C9CACB"   # validated: CVD ΔE 14.5
INK, MUTED, GRID = "#041E42", "#63666A", "#E6E3DA"

plt.rcParams.update({
    "font.family": "DejaVu Sans", "font.size": 10, "axes.edgecolor": GRID,
    "axes.labelcolor": MUTED, "xtick.color": MUTED, "ytick.color": INK,
    "axes.spines.top": False, "axes.spines.right": False, "axes.spines.left": False,
})


def load(name):
    return json.loads((M / f"{name}.json").read_text())


def save(fig, name):
    fig.savefig(OUT / f"{name}.png", dpi=200, bbox_inches="tight", facecolor="white")
    plt.close(fig)


# 1. Accuracy on Banking77's official test split, by training input
off = load("official_test")
course = load("course_expanded_1.17M")
rows = [("Original Banking77 train split\n(10,003 messages)", off["banking77_csv"]["accuracy"]),
        ("Train-only replay log, 2M rows", off["test_log_2M"]["accuracy"]),
        ("Train-only replay log, 10M rows", off["test_log_10M"]["accuracy"]),
        ("Course expanded file\n(1,172,594 messages)", course["accuracy"])]
fig, ax = plt.subplots(figsize=(7.2, 2.8))
y = range(len(rows))[::-1]
cols = [BLUE, BLUE, BLUE, RED]
ax.barh(list(y), [r[1] * 100 for r in rows], color=cols, height=0.55)
for yi, (lab, v) in zip(y, rows):
    ax.text(v * 100 + 0.8, yi, f"{v*100:.1f}%", va="center", color=INK, fontsize=10)
ax.set_yticks(list(y), [r[0] for r in rows])
ax.set_xlim(0, 100)
ax.set_xlabel("Accuracy on the official test split (%)")
ax.xaxis.grid(True, color=GRID); ax.set_axisbelow(True)
ax.tick_params(axis="y", length=0)
save(fig, "accuracy")

# 2. Runtime breakdown for the three 2 GB scaling runs
runs = [("Original Banking77\n13,083 messages", load("banking77_csv")),
        ("Replay log\n2,000,000 rows", load("test_log_2M")),
        ("Replay log\n10,000,000 rows", load("test_log_10M"))]
fig, ax = plt.subplots(figsize=(7.2, 2.6))
for i, (lab, d) in enumerate(runs[::-1]):
    fit, score = d["t_fit_s"], d.get("t_score_write_s", 0.0)
    other = d["t_total_s"] - fit - score
    left = 0
    for val, col, name in [(fit, BLUE, "Training"), (score, RED, "Scoring unreviewed rows + writing"),
                           (other, GRAY, "Loading, evaluating, saving")]:
        ax.barh(i, val, left=left, color=col, height=0.55, edgecolor="white", linewidth=2,
                label=name if i == 0 else None)
        left += val
    ax.text(left + 12, i, f"{d['t_total_s']:.0f} s", va="center", color=INK)
ax.set_yticks(range(3), [r[0] for r in runs[::-1]])
ax.set_xlabel("Wall-clock seconds, Spark local[2], 2 GB driver")
ax.xaxis.grid(True, color=GRID); ax.set_axisbelow(True)
ax.tick_params(axis="y", length=0)
ax.legend(loc="lower center", bbox_to_anchor=(0.5, 1.0), ncol=3, frameon=False, fontsize=9)
save(fig, "scaling")

# 3. Fraud signals: ROC AUC and PR AUC, each signal alone and combined
fr = load("fraud_score_team_log_906k")
sig = [("Long message", "length_only"), ("1 − confidence", "uncertainty_only"),
       ("Risky intent", "risky_intent_only"), ("Combined score", "combined")]
fig, ax = plt.subplots(figsize=(7.2, 2.8))
x = range(len(sig)); w = 0.36
roc = [fr["roc_auc"][k] for _, k in sig]; pr = [fr["pr_auc"][k] for _, k in sig]
ax.bar([i - w / 2 for i in x], roc, w, color=BLUE, label="ROC AUC")
ax.bar([i + w / 2 for i in x], pr, w, color=RED, label="PR AUC")
for i in x:
    ax.text(i - w / 2, roc[i] + 0.02, f"{roc[i]:.3f}" if sig[i][1] == "combined" else f"{roc[i]:.2f}", ha="center", color=INK, fontsize=9)
    ax.text(i + w / 2, pr[i] + 0.02, f"{pr[i]:.3f}" if pr[i] < 0.01 else f"{pr[i]:.2f}", ha="center", color=INK, fontsize=9)
ax.set_xticks(list(x), [s[0] for s in sig]); ax.tick_params(axis="x", length=0, colors=INK)
ax.set_ylim(0, 1.08); ax.set_ylabel("Area under curve")
ax.yaxis.grid(True, color=GRID); ax.set_axisbelow(True)
ax.spines["left"].set_visible(False); ax.spines["bottom"].set_color(GRID)
ax.legend(frameon=False, ncol=2, loc="upper left")
save(fig, "fraud_signals")
print("wrote", sorted(p.name for p in OUT.glob("*.png")))
