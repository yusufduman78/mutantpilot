"""Draw the paired rank plot from the checked-in measured GFP rows."""

import csv
from collections import defaultdict
from statistics import mean

from matplotlib.backends.backend_agg import FigureCanvasAgg
from matplotlib.figure import Figure

from reproduce_gfp_rank_comparison import PLOT_INPUTS, spearman


def weighted_spearman(folds, field):
    weighted_total = 0.0
    total_rows = 0
    for rows in folds.values():
        observed = [float(row["measured_score"]) for row in rows]
        predicted = [float(row[field]) for row in rows]
        weighted_total += len(rows) * spearman(observed, predicted)
        total_rows += len(rows)
    return weighted_total / total_rows


def print_rank_distances(rows):
    observed = [float(row["measured_rank_percentile"]) for row in rows]
    pair_distances = [
        abs(actual - float(row["pair_rank_percentile"])) for actual, row in zip(observed, rows)
    ]
    esm_distances = [
        abs(actual - float(row["esm1v_rank_percentile"])) for actual, row in zip(observed, rows)
    ]
    tolerance = 1e-9  # Treat differences due to floating-point rounding as ties.
    pair_closer = sum(pair + tolerance < esm for pair, esm in zip(pair_distances, esm_distances))
    esm_closer = sum(esm + tolerance < pair for pair, esm in zip(pair_distances, esm_distances))
    print(f"Closer to the measured rank: pair mean {pair_closer}, ESM-1v {esm_closer}, "
          f"ties {len(rows) - pair_closer - esm_closer}")
    print(f"Mean absolute rank distance: pair mean {mean(pair_distances):.2f}, "
          f"ESM-1v {mean(esm_distances):.2f} percentile points")


def main():
    with PLOT_INPUTS.open(encoding="utf-8", newline="") as file:
        rows = list(csv.DictReader(file))
    folds = defaultdict(list)
    for row in rows:
        folds[row["fold"]].append(row)

    figure = Figure(figsize=(9.0, 5.9), facecolor="#f7f9fc")
    FigureCanvasAgg(figure)
    axes = figure.subplots(1, 2, sharex=True, sharey=True)
    figure.subplots_adjust(left=0.10, right=0.96, bottom=0.22, top=0.73, wspace=0.15)
    figure.text(0.10, 0.94, "How well do predictions rank measured GFP variants?",
                fontsize=18, fontweight="bold", color="#15253a")
    figure.text(0.10, 0.875, f"{len(rows):,} matched variants across five tests on held-out positions",
                fontsize=11, color="#41546b")

    observed_ranks = [float(row["measured_rank_percentile"]) for row in rows]
    example = next(row for row in rows if row["mutant"] == "K3Q")
    for axis, rank_field, score_field, title, color in (
        (axes[0], "pair_rank_percentile", "pair_mean", "Amino acid pair mean", "#2262a2"),
        (axes[1], "esm1v_rank_percentile", "esm1v_score", "Published ESM-1v scores", "#178276"),
    ):
        predicted_ranks = [float(row[rank_field]) for row in rows]
        rho = weighted_spearman(folds, score_field)
        axis.scatter(observed_ranks, predicted_ranks, s=14,
                     color=color, alpha=0.24, linewidths=0, zorder=3)
        axis.plot([0, 100], [0, 100], color="#263a53", linestyle="--", linewidth=1.2, zorder=2)
        example_x = float(example["measured_rank_percentile"])
        example_y = float(example[rank_field])
        axis.scatter(example_x, example_y, s=48, color="#e6a13a", edgecolor="white",
                     linewidth=1.0, zorder=4)
        axis.annotate("K3Q", (example_x, example_y), xytext=(-6, 7),
                      textcoords="offset points", ha="right", fontsize=8, color="#15253a",
                      bbox={"facecolor": "white", "edgecolor": "none", "pad": 1.5}, zorder=5)
        axis.set(xlim=(-1.5, 101.5), ylim=(-1.5, 101.5), aspect="equal", adjustable="box")
        axis.set_xticks(range(0, 101, 20))
        axis.set_yticks(range(0, 101, 20))
        axis.set_title(f"{title}\nWeighted Spearman {rho:.3f}",
                       loc="left", fontsize=10.5, color="#15253a", pad=10)
        axis.grid(color="#dce4ee", linewidth=0.65)
        axis.set_axisbelow(True)
        axis.tick_params(color="#9eacbc", labelcolor="#41546b", labelsize=9)
        for spine in axis.spines.values():
            spine.set_color("#bfccda")

    figure.supxlabel("Measured fluorescence rank within test fold (percentile)", y=0.135, fontsize=11)
    figure.supylabel("Predicted rank within test fold (percentile)", x=0.06, y=0.475, fontsize=11)
    figure.text(0.10, 0.065, "Dashed line shows exact rank agreement. Higher percentiles mean higher scores.",
                fontsize=9.5, color="#41546b")
    figure.savefig(PLOT_INPUTS.with_name("gfp_rank_comparison.png"), dpi=180)
    print_rank_distances(rows)


if __name__ == "__main__":
    main()
