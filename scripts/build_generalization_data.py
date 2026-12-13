"""Build the offline coverage and generalization bundle for the benchmark view.

Every value comes from a tracked table in results/. The build recomputes the
seed 42 aggregates, checks them against the archived sensitivity summary and the
values the benchmark chart already shows, and fails on any mismatch. No model is
refitted and no raw dataset is read.
"""

import csv
import json
import re
from collections import defaultdict
from math import isclose, isfinite
from pathlib import Path
from statistics import mean

from evaluate_avgfp_pair_esm import PRIMARY_BUDGET
from evaluate_gfp_rank_vs_recovery import RESULTS, SEEDS, summarize_seed
from reproduce_gfp_rank_comparison import spearman
from summarize_gfp_sensitivity import (
    ASSAY_SIZES, COMPARISON_FILE, FOLDS, SPLIT_SEED, build_summary, compare_splits, read_csv,
)

ROOT = RESULTS.parent
OUTPUT = ROOT / "demo" / "generalization-data.js"
BENCHMARK_SCRIPT = ROOT / "demo" / "benchmark.js"
SENSITIVITY_FILE = "gfp_archived_sensitivity.json"
PREDICTIONS_FILE = "gfp_sequence_feature_predictions.csv"
ABLATION_FILE = "avgfp_context_ablation.csv"
TRAINING_FILES = {"avGFP": "avgfp_training_size.csv", "cgreGFP": "cgregfp_training_size.csv"}
LITERATURE_FILE = "proteingym_gfp_published_scores.csv"
ROWS_FILE = "gfp_rank_plot_inputs.csv"
ABLATION_SEEDS = (SPLIT_SEED, *range(100, 105))
# Values match when they agree to well below the precision shown on the page.
MATCH_TOL = 1e-9
PRECISION = {"spearman": 4, "hits": 3}

PROTEINGYM = {
    "name": "ProteinGym",
    "citation": ("Notin, P., et al. ProteinGym: Large-Scale Benchmarks for Protein Fitness "
                 "Prediction and Design. NeurIPS 2023 Datasets and Benchmarks."),
    "paper": ("https://papers.nips.cc/paper_files/paper/2023/hash/"
              "cac723e5ff29f65e3fcbb0739ae91bee-Abstract-Datasets_and_Benchmarks.html"),
    "commit": "144fe22b07dfaeec2b366f2346203a9838a55b4c",
    "repository": "https://github.com/OATML-Markslab/ProteinGym",
}
# The only published rows the comparison accepts: the pinned zero-shot ESM-1v Spearman per assay.
PUBLISHED_ROW = {
    "setting": "zero-shot",
    "model": "ESM-1v (ensemble)",
    "metric": "Spearman",
    "source_file": "benchmarks/DMS_zero_shot/substitutions/Spearman/DMS_substitutions_Spearman_DMS_level.csv",
}
PUBLISHED_DMS_IDS = {"avGFP": "GFP_AEQVI_Sarkisyan_2016", "cgreGFP": "D7PM05_CLYGR_Somermeyer_2022"}
TEAM_PROTOCOL = {
    "metric": "Spearman",
    "record_set": "single substitutions",
    "averaging": "within each of 5 held-out-position folds, weighted by fold size (seed 42)",
}
PROTEINGYM_PROTOCOL = {
    "metric": "Spearman",
    "record_set": "single and multiple substitutions",
    "averaging": "one ranking over every record in the assay",
}

KINDS = {
    "team-fitted": "Team-fitted estimate",
    "published": "Published score",
    "random": "Random expectation",
}
SEQUENCE_MODELS = {
    "RidgeCV": "ridge",
    "Gradient boosting": "gradient_boosting",
    "Random forest": "random_forest",
}
METHODS = (
    ("Amino-acid pair mean", "team-fitted", "pair"),
    ("Pair mean + ESM-1v", "team-fitted", "adjusted"),
    ("Published ESM-1v", "published", "esm"),
    ("RidgeCV", "team-fitted", None),
    ("Gradient boosting", "team-fitted", None),
    ("Random forest", "team-fitted", None),
    ("Random choice (expected)", "random", "random"),
)
NOT_FITTED_ON_CGREGFP = "Sequence-feature models were fitted on avGFP only."
NO_HIT_COUNT = ("No archived aggregate table records this hit count; only the random forest ablation does. "
                "Model disagreements calculates it from the per-variant predictions, outside these tables.")
NO_RANDOM_RANK = "A random shortlist has no fixed order to correlate with the measurements."


def reported(value, source):
    if not isfinite(value):
        raise ValueError(f"Non-finite value from {source}.")
    return {"status": "reported", "value": round(value, 6), "source": f"results/{source}"}


def absent(status, reason):
    return {"status": status, "reason": reason}


def split_seeds(rows):
    return sorted({int(row["seed"]) for row in rows})


def original_split(results):
    """Seed 42 aggregates for the pair mean, its ESM-1v adjustment, ESM-1v and random."""
    rows = read_csv(results / COMPARISON_FILE)
    _, original = compare_splits(rows)
    summary = {}
    for assay, folds in original.items():
        summary[assay] = {
            "values": summarize_seed(list(folds.values())),
            "folds": folds,
            "positions": sum(int(fold["test_positions"]) for fold in folds.values()),
            "seeds": split_seeds(row for row in rows if row["assay"] == assay),
        }
    return summary


def reconcile_sensitivity(results):
    """The tracked summary must be exactly what its own script derives from the CSVs."""
    archived = json.loads((results / SENSITIVITY_FILE).read_text(encoding="utf-8"))
    if json.loads(json.dumps(build_summary(results))) != archived:
        raise ValueError("The archived sensitivity summary differs from the tracked fold rows.")
    return archived


def sequence_feature_spearman(results, original):
    """Weighted Spearman of the archived avGFP sequence-feature predictions on seed 42 folds."""
    rows = read_csv(results / PREDICTIONS_FILE)
    missing = [column for column in (*SEQUENCE_MODELS.values(), "pair_mean", "esm1v_score")
               if rows and column not in rows[0]]
    if missing:
        raise ValueError(f"Missing prediction columns: {', '.join(missing)}.")
    if len({row["mutant"] for row in rows}) != len(rows):
        raise ValueError("Duplicate variant in the sequence-feature predictions.")
    archived = {(row["fold"], row["mutant"]) for row in read_csv(results / ROWS_FILE)}
    if {(row["fold"], row["mutant"]) for row in rows} != archived:
        raise ValueError(f"Sequence-feature predictions cover different variants or folds from {ROWS_FILE}.")
    folds = defaultdict(list)
    for row in rows:
        folds[int(row["fold"])].append(row)
    archived_folds = original["avGFP"]["folds"]
    if set(folds) != set(FOLDS) or any(
        len(folds[fold]) != int(archived_folds[fold]["test_variants"]) for fold in FOLDS
    ):
        raise ValueError("Sequence-feature predictions do not cover the original avGFP folds.")

    def weighted(column):
        return sum(
            len(fold) * spearman([float(row["measured_score"]) for row in fold],
                                 [float(row[column]) for row in fold])
            for fold in folds.values()
        ) / len(rows)

    checks = {"pair_mean": "pair_spearman", "esm1v_score": "esm_spearman"}
    for column, key in checks.items():
        if not isclose(weighted(column), original["avGFP"]["values"][key], rel_tol=0, abs_tol=MATCH_TOL):
            raise ValueError(f"The {column} column no longer reproduces the archived comparison.")
    return {name: weighted(column) for name, column in SEQUENCE_MODELS.items()}


def context_ablation(results, original):
    """Random forest with local context on the original split, plus its extra split count."""
    rows = read_csv(results / ABLATION_FILE)
    keys = [(int(row["seed"]), int(row["fold"])) for row in rows]
    if len(set(keys)) != len(keys) or set(keys) != {(s, f) for s in ABLATION_SEEDS for f in FOLDS}:
        raise ValueError("Unexpected split seeds or folds in the context ablation.")
    base = [row for row in rows if int(row["seed"]) == SPLIT_SEED]
    archived_folds = original["avGFP"]["folds"]
    for row in base:
        fold = archived_folds[int(row["fold"])]
        if int(row["test_variants"]) != int(fold["test_variants"]) or int(row["budget"]) != PRIMARY_BUDGET:
            raise ValueError("The context ablation does not reuse the original avGFP folds.")
        if not isclose(float(row["pair_hits"]), fold["pair_hits"], rel_tol=0, abs_tol=MATCH_TOL):
            raise ValueError("The context ablation pair-mean hits differ from the archived comparison.")
    total = sum(int(row["test_variants"]) for row in base)
    return {
        "hits": mean(float(row["with_context_hits"]) for row in base),
        "spearman": sum(int(row["test_variants"]) * float(row["with_context_spearman"])
                        for row in base) / total,
        "seeds": sorted({seed for seed, _ in keys}),
    }


def coverage(original, sequence, forest):
    methods = []
    for name, kind, key in METHODS:
        cells = {}
        for assay in ASSAY_SIZES:
            values = original[assay]["values"]
            if key == "random":
                cells[assay] = {
                    "spearman": absent("not-applicable", NO_RANDOM_RANK),
                    "hits": reported(values["random_hits"], COMPARISON_FILE),
                }
            elif key:
                cells[assay] = {
                    "spearman": reported(values[f"{key}_spearman"], COMPARISON_FILE),
                    "hits": reported(values[f"{key}_hits"], COMPARISON_FILE),
                }
            elif assay != "avGFP":
                cells[assay] = {metric: absent("not-evaluated", NOT_FITTED_ON_CGREGFP)
                                for metric in PRECISION}
            elif name == "Random forest":
                cells[assay] = {
                    "spearman": reported(sequence[name], PREDICTIONS_FILE),
                    "hits": reported(forest["hits"], ABLATION_FILE),
                }
            else:
                cells[assay] = {
                    "spearman": reported(sequence[name], PREDICTIONS_FILE),
                    "hits": absent("not-reported", NO_HIT_COUNT),
                }
        methods.append({"name": name, "kind": kind, "cells": cells})
    if round(forest["spearman"], 4) != round(sequence["Random forest"], 4):
        raise ValueError("The two archived random forest runs disagree at the displayed precision.")
    return methods


def chart_values(script=BENCHMARK_SCRIPT):
    """Read the values the existing benchmark chart transcribes, keyed by assay and method."""
    text = script.read_text(encoding="utf-8")
    values = {}
    for assay, body in re.findall(r"(\w+): \{\s*records: \d+,\s*methods: \[(.*?)\]", text, re.S):
        for entry in re.findall(r"\{([^{}]*)\}", body):
            fields = dict(re.findall(r'(\w+): ("[^"]*"|[-\d.]+)', entry))
            name = fields.pop("name").strip('"')
            fields.pop("style", None)
            values[assay, name] = {key: value for key, value in fields.items()}
    if not values:
        raise ValueError("Could not read the benchmark chart values.")
    return values


def reconcile_chart(methods, chart):
    """The chart and the coverage table must agree, including which values are missing."""
    shown = {(assay, method["name"]) for method in methods for assay, cells in method["cells"].items()
             if any(cell["status"] == "reported" for cell in cells.values())}
    if set(chart) != shown:
        raise ValueError("The benchmark chart lists different methods from the coverage table.")
    for method in methods:
        for assay, cells in method["cells"].items():
            if (assay, method["name"]) not in chart:
                continue
            listed = chart[assay, method["name"]]
            for metric, key in (("spearman", "rank"), ("hits", "hits")):
                cell = cells[metric]
                if cell["status"] != "reported":
                    if key in listed:
                        raise ValueError(f"The chart shows {assay} {method['name']} {metric}, "
                                         "which the archive does not report.")
                    continue
                expected = f"{cell['value']:.{PRECISION[metric]}f}"
                if listed.get(key) != expected:
                    raise ValueError(f"The chart shows {assay} {method['name']} {metric} as "
                                     f"{listed.get(key)}, the archive gives {expected}.")


def training_draws(results, sensitivity):
    draws = {}
    for assay, filename in TRAINING_FILES.items():
        fractions = sensitivity["training_size"][assay]["fractions"]
        partial = {int(fraction): summary["n"] for fraction, summary in fractions.items()
                   if int(fraction) != 100}
        seeds = {row["seed"] for row in read_csv(results / filename) if row["seed"]}
        if any(count != len(seeds) for count in partial.values()):
            raise ValueError(f"{assay} training-size draws differ from the archived summary.")
        draws[assay] = {"fractions": sorted(partial), "draws": len(seeds)}
    if draws["avGFP"] != draws["cgreGFP"]:
        raise ValueError("The two training-size studies use different designs.")
    return draws["avGFP"]


def comparisons(original, forest, draws):
    for assay in ASSAY_SIZES:
        if original[assay]["seeds"] != list(SEEDS):
            raise ValueError(f"Unexpected {assay} split seeds.")
    repeats = len(SEEDS) - 1
    seeds = f"{SEEDS[1]}–{SEEDS[-1]}"
    extra = forest["seeds"][1:]
    position_unit = "Whole positions held out in 5 folds; fitted and tested on the same assay"
    fractions = ", ".join(f"{fraction}%" for fraction in draws["fractions"])
    within = [
        {
            "question": "Does adjusting the pair mean with ESM-1v help?",
            "assays": [assay],
            "unit": position_unit,
            "metrics": "Weighted Spearman; mean bright hits in 25 choices",
            "sources": [f"results/{COMPARISON_FILE}", f"results/{SENSITIVITY_FILE}"],
            "splits": 1 + repeats,
            "repeats": f"Original split (seed {SPLIT_SEED}) + {repeats} reshuffled splits (seeds {seeds})",
        }
        for assay in ASSAY_SIZES
    ]
    within += [
        {
            "question": "Do sequence-feature models rank avGFP better than the pair mean?",
            "assays": ["avGFP"],
            "unit": position_unit,
            "metrics": "Weighted Spearman for all three; bright hits for the random forest only",
            "sources": [f"results/{PREDICTIONS_FILE}", f"results/{ABLATION_FILE}"],
            "splits": 1,
            "repeats": f"Original split (seed {SPLIT_SEED}) only",
        },
        {
            "question": "Does local sequence context help the random forest?",
            "assays": ["avGFP"],
            "unit": position_unit,
            "metrics": "Weighted Spearman; mean bright hits in 25 choices",
            "sources": [f"results/{ABLATION_FILE}"],
            "splits": len(forest["seeds"]),
            "repeats": (f"Original split (seed {SPLIT_SEED}) + {len(extra)} reshuffled splits "
                        f"(seeds {extra[0]}–{extra[-1]})"),
        },
        {
            "question": "How much does a smaller training history cost?",
            "assays": list(ASSAY_SIZES),
            "unit": ("Original 5 test folds kept fixed; random training subsets; "
                     "each assay fitted separately"),
            "metrics": "Mean bright hits in 25 choices",
            "sources": [f"results/{name}" for name in TRAINING_FILES.values()] + [f"results/{SENSITIVITY_FILE}"],
            "splits": 1,
            "repeats": f"{draws['draws']} training draws at each of {fractions} on the original split",
        },
    ]
    cross = [{
        "question": "Does a model fitted on one GFP rank the other?",
        "assays": list(ASSAY_SIZES),
        "unit": "Not run: no model in the archive was fitted on one protein and tested on the other",
        "metrics": "None",
        "sources": [],
        "splits": 0,
        "repeats": "None",
    }]
    for row in within:
        row["status"] = "supported"
    cross[0]["status"] = "not-run"
    return {"within": within, "cross": cross}


def literature(results, original):
    rows = read_csv(results / LITERATURE_FILE)
    if {row["assay"] for row in rows} != set(ASSAY_SIZES) or len(rows) != len(ASSAY_SIZES):
        raise ValueError("Expected one published ProteinGym row per assay.")
    entries = []
    for row in rows:
        assay = row["assay"]
        expected = {**PUBLISHED_ROW, "dms_id": PUBLISHED_DMS_IDS[assay]}
        wrong = [field for field, value in expected.items() if row.get(field) != value]
        if wrong:
            raise ValueError(f"The published {assay} row is not the pinned zero-shot ESM-1v Spearman: "
                             f"unexpected {', '.join(wrong)}.")
        singles, multiples, scored = (int(row[key]) for key in
                                      ("single_substitutions", "multiple_substitutions", "scored_records"))
        if singles != ASSAY_SIZES[assay]:
            raise ValueError(f"ProteinGym lists {singles} {assay} single substitutions, "
                             f"the archive retains {ASSAY_SIZES[assay]}.")
        if singles + multiples != scored:
            raise ValueError(f"ProteinGym {assay} record counts do not add up.")
        value = float(row["value"])
        if not -1 <= value <= 1:
            raise ValueError(f"Invalid published {assay} Spearman.")
        entries.append({
            "assay": assay,
            "dms_id": row["dms_id"],
            "model": row["model"],
            "published": {"value": value, "records": scored, "singles": singles,
                          "multiples": multiples, "protocol": dict(PROTEINGYM_PROTOCOL),
                          "source": f"{PROTEINGYM['repository']}/blob/{PROTEINGYM['commit']}/{row['source_file']}"},
            "team": {"value": round(original[assay]["values"]["esm_spearman"], 6), "records": singles,
                     "protocol": dict(TEAM_PROTOCOL), "source": f"results/{COMPARISON_FILE}"},
        })
    return {**PROTEINGYM, "extract": f"results/{LITERATURE_FILE}", "rows": entries}


def build_bundle(results=RESULTS, script=BENCHMARK_SCRIPT):
    original = original_split(results)
    sensitivity = reconcile_sensitivity(results)
    sequence = sequence_feature_spearman(results, original)
    forest = context_ablation(results, original)
    methods = coverage(original, sequence, forest)
    reconcile_chart(methods, chart_values(script))
    bundle = {
        "selection_budget": PRIMARY_BUDGET,
        "original_split_seed": SPLIT_SEED,
        "assays": {assay: {"records": ASSAY_SIZES[assay], "positions": original[assay]["positions"]}
                   for assay in ASSAY_SIZES},
        "kinds": KINDS,
        "methods": methods,
        "comparisons": comparisons(original, forest, training_draws(results, sensitivity)),
        "literature": literature(results, original),
    }
    return (
        "// Generated by scripts/build_generalization_data.py.\n"
        "// Coverage, validation units and a published comparison for the benchmark view.\n"
        "window.GENERALIZATION_DATA = "
        + json.dumps(bundle, indent=2, ensure_ascii=False, allow_nan=False)
        + ";\n"
    )


if __name__ == "__main__":
    OUTPUT.write_text(build_bundle(), encoding="utf-8", newline="\n")
