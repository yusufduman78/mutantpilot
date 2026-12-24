import csv
import json
import re
import shutil
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))

from build_generalization_data import (
    ABLATION_FILE, BENCHMARK_SCRIPT, LITERATURE_FILE, OUTPUT, PREDICTIONS_FILE, RESULTS,
    SENSITIVITY_FILE, build_bundle,
)

ROOT = RESULTS.parent
REPORT = ROOT / "report" / "mutantpilot-report.md"


def load(text):
    return json.loads(text.split("window.GENERALIZATION_DATA = ", 1)[1].rstrip().rstrip(";"))


class GeneralizationBundleTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.bundle = load(build_bundle())

    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.results = Path(self.temp.name) / "results"
        shutil.copytree(RESULTS, self.results)
        self.script = Path(self.temp.name) / "benchmark.js"
        shutil.copyfile(BENCHMARK_SCRIPT, self.script)

    def cell(self, method, assay, metric):
        entry = next(item for item in self.bundle["methods"] if item["name"] == method)
        return entry["cells"][assay][metric]

    def rewrite_csv(self, name, change):
        path = self.results / name
        with path.open(encoding="utf-8", newline="") as file:
            reader = csv.DictReader(file)
            fields, rows = list(reader.fieldnames), list(reader)
        fields, rows = change(fields, rows)
        with path.open("w", encoding="utf-8", newline="") as file:
            writer = csv.DictWriter(file, fieldnames=fields, lineterminator="\n")
            writer.writeheader()
            writer.writerows(rows)

    def build(self):
        return build_bundle(self.results, self.script)

    def test_tracked_bundle_matches_a_fresh_build(self):
        self.assertEqual(OUTPUT.read_text(encoding="utf-8"), build_bundle())

    def test_supported_values_match_the_frozen_course_report(self):
        report = REPORT.read_text(encoding="utf-8")
        rows = {
            ("avGFP", "Pair mean"): ("Amino-acid pair mean", "0.2228", "3.110"),
            ("avGFP", "Pair mean + ESM-1v"): ("Pair mean + ESM-1v", "0.2392", "3.000"),
            ("avGFP", "Published ESM-1v"): ("Published ESM-1v", "0.0512", "2.800"),
            ("cgreGFP", "Pair mean"): ("Amino-acid pair mean", "0.3969", "3.800"),
            ("cgreGFP", "Pair mean + ESM-1v"): ("Pair mean + ESM-1v", "0.4010", "3.800"),
            ("cgreGFP", "Published ESM-1v"): ("Published ESM-1v", "0.0012", "3.200"),
        }
        for (assay, label), (method, rank, hits) in rows.items():
            with self.subTest(assay=assay, method=label):
                self.assertIn(f"| {assay} (`n = {self.bundle['assays'][assay]['records']:,}`) | {label} | "
                              f"{rank} | {hits} |", report)
                self.assertEqual(f"{self.cell(method, assay, 'spearman')['value']:.4f}", rank)
                self.assertEqual(f"{self.cell(method, assay, 'hits')['value']:.3f}", hits)
        for assay, expected in (("avGFP", "2.560"), ("cgreGFP", "2.566")):
            self.assertIn(f"| {assay} (`n = {self.bundle['assays'][assay]['records']:,}`) | Random expectation | — | "
                          f"{expected} |", report)
            self.assertEqual(f"{self.cell('Random choice (expected)', assay, 'hits')['value']:.3f}", expected)
        for method, rank in (("RidgeCV", "0.2888"), ("Gradient boosting", "0.2829")):
            self.assertRegex(report, rf"\| {re.escape(method)} \(67 sequence features\) \| — \| {rank} \| — "
                                     r"\*\(not in ablation table\)\*")
            self.assertEqual(f"{self.cell(method, 'avGFP', 'spearman')['value']:.4f}", rank)
        self.assertIn("| Random forest (67 sequence features) | — | **0.3174** | **4.000** |", report)

    def test_missing_hit_counts_are_explicit(self):
        for method in ("RidgeCV", "Gradient boosting"):
            cell = self.cell(method, "avGFP", "hits")
            self.assertEqual(cell["status"], "not-reported")
            self.assertNotIn("value", cell)
            self.assertIn("Model disagreements", cell["reason"])
            for metric in ("spearman", "hits"):
                self.assertEqual(self.cell(method, "cgreGFP", metric)["status"], "not-evaluated")
        self.assertEqual(self.cell("Random forest", "avGFP", "hits")["source"], f"results/{ABLATION_FILE}")

    def test_missing_method_predictions_fail_the_build(self):
        self.rewrite_csv(PREDICTIONS_FILE, lambda fields, rows: (
            [field for field in fields if field != "ridge"],
            [{key: value for key, value in row.items() if key != "ridge"} for row in rows],
        ))
        with self.assertRaisesRegex(ValueError, "Missing prediction columns: ridge"):
            self.build()

    def test_chart_showing_an_unreported_hit_count_fails_the_build(self):
        text = self.script.read_text(encoding="utf-8")
        self.script.write_text(text.replace('{ name: "RidgeCV", rank: 0.2888 }',
                                            '{ name: "RidgeCV", rank: 0.2888, hits: 0.000 }'), encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "which the archive does not report"):
            self.build()

    def test_chart_value_drift_fails_the_build(self):
        text = self.script.read_text(encoding="utf-8")
        self.script.write_text(text.replace("rank: 0.2392", "rank: 0.2393"), encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "Pair mean \\+ ESM-1v spearman as 0.2393, the archive gives 0.2392"):
            self.build()

    def test_shifted_predictions_no_longer_reproduce_the_comparison(self):
        def shift(fields, rows):
            rows[0]["pair_mean"], rows[1]["pair_mean"] = rows[1]["pair_mean"], rows[0]["pair_mean"]
            return fields, rows
        self.rewrite_csv(PREDICTIONS_FILE, shift)
        with self.assertRaisesRegex(ValueError, "pair_mean column no longer reproduces"):
            self.build()

    def test_edited_sensitivity_summary_fails_the_build(self):
        path = self.results / SENSITIVITY_FILE
        summary = json.loads(path.read_text(encoding="utf-8"))
        summary["paired_changes"]["avGFP"]["hits"]["repeats"]["higher"] = 12
        path.write_text(json.dumps(summary), encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "sensitivity summary differs"):
            self.build()

    def test_missing_ablation_split_fails_the_build(self):
        self.rewrite_csv(ABLATION_FILE, lambda fields, rows: (fields, rows[:-1]))
        with self.assertRaisesRegex(ValueError, "Unexpected split seeds or folds"):
            self.build()

    def test_published_scores_use_an_incompatible_protocol(self):
        literature = self.bundle["literature"]
        self.assertEqual(literature["commit"], "144fe22b07dfaeec2b366f2346203a9838a55b4c")
        for row in literature["rows"]:
            with self.subTest(assay=row["assay"]):
                published, team = row["published"], row["team"]
                self.assertEqual(published["singles"], self.bundle["assays"][row["assay"]]["records"])
                self.assertGreater(published["records"], team["records"])
                self.assertNotEqual(published["protocol"]["record_set"], team["protocol"]["record_set"])
                self.assertNotEqual(published["protocol"]["averaging"], team["protocol"]["averaging"])
                self.assertIn(literature["commit"], published["source"])
        self.assertEqual([round(row["team"]["value"], 4) for row in literature["rows"]], [0.0512, 0.0012])

    def test_published_single_count_mismatch_fails_the_build(self):
        def change(fields, rows):
            rows[0]["single_substitutions"] = "1083"
            rows[0]["multiple_substitutions"] = "50631"
            return fields, rows
        self.rewrite_csv(LITERATURE_FILE, change)
        with self.assertRaisesRegex(ValueError, "ProteinGym lists 1083 avGFP single substitutions"):
            self.build()

    def test_published_row_from_another_source_fails_the_build(self):
        wrong = {
            "dms_id": "GFP_AEQVI_Other_2020",
            "model": "ESM2 (15B)",
            "setting": "supervised",
            "metric": "Kendall",
            "source_file": "benchmarks/DMS_supervised/substitutions/Spearman/"
                           "DMS_substitutions_Spearman_DMS_level_fold_contiguous_5.csv",
        }
        cases = [{field: value} for field, value in wrong.items()] + [wrong]
        for case in cases:
            with self.subTest(fields=sorted(case)):
                shutil.copyfile(RESULTS / LITERATURE_FILE, self.results / LITERATURE_FILE)

                def change(fields, rows, case=case):
                    rows[0].update(case)
                    return fields, rows
                self.rewrite_csv(LITERATURE_FILE, change)
                pattern = "not the pinned zero-shot ESM-1v Spearman: unexpected " + re.escape(
                    ", ".join(field for field in ("setting", "model", "metric", "source_file", "dms_id")
                              if field in case))
                with self.assertRaisesRegex(ValueError, pattern):
                    self.build()

    def test_cgregfp_row_must_name_its_own_assay(self):
        def change(fields, rows):
            rows[1]["dms_id"] = rows[0]["dms_id"]
            return fields, rows
        self.rewrite_csv(LITERATURE_FILE, change)
        with self.assertRaisesRegex(ValueError, "published cgreGFP row .* unexpected dms_id"):
            self.build()

    def test_renamed_or_moved_prediction_record_fails_the_build(self):
        def rename(fields, rows):
            rows[0]["mutant"] = "Z999Z"
            return fields, rows

        def move(fields, rows):
            first = rows[0]["fold"]
            other = next(row for row in rows if row["fold"] != first)
            rows[0]["fold"], other["fold"] = other["fold"], first
            return fields, rows
        for change in (rename, move):
            with self.subTest(change=change.__name__):
                shutil.copyfile(RESULTS / PREDICTIONS_FILE, self.results / PREDICTIONS_FILE)
                self.rewrite_csv(PREDICTIONS_FILE, change)
                with self.assertRaisesRegex(ValueError, "cover different variants or folds"):
                    self.build()

    def test_validation_units_and_repeat_counts(self):
        within = self.bundle["comparisons"]["within"]
        self.assertEqual([row["splits"] for row in within], [31, 31, 1, 6, 1])
        sensitivity = json.loads((RESULTS / SENSITIVITY_FILE).read_text(encoding="utf-8"))
        for row, assay in zip(within[:2], ("avGFP", "cgreGFP")):
            self.assertEqual(row["assays"], [assay])
            self.assertEqual(row["splits"] - 1, sensitivity["paired_changes"][assay]["spearman"]["repeats"]["n"])
        draws = sensitivity["training_size"]["avGFP"]["fractions"]["25"]["n"]
        self.assertIn(f"{draws} training draws", within[4]["repeats"])
        cross = self.bundle["comparisons"]["cross"]
        self.assertEqual([(row["status"], row["splits"], row["sources"]) for row in cross], [("not-run", 0, [])])


if __name__ == "__main__":
    unittest.main()
