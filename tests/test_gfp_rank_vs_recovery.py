import sys
import unittest
from fractions import Fraction
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))

from evaluate_avgfp_budget import expected_hits, top_weights
from evaluate_avgfp_pair_esm import MeasuredVariant, fit_and_predict, load_folds
from evaluate_avgfp_training_size import evaluate, seed_means, training_count, training_order
from evaluate_gfp_rank_vs_recovery import SEEDS, evaluate_folds, summarize_seed
from reproduce_gfp_baselines import position, position_folds


class GfpRankVsRecoveryTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.archived_folds, cls.archived_pair = load_folds()
        cls.rows = [row for fold in cls.archived_folds.values() for row in fold]

    def test_each_seed_holds_out_whole_positions_and_tests_each_variant_once(self):
        measurements = sorted((row.variant, row.measured) for row in self.rows)
        for seed in SEEDS:
            with self.subTest(seed=seed):
                tested = []
                for training, test, n_positions in position_folds(measurements, seed=seed):
                    test_positions = {position(variant) for variant, _ in test}
                    self.assertEqual(len(test_positions), n_positions)
                    self.assertTrue(test_positions.isdisjoint(
                        position(variant) for variant, _ in training
                    ))
                    tested.extend(test)
                self.assertEqual(sorted(tested), measurements)

    def test_original_avgfp_run_matches_the_archived_benchmark(self):
        summary = summarize_seed(list(evaluate_folds(
            "avGFP", self.rows, 42, (self.archived_folds, self.archived_pair),
        )))
        self.assertAlmostEqual(summary["pair_spearman"], 0.222751, places=6)
        self.assertAlmostEqual(summary["adjusted_spearman"], 0.239187, places=6)
        self.assertAlmostEqual(summary["pair_hits"], 3.110, places=3)
        self.assertAlmostEqual(summary["adjusted_hits"], 3.000, places=3)

    def test_adjustment_uses_training_pairs_and_ignores_test_measurements(self):
        training = [MeasuredVariant("A1C", 1., 0.), MeasuredVariant("A2C", 3., 1.)]
        test = [MeasuredVariant("A3C", 900., 2.), MeasuredVariant("A4D", -900., 10.)]
        adjusted, slope = fit_and_predict(training, test, [2., 2.])
        self.assertEqual(slope, 2.)
        self.assertEqual(adjusted, [5., 2.])
        changed = [row._replace(measured=0.) for row in test]
        self.assertEqual(fit_and_predict(training, changed, [2., 2.]), (adjusted, slope))

    def test_hit_expectation_averages_ties_at_both_cutoffs(self):
        relevance = top_weights([4., 3., 3., 1.], 2)
        self.assertEqual(relevance, [1, Fraction(1, 2), Fraction(1, 2), 0])
        self.assertEqual(expected_hits([9., 9., 1., 0.], relevance, 1), Fraction(3, 4))

    def test_learning_curve_keeps_test_positions_fixed_and_replays_full_data(self):
        folds = self.archived_folds
        order = training_order(folds, 3, 1000)
        test_positions = {position(row.variant) for row in folds[3]}
        self.assertEqual(order, training_order(folds, 3, 1000))
        self.assertNotEqual(order, training_order(folds, 3, 1001))
        self.assertTrue(test_positions.isdisjoint(position(row.variant) for row in order))
        self.assertEqual([training_count(len(order), percent) for percent in (10, 25, 50, 100)],
                         [86, 217, 434, 868])
        results = list(evaluate(folds, self.archived_pair, seeds=(1000, 1001)))
        trials = seed_means(results)
        self.assertEqual(len(results), 35)
        self.assertEqual(trials[100], [3.11])
        for percent in (10, 25, 50):
            self.assertEqual(len(trials[percent]), 2)


if __name__ == "__main__":
    unittest.main()
