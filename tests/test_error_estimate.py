"""Tracked results of the avGFP disagreement-error study (#58).

These read the committed outputs and need no research dependencies. The full
nested rerun is `python scripts/evaluate_avgfp_error_estimate.py --check`.
"""

import csv
import json
import math
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

import error_estimate_splits as splits  # noqa: E402

RESULTS = ROOT / "results"


def read_csv(name):
    with (RESULTS / name).open(encoding="utf-8", newline="") as file:
        return list(csv.DictReader(file))


class TrackedResultsTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.summary = json.loads((RESULTS / "avgfp_error_estimate_splits.json").read_text(encoding="utf-8"))
        cls.records = read_csv("avgfp_error_estimate.csv")
        cls.archive = {row["mutant"]: row for row in read_csv("gfp_sequence_feature_predictions.csv")}
        for row in cls.records:
            row["fold"] = int(row["fold"])
            for key in ("measured_score", "random_forest", "range", "sd", "error", "constant_estimate",
                        "spread_estimate", "constant_deviation", "spread_deviation"):
                row[key] = float(row[key])

    def test_one_record_per_archived_prediction(self):
        self.assertEqual(len(self.records), 1084)
        self.assertEqual({row["mutant"] for row in self.records}, set(self.archive))
        for row in self.records:
            archived = self.archive[row["mutant"]]
            self.assertEqual(row["fold"], int(archived["fold"]))
            values = [float(archived[model]) for model in splits.SPREAD_MODELS]
            self.assertAlmostEqual(row["range"], splits.spread_range(values), places=8)
            self.assertAlmostEqual(row["sd"], splits.spread_sd(values), places=8)
            self.assertAlmostEqual(
                row["error"], abs(float(archived["random_forest"]) - float(archived["measured_score"])), places=8)

    def test_plan_matches_archived_folds(self):
        plan = splits.nested_plan(splits.fold_positions(self.archive.values()))
        self.assertEqual(self.summary["plan"], plan)
        splits.check_independence(self.summary["plan"])

    def test_estimates_follow_fitted_lines(self):
        fitted = {item["outer_fold"]: item["estimators"]["range"] for item in self.summary["fitted"]}
        for row in self.records:
            line = fitted[row["fold"]]
            self.assertAlmostEqual(row["constant_estimate"], line["constant"], places=8)
            self.assertAlmostEqual(row["spread_estimate"], line["intercept"] + line["slope"] * row["range"],
                                   places=7)
            self.assertAlmostEqual(row["constant_deviation"], abs(row["constant_estimate"] - row["error"]), places=8)
            self.assertAlmostEqual(row["spread_deviation"], abs(row["spread_estimate"] - row["error"]), places=8)

    def test_calibration_sizes_are_outer_training_records(self):
        for item in self.summary["fitted"]:
            held = sum(row["fold"] == item["outer_fold"] for row in self.records)
            self.assertEqual(item["outer_test"]["n"], held)
            for estimator in item["estimators"].values():
                self.assertEqual(estimator["n"], 1084 - held)

    def test_summary_recomputes_from_records(self):
        result = splits.compare(self.records)
        primary = self.summary["primary"]
        self.assertEqual(result["counts"], primary["counts"])
        self.assertEqual(result["success"], primary["success"])
        for key in ("pooled_constant", "pooled_spread"):
            self.assertTrue(math.isclose(result[key], primary[key], abs_tol=1e-8))
        for mine, tracked in zip(result["folds"], primary["folds"]):
            self.assertEqual((mine["fold"], mine["n"], mine["outcome"]),
                             (tracked["fold"], tracked["n"], tracked["outcome"]))

    def test_rule_and_descriptive_check_are_recorded(self):
        self.assertEqual(self.summary["success_rule"], splits.SUCCESS_RULE)
        self.assertEqual(self.summary["primary_metric"], splits.PRIMARY_METRIC)
        check = self.summary["descriptive_check"]
        self.assertEqual((check["lower_n"], check["upper_n"], check["same_direction"]), (543, 541, 5))


if __name__ == "__main__":
    unittest.main()
