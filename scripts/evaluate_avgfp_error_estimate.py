"""Test whether model disagreement predicts random forest error on archived avGFP (#58).

For every outer position holdout, the error estimators are fitted only on inner
out-of-fold predictions for outer-training positions. Inner folds are the four
other archived folds; no new split seed is drawn. The estimators are then
applied to the archived outer-test predictions in
results/gfp_sequence_feature_predictions.csv.

Needs the pinned packages in requirements-research.txt.
"""

from __future__ import annotations

import argparse
import csv
import json
import math
from pathlib import Path

import numpy as np
import pandas
import scipy
import sklearn
from sklearn.linear_model import QuantileRegressor

from error_estimate_splits import (
    ERROR_MODEL, FOLDS, PRIMARY_METRIC, SPREAD_MODELS, SUCCESS_RULE, compare, constant_estimate,
    descriptive_check, deviation, fold_positions, nested_plan, spread_range, spread_sd,
)
from evaluate_gfp_sequence_features import PREDICTIONS_TABLE, features, load_table, models

RESULTS = Path(__file__).resolve().parents[1] / "results"
RECORDS_FILE = RESULTS / "avgfp_error_estimate.csv"
SPLITS_FILE = RESULTS / "avgfp_error_estimate_splits.json"
SOLVER = "highs"
MODEL_SEED = 42  # random_state of the gradient boosting and random forest in models()
DECIMALS = 9
CHECK_TOL = 1e-6


def spread_model():
    return QuantileRegressor(quantile=0.5, alpha=0, solver=SOLVER)


def read_archived():
    with PREDICTIONS_TABLE.open(encoding="utf-8", newline="") as file:
        rows = list(csv.DictReader(file))
    for row in rows:
        row["fold"] = int(row["fold"])
        row["position"] = int(row["position"])
        for key in ("measured_score", *SPREAD_MODELS):
            row[key] = float(row[key])
    return rows


def scored(row, predictions):
    values = [predictions[model] for model in SPREAD_MODELS]
    return {
        "range": spread_range(values),
        "sd": spread_sd(values),
        "error": abs(predictions[ERROR_MODEL] - row["measured_score"]),
    }


def inner_predictions(table, outer):
    """Fit the three models on each inner fit set and score its held-out inner fold."""
    rows = []
    for inner in outer["inner"]:
        fit = table[table["position"].isin(inner["fit"])]
        held = table[table["position"].isin(inner["predict"])]
        if set(fit["position"]) & set(outer["outer_test"]) or set(held["position"]) & set(outer["outer_test"]):
            raise ValueError("An outer-test position reached an inner fit.")
        x_fit, x_held = features(fit), features(held)
        predicted = {}
        for name, estimator in models().items():
            estimator.fit(x_fit, fit["measured_score"])
            predicted[name] = estimator.predict(x_held)
        for index, (_, row) in enumerate(held.iterrows()):
            values = {name: float(predicted[name][index]) for name in SPREAD_MODELS}
            rows.append({"mutant": row["mutant"], "inner_fold": inner["inner_fold"],
                         **scored({"measured_score": float(row["measured_score"])}, values)})
    return rows


def fit_estimators(calibration, spread):
    errors = [row["error"] for row in calibration]
    regression = spread_model().fit(np.array([[row[spread]] for row in calibration]), np.array(errors))
    return {
        "constant": constant_estimate(errors),
        "intercept": float(regression.intercept_),
        "slope": float(regression.coef_[0]),
        "n": len(calibration),
        "mean_spread": float(np.mean([row[spread] for row in calibration])),
        "mean_error": float(np.mean(errors)),
    }


def evaluate():
    table = load_table()
    archived = read_archived()
    if sorted((row["mutant"], row["fold"]) for row in archived) != sorted(
            zip(table["mutant"], table["fold"].astype(int))):
        raise ValueError("The archived predictions do not cover the analysis table folds.")
    plan = nested_plan(fold_positions(archived))
    records, fitted = {"range": [], "sd": []}, []
    for outer in plan:
        calibration = inner_predictions(table, outer)
        if {row["mutant"] for row in calibration} != set(
                table[table["position"].isin(outer["outer_train"])]["mutant"]):
            raise ValueError("Inner predictions must cover every outer-training record once.")
        both = {name: fit_estimators(calibration, name) for name in ("range", "sd")}
        held = [row for row in archived if row["fold"] == outer["outer_fold"]]
        outer_values = [scored(row, row) for row in held]
        fitted.append({"outer_fold": outer["outer_fold"], "estimators": both,
                       "outer_test": {"n": len(held),
                                      "mean_range": float(np.mean([v["range"] for v in outer_values])),
                                      "mean_sd": float(np.mean([v["sd"] for v in outer_values])),
                                      "mean_error": float(np.mean([v["error"] for v in outer_values]))}})
        for row, values in zip(held, outer_values):
            for name, chosen in both.items():
                estimate = chosen["intercept"] + chosen["slope"] * values[name]
                records[name].append({
                    "mutant": row["mutant"], "fold": row["fold"], "position": row["position"],
                    "measured_score": row["measured_score"], "random_forest": row[ERROR_MODEL],
                    "range": values["range"], "sd": values["sd"], "error": values["error"],
                    "constant_estimate": chosen["constant"], "spread_estimate": estimate,
                    "constant_deviation": deviation(chosen["constant"], values["error"]),
                    "spread_deviation": deviation(estimate, values["error"]),
                })
    return plan, fitted, records


def archived_descriptive():
    rows = [{"mutant": row["mutant"], "fold": row["fold"], **scored(row, row)} for row in read_archived()]
    for row in rows:
        row["spread"] = row["range"]
    return descriptive_check(rows)


def rounded(value):
    if isinstance(value, float):
        return round(value, DECIMALS)
    if isinstance(value, dict):
        return {key: rounded(item) for key, item in value.items()}
    if isinstance(value, list):
        return [rounded(item) for item in value]
    return value


def build():
    plan, fitted, records = evaluate()
    summary = {
        "issue": 58,
        "primary_metric": PRIMARY_METRIC,
        "success_rule": SUCCESS_RULE,
        "spread": "range of RidgeCV, gradient boosting and random forest predictions (max minus min)",
        "error": "absolute random forest error on the DMS_score scale",
        "solver": SOLVER,
        "quantile_regressor": {"quantile": 0.5, "alpha": 0, "solver": SOLVER},
        "model_seed": MODEL_SEED,
        "versions": {"scikit-learn": sklearn.__version__, "numpy": np.__version__,
                     "pandas": pandas.__version__, "scipy": scipy.__version__},
        "split_seed": "none: outer and inner folds are the archived seed 42 position folds",
        "descriptive_check": archived_descriptive(),
        "primary": compare(records["range"]),
        "supplementary_sd": compare(records["sd"]),
        "fitted": fitted,
        "plan": plan,
    }
    return rounded(summary), rounded(records["range"])


FIELDS = ("mutant", "fold", "position", "measured_score", "random_forest", "range", "sd", "error",
          "constant_estimate", "spread_estimate", "constant_deviation", "spread_deviation")


def ordered(records):
    return [{key: row[key] for key in FIELDS} for row in sorted(records, key=lambda row: (row["fold"], row["mutant"]))]


def write(summary, records):
    SPLITS_FILE.write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8", newline="\n")
    with RECORDS_FILE.open("w", encoding="utf-8", newline="") as file:
        writer = csv.DictWriter(file, fieldnames=FIELDS, lineterminator="\n")
        writer.writeheader()
        writer.writerows(ordered(records))


def close(left, right):
    if isinstance(left, dict) and isinstance(right, dict):
        return left.keys() == right.keys() and all(close(left[key], right[key]) for key in left)
    if isinstance(left, list) and isinstance(right, list):
        return len(left) == len(right) and all(close(a, b) for a, b in zip(left, right))
    if isinstance(left, float) or isinstance(right, float):
        return math.isclose(float(left), float(right), rel_tol=0, abs_tol=CHECK_TOL)
    return left == right


def tracked_records():
    with RECORDS_FILE.open(encoding="utf-8", newline="") as file:
        rows = list(csv.DictReader(file))
    for row in rows:
        for key in FIELDS[1:]:
            row[key] = int(row[key]) if key in ("fold", "position") else float(row[key])
    return rows


def check(summary, records):
    archived = json.loads(SPLITS_FILE.read_text(encoding="utf-8"))
    if not close(archived, json.loads(json.dumps(summary))):
        raise SystemExit(f"The rerun differs from {SPLITS_FILE.name} by more than {CHECK_TOL}.")
    if not close(tracked_records(), ordered(records)):
        raise SystemExit(f"The rerun differs from {RECORDS_FILE.name} by more than {CHECK_TOL}.")
    print(f"Rerun matches {SPLITS_FILE.name} and {RECORDS_FILE.name} within {CHECK_TOL}.")


def report(summary):
    d = summary["descriptive_check"]
    print(f"Descriptive check: lower {d['lower_n']} rows {d['lower_error']:.3f}, "
          f"upper {d['upper_n']} rows {d['upper_error']:.3f}, {d['same_direction']}/5 folds same direction")
    for name in ("primary", "supplementary_sd"):
        result = summary[name]
        print(f"\n{name}: pooled constant {result['pooled_constant']:.4f}, spread {result['pooled_spread']:.4f}, "
              f"counts {result['counts']}, success {result['success']}")
        for fold in result["folds"]:
            print(f"  fold {fold['fold']} n={fold['n']} constant {fold['constant']:.4f} "
                  f"spread {fold['spread']:.4f} {fold['outcome']}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="compare a rerun with the tracked results")
    args = parser.parse_args()
    summary, records = build()
    if args.check:
        check(summary, records)
    else:
        write(summary, records)
    report(summary)


if __name__ == "__main__":
    main()
