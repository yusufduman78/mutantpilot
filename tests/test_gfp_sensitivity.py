import json
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))

from summarize_gfp_sensitivity import (
    COMPARISON_FILE, RESULTS, TRAINING_FILES, build_summary, compare_splits,
    compare_training_sizes, describe, read_csv,
)


class ArchivedSensitivityTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.rows = read_csv(RESULTS / COMPARISON_FILE)
        cls.changes, cls.original = compare_splits(cls.rows)

    def test_uses_fold_size_weights_for_spearman_and_equal_weights_for_hits(self):
        first = next(row for row in self.rows if row["assay"] == "avGFP" and row["seed"] == "42")
        changed = [dict(row) for row in self.rows]
        replacement = changed[self.rows.index(first)]
        replacement["adjusted_spearman"] = str(float(first["adjusted_spearman"]) + 0.25)
        replacement["adjusted_hits"] = str(float(first["adjusted_hits"]) + 1)
        updated, _ = compare_splits(changed)
        self.assertAlmostEqual(
            updated["avGFP"]["spearman"]["original"] - self.changes["avGFP"]["spearman"]["original"],
            0.25 * int(first["test_variants"]) / 1084,
        )
        self.assertAlmostEqual(
            updated["avGFP"]["hits"]["original"] - self.changes["avGFP"]["hits"]["original"],
            1 / 5,
        )

    def test_reconciles_archived_improvement_counts(self):
        for assay, expected in (("avGFP", (29, 11)), ("cgreGFP", (22, 22))):
            for metric, higher in zip(("spearman", "hits"), expected):
                result = self.changes[assay][metric]["repeats"]
                self.assertEqual((result["higher"], result["tied"], result["lower"], result["n"]),
                                 (higher, 0, 30 - higher, 30))

    def test_tolerance_and_quartiles(self):
        values = describe([1, 2 + 1e-13, 3, 4], reference=2)
        self.assertEqual((values["higher"], values["tied"], values["lower"]), (2, 1, 1))
        self.assertAlmostEqual(values["q1"], 1.75)
        self.assertAlmostEqual(values["q3"], 3.25)

    def test_rejects_incomplete_and_duplicate_fold_groups(self):
        for reducer, rows in (
            (compare_splits, self.rows),
            (lambda trials: compare_training_sizes(trials, self.original["avGFP"]),
             read_csv(RESULTS / TRAINING_FILES["avGFP"])),
        ):
            with self.assertRaisesRegex(ValueError, "Incomplete"):
                reducer(rows[:-1])
            with self.assertRaisesRegex(ValueError, "Duplicate"):
                reducer([*rows, rows[0]])

    def test_training_spread_uses_seed_means_and_full_history_has_one_run(self):
        for assay, above_random, expected_mean in (("avGFP", 24, 2.568), ("cgreGFP", 50, 4.005)):
            fractions = compare_training_sizes(
                read_csv(RESULTS / TRAINING_FILES[assay]), self.original[assay]
            )["fractions"]
            self.assertEqual([summary["n"] for summary in fractions.values()], [50, 50, 50, 1])
            self.assertEqual(fractions[25]["higher"], above_random)
            self.assertAlmostEqual(fractions[25]["mean"], expected_mean, places=3)
            self.assertIsNone(fractions[100]["q1"])
            self.assertIsNone(fractions[100]["q3"])

    def test_checked_in_summary_matches_sources(self):
        with (RESULTS / "gfp_archived_sensitivity.json").open(encoding="utf-8") as file:
            archived = json.load(file)
        self.assertEqual(json.loads(json.dumps(build_summary())), archived)


if __name__ == "__main__":
    unittest.main()
