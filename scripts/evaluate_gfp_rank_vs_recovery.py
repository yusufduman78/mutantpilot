"""Compare overall rank agreement and fixed-budget recovery on two measured GFP assays."""

import argparse
import csv
from collections import defaultdict
from fractions import Fraction
from math import isclose
from pathlib import Path
from statistics import mean

from evaluate_avgfp_budget import expected_hits, top_weights
from evaluate_avgfp_pair_esm import PRIMARY_BUDGET, MeasuredVariant, fit_and_predict, load_folds
from reproduce_cgregfp_comparison import load_cgregfp
from reproduce_gfp_baselines import baseline_predictions, position, position_folds
from reproduce_gfp_rank_comparison import spearman


RESULTS = Path(__file__).resolve().parents[1] / "results"
SEEDS = (42, *range(100, 130))


def load_assays():
    archived_folds, archived_pair = load_folds()
    avgfp = [row for rows in archived_folds.values() for row in rows]
    cgregfp, esm_scores = load_cgregfp()
    yield "avGFP", avgfp, (archived_folds, archived_pair)
    yield "cgreGFP", [
        MeasuredVariant(variant, score, esm_scores[variant]) for variant, score in cgregfp
    ], None


def evaluate_folds(assay, rows, seed, archived=None):
    measurements = sorted((row.variant, row.measured) for row in rows)
    by_variant = {row.variant: row for row in rows}
    for fold, (training, test, n_test_positions) in enumerate(
        position_folds(measurements, seed=seed), start=1,
    ):
        training_rows = [by_variant[variant] for variant, _ in training]
        test_rows = [by_variant[variant] for variant, _ in test]
        predictions, _ = baseline_predictions(training, test)
        pair = [values[-1] for values in predictions]
        if archived is not None and seed == 42:
            archived_folds, archived_pair = archived
            if test_rows != archived_folds[fold] or pair != [
                archived_pair[row.variant] for row in test_rows
            ]:
                raise ValueError("The original avGFP folds or pair predictions changed.")

        adjusted, slope = fit_and_predict(training_rows, test_rows, pair)
        observed = [score for _, score in test]
        bright_count = (len(test) + 9) // 10
        relevance = top_weights(observed, bright_count)
        result = {
            "assay": assay,
            "seed": seed,
            "fold": fold,
            "training_positions": len({position(variant) for variant, _ in training}),
            "test_positions": n_test_positions,
            "test_variants": len(test),
            "bright_count": bright_count,
            "budget": PRIMARY_BUDGET,
            "esm_coefficient": slope,
            "random_expected_hits": float(Fraction(PRIMARY_BUDGET * bright_count, len(test))),
        }
        esm = [row.esm for row in test_rows]
        for method, scores in (("pair", pair), ("adjusted", adjusted), ("esm", esm)):
            result[f"{method}_spearman"] = spearman(observed, scores)
            result[f"{method}_hits"] = float(expected_hits(scores, relevance, PRIMARY_BUDGET))
        yield result


def summarize_seed(rows):
    n_variants = sum(row["test_variants"] for row in rows)
    summary = {"random_hits": mean(row["random_expected_hits"] for row in rows)}
    for method in ("pair", "adjusted", "esm"):
        summary[f"{method}_spearman"] = sum(
            row["test_variants"] * row[f"{method}_spearman"] for row in rows
        ) / n_variants
        summary[f"{method}_hits"] = mean(row[f"{method}_hits"] for row in rows)
    for metric in ("spearman", "hits"):
        delta = summary[f"adjusted_{metric}"] - summary[f"pair_{metric}"]
        summary[f"delta_{metric}"] = 0.0 if isclose(delta, 0, abs_tol=1e-12) else delta
    return summary


def summarize(rows):
    by_seed = defaultdict(list)
    for row in rows:
        by_seed[(row["assay"], row["seed"])].append(row)
    return {key: summarize_seed(folds) for key, folds in by_seed.items()}


def print_summary(summaries):
    for assay in dict.fromkeys(assay for assay, _ in summaries):
        original = summaries[assay, 42]
        print(f"\n{assay} | Original split | Weighted Spearman | Mean bright hits at 25")
        for method in ("pair", "adjusted", "esm", "random"):
            rho = f"{original[f'{method}_spearman']:.4f}" if method != "random" else "n/a"
            print(f"{method:8} | {rho:>8} | {original[f'{method}_hits']:.3f}")
        repeats = [summaries[assay, seed] for seed in SEEDS[1:]]
        rank_gains = [row["delta_spearman"] for row in repeats]
        hit_gains = [row["delta_hits"] for row in repeats]
        opposed = sum(rank * hits < 0 for rank, hits in zip(rank_gains, hit_gains))
        improved_rank = sum(gain > 0 for gain in rank_gains)
        improved_hits = sum(gain > 0 for gain in hit_gains)
        print(f"Repeated splits: rank improved {improved_rank}/{len(repeats)}, "
              f"hits improved {improved_hits}/{len(repeats)}, opposite signs {opposed}/{len(repeats)}")
        for name, gains in (("Spearman", rank_gains), ("hits", hit_gains)):
            print(f"Mean {name} change {mean(gains):+.4f}; "
                  f"range {min(gains):+.4f} to {max(gains):+.4f}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=RESULTS / "gfp_rank_vs_recovery.csv")
    args = parser.parse_args()
    rows = [
        result
        for assay, variants, archived in load_assays()
        for seed in SEEDS
        for result in evaluate_folds(assay, variants, seed, archived)
    ]
    args.output.parent.mkdir(parents=True, exist_ok=True)
    with args.output.open("w", encoding="utf-8", newline="") as file:
        writer = csv.DictWriter(file, fieldnames=list(rows[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
    print_summary(summarize(rows))
    print(f"\nWrote {len(rows)} fold results to {args.output}")


if __name__ == "__main__":
    main()
