"""Test the contribution of local sequence context on previously measured avGFP."""

import argparse
import csv
from itertools import groupby
from pathlib import Path
from statistics import mean

from sklearn.base import clone

from evaluate_avgfp_budget import expected_hits, top_weights
from evaluate_avgfp_pair_esm import PRIMARY_BUDGET
from evaluate_gfp_sequence_features import features, load_table, models
from reproduce_gfp_baselines import baseline_predictions, position_folds
from reproduce_gfp_rank_comparison import spearman


RESULTS = Path(__file__).resolve().parents[1] / "results"
SEEDS = (42, 100, 101, 102, 103, 104)
METHODS = ("pair", "no_context", "with_context")


def evaluate(table, seeds=SEEDS):
    measurements = list(zip(table["mutant"], table["measured_score"]))
    full = features(table).set_axis(table["mutant"])
    context_columns = full.columns[full.columns.str.startswith("window_")]
    if len(context_columns) != 5:
        raise ValueError("Expected the five local sequence-window features in the baseline.")
    ablated = full.drop(columns=context_columns)
    archived_folds = table.set_index("mutant")["fold"]
    forest_settings = models()["random_forest"]

    for seed in seeds:
        for fold, (train, test, test_positions) in enumerate(
            position_folds(measurements, seed=seed), start=1,
        ):
            train_ids, train_scores = map(list, zip(*train))
            test_ids, observed = map(list, zip(*test))
            if seed == 42 and not archived_folds.loc[test_ids].eq(fold).all():
                raise ValueError("The test positions differ from the archived avGFP split.")

            baseline, _ = baseline_predictions(train, test)
            predictions = {"pair": [row[-1] for row in baseline]}
            for method, matrix in (("no_context", ablated), ("with_context", full)):
                forest = clone(forest_settings)
                forest.fit(matrix.loc[train_ids], train_scores)
                predictions[method] = forest.predict(matrix.loc[test_ids]).tolist()

            bright_count = (len(test) + 9) // 10
            relevance = top_weights(observed, bright_count)
            result = {
                "seed": seed,
                "fold": fold,
                "test_positions": test_positions,
                "test_variants": len(test),
                "budget": PRIMARY_BUDGET,
                "bright_count": bright_count,
                "random_expected_hits": PRIMARY_BUDGET * bright_count / len(test),
            }
            for method, scores in predictions.items():
                result[f"{method}_hits"] = float(expected_hits(scores, relevance, PRIMARY_BUDGET))
                result[f"{method}_spearman"] = spearman(observed, scores)
            yield result


def summarize(folds):
    n_test = sum(row["test_variants"] for row in folds)
    result = {"random_hits": mean(row["random_expected_hits"] for row in folds)}
    for method in METHODS:
        result[f"{method}_hits"] = mean(row[f"{method}_hits"] for row in folds)
        result[f"{method}_spearman"] = sum(
            row[f"{method}_spearman"] * row["test_variants"] for row in folds
        ) / n_test
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=RESULTS / "avgfp_context_ablation.csv")
    args = parser.parse_args()
    rows = []
    print("Seed | Pair hits | Forest without context | Forest with context | Random hits", flush=True)
    for seed, group in groupby(evaluate(load_table()), key=lambda row: row["seed"]):
        folds = list(group)
        rows.extend(folds)
        summary = summarize(folds)
        print(f"{seed} | " + " | ".join(
            f"{summary[f'{method}_hits']:.3f}" for method in (*METHODS, "random")
        ), flush=True)

    args.output.parent.mkdir(parents=True, exist_ok=True)
    with args.output.open("w", encoding="utf-8", newline="") as file:
        writer = csv.DictWriter(file, fieldnames=list(rows[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
    print(f"Wrote {len(rows)} fold results to {args.output}")


if __name__ == "__main__":
    main()
