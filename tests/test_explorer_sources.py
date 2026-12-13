import csv
import shutil
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

from build_explorer_sources import (
    FOLDS_FILE, OUTPUT, QUOTES, RANK_GAPS_FILE, ROWS_FILE, build_sources, check_documented_numbers, read_rows,
    check_quotes, count_avgfp_rows, documented_totals, fold_summaries, reconcile, render,
)


def fold_rows(assay, records, positions, training=None, seed="42"):
    return [
        {"assay": assay, "seed": seed, "fold": str(fold), "test_variants": str(count),
         "test_positions": str(position),
         "training_positions": str(training[fold - 1] if training else 234 - position)}
        for fold, (count, position) in enumerate(zip(records, positions), 1)
    ]


class ExplorerSourcesTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name)
        for path in {ROWS_FILE, FOLDS_FILE, RANK_GAPS_FILE, *(path for path, _ in QUOTES.values())}:
            (self.root / path).parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(ROOT / path, self.root / path)

    def tearDown(self):
        self.temp.cleanup()

    def rewrite_csv(self, path, change):
        file = self.root / path
        with file.open(encoding="utf-8", newline="") as handle:
            rows = list(csv.DictReader(handle))
        fields = list(rows[0])
        rows = change(rows)
        with file.open("w", encoding="utf-8", newline="") as handle:
            writer = csv.DictWriter(handle, fields, lineterminator="\n")
            writer.writeheader()
            writer.writerows(rows)

    def test_tracked_bundle_matches_a_fresh_build(self):
        self.assertEqual(OUTPUT.read_text(encoding="utf-8"), render(build_sources()))

    def test_published_totals_match_the_tracked_results(self):
        sources = build_sources(self.root)
        av, cg = sources["assays"]["avGFP"], sources["assays"]["cgreGFP"]
        self.assertEqual((av["documented"]["records"], av["documented"]["positions"]), (1084, 233))
        self.assertEqual(av["documented"]["source_rows"] - av["documented"]["exclusions"][0]["count"], 1084)
        self.assertEqual(av["documented"]["score_range"], [1.298941, 3.649322, 4.113576])
        self.assertEqual([fold["records"] for fold in cg["folds"]], [237, 241, 225, 233, 233])
        self.assertEqual([fold["positions"] for fold in cg["folds"]], [47, 47, 47, 47, 46])
        self.assertEqual(sum(fold["records"] for fold in cg["folds"]), 1169)
        self.assertEqual(sum(fold["positions"] for fold in cg["folds"]), 234)
        self.assertEqual(av["access"], "rows")
        self.assertEqual(cg["access"], "fold_summaries")

    def test_absent_cgregfp_exclusions_stay_absent(self):
        cg = build_sources(self.root)["assays"]["cgreGFP"]
        self.assertNotIn("source_rows", cg["documented"])
        self.assertNotIn("exclusions", cg["documented"])
        source = next(check for check in cg["checks"] if check["id"] == "source")
        self.assertEqual(source["status"], "unavailable")

    def test_every_check_has_a_known_status_and_evidence(self):
        for assay, entry in build_sources(self.root)["assays"].items():
            for check in entry["checks"]:
                with self.subTest(assay=assay, check=check["id"]):
                    self.assertIn(check["status"], {"verified", "documented", "unavailable"})
                    self.assertTrue(check["evidence"])

    def test_missing_documented_sentence_fails_the_build(self):
        path = self.root / QUOTES["avgfp_source_rows"][0]
        path.write_text(path.read_text(encoding="utf-8").replace("51,714", "51,715"), encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "avgfp_source_rows"):
            build_sources(self.root)

    def test_sentences_match_across_line_breaks(self):
        path = self.root / QUOTES["cgregfp_matched"][0]
        path.write_text(path.read_text(encoding="utf-8").replace("All 1,169 IDs", "All\n1,169 IDs"),
                        encoding="utf-8")
        check_quotes(self.root)

    def test_documented_totals_must_appear_in_their_sentences(self):
        documented = documented_totals()
        documented["cgreGFP"]["records"] = 1170
        with self.assertRaisesRegex(ValueError, "cgreGFP records"):
            check_documented_numbers(documented)
        documented = documented_totals()
        documented["avGFP"]["score_range"][0] = 1.3
        with self.assertRaisesRegex(ValueError, "score range"):
            check_documented_numbers(documented)

    def test_dropped_avgfp_row_fails_the_build(self):
        self.rewrite_csv(ROWS_FILE, lambda rows: rows[:-1])
        with self.assertRaisesRegex(ValueError, "avGFP rows"):
            build_sources(self.root)

    def test_inconsistent_cgregfp_fold_total_fails_the_build(self):
        def bump(rows):
            for row in rows:
                if row["assay"] == "cgreGFP" and row["seed"] == "42" and row["fold"] == "2":
                    row["test_variants"] = "240"
            return rows
        self.rewrite_csv(FOLDS_FILE, bump)
        with self.assertRaisesRegex(ValueError, "cgreGFP folds hold 1168 records"):
            build_sources(self.root)

    def test_matched_score_count_is_reconciled(self):
        def change(rows):
            for row in rows:
                if row["assay"] == "cgreGFP":
                    row["matched_variants"] = "1168"
            return rows
        self.rewrite_csv(RANK_GAPS_FILE, change)
        with self.assertRaisesRegex(ValueError, "cgreGFP matched ESM-1v"):
            build_sources(self.root)

    def test_exclusions_must_account_for_the_source_rows(self):
        documented = documented_totals()
        documented["avGFP"]["exclusions"][0]["count"] = 50629
        avgfp = {"records": 1084, "positions": 233, "score_range": documented["avGFP"]["score_range"]}
        folds = fold_rows("cgreGFP", [237, 241, 225, 233, 233], [47, 47, 47, 47, 46])
        with self.assertRaisesRegex(ValueError, "minus exclusions"):
            reconcile(documented, avgfp, fold_summaries(folds, "cgreGFP"), {"avGFP": 1084, "cgreGFP": 1169})

    def test_fold_summaries_reject_missing_repeated_and_uncovered_folds(self):
        rows = fold_rows("cgreGFP", [1, 2, 3, 4, 5], [47, 47, 47, 47, 46])
        with self.assertRaisesRegex(ValueError, "exactly one row"):
            fold_summaries(rows[:-1], "cgreGFP")
        with self.assertRaisesRegex(ValueError, "exactly one row"):
            fold_summaries(rows + rows[:1], "cgreGFP")
        with self.assertRaisesRegex(ValueError, "exactly one row"):
            fold_summaries(fold_rows("cgreGFP", [1] * 5, [47] * 5, seed="100"), "cgreGFP")
        documented = documented_totals()
        avgfp = {"records": 1084, "positions": 233, "score_range": documented["avGFP"]["score_range"]}
        uncovered = fold_rows("cgreGFP", [237, 241, 225, 233, 233], [47, 47, 47, 47, 46],
                              training=[187, 187, 187, 186, 188])
        with self.assertRaisesRegex(ValueError, "fold 4 training"):
            reconcile(documented, avgfp, fold_summaries(uncovered, "cgreGFP"), {"avGFP": 1084, "cgreGFP": 1169})

    def test_one_corrupt_fold_fails_even_when_totals_still_match(self):
        def corrupt(change):
            def apply(rows):
                original = [row for row in rows if row["assay"] == "cgreGFP" and row["seed"] == "42"]
                change({int(row["fold"]): row for row in original})
                return rows
            return apply

        def relabel(folds):
            folds[1]["fold"] = "0"

        def negative_records(folds):
            folds[2]["test_variants"] = str(int(folds[2]["test_variants"]) + int(folds[1]["test_variants"]) + 1)
            folds[1]["test_variants"] = "-1"

        def zero_positions(folds):
            folds[2]["test_positions"] = str(int(folds[2]["test_positions"]) + int(folds[1]["test_positions"]))
            folds[1]["test_positions"] = "0"

        def more_positions_than_records(folds):
            folds[1]["test_variants"], folds[2]["test_variants"] = "40", str(
                int(folds[2]["test_variants"]) + int(folds[1]["test_variants"]) - 40)
            folds[1]["test_positions"], folds[2]["test_positions"] = "57", str(int(folds[2]["test_positions"]) - 10)

        for change, message in (
            (relabel, "exactly one row"),
            (negative_records, "fold 1 has invalid"),
            (zero_positions, "fold 1 has invalid"),
            (more_positions_than_records, "fold 1 has invalid"),
        ):
            with self.subTest(change=change.__name__):
                shutil.copyfile(ROOT / FOLDS_FILE, self.root / FOLDS_FILE)
                self.rewrite_csv(FOLDS_FILE, corrupt(change))
                rows = read_rows(self.root / FOLDS_FILE)
                selected = [row for row in rows if row["assay"] == "cgreGFP" and row["seed"] == "42"]
                self.assertEqual(sum(int(row["test_variants"]) for row in selected), 1169)
                self.assertEqual(sum(int(row["test_positions"]) for row in selected), 234)
                with self.assertRaisesRegex(ValueError, message):
                    build_sources(self.root)

    def test_malformed_avgfp_rows_are_rejected(self):
        row = {"mutant": "K3Q", "fold": "3", "measured_score": "3.1"}
        for bad, message in (
            ({**row, "mutant": "K3Q:A4G"}, "Invalid avGFP variant ID"),
            ({**row, "fold": "6"}, "Unexpected avGFP fold"),
            ({**row, "measured_score": "nan"}, "Non-finite"),
        ):
            with self.subTest(message=message), self.assertRaisesRegex(ValueError, message):
                count_avgfp_rows([bad])
        with self.assertRaisesRegex(ValueError, "Duplicate"):
            count_avgfp_rows([row, row])
        with self.assertRaisesRegex(ValueError, "more than one test fold"):
            count_avgfp_rows([row, {**row, "mutant": "K3A", "fold": "2"}])
        with self.assertRaisesRegex(ValueError, "No avGFP rows"):
            count_avgfp_rows([])


if __name__ == "__main__":
    unittest.main()
