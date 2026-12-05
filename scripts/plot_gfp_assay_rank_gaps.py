"""Plot the measured-rank gap summary for the avGFP and cgreGFP assays."""

import csv
from math import ceil

from matplotlib.backends.backend_agg import FigureCanvasAgg
from matplotlib.figure import Figure

from reproduce_cgregfp_comparison import RANK_GAP_SUMMARY


def main():
    with RANK_GAP_SUMMARY.open(encoding="utf-8", newline="") as file:
        assays = list(csv.DictReader(file))
    assay_rows = list(range(len(assays)))
    labels = [f"{row['assay']}\n{int(row['matched_variants']):,} variants" for row in assays]
    pair_gaps = [float(row["pair_mean_rank_gap"]) for row in assays]
    esm_gaps = [float(row["esm1v_mean_rank_gap"]) for row in assays]
    upper_limit = 10 * ceil((max(pair_gaps + esm_gaps) + 4) / 10)

    figure = Figure(figsize=(8.6, 4.6), facecolor="#f7f9fc")
    FigureCanvasAgg(figure)
    axis = figure.subplots()
    figure.subplots_adjust(left=0.20, right=0.93, bottom=0.23, top=0.68)
    figure.text(0.08, 0.92, "How far off were the GFP rankings?",
                fontsize=21, fontweight="bold", color="#15253a")
    figure.text(0.08, 0.84, "Two published fluorescence assays · five held-out position folds per assay",
                fontsize=10.5, color="#41546b")

    for scores, offset, label, color in (
        (pair_gaps, -0.17, "Amino acid pair mean", "#2262a2"),
        (esm_gaps, 0.17, "Published ESM-1v", "#178276"),
    ):
        bars = axis.barh([row + offset for row in assay_rows], scores, height=0.25,
                         color=color, label=label, zorder=3)
        axis.bar_label(bars, fmt="%.2f", padding=6, fontsize=10, color="#15253a")

    axis.set_yticks(assay_rows, labels)
    axis.invert_yaxis()
    axis.set_xlim(0, upper_limit)
    axis.set_xticks(range(0, upper_limit + 1, 10))
    axis.set_xlabel("Average gap from the measured rank (percentile points)", labelpad=12)
    axis.legend(loc="lower left", bbox_to_anchor=(-0.01, 1.02), frameon=False, ncols=2)
    axis.grid(axis="x", color="#dce4ee", linewidth=0.8)
    axis.tick_params(axis="both", length=0, pad=7, labelcolor="#41546b")
    for spine in axis.spines.values():
        spine.set_visible(False)
    figure.text(0.20, 0.065, "Shorter bars mean ranks closer to the experiment. Zero means an exact match.",
                fontsize=9.5, color="#41546b")
    figure.savefig(RANK_GAP_SUMMARY.with_suffix(".png"), dpi=180)


if __name__ == "__main__":
    main()
