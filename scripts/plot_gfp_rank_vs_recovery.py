"""Plot the change in rank agreement and bright hits when adding the ESM-1v adjustment."""

import argparse
import csv
from pathlib import Path

import matplotlib.pyplot as plt
from matplotlib.ticker import MultipleLocator

from evaluate_gfp_rank_vs_recovery import RESULTS, summarize


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", type=Path, default=RESULTS / "gfp_rank_vs_recovery.csv")
    parser.add_argument("--output", type=Path, default=RESULTS / "gfp_rank_vs_recovery.png")
    args = parser.parse_args()
    with args.input.open(encoding="utf-8", newline="") as file:
        summaries = summarize(
            {key: value if key == "assay" else int(value) if key == "seed" else float(value)
             for key, value in row.items()}
            for row in csv.DictReader(file)
        )

    fig, axes = plt.subplots(1, 2, figsize=(9.2, 4.8), sharex=True, sharey=True)
    fig.subplots_adjust(left=0.12, right=0.97, top=0.77, bottom=0.24, wspace=0.12)
    fig.suptitle("Does better overall ranking recover more bright GFP variants?", x=0.12,
                 y=0.97, ha="left", fontsize=16, fontweight="bold")
    fig.text(0.12, 0.88, "Change when adding the ESM-1v adjustment to the pair mean",
             color="#334155", fontsize=10)
    for assay, ax in zip(("avGFP", "cgreGFP"), axes):
        repeats = [row for (name, seed), row in summaries.items() if name == assay and seed != 42]
        original = summaries[assay, 42]
        ax.axhline(0, color="#64748b", linewidth=0.9, zorder=1)
        ax.axvline(0, color="#64748b", linewidth=0.9, zorder=1)
        ax.grid(color="#e2e8f0", linewidth=0.6, zorder=0)
        ax.set_axisbelow(True)
        ax.scatter(
            [row["delta_spearman"] for row in repeats], [row["delta_hits"] for row in repeats],
            color="#087f8c", alpha=0.75, edgecolor="white", linewidth=0.4, s=31,
            label="Repeated splits", zorder=2,
        )
        ax.scatter(original["delta_spearman"], original["delta_hits"], marker="D",
                   color="#b34b13", edgecolor="white", linewidth=0.7, s=60,
                   label="Original split", zorder=3)
        ax.set_title(assay, loc="left", fontweight="bold")
        ax.spines[["top", "right"]].set_visible(False)
        ax.xaxis.set_major_locator(MultipleLocator(0.01))
        ax.yaxis.set_major_locator(MultipleLocator(0.4))

    axes[0].set_ylabel("Change in mean bright hits at 25")
    fig.supxlabel("Change in weighted Spearman correlation", y=0.12, fontsize=10)
    handles, labels = axes[0].get_legend_handles_labels()
    fig.legend(handles, labels, loc="lower center", bbox_to_anchor=(0.5, 0.015),
               ncol=2, frameon=False, fontsize=9)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(args.output, dpi=180)
    plt.close(fig)


if __name__ == "__main__":
    main()
