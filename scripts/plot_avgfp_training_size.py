"""Plot bright-variant recovery as a function of avGFP training set size."""

import argparse
import csv
from pathlib import Path
from statistics import mean

import matplotlib.pyplot as plt
from matplotlib.ticker import PercentFormatter

from evaluate_avgfp_training_size import RESULTS, seed_means


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", type=Path, default=RESULTS / "avgfp_training_size.csv")
    parser.add_argument("--output", type=Path, default=RESULTS / "avgfp_training_size.png")
    args = parser.parse_args()
    with args.input.open(encoding="utf-8", newline="") as file:
        rows = list(csv.DictReader(file))
    trials = seed_means(rows)
    random_hits = mean(float(row["random_expected_hits"]) for row in rows if row["training_percent"] == "100")

    fig, ax = plt.subplots(figsize=(7.6, 4.3), layout="constrained")
    ax.set_title("How much avGFP training data recovers bright variants?", loc="left",
                 fontweight="bold", pad=12)
    ax.set(xlabel="Available training measurements used", ylabel="Mean bright hits at 25 selections")
    ax.set_xticks(list(trials))
    ax.xaxis.set_major_formatter(PercentFormatter())
    ax.set_xlim(3, 107)
    ax.spines[["top", "right"]].set_visible(False)
    ax.grid(axis="y", color="#e2e8f0")
    ax.set_axisbelow(True)
    for percent, hits in trials.items():
        if len(hits) > 1:
            ax.vlines(percent, min(hits), max(hits), color="#087f8c", linewidth=2, alpha=0.55)
    ax.plot(list(trials), [mean(hits) for hits in trials.values()], "o-", color="#087f8c",
            label="Mean across trials", linewidth=1.5, zorder=3)
    ax.plot([], [], "|", color="#087f8c", markersize=12, markeredgewidth=2, alpha=0.55,
            label="Observed trial range")
    ax.axhline(random_hits, color="#9a4318", linestyle="--", linewidth=1.2,
               label=f"Random expectation ({random_hits:.2f})")
    ax.legend(frameon=False, loc="upper right", fontsize=9)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(args.output, dpi=180)
    plt.close(fig)


if __name__ == "__main__":
    main()
