"""Position splits and scoring for the avGFP disagreement-error study (#58).

Standard library only, so the split independence checks run without the
research dependencies. The model fits live in evaluate_avgfp_error_estimate.py.
"""

from math import isclose
from statistics import mean, median

FOLDS = (1, 2, 3, 4, 5)
SPREAD_MODELS = ("ridge", "gradient_boosting", "random_forest")
ERROR_MODEL = "random_forest"
TIE_TOL = 1e-12

# Pre-specified before the nested run (#58). Do not change after seeing results.
PRIMARY_METRIC = "mean absolute deviation between estimated and observed absolute error"
SUCCESS_RULE = {
    "pooled": "spread estimate has a lower pooled mean absolute deviation than the constant",
    "min_fold_wins": 4,
    "folds": len(FOLDS),
}


def fold_positions(rows):
    """Map each outer fold to its positions, and refuse a position in two folds."""
    owner = {}
    for row in rows:
        fold, position = int(row["fold"]), int(row["position"])
        if fold not in FOLDS:
            raise ValueError(f"Unexpected fold {fold}.")
        if owner.setdefault(position, fold) != fold:
            raise ValueError(f"Position {position} appears in folds {owner[position]} and {fold}.")
    positions = {fold: set() for fold in FOLDS}
    for position, fold in owner.items():
        positions[fold].add(position)
    if any(not values for values in positions.values()):
        raise ValueError("Every outer fold needs at least one position.")
    return positions


def nested_plan(positions):
    """Outer position holdouts, each with inner folds made of the other four outer folds."""
    plan = []
    for outer in FOLDS:
        training = [fold for fold in FOLDS if fold != outer]
        plan.append({
            "outer_fold": outer,
            "outer_test": sorted(positions[outer]),
            "outer_train": sorted(set().union(*(positions[fold] for fold in training))),
            "inner": [
                {
                    "inner_fold": inner,
                    "fit": sorted(set().union(*(positions[fold] for fold in training if fold != inner))),
                    "predict": sorted(positions[inner]),
                }
                for inner in training
            ],
        })
    check_independence(plan)
    return plan


def check_independence(plan):
    """No outer-test position may enter any inner fit, inner prediction or calibration set."""
    for outer in plan:
        test = set(outer["outer_test"])
        train = set(outer["outer_train"])
        if test & train:
            raise ValueError(f"Outer fold {outer['outer_fold']} trains on its own test positions.")
        calibration = set()
        for inner in outer["inner"]:
            fit, predict = set(inner["fit"]), set(inner["predict"])
            if test & (fit | predict):
                raise ValueError(f"Outer fold {outer['outer_fold']} inner fold {inner['inner_fold']} "
                                 "uses an outer-test position.")
            if fit & predict:
                raise ValueError(f"Inner fold {inner['inner_fold']} fits on its own held-out positions.")
            if not (fit | predict) <= train:
                raise ValueError(f"Inner fold {inner['inner_fold']} uses positions outside outer training.")
            if calibration & predict:
                raise ValueError(f"Inner fold {inner['inner_fold']} repeats calibration positions.")
            calibration |= predict
        if calibration != train:
            raise ValueError(f"Outer fold {outer['outer_fold']} calibration does not cover its training positions.")


def spread_range(values):
    return max(values) - min(values)


def spread_sd(values):
    """Population standard deviation of the three predictions."""
    centre = mean(values)
    return mean((value - centre) ** 2 for value in values) ** 0.5


def median_split(records, key="spread"):
    """Split one fold at its median spread; records tied with the median join the lower group."""
    cutoff = median(record[key] for record in records)
    lower = [record for record in records if record[key] <= cutoff]
    upper = [record for record in records if record[key] > cutoff]
    return lower, upper


def descriptive_check(records):
    """Mean absolute forest error below and above the within-fold median spread."""
    folds, lower_all, upper_all = [], [], []
    for fold in FOLDS:
        part = [record for record in records if record["fold"] == fold]
        lower, upper = median_split(part)
        lower_all += lower
        upper_all += upper
        folds.append({
            "fold": fold,
            "lower_n": len(lower), "lower_error": mean(r["error"] for r in lower),
            "upper_n": len(upper), "upper_error": mean(r["error"] for r in upper),
        })
    return {
        "folds": folds,
        "lower_n": len(lower_all), "lower_error": mean(r["error"] for r in lower_all),
        "upper_n": len(upper_all), "upper_error": mean(r["error"] for r in upper_all),
        "same_direction": sum(fold["upper_error"] > fold["lower_error"] for fold in folds),
    }


def constant_estimate(errors):
    """The constant that minimises mean absolute deviation: the median error."""
    return median(errors)


def deviation(estimate, observed):
    return abs(estimate - observed)


def compare(records):
    """Fold-level and pooled mean absolute deviation, one score per held-out record."""
    seen = set()
    for record in records:
        if record["mutant"] in seen:
            raise ValueError(f"Record {record['mutant']} is scored twice.")
        seen.add(record["mutant"])
    folds = []
    for fold in FOLDS:
        part = [record for record in records if record["fold"] == fold]
        if not part:
            raise ValueError(f"No held-out records in fold {fold}.")
        constant = mean(record["constant_deviation"] for record in part)
        spread = mean(record["spread_deviation"] for record in part)
        if isclose(constant, spread, rel_tol=0, abs_tol=TIE_TOL):
            outcome = "tie"
        else:
            outcome = "win" if spread < constant else "loss"
        folds.append({"fold": fold, "n": len(part), "constant": constant, "spread": spread,
                      "difference": spread - constant, "outcome": outcome})
    pooled_constant = mean(record["constant_deviation"] for record in records)
    pooled_spread = mean(record["spread_deviation"] for record in records)
    counts = {outcome: sum(fold["outcome"] == outcome for fold in folds) for outcome in ("win", "tie", "loss")}
    pooled_lower = pooled_spread < pooled_constant and not isclose(
        pooled_constant, pooled_spread, rel_tol=0, abs_tol=TIE_TOL)
    return {
        "folds": folds,
        "n": len(records),
        "pooled_constant": pooled_constant,
        "pooled_spread": pooled_spread,
        "pooled_difference": pooled_spread - pooled_constant,
        "counts": counts,
        "success": pooled_lower and counts["win"] >= SUCCESS_RULE["min_fold_wins"],
    }
