"""Summarize sensitivity across the recorded GFP evaluations without rerunning models."""

import argparse
import csv
import json
from itertools import product
from math import isclose, isfinite
from pathlib import Path
from statistics import mean, median, quantiles

from evaluate_avgfp_pair_esm import PRIMARY_BUDGET
from evaluate_avgfp_training_size import REPEAT_SEEDS, TRAINING_PERCENTAGES, seed_means
from evaluate_gfp_rank_vs_recovery import RESULTS, SEEDS, summarize


ASSAY_SIZES = {"avGFP": 1084, "cgreGFP": 1169}
TRAINING_FILES = {"avGFP": "avgfp_training_size.csv", "cgreGFP": "cgregfp_training_size.csv"}
COMPARISON_FILE = "gfp_rank_vs_recovery.csv"
SPLIT_SEED = SEEDS[0]
FOLDS = tuple(range(1, 6))
DECIMAL_PLACES = 12
ABS_TOL = 10 ** -DECIMAL_PLACES
METRICS = {
    "spearman": "change in weighted Spearman correlation",
    "hits": "change in mean bright hits per fold at 25 selections",
}


def require_keys(keys, expected, label):
    encountered = set()
    for key in keys:
        if key in encountered:
            raise ValueError(f"Duplicate {label} key {key!r}.")
        encountered.add(key)
    if encountered != expected:
        raise ValueError(f"Incomplete or unexpected {label} keys.")


def numeric_fields(row, bounds):
    for field, (lower, upper) in bounds.items():
        value = float(row[field])
        if not isfinite(value) or not lower <= value <= upper:
            raise ValueError(f"Invalid {field}: {value!r}.")
        row[field] = value


def describe(values, reference=0):
    differences = [value - reference for value in values]
    ties = sum(abs(value) <= ABS_TOL for value in differences)
    improving = sum(value > ABS_TOL for value in differences)
    q1, _, q3 = quantiles(values, n=4, method="inclusive") if len(values) > 1 else (None,) * 3
    return {
        "n": len(values),
        "reference": round(reference, DECIMAL_PLACES),
        "mean": round(mean(values), DECIMAL_PLACES),
        "median": round(median(values), DECIMAL_PLACES),
        "min": round(min(values), DECIMAL_PLACES),
        "q1": round(q1, DECIMAL_PLACES) if q1 is not None else None,
        "q3": round(q3, DECIMAL_PLACES) if q3 is not None else None,
        "max": round(max(values), DECIMAL_PLACES),
        "higher": improving,
        "tied": ties,
        "lower": len(values) - improving - ties,
    }


def validate_comparison_rows(rows):
    """Parse and check the recorded per-fold comparison rows.

    Every assay, split seed and fold must appear exactly once, every numeric
    field must sit in range, and each split must cover its whole assay. Both
    archive views built from this file depend on the same checks.
    """
    require_keys(
        ((row["assay"], int(row["seed"]), int(row["fold"])) for row in rows),
        set(product(ASSAY_SIZES, SEEDS, FOLDS)),
        "assay, split seed and fold",
    )
    bounds = {"random_expected_hits": (0, PRIMARY_BUDGET)}
    for method in ("pair", "adjusted", "esm"):
        bounds[f"{method}_spearman"] = (-1, 1)
        bounds[f"{method}_hits"] = (0, PRIMARY_BUDGET)

    parsed = []
    for source in rows:
        row = dict(source)
        for field in ("seed", "fold", "test_variants", "bright_count", "budget"):
            row[field] = int(row[field])
        if row["budget"] != PRIMARY_BUDGET or row["test_variants"] < PRIMARY_BUDGET:
            raise ValueError("Invalid comparison budget or test fold size.")
        numeric_fields(row, bounds)
        parsed.append(row)

    for assay, count in ASSAY_SIZES.items():
        for seed in SEEDS:
            if sum(row["test_variants"] for row in parsed
                   if row["assay"] == assay and row["seed"] == seed) != count:
                raise ValueError(f"Unexpected test coverage for {assay} split {seed}.")
    return parsed


def compare_splits(rows):
    parsed = validate_comparison_rows(rows)
    summaries = summarize(parsed)
    changes = {}
    for assay in ASSAY_SIZES:
        original = summaries[assay, SPLIT_SEED]
        repeats = [summaries[assay, seed] for seed in SEEDS[1:]]
        changes[assay] = {
            metric: {
                "unit": unit,
                "original": round(original[f"delta_{metric}"], DECIMAL_PLACES),
                "repeats": describe([row[f"delta_{metric}"] for row in repeats]),
            }
            for metric, unit in METRICS.items()
        }
    original_folds = {
        assay: {row["fold"]: row for row in parsed if row["seed"] == SPLIT_SEED and row["assay"] == assay}
        for assay in ASSAY_SIZES
    }
    return changes, original_folds


def compare_training_sizes(rows, original):
    expected = {(fraction, str(seed), fold) for fraction, seed, fold in product(
        TRAINING_PERCENTAGES[:-1], REPEAT_SEEDS, FOLDS
    )}
    expected.update((100, "", fold) for fold in FOLDS)
    require_keys(
        ((int(row["training_percent"]), row["seed"], int(row["fold"])) for row in rows),
        expected,
        "training fraction, trial seed and fold",
    )

    parsed = []
    for source in rows:
        row = dict(source)
        fold = original[int(row["fold"])]
        if any(int(row[field]) != fold[field] for field in ("budget", "test_variants", "bright_count")):
            raise ValueError("Training-size fold differs from the original test fold.")
        numeric_fields(row, {"bright_hits": (0, PRIMARY_BUDGET), "random_expected_hits": (0, PRIMARY_BUDGET)})
        if not isclose(row["random_expected_hits"], fold["random_expected_hits"], rel_tol=0, abs_tol=ABS_TOL):
            raise ValueError("Training-size random expectation differs from the original test fold.")
        if int(row["training_percent"]) == 100 and not isclose(
            row["bright_hits"], fold["pair_hits"], rel_tol=0, abs_tol=ABS_TOL
        ):
            raise ValueError("Full-history hits differ from the original pair mean.")
        parsed.append(row)

    random = mean(fold["random_expected_hits"] for fold in original.values())
    return {
        "unit": "mean bright hits per fold at 25 selections",
        "fractions": {fraction: describe(trials, random) for fraction, trials in seed_means(parsed).items()},
    }


def read_csv(path):
    with path.open(encoding="utf-8", newline="") as file:
        return list(csv.DictReader(file))


def build_summary(results=RESULTS):
    changes, original = compare_splits(read_csv(results / COMPARISON_FILE))
    return {
        "selection_budget": PRIMARY_BUDGET,
        "folds_per_observation": len(FOLDS),
        "original_split_seed": SPLIT_SEED,
        "repeated_split_seeds": list(SEEDS[1:]),
        "partial_history_seeds": list(REPEAT_SEEDS),
        "sources": {
            "paired_changes": f"results/{COMPARISON_FILE}",
            "training_size": {assay: f"results/{file}" for assay, file in TRAINING_FILES.items()},
        },
        "paired_changes": changes,
        "training_size": {
            assay: compare_training_sizes(read_csv(results / filename), original[assay])
            for assay, filename in TRAINING_FILES.items()
        },
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output-dir", type=Path, required=True)
    args = parser.parse_args()
    summary = build_summary()
    from plot_gfp_sensitivity import plot_sensitivity

    args.output_dir.mkdir(parents=True, exist_ok=True)
    plot_sensitivity(summary, args.output_dir / "gfp_archived_sensitivity.png")
    (args.output_dir / "gfp_archived_sensitivity.json").write_text(
        json.dumps(summary, indent=2, allow_nan=False) + "\n", encoding="utf-8",
    )


if __name__ == "__main__":
    main()
