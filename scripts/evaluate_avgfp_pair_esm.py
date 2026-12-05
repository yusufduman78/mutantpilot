"""Compare an ESM-adjusted pair mean on the pinned measured avGFP folds."""

import csv
import hashlib
import io
from collections import defaultdict
from fractions import Fraction
from math import fsum
from statistics import mean
from typing import NamedTuple

from evaluate_avgfp_budget import BUDGETS, SOURCE, SOURCE_SHA256, expected_hits, top_weights
from reproduce_gfp_baselines import baseline_predictions, means_by_group
from reproduce_gfp_rank_comparison import spearman


PAIR = "Pair mean"
HYBRID = "Pair mean + ESM-1v"
ESM = "Published ESM-1v"
RANDOM = "Random"
PRIMARY_BUDGET = 25


class MeasuredVariant(NamedTuple):
    variant: str
    measured: float
    pair: float
    esm: float


def load_folds():
    data = SOURCE.read_bytes()
    if hashlib.sha256(data).hexdigest() != SOURCE_SHA256:
        raise SystemExit("Expected the pinned avGFP held-out comparison table.")

    folds = defaultdict(list)
    for row in csv.DictReader(io.StringIO(data.decode("utf-8"))):
        folds[int(row["fold"])].append(MeasuredVariant(
            row["mutant"], float(row["measured_score"]), float(row["pair_mean"]),
            float(row["esm1v_score"]),
        ))
    return folds


def amino_acid_pair(variant):
    return variant[0], variant[-1]


def fit_and_predict(training, test):
    training_scores = [(row.variant, row.measured) for row in training]
    measured_means = means_by_group(training_scores, amino_acid_pair)
    esm_means = means_by_group(
        [(row.variant, row.esm) for row in training], amino_acid_pair,
    )
    centered = []
    for row in training:
        pair = amino_acid_pair(row.variant)
        centered.append((row.esm - esm_means[pair], row.measured - measured_means[pair]))
    variation = fsum(esm * esm for esm, _ in centered)
    slope = fsum(esm * measured for esm, measured in centered) / variation if variation else 0.0

    baseline, _ = baseline_predictions(training_scores, [(row.variant, None) for row in test])
    predictions = []
    for row, (_, _, _, pair_mean) in zip(test, baseline):
        pair = amino_acid_pair(row.variant)
        adjustment = slope * (row.esm - esm_means[pair]) if pair in esm_means else 0.0
        predictions.append(pair_mean + adjustment)
    return predictions, slope


def main():
    folds = load_folds()
    fold_count = len(folds)
    count = sum(map(len, folds.values()))
    hits = {name: dict.fromkeys(BUDGETS, Fraction(0)) for name in (PAIR, HYBRID, ESM, RANDOM)}
    rank_sums = dict.fromkeys((PAIR, HYBRID, ESM), 0.0)
    absolute_errors = defaultdict(list)

    print("Fold | Test variants | ESM coefficient | Pair mean at 25 | Pair + ESM at 25 | ESM-1v at 25 | Random at 25")
    for fold, test in sorted(folds.items()):
        training = [row for other, rows in folds.items() if other != fold for row in rows]
        hybrid, slope = fit_and_predict(training, test)
        measured = [row.measured for row in test]
        predictions = {PAIR: [row.pair for row in test], HYBRID: hybrid, ESM: [row.esm for row in test]}
        bright_count = (len(test) + 9) // 10
        relevance = top_weights(measured, bright_count)
        primary = []

        for name, scores in predictions.items():
            rank_sums[name] += len(test) * spearman(measured, scores)
            if name != ESM:
                absolute_errors[name].extend(abs(value - score) for value, score in zip(measured, scores))
            for budget in BUDGETS:
                result = expected_hits(scores, relevance, budget)
                hits[name][budget] += result
                if budget == PRIMARY_BUDGET:
                    primary.append(result)

        for budget in BUDGETS:
            random_hits = Fraction(budget * bright_count, len(test))
            hits[RANDOM][budget] += random_hits
            if budget == PRIMARY_BUDGET:
                primary.append(random_hits)
        cells = " | ".join(f"{float(result):.3f}" for result in primary)
        print(f"{fold} | {len(test)} | {slope:.4f} | {cells}")

    print("\nMethod | Coverage | MAE | Weighted Spearman | Avg. bright hits at 5 | At 10 | At 25")
    for name, budgets in hits.items():
        mae = f"{mean(absolute_errors[name]):.6f}" if name in absolute_errors else "–"
        rho = f"{rank_sums[name] / count:.6f}" if name in rank_sums else "–"
        cells = " | ".join(f"{float(total / fold_count):.3f}" for total in budgets.values())
        print(f"{name} | {count}/{count} | {mae} | {rho} | {cells}")


if __name__ == "__main__":
    main()
