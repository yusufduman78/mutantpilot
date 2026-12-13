"""Split independence and scoring for the avGFP disagreement-error study (#58).

Standard library only: these run in every CI job.
"""

import copy
import csv
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

import error_estimate_splits as splits  # noqa: E402

ARCHIVE = ROOT / "results" / "gfp_sequence_feature_predictions.csv"


def archived_rows():
    with ARCHIVE.open(encoding="utf-8", newline="") as file:
        rows = list(csv.DictReader(file))
    for row in rows:
        values = [float(row[model]) for model in splits.SPREAD_MODELS]
        row["fold"] = int(row["fold"])
        row["spread"] = splits.spread_range(values)
        row["error"] = abs(float(row[splits.ERROR_MODEL]) - float(row["measured_score"]))
    return rows


class PlanTest(unittest.TestCase):
    def setUp(self):
        self.positions = splits.fold_positions(archived_rows())
        self.plan = splits.nested_plan(self.positions)

    def test_archive_folds(self):
        self.assertEqual(sum(len(p) for p in self.positions.values()), 233)

    def test_outer_test_never_fits_or_calibrates(self):
        for outer in self.plan:
            test = set(outer["outer_test"])
            self.assertEqual(len(outer["inner"]), 4)
            for inner in outer["inner"]:
                self.assertFalse(test & set(inner["fit"]))
                self.assertFalse(test & set(inner["predict"]))
                self.assertFalse(set(inner["fit"]) & set(inner["predict"]))
            calibration = [p for inner in outer["inner"] for p in inner["predict"]]
            self.assertEqual(sorted(calibration), outer["outer_train"])

    def test_leak_is_refused(self):
        leaked = copy.deepcopy(self.plan)
        leaked[0]["inner"][0]["fit"].append(leaked[0]["outer_test"][0])
        with self.assertRaisesRegex(ValueError, "outer-test"):
            splits.check_independence(leaked)
        overlap = copy.deepcopy(self.plan)
        overlap[1]["inner"][2]["fit"].append(overlap[1]["inner"][2]["predict"][0])
        with self.assertRaisesRegex(ValueError, "own held-out"):
            splits.check_independence(overlap)
        missing = copy.deepcopy(self.plan)
        missing[2]["inner"][1]["predict"].pop()
        with self.assertRaisesRegex(ValueError, "calibration"):
            splits.check_independence(missing)

    def test_position_in_two_folds_is_refused(self):
        rows = [{"fold": 1, "position": 3}, {"fold": 2, "position": 3}]
        with self.assertRaisesRegex(ValueError, "Position 3"):
            splits.fold_positions(rows)
        with self.assertRaisesRegex(ValueError, "at least one"):
            splits.fold_positions([{"fold": 1, "position": 3}])


class DescriptiveTest(unittest.TestCase):
    def test_reproduces_issue_numbers(self):
        result = splits.descriptive_check(archived_rows())
        self.assertEqual((result["lower_n"], result["upper_n"]), (543, 541))
        self.assertAlmostEqual(result["lower_error"], 0.206, places=3)
        self.assertAlmostEqual(result["upper_error"], 0.482, places=3)
        self.assertEqual(result["same_direction"], 5)
        self.assertEqual([(f["lower_n"], f["upper_n"]) for f in result["folds"]],
                         [(122, 122), (102, 102), (108, 108), (103, 102), (108, 107)])

    def test_ties_join_lower_group(self):
        lower, upper = splits.median_split([{"spread": v} for v in (1, 2, 2, 3)])
        self.assertEqual([r["spread"] for r in lower], [1, 2, 2])
        self.assertEqual([r["spread"] for r in upper], [3])


class ScoringTest(unittest.TestCase):
    def test_median_is_the_best_constant(self):
        errors = [0.1, 0.2, 0.9, 1.4, 3.0]
        best = splits.constant_estimate(errors)
        score = lambda c: sum(abs(c - e) for e in errors)
        for other in (best - 0.05, best + 0.05, sum(errors) / len(errors)):
            self.assertLess(score(best), score(other))

    def records(self, spread_dev, constant_dev=0.5):
        return [{"mutant": f"m{fold}{i}", "fold": fold, "constant_deviation": constant_dev,
                 "spread_deviation": spread_dev(fold)} for fold in splits.FOLDS for i in range(3)]

    def test_spread_that_determines_error_wins(self):
        result = splits.compare(self.records(lambda fold: 0.0))
        self.assertEqual(result["counts"], {"win": 5, "tie": 0, "loss": 0})
        self.assertTrue(result["success"])

    def test_rule_needs_four_fold_wins(self):
        result = splits.compare(self.records(lambda fold: 0.0 if fold <= 3 else 0.5))
        self.assertEqual(result["counts"], {"win": 3, "tie": 2, "loss": 0})
        self.assertLess(result["pooled_spread"], result["pooled_constant"])
        self.assertFalse(result["success"])

    def test_rule_needs_lower_pooled_deviation(self):
        result = splits.compare(self.records(lambda fold: 0.4 if fold <= 4 else 5.0))
        self.assertEqual(result["counts"]["win"], 4)
        self.assertFalse(result["success"])

    def test_record_scored_once(self):
        records = self.records(lambda fold: 0.0)
        records.append(dict(records[0]))
        with self.assertRaisesRegex(ValueError, "twice"):
            splits.compare(records)

    def test_rule_constant(self):
        self.assertEqual(splits.SUCCESS_RULE["min_fold_wins"], 4)
        self.assertEqual(splits.SUCCESS_RULE["folds"], 5)


if __name__ == "__main__":
    unittest.main()
