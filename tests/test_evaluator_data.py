"""Offline unit tests for scripts/build_evaluator_data.py and tracked evaluator artifacts."""

import csv
import json
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

import build_evaluator_data as evaluator
from reproduce_gfp_baselines import position, position_folds
from reproduce_gfp_rank_comparison import spearman


class EvaluatorDataTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.payload = evaluator.check_offline()

    def test_offline_check_reconciles_tracked_bundle_csv_and_json(self):
        self.assertEqual(self.payload["schema_version"], "1.0")
        self.assertEqual(set(self.payload["assays"].keys()), {"avGFP", "cgreGFP"})
        self.assertEqual(len(self.payload["models"]), 13)

    def test_provenance_sha256_and_archive_metadata_present(self):
        prov = self.payload["provenance"]
        self.assertIn("ProteinGym_v1.3/zero_shot_substitutions_scores.zip", prov["archive_url"])
        self.assertEqual(prov["archive_size_bytes"], 1911045703)
        for assay_id, expected_n, expected_pos in (
            ("avGFP", 1084, 233),
            ("cgreGFP", 1169, 234),
        ):
            member = prov["members"][assay_id]
            self.assertRegex(member["sha256"], r"^[0-9a-f]{64}$")
            self.assertRegex(member["byte_range"], r"^\d+-\d+$")
            self.assertEqual(member["single_substitutions"], expected_n)
            self.assertEqual(member["positions"], expected_pos)

    def test_non_pooling_and_exact_variant_counts(self):
        av = self.payload["assays"]["avGFP"]
        cg = self.payload["assays"]["cgreGFP"]
        self.assertEqual(av["variant_count"], 1084)
        self.assertEqual(av["position_count"], 233)
        self.assertEqual(len(av["variants"]), 1084)
        self.assertEqual(cg["variant_count"], 1169)
        self.assertEqual(cg["position_count"], 234)
        self.assertEqual(len(cg["variants"]), 1169)
        # No pooled key allowed
        self.assertNotIn("pooled", self.payload["assays"])
        self.assertNotIn("combined", self.payload["assays"])
        # Distinct measurement scales verify assays are not mixed
        self.assertLess(av["measured_stats"]["max"], 10.0)
        self.assertGreater(cg["measured_stats"]["max"], 10000.0)

    def test_average_rank_spearman_tie_math(self):
        # Exact manual check with ties: [1, 2, 2, 4] has average ranks [1, 2.5, 2.5, 4]
        obs = [1.0, 2.0, 3.0, 4.0]
        pred_tied = [10.0, 20.0, 20.0, 40.0]
        # Centered ranks: x=[-1.5, -0.5, 0.5, 1.5], y=[-1.5, 0.0, 0.0, 1.5]
        # dot = 4.5, ||x||=sqrt(5), ||y||=sqrt(4.5) => 4.5 / sqrt(22.5) = 3 / sqrt(10)
        expected = 3.0 / (10.0 ** 0.5)
        self.assertAlmostEqual(spearman(obs, pred_tied), expected, places=12)

    def test_flat_score_tie_collapse_detection_unit_and_tracked(self):
        # Synthetic tie block straddling Top-2 and Top-3
        vals = [5.0, 4.0, 4.0, 4.0, 1.0, 1.0]
        audit = evaluator.compute_tie_audit(vals, budgets=(1, 2, 3, 4))
        self.assertEqual(audit["unique_values"], 3)
        self.assertEqual(audit["max_tie_group"], 3)
        self.assertEqual(audit["tied_variants"], 5)
        self.assertEqual(audit["boundary_ties"]["1"], 0)
        self.assertEqual(audit["boundary_ties"]["2"], 3)
        self.assertEqual(audit["boundary_ties"]["3"], 3)
        self.assertEqual(audit["boundary_ties"]["4"], 0)

        # Tracked real-archive tie collapse findings
        av_esmc = self.payload["assays"]["avGFP"]["model_summaries"]["ESMC-600M"]["ties"]
        self.assertGreater(av_esmc["tied_pct"], 95.0)
        self.assertEqual(av_esmc["max_tie_group"], 90)
        cg_evmut = self.payload["assays"]["cgreGFP"]["model_summaries"]["EVmutation"]["ties"]
        self.assertEqual(cg_evmut["max_tie_group"], 93)
        self.assertEqual(cg_evmut["boundary_ties"]["20"], 93)
        self.assertEqual(cg_evmut["boundary_ties"]["50"], 93)
        self.assertEqual(cg_evmut["boundary_ties"]["100"], 93)

    def test_zero_position_overlap_in_all_30_combiner_splits(self):
        records = evaluator.records_from_bundle(self.payload)
        for assay_id in ("avGFP", "cgreGFP"):
            measurements = [(r["mutant"], r["measured_score"]) for r in records[assay_id]]
            split_count = 0
            for seed in evaluator.COMBINER_SEEDS:
                seen_test = set()
                for training, test, _ in position_folds(measurements, seed=seed):
                    tr_pos = {position(m) for m, _ in training}
                    te_pos = {position(m) for m, _ in test}
                    self.assertTrue(tr_pos.isdisjoint(te_pos))
                    self.assertTrue(seen_test.isdisjoint(te_pos))
                    seen_test.update(te_pos)
                    split_count += 1
                self.assertEqual(len(seen_test), evaluator.ASSAY_SPECS[assay_id]["expected_positions"])
            self.assertEqual(split_count, 30)

    def test_combiner_gate_verdict_pass_and_fail_cases(self):
        # PASS case: exceeds min gain, >=70% wins, beats oracle
        verdict, rec, _ = evaluator.evaluate_gate(
            mean_delta=0.03, win_rate_pct=80.0, mean_score=0.65, oracle_mean=0.62, min_gain=0.01
        )
        self.assertEqual(verdict, "PASS")
        self.assertEqual(rec, "Keep")

        # FAIL case 1: insufficient gain
        verdict, rec, reason = evaluator.evaluate_gate(
            mean_delta=0.005, win_rate_pct=85.0, mean_score=0.65, oracle_mean=0.62, min_gain=0.01
        )
        self.assertEqual(verdict, "FAIL")
        self.assertIn("Do not combine", rec)
        self.assertIn("mean delta", reason)

        # FAIL case 2: win rate below 70%
        verdict, _, reason = evaluator.evaluate_gate(
            mean_delta=0.03, win_rate_pct=66.7, mean_score=0.65, oracle_mean=0.62, min_gain=0.01
        )
        self.assertEqual(verdict, "FAIL")
        self.assertIn("win rate", reason)

        # FAIL case 3: does not beat oracle single model
        verdict, _, reason = evaluator.evaluate_gate(
            mean_delta=0.03, win_rate_pct=80.0, mean_score=0.61, oracle_mean=0.62, min_gain=0.01
        )
        self.assertEqual(verdict, "FAIL")
        self.assertIn("oracle", reason)

    def test_tracked_combiner_audit_shows_top20_failures_and_spearman_passes(self):
        audit = json.loads(evaluator.COMBINER_JSON.read_text(encoding="utf-8"))
        self.assertEqual(audit, self.payload["combiner_audit"])
        for assay_id in ("avGFP", "cgreGFP"):
            combiners = audit["assays"][assay_id]["combiners"]
            # Every predeclared combiner fails Top-20 bright hit recovery on both assays
            for cid, cdata in combiners.items():
                self.assertEqual(
                    cdata["metrics"]["hits_top20"]["verdict"],
                    "FAIL",
                    f"Expected {assay_id} {cid} Top-20 to FAIL",
                )
            # Top-2 equal rank average passes Spearman on both assays
            self.assertEqual(combiners["top2_rank_avg"]["metrics"]["spearman"]["verdict"], "PASS")
        # All 5 combiners fail cgreGFP Top-50
        for cid, cdata in audit["assays"]["cgreGFP"]["combiners"].items():
            self.assertEqual(cdata["metrics"]["hits_top50"]["verdict"], "FAIL")

    def test_summary_csv_matches_bundle_and_rejects_drift(self):
        with evaluator.SUMMARY_CSV.open(encoding="utf-8", newline="") as handle:
            rows = list(csv.DictReader(handle))
        self.assertEqual(len(rows), 26)
        by_key = {(r["assay"], r["model_id"]): r for r in rows}
        for assay_id in ("avGFP", "cgreGFP"):
            for mid in evaluator.ALL_MODEL_IDS:
                summary = self.payload["assays"][assay_id]["model_summaries"][mid]
                row = by_key[(assay_id, mid)]
                self.assertAlmostEqual(
                    float(row["single_spearman"]), summary["single_spearman"], places=6
                )
                self.assertAlmostEqual(
                    float(row["hits_top20"]), summary["hits"]["20"], places=4
                )
                self.assertEqual(int(row["max_tie_group"]), summary["ties"]["max_tie_group"])

        # Tampering with a single CSV cell must make check_offline fail
        with tempfile.TemporaryDirectory() as tmp:
            bad_csv = Path(tmp) / "summary.csv"
            bad_csv.write_text(
                evaluator.SUMMARY_CSV.read_text(encoding="utf-8").replace("0.569235", "0.999999", 1),
                encoding="utf-8",
            )
            with self.assertRaises(ValueError):
                evaluator.check_offline(summary_csv=bad_csv)

    def test_landscape_audit_records_missing_leaderboard_models_and_five_reporters(self):
        la = self.payload["landscape_audit"]
        self.assertEqual(la["proteingym_version"], "v1.3")
        self.assertEqual(la["leaderboard_models"], 97)
        self.assertEqual(la["downloadable_v13_models"], 95)
        missing_names = {item["model"] for item in la["missing_from_v13_zip"]}
        self.assertEqual(missing_names, {"AIDO Protein-RAG (16B)", "Protriever"})
        reporter_names = [item["short_name"] for item in la["fluorescent_reporters_in_proteingym"]]
        self.assertEqual(reporter_names, ["avGFP", "cgreGFP", "amacGFP", "ppluGFP2", "CreiLOV"])


if __name__ == "__main__":
    unittest.main()
