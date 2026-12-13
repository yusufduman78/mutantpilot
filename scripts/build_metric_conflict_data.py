"""Build the offline bundle of paired metric changes across archived GFP splits.

Reads the recorded per-fold comparison and reconciles the per-split changes with
the archived sensitivity summary. No model is refitted.
"""

import json
from math import isclose, isfinite
from pathlib import Path

from summarize_gfp_sensitivity import (
    ABS_TOL, ASSAY_SIZES, COMPARISON_FILE, DECIMAL_PLACES, METRICS, SPLIT_SEED, read_csv,
)
from evaluate_avgfp_pair_esm import PRIMARY_BUDGET
from evaluate_gfp_rank_vs_recovery import RESULTS, SEEDS, summarize

SENSITIVITY_FILE = "gfp_archived_sensitivity.json"
OUTPUT = RESULTS.parent / "demo" / "metric-conflict-data.js"
BASELINE_METHOD = "Amino-acid pair mean"
ADJUSTED_METHOD = "Pair mean + ESM-1v"
FOLDS = tuple(range(1, 6))


def parse_rows(rows):
    """Return the comparison rows with the fields summarize() needs as numbers."""
    parsed = []
    for source in rows:
        row = dict(source)
        for field in ("seed", "fold", "test_variants", "bright_count", "budget"):
            row[field] = int(row[field])
        fields = ["random_expected_hits"]
        fields += [f"{method}_{metric}" for method in ("pair", "adjusted", "esm") for metric in METRICS]
        for field in fields:
            value = float(row[field])
            if not isfinite(value):
                raise ValueError(f"Non-finite {field} for split {row['seed']}.")
            row[field] = value
        if row["assay"] not in ASSAY_SIZES:
            raise ValueError(f"Unexpected assay {row['assay']!r}.")
        if row["budget"] != PRIMARY_BUDGET:
            raise ValueError("Unexpected selection budget.")
        if row["fold"] not in FOLDS:
            raise ValueError(f"Unexpected fold {row['fold']}.")
        parsed.append(row)
    return parsed


def split_changes(rows):
    """Return per-assay changes keyed by split seed, as adjusted minus baseline."""
    summaries = summarize(parse_rows(rows))
    expected = {(assay, seed) for assay in ASSAY_SIZES for seed in SEEDS}
    if summaries.keys() != expected:
        raise ValueError("Incomplete or unexpected assay and split seed coverage.")
    return {
        assay: {seed: {metric: round(summaries[assay, seed][f"delta_{metric}"], DECIMAL_PLACES)
                       for metric in METRICS}
                for seed in SEEDS}
        for assay in ASSAY_SIZES
    }


def reconcile(changes, sensitivity):
    """Check the per-split changes against the archived sensitivity summary.

    The summary records how many repeats moved each metric up, down or not at
    all. Those marginal counts must follow from the same per-split values the
    bundle ships, otherwise the two published views would disagree.
    """
    if sensitivity.get("selection_budget") != PRIMARY_BUDGET:
        raise ValueError("Sensitivity summary uses a different selection budget.")
    if sensitivity.get("original_split_seed") != SPLIT_SEED:
        raise ValueError("Sensitivity summary uses a different original split.")
    if sensitivity.get("repeated_split_seeds") != list(SEEDS[1:]):
        raise ValueError("Sensitivity summary repeats a different set of splits.")
    for assay, splits in changes.items():
        archived = sensitivity["paired_changes"][assay]
        for metric, unit in METRICS.items():
            summary = archived[metric]
            if summary["unit"] != unit:
                raise ValueError(f"Unexpected {assay} {metric} unit.")
            if not isclose(summary["original"], splits[SPLIT_SEED][metric],
                           rel_tol=0, abs_tol=ABS_TOL):
                raise ValueError(f"Original {assay} {metric} change differs from the summary.")
            repeats = [splits[seed][metric] for seed in SEEDS[1:]]
            counted = {
                "n": len(repeats),
                "higher": sum(value > ABS_TOL for value in repeats),
                "tied": sum(abs(value) <= ABS_TOL for value in repeats),
                "lower": sum(value < -ABS_TOL for value in repeats),
            }
            if any(summary["repeats"][key] != value for key, value in counted.items()):
                raise ValueError(f"Repeat direction counts for {assay} {metric} differ from the summary.")


def build_bundle(results=RESULTS):
    changes = split_changes(read_csv(results / COMPARISON_FILE))
    sensitivity = json.loads((results / SENSITIVITY_FILE).read_text(encoding="utf-8"))
    reconcile(changes, sensitivity)
    bundle = {
        "selection_budget": PRIMARY_BUDGET,
        "folds_per_split": len(FOLDS),
        "original_split_seed": SPLIT_SEED,
        "repeated_split_seeds": list(SEEDS[1:]),
        "baseline_method": BASELINE_METHOD,
        "adjusted_method": ADJUSTED_METHOD,
        "metric_units": dict(METRICS),
        "sources": {
            "paired_changes": f"results/{COMPARISON_FILE}",
            "sensitivity_summary": f"results/{SENSITIVITY_FILE}",
        },
        "assays": {
            assay: {
                "records": ASSAY_SIZES[assay],
                "original": splits[SPLIT_SEED],
                "repeats": [{"seed": seed, **splits[seed]} for seed in SEEDS[1:]],
            }
            for assay, splits in changes.items()
        },
    }
    return (
        "// Generated by scripts/build_metric_conflict_data.py.\n"
        "// Per-split changes in both metrics, as the ESM-1v adjustment minus the pair mean.\n"
        "window.METRIC_CONFLICT_DATA = "
        + json.dumps(bundle, indent=2, allow_nan=False, sort_keys=False)
        + ";\n"
    )


if __name__ == "__main__":
    OUTPUT.write_text(build_bundle(), encoding="utf-8", newline="\n")
