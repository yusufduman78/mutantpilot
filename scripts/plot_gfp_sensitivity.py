"""Render empirical spread for the archived split and training-size summaries."""

from math import ceil
from pathlib import Path

import matplotlib
matplotlib.use("Agg")

import matplotlib.pyplot as plt
from matplotlib.lines import Line2D
from matplotlib.ticker import MaxNLocator


ASSAY_COLORS = {"avGFP": "#087A80", "cgreGFP": "#514B9F"}
ORIGINAL = "#A54111"
REFERENCE = "#667085"


def split_spread(ax, by_assay, metric, xlabel):
    ax.axvline(0, color=REFERENCE, linestyle="--", linewidth=1)
    for y, (assay, color) in zip((1, 0), ASSAY_COLORS.items()):
        values = by_assay[assay][metric]
        repeats = values["repeats"]
        ax.hlines(y - 0.10, repeats["min"], repeats["max"], color=color, linewidth=1)
        ax.hlines(y - 0.10, repeats["q1"], repeats["q3"], color=color, linewidth=5)
        ax.scatter(repeats["median"], y - 0.10, color=color, edgecolor="white", s=45, zorder=3)
        ax.scatter(values["original"], y + 0.14, color=ORIGINAL, marker="D", s=30)
    ax.set(ylim=(-0.45, 1.46), yticks=[0, 1], yticklabels=["cgreGFP", "avGFP"], xlabel=xlabel)
    ax.xaxis.set_major_locator(MaxNLocator(5))


def trial_spread(ax, assay, values, upper):
    color = ASSAY_COLORS[assay]
    fractions = values["fractions"]
    ax.axhline(fractions[100]["reference"], linestyle="--", linewidth=1, color=REFERENCE)
    for x, (fraction, trials) in enumerate(fractions.items()):
        if fraction != 100:
            ax.vlines(x, trials["min"], trials["max"], color=color, linewidth=1)
            ax.vlines(x, trials["q1"], trials["q3"], color=color, linewidth=5)
        ax.scatter(x, trials["median"], color=color, edgecolor="white", s=45, zorder=3)
    ax.set(
        xticks=range(len(fractions)),
        xticklabels=["10%\n50 draws", "25%\n50 draws", "50%\n50 draws", "100%\n1 run"],
        xlabel="Available training measurements used",
        xlim=(-0.40, len(fractions) - 0.60),
        ylim=(0, upper),
    )


def plot_sensitivity(summary, output: Path):
    fig, axes = plt.subplots(2, 2, figsize=(10.5, 7.4))
    fig.subplots_adjust(left=0.11, right=0.97, bottom=0.14, top=0.84, hspace=0.74, wspace=0.27)
    fig.suptitle("How sensitive are the archived GFP results?", x=0.11, ha="left",
                 fontsize=18, fontweight="bold")
    fig.text(0.11, 0.909, "Panels A–B compare the adjusted pair mean with the pair mean across 30 splits.",
             color="#475569", fontsize=11)
    for ax in axes.flat:
        ax.spines[["top", "right"]].set_visible(False)
        ax.grid(axis="x", color="#e2e8f0", linewidth=0.65)
        ax.set_axisbelow(True)

    split_spread(axes[0, 0], summary["paired_changes"], "spearman", "Δ weighted Spearman")
    split_spread(axes[0, 1], summary["paired_changes"], "hits", "Δ mean bright hits at 25")
    axes[0, 0].set_title("A  ·  Adjustment and rank agreement", loc="left", fontweight="bold")
    axes[0, 1].set_title("B  ·  Adjustment and fixed-budget recovery", loc="left", fontweight="bold")
    history = summary["training_size"]
    upper = max(1, ceil(max(values["max"] for cohort in history.values() for values in cohort["fractions"].values())))
    for panel, assay, ax in zip(("C", "D"), ASSAY_COLORS, axes[1]):
        trial_spread(ax, assay, history[assay], upper)
        ax.set_title(f"{panel}  ·  Training draws on {assay}", loc="left", fontweight="bold")
    axes[1, 0].set_ylabel("Mean bright hits per fold at 25")
    axes[1, 1].set_ylabel("Mean bright hits per fold at 25")

    fig.legend(handles=[
        Line2D([], [], color="#334155", label="Observed range"),
        Line2D([], [], color="#334155", linewidth=5, label="Central 50%"),
        Line2D([], [], color="#334155", marker="o", linestyle="", label="Median or single run"),
        Line2D([], [], color=ORIGINAL, marker="D", linestyle="", label="Original split"),
        Line2D([], [], color=REFERENCE, linestyle="--", label="Zero change or random"),
    ], loc="lower center", bbox_to_anchor=(0.5, 0.011), ncol=5, frameon=False, fontsize=9)
    fig.savefig(output, dpi=180)
    plt.close(fig)
