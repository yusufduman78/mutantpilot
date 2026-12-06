"""Evaluate fixed selection budgets on published, already-measured avGFP variants."""

import csv
import hashlib
import io
from collections import defaultdict
from fractions import Fraction
from pathlib import Path


SOURCE = Path(__file__).resolve().parents[1] / "results" / "gfp_rank_plot_inputs.csv"
SOURCE_SHA256 = "3e7d61d3653fbabfdd02f639b59ee95a2d44961f51f4c9274a6c50d7575e98ef"
BUDGETS = (5, 10, 25)


def top_weights(scores, slots):
    """Return selection weights under uniform tie-breaking at the cutoff."""
    cutoff = sorted(scores, reverse=True)[slots - 1]
    above = sum(score > cutoff for score in scores)
    at_cutoff = scores.count(cutoff)
    tied_weight = Fraction(slots - above, at_cutoff)
    return [1 if score > cutoff else tied_weight if score == cutoff else 0 for score in scores]


def expected_hits(predicted, relevance, budget):
    return sum(
        selected * relevant
        for selected, relevant in zip(top_weights(predicted, budget), relevance)
    )


def main():
    data = SOURCE.read_bytes()
    if hashlib.sha256(data).hexdigest() != SOURCE_SHA256:
        raise SystemExit("Expected the pinned avGFP held-out comparison table.")
    folds = defaultdict(list)
    for row in csv.DictReader(io.StringIO(data.decode("utf-8"))):
        folds[int(row["fold"])].append(row)

    totals = {budget: [Fraction(0), Fraction(0), Fraction(0)] for budget in BUDGETS}
    print("Fold | Test variants | Bright-group size | Pair mean at 25 | ESM-1v at 25 | Random at 25")
    for fold, rows in sorted(folds.items()):
        measured = [float(row["measured_score"]) for row in rows]
        pair = [float(row["pair_mean"]) for row in rows]
        esm = [float(row["esm1v_score"]) for row in rows]
        bright_count = (len(rows) + 9) // 10
        relevance = top_weights(measured, bright_count)
        fold_hits = {
            budget: (
                expected_hits(pair, relevance, budget),
                expected_hits(esm, relevance, budget),
                Fraction(budget * bright_count, len(rows)),
            )
            for budget in BUDGETS
        }
        for budget, hits in fold_hits.items():
            for index, value in enumerate(hits):
                totals[budget][index] += value
        formatted = " | ".join(f"{float(hit):.3f}" for hit in fold_hits[25])
        print(f"{fold} | {len(rows)} | {bright_count} | {formatted}")

    print("\nHit totals across all five test folds")
    print("Budget per fold | Pair mean hits | ESM-1v hits | Random expected hits | Pair vs random | ESM-1v vs random")
    for budget, (pair, esm, random) in totals.items():
        values = (pair, esm, random, pair / random, esm / random)
        print(f"{budget} | " + " | ".join(f"{float(value):.3f}" for value in values))


if __name__ == "__main__":
    main()
