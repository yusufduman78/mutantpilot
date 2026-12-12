import sys
import unittest
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))

from build_disagreement_data import (
    OUTPUT, PERCENTILES, PLOT_INPUTS, PREDICTIONS, SHARED, build_bundle, join_rows, read_rows,
)
from reproduce_gfp_rank_comparison import rank_percentiles


class DisagreementDataTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.ranks = read_rows(PLOT_INPUTS)
        cls.features = read_rows(PREDICTIONS)

    def test_join_by_id_and_fold_is_independent_of_order(self):
        joined = join_rows(self.ranks, reversed(self.features))
        self.assertEqual(len(joined), 1084)
        self.assertEqual(joined, join_rows(reversed(self.ranks), self.features))
        by_id = {row["mutant"]: row for row in self.features}
        for mutant, fold, position, *scores in joined:
            source = by_id[mutant]
            self.assertEqual((fold, position), (int(source["fold"]), int(source["position"])))
            for key, value in zip((*SHARED, "ridge", "gradient_boosting", "random_forest"), scores):
                self.assertAlmostEqual(float(source[key]), value, delta=1e-9)

    def test_reject_duplicate_ids_even_across_folds(self):
        for fold in ("1", "2"):
            with self.assertRaisesRegex(ValueError, "Duplicate ID"):
                join_rows(self.ranks + [dict(self.ranks[0], fold=fold)], self.features)
            with self.assertRaisesRegex(ValueError, "Duplicate ID"):
                join_rows(self.ranks, self.features + [dict(self.features[0], fold=fold)])

    def test_reject_missing_records_and_mismatched_folds(self):
        for ranks, features in (
            (self.ranks[1:], self.features),
            (self.ranks, self.features[1:]),
            (self.ranks[:1], [dict(self.features[0], fold="2")]),
        ):
            with self.assertRaisesRegex(ValueError, "Unmatched"):
                join_rows(ranks, features)

    def test_reject_malformed_or_missing_fields_in_both_sources(self):
        for side, source in enumerate((self.ranks[0], self.features[0])):
            for key in source:
                for value in (None, "", "nan", "inf", "invalid"):
                    pair = [self.ranks[:1], self.features[:1]]
                    pair[side] = [{**source, key: value}]
                    with self.subTest(side=side, key=key, value=value), self.assertRaisesRegex(ValueError, key):
                        join_rows(*pair)

    def test_shared_score_tolerance_is_absolute(self):
        for key in SHARED:
            value = float(self.features[0][key])
            for delta in (-2e-9, 2e-9):
                with self.assertRaisesRegex(ValueError, key):
                    join_rows(self.ranks[:1], [{**self.features[0], key: str(value + delta)}])
            join_rows(self.ranks[:1], [{**self.features[0], key: str(value + 5e-10)}])

    def test_archived_percentiles_and_closer_counts(self):
        counts = Counter()
        for fold in range(1, 6):
            group = [row for row in self.ranks if int(row["fold"]) == fold]
            for score, field in zip(SHARED, PERCENTILES):
                self.assertEqual(rank_percentiles([float(row[score]) for row in group]),
                                 [float(row[field]) for row in group])
            for row in group:
                measured, pair, esm = (float(row[key]) for key in PERCENTILES)
                a, b = abs(measured - pair), abs(measured - esm)
                counts["pair" if a + 1e-9 < b else "esm" if b + 1e-9 < a else "tie"] += 1
        self.assertEqual(counts, {"pair": 589, "esm": 494, "tie": 1})

    def test_checked_in_bundle_is_reproducible(self):
        self.assertEqual(OUTPUT.read_bytes(), build_bundle().encode("utf-8"))
