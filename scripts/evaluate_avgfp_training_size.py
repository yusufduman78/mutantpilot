"""Measure how much training data the avGFP pair mean needs at a budget of 25."""

import argparse
import csv
from collections import defaultdict
from fractions import Fraction
from pathlib import Path
from random import Random
from statistics import mean, stdev

from evaluate_avgfp_budget import expected_hits, top_weights
from evaluate_avgfp_pair_esm import PRIMARY_BUDGET, load_folds
from reproduce_gfp_baselines import baseline_predictions


RESULTS = Path(__file__).resolve().parents[1] / "results"
TRAINING_PERCENTAGES = (10, 25, 50, 100)
REPEAT_SEEDS = range(1000, 1050)


def training_order(folds, held_out, seed):
    """Shuffle only the training records, using a separate draw for each fold."""
    rows = sorted(row for fold, cohort in folds.items() if fold != held_out for row in cohort)
    Random(seed * len(folds) + held_out).shuffle(rows)
    return rows


def training_count(available, percent):
    return max(1, available * percent // 100)


def pair_predictions(training, test):
    scores, fallbacks = baseline_predictions(
        [(row.variant, row.measured) for row in training],
        [(row.variant, None) for row in test],
    )
    return [row[-1] for row in scores], fallbacks


def evaluate(folds, archived=None, seeds=REPEAT_SEEDS):
    for fold, test in sorted(folds.items()):
        observed = [row.measured for row in test]
        bright_count = (len(test) + 9) // 10
        relevance = top_weights(observed, bright_count)
        random_hits = float(Fraction(PRIMARY_BUDGET * bright_count, len(test)))
        for trial, seed in enumerate(seeds):
            available = training_order(folds, fold, seed)
            for percent in TRAINING_PERCENTAGES:
                if percent == 100 and trial:
                    continue
                training = available[:training_count(len(available), percent)]
                predicted, fallbacks = pair_predictions(training, test)
                if percent == 100 and archived is not None and predicted != [archived[row.variant] for row in test]:
                    raise ValueError(f"Full-data predictions changed in fold {fold}.")
                yield {
                    "fold": fold,
                    "seed": seed if percent < 100 else "",
                    "training_percent": percent,
                    "training_variants": len(training),
                    "test_variants": len(test),
                    "bright_count": bright_count,
                    "budget": PRIMARY_BUDGET,
                    "pair_fallbacks": fallbacks,
                    "bright_hits": float(expected_hits(predicted, relevance, PRIMARY_BUDGET)),
                    "random_expected_hits": random_hits,
                }


def seed_means(rows):
    per_trial = defaultdict(list)
    for row in rows:
        per_trial[int(row["training_percent"]), str(row["seed"])].append(float(row["bright_hits"]))
    per_percent = defaultdict(list)
    for (percent, _), hits in per_trial.items():
        per_percent[percent].append(mean(hits))
    return dict(sorted(per_percent.items()))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=RESULTS / "avgfp_training_size.csv")
    args = parser.parse_args()
    rows = list(evaluate(*load_folds()))
    args.output.parent.mkdir(parents=True, exist_ok=True)
    with args.output.open("w", encoding="utf-8", newline="") as file:
        writer = csv.DictWriter(file, fieldnames=list(rows[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)

    print("Training percent | Trials | Mean bright hits at 25 | SD | Minimum | Maximum")
    for percent, hits in seed_means(rows).items():
        spread = f"{stdev(hits):.3f}" if len(hits) > 1 else "n/a"
        print(f"{percent:3}% | {len(hits):2} | {mean(hits):.3f} | {spread} | {min(hits):.3f} | {max(hits):.3f}")
    random_hits = mean(row["random_expected_hits"] for row in rows if row["training_percent"] == 100)
    print(f"Matched random expectation: {random_hits:.3f}. Wrote {len(rows)} fold results to {args.output}")


if __name__ == "__main__":
    main()
