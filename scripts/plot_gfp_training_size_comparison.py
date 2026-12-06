"""Plot the two GFP training-size curves on a shared scale."""

import argparse
from pathlib import Path
from statistics import mean

import matplotlib.pyplot as plt
from matplotlib.ticker import PercentFormatter

from compare_gfp_training_size import load_table
from evaluate_avgfp_training_size import RESULTS, seed_means


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=RESULTS / "gfp_training_size_comparison.png")
    args = parser.parse_args()

    fig, axes = plt.subplots(1, 2, figsize=(9.5, 4.8), sharey=True)
    fig.subplots_adjust(left=0.095, right=0.98, top=0.82, bottom=0.23, wspace=0.11)
    for assay, filename, color, ax in (
        ("avGFP", "avgfp_training_size.csv", "#087f8c", axes[0]),
        ("cgreGFP", "cgregfp_training_size.csv", "#4e49a1", axes[1]),
    ):
        rows = load_table(RESULTS / filename)
        trials = seed_means(rows)
        chance = mean(float(row["random_expected_hits"]) for row in rows if row["training_percent"] == "100")
        for percent, hits in trials.items():
            if len(hits) > 1:
                ax.vlines(percent, min(hits), max(hits), color=color, linewidth=2, alpha=0.48)
        ax.plot(list(trials), [mean(hits) for hits in trials.values()], "o-", color=color, linewidth=1.5)
        ax.axhline(chance, color="#9a4318", linestyle="--", linewidth=1)
        ax.set(title=assay, xlim=(3, 107), xticks=list(trials))
        ax.xaxis.set_major_formatter(PercentFormatter())
        ax.spines[["top", "right"]].set_visible(False)
        ax.grid(axis="y", color="#e2e8f0")
        ax.set_axisbelow(True)

    axes[0].set_ylabel("Mean bright hits at 25 selections")
    fig.supxlabel("Available training measurements used", y=0.11, fontsize=10)
    fig.suptitle("Bright-variant recovery varies by training size and GFP assay", y=0.95, fontweight="bold")
    fig.legend(handles=[
        plt.Line2D([], [], marker="o", color="#475569", label="Mean across trials"),
        plt.Line2D([], [], marker="|", linestyle="", color="#475569", markersize=11,
                   markeredgewidth=2, alpha=0.55, label="Observed trial range"),
        plt.Line2D([], [], linestyle="--", color="#9a4318", label="Random expectation"),
    ], loc="lower center", bbox_to_anchor=(0.5, 0.015), ncol=3, frameon=False, fontsize=9)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(args.output, dpi=180)
    plt.close(fig)


if __name__ == "__main__":
    main()
