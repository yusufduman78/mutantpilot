"""Compare fixed-budget training curves on the two published GFP assays."""

import argparse
import csv
from math import isclose
from pathlib import Path
from statistics import mean

from evaluate_avgfp_pair_esm import MeasuredVariant
from evaluate_avgfp_training_size import RESULTS, evaluate, seed_means
from reproduce_cgregfp_comparison import load_cgregfp
from reproduce_gfp_baselines import position_folds


def load_table(path):
    with path.open(encoding="utf-8", newline="") as file:
        return list(csv.DictReader(file))


def cgregfp_folds():
    measurements, esm = load_cgregfp()
    return {
        fold: [MeasuredVariant(variant, score, esm[variant]) for variant, score in test]
        for fold, (_, test, _) in enumerate(position_folds(measurements), start=1)
    }


def check_full_data(assay, rows, archived):
    full = {int(row["fold"]): row for row in rows if int(row["training_percent"]) == 100}
    original = {
        int(row["fold"]): row for row in archived if row["assay"] == assay and row["seed"] == "42"
    }
    if original.keys() != full.keys() or len(full) != 5:
        raise ValueError(f"{assay} full-data folds differ from the archived benchmark.")
    for fold, row in full.items():
        original_row = original[fold]
        if int(row["test_variants"]) != int(original_row["test_variants"]) or not all(
            isclose(float(row[field]), float(original_row[reference]), rel_tol=0, abs_tol=1e-12)
            for field, reference in (("bright_hits", "pair_hits"), ("random_expected_hits", "random_expected_hits"))
        ):
            raise ValueError(f"{assay} full-data result differs in fold {fold}.")


def print_comparison(assay, rows):
    expected = mean(float(row["random_expected_hits"]) for row in rows if int(row["training_percent"]) == 100)
    for percent, hits in seed_means(rows).items():
        above_random = sum(hit > expected + 1e-12 for hit in hits)
        print(f"{assay} | {percent}% | {mean(hits):.3f} | {expected:.3f} | "
              f"{mean(hits) - expected:+.3f} | {min(hits):.3f}–{max(hits):.3f} | {above_random}/{len(hits)}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=RESULTS / "cgregfp_training_size.csv")
    args = parser.parse_args()
    avgfp = load_table(RESULTS / "avgfp_training_size.csv")
    cgregfp = list(evaluate(cgregfp_folds()))
    archived = load_table(RESULTS / "gfp_rank_vs_recovery.csv")
    for assay, rows in (("avGFP", avgfp), ("cgreGFP", cgregfp)):
        check_full_data(assay, rows, archived)

    args.output.parent.mkdir(parents=True, exist_ok=True)
    with args.output.open("w", encoding="utf-8", newline="") as file:
        writer = csv.DictWriter(file, fieldnames=list(cgregfp[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(cgregfp)
    print("Assay | Training data | Mean hits at 25 | Random | Gain | Trial range | Above random")
    print_comparison("avGFP", avgfp)
    print_comparison("cgreGFP", cgregfp)
    print(f"Wrote {len(cgregfp)} cgreGFP fold results to {args.output}")


if __name__ == "__main__":
    main()
