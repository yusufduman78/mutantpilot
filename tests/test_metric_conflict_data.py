import json
import sys
import unittest
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))

from build_metric_conflict_data import (
    ADJUSTED_METHOD, BASELINE_METHOD, OUTPUT, SENSITIVITY_FILE, build_bundle, reconcile, split_changes,
)
from summarize_gfp_sensitivity import ABS_TOL, ASSAY_SIZES, COMPARISON_FILE, METRICS, SPLIT_SEED, read_csv
from evaluate_gfp_rank_vs_recovery import RESULTS, SEEDS

PUBLISHED_OPPOSITE = {"avGFP": 18, "cgreGFP": 10}
PUBLISHED_JOINT = {
    "avGFP": {"both_improve": 11, "both_decline": 1, "opposite": 18, "tied": 0},
    "cgreGFP": {"both_improve": 17, "both_decline": 3, "opposite": 10, "tied": 0},
}


def sign(value):
    if abs(value) <= ABS_TOL:
        return 0
    return 1 if value > 0 else -1


def joint_counts(splits):
    counts = Counter({"both_improve": 0, "both_decline": 0, "opposite": 0, "tied": 0})
    for seed in SEEDS[1:]:
        spearman, hits = (sign(splits[seed][metric]) for metric in ("spearman", "hits"))
        if not spearman or not hits:
            counts["tied"] += 1
        elif spearman > 0 and hits > 0:
            counts["both_improve"] += 1
        elif spearman < 0 and hits < 0:
            counts["both_decline"] += 1
        else:
            counts["opposite"] += 1
    return counts


class MetricConflictDataTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.rows = read_csv(RESULTS / COMPARISON_FILE)
        cls.sensitivity = json.loads((RESULTS / SENSITIVITY_FILE).read_text(encoding="utf-8"))
        cls.changes = split_changes(cls.rows)

    def test_published_direction_conflicts_are_reproduced_from_the_comparison_rows(self):
        for assay, splits in self.changes.items():
            with self.subTest(assay=assay):
                counts = joint_counts(splits)
                self.assertEqual(dict(counts), PUBLISHED_JOINT[assay])
                self.assertEqual(counts["opposite"], PUBLISHED_OPPOSITE[assay])
                self.assertEqual(sum(counts.values()), len(SEEDS) - 1)

    def test_original_split_is_separate_and_cgregfp_hits_are_tied(self):
        for assay, splits in self.changes.items():
            self.assertIn(SPLIT_SEED, splits)
            self.assertEqual(len(splits), len(SEEDS))
        self.assertEqual(sign(self.changes["avGFP"][SPLIT_SEED]["spearman"]), 1)
        self.assertEqual(sign(self.changes["avGFP"][SPLIT_SEED]["hits"]), -1)
        self.assertEqual(self.changes["cgreGFP"][SPLIT_SEED]["hits"], 0)

    def test_marginal_counts_match_the_archived_sensitivity_summary(self):
        for assay, splits in self.changes.items():
            for metric in METRICS:
                repeats = [splits[seed][metric] for seed in SEEDS[1:]]
                summary = self.sensitivity["paired_changes"][assay][metric]["repeats"]
                with self.subTest(assay=assay, metric=metric):
                    self.assertEqual(sum(sign(value) > 0 for value in repeats), summary["higher"])
                    self.assertEqual(sum(sign(value) < 0 for value in repeats), summary["lower"])
                    self.assertEqual(sum(sign(value) == 0 for value in repeats), summary["tied"])

    def test_reconcile_rejects_a_summary_that_disagrees_with_the_rows(self):
        for mutate, message in (
            (lambda s: s.__setitem__("selection_budget", 10), "selection budget"),
            (lambda s: s.__setitem__("original_split_seed", 7), "original split"),
            (lambda s: s.__setitem__("repeated_split_seeds", [1, 2]), "different set of splits"),
            (lambda s: s["paired_changes"]["avGFP"]["hits"].__setitem__("unit", "other"), "unit"),
            (lambda s: s["paired_changes"]["avGFP"]["hits"].__setitem__("original", 0.5), "Original"),
            (lambda s: s["paired_changes"]["avGFP"]["spearman"]["repeats"].__setitem__("higher", 28),
             "Repeat direction counts"),
            (lambda s: s["paired_changes"]["cgreGFP"]["hits"]["repeats"].__setitem__("tied", 1),
             "Repeat direction counts"),
        ):
            sensitivity = json.loads(json.dumps(self.sensitivity))
            mutate(sensitivity)
            with self.subTest(message=message), self.assertRaisesRegex(ValueError, message):
                reconcile(self.changes, sensitivity)

    def test_reconcile_accepts_the_published_summary(self):
        reconcile(self.changes, json.loads(json.dumps(self.sensitivity)))

    def test_rejects_missing_split_seeds_and_malformed_rows(self):
        with self.assertRaisesRegex(ValueError, "Incomplete or unexpected"):
            split_changes([row for row in self.rows if int(row["seed"]) != 100])
        for field, value, message in (
            ("assay", "other", "Incomplete or unexpected"),
            ("fold", "6", "Incomplete or unexpected"),
            ("budget", "10", "Invalid comparison budget"),
            ("test_variants", "4", "Invalid comparison budget"),
            ("pair_spearman", "nan", "Invalid pair_spearman"),
            ("adjusted_hits", "inf", "Invalid adjusted_hits"),
        ):
            rows = [dict(self.rows[0], **{field: value})] + self.rows[1:]
            with self.subTest(field=field), self.assertRaisesRegex(ValueError, message):
                split_changes(rows)
        for field in ("seed", "fold", "pair_hits"):
            rows = [dict(self.rows[0], **{field: ""})] + self.rows[1:]
            with self.subTest(field=field), self.assertRaises(ValueError):
                split_changes(rows)

    def test_rejects_a_dropped_fold(self):
        """A split missing one fold changes its deltas, so the build must refuse it."""
        kept = [row for row in self.rows
                if not (row["assay"] == "cgreGFP" and int(row["seed"]) == 100 and int(row["fold"]) == 1)]
        self.assertEqual(len(kept), len(self.rows) - 1)
        with self.assertRaisesRegex(ValueError, "Incomplete or unexpected assay, split seed and fold"):
            split_changes(kept)

    def test_rejects_a_repeated_fold(self):
        """Relabelling one fold as another leaves the seed present but double-counts a fold."""
        relabelled = [dict(row, fold="2") if (
            row["assay"] == "cgreGFP" and int(row["seed"]) == 100 and int(row["fold"]) == 1
        ) else row for row in self.rows]
        self.assertEqual(len(relabelled), len(self.rows))
        with self.assertRaisesRegex(ValueError, "Duplicate assay, split seed and fold key"):
            split_changes(relabelled)

    def test_rejects_a_changed_test_record_total(self):
        """A fold that keeps its key and a valid size but miscounts records breaks split coverage."""
        target = ("cgreGFP", 100, 1)
        altered = [dict(row, test_variants=str(int(row["test_variants"]) + 1)) if (
            (row["assay"], int(row["seed"]), int(row["fold"])) == target
        ) else row for row in self.rows]
        with self.assertRaisesRegex(ValueError, "Unexpected test coverage for cgreGFP split 100"):
            split_changes(altered)

    def test_unaltered_rows_still_give_the_published_conflict_counts(self):
        """The stricter validation must not change the numbers the page ships."""
        for assay, expected in PUBLISHED_OPPOSITE.items():
            with self.subTest(assay=assay):
                self.assertEqual(joint_counts(self.changes[assay])["opposite"], expected)

    def test_bundle_shape_methods_and_record_counts(self):
        bundle = json.loads(OUTPUT.read_text(encoding="utf-8").split("= ", 1)[1].rstrip().rstrip(";"))
        self.assertEqual(bundle["baseline_method"], BASELINE_METHOD)
        self.assertEqual(bundle["adjusted_method"], ADJUSTED_METHOD)
        self.assertEqual(bundle["original_split_seed"], SPLIT_SEED)
        self.assertEqual(bundle["repeated_split_seeds"], list(SEEDS[1:]))
        self.assertEqual(bundle["metric_units"], dict(METRICS))
        self.assertEqual(set(bundle["assays"]), set(ASSAY_SIZES))
        for assay, panel in bundle["assays"].items():
            with self.subTest(assay=assay):
                self.assertEqual(panel["records"], ASSAY_SIZES[assay])
                self.assertEqual([repeat["seed"] for repeat in panel["repeats"]], list(SEEDS[1:]))
                self.assertEqual(panel["original"], self.changes[assay][SPLIT_SEED])
                for repeat in panel["repeats"]:
                    seed = repeat["seed"]
                    self.assertEqual({key: repeat[key] for key in METRICS}, self.changes[assay][seed])

    def test_checked_in_bundle_is_reproducible(self):
        self.assertEqual(OUTPUT.read_bytes(), build_bundle().encode("utf-8"))
