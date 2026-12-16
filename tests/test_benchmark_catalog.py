"""Offline regression checks for the published summary catalog."""

import hashlib
import json
import os
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import build_benchmark_catalog as audit


class BenchmarkCatalogTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.raw = audit.EXTRACT.read_bytes()
        cls.catalog = audit.catalog(cls.raw)

    def test_one_audit_per_study_with_stable_citations(self):
        self.assertEqual(self.catalog["schema"], 1)
        self.assertEqual(self.catalog["scope"], "one published assay at a time")
        self.assertEqual(self.catalog["recall_percentile"], 90)
        self.assertNotIn("audit", self.catalog)
        studies = self.catalog["studies"]
        self.assertEqual([(s["anchor"], s["id"], s["records"], s["singles"]) for s in studies], [
            ("T1", "avgfp", 51714, 1084), ("T2", "cgregfp", 24515, 1169),
            ("T3", "hsp82", 4323, 4323), ("T4", "ubiquitin", 1195, 1195),
        ])
        self.assertEqual(len({s["dms_id"] for s in studies}), 4)
        for study in studies:
            self.assertTrue(study["readout"])
            self.assertTrue(study["paper"].startswith("https://doi.org/"))
            self.assertEqual(tuple(m["name"] for m in study["models"]), audit.MODELS)
            self.assertIn("audit", study)

    def test_provenance(self):
        self.assertEqual(self.catalog["extract_sha256"], hashlib.sha256(self.raw).hexdigest())
        self.assertEqual(set(self.catalog["sources"]), {"Spearman", "Top_recall"})
        for metric, source in self.catalog["sources"].items():
            self.assertIn("/" + self.catalog["revision"] + "/", source["url"])
            self.assertIn("/" + metric + "/", source["url"])
            self.assertRegex(source["sha256"], r"^[0-9a-f]{64}$")
        with self.assertRaisesRegex(ValueError, "Checksum mismatch for Spearman"):
            audit.extract_tables({"Spearman": b"wrong upstream version"})

    def test_published_counts_and_named_exceptions(self):
        expected = [(4, 6, 0, 0), (5, 10, 0, 0), (4, 4, 2, 0), (5, 6, 3, 1)]
        for study, (complete, agree, reverse, tied) in zip(self.catalog["studies"], expected):
            result = study["audit"]
            self.assertEqual(result["shared_models"], complete)
            self.assertEqual(result["pairs"], complete * (complete - 1) // 2)
            self.assertEqual((result["agree"], result["reverse"], result["tied"]),
                             (agree, reverse, tied))
            self.assertEqual(len(result["exceptions"]), reverse + tied)
        yeast = self.catalog["studies"][2]
        self.assertIsNone(yeast["models"][-1]["rho"])
        self.assertIsNone(yeast["models"][-1]["recall"])
        self.assertEqual(yeast["audit"]["exceptions"], [
            {"models": ["ESM-1v (ensemble)", "MSA Transformer (ensemble)"], "outcome": "reverse"},
            {"models": ["EVmutation", "PoET (200M)"], "outcome": "reverse"},
        ])

    def test_missing_is_distinct_from_zero_and_ties_count_once(self):
        models = [{"name": name, "rho": rho, "recall": recall} for name, rho, recall in [
            ("a", 0, 0), ("b", 0, 0), ("c", 1, None), ("d", None, 1),
        ]]
        result = audit.compare(models)
        self.assertEqual((result["shared_models"], result["pairs"], result["tied"]), (2, 1, 1))
        self.assertEqual(audit.compare(models[1:])["pairs"], 0)
        self.assertEqual(audit.score("0", 0), 0)
        self.assertIsNone(audit.score("", 0))

    def test_reject_any_unlisted_study_or_alias(self):
        for unknown in [b"unlisted", b"pathogen_test", b"toxin_test"]:
            with self.subTest(unknown=unknown):
                with self.assertRaisesRegex(ValueError, "Unexpected"):
                    audit.catalog(self.raw.replace(b"avgfp,", unknown + b",", 1))
                with self.assertRaisesRegex(ValueError, "identity"):
                    audit.catalog(self.raw.replace(b"GFP_AEQVI_Sarkisyan_2016", unknown, 1))

    def test_malformed_or_modified_extract(self):
        lines = self.raw.splitlines(keepends=True)
        for bad, message in [
            (self.raw.replace(b"Spearman,", b"", 1), "columns"),
            (self.raw + lines[1], "duplicate"),
            (b"".join(lines[:-1]), "Incomplete"),
            (self.raw.replace(b"51714", b"4323", 1), "record count"),
            (self.raw.replace(b"0.103,0.086", b"0.103", 1), "Unexpected"),
            (self.raw.replace(b"0.103", b"NaN", 1), "Invalid"),
            (self.raw.replace(b"0.086", b"-0.1", 1), "Invalid"),
            (self.raw.replace(b"0.103", b"1.1", 1), "Invalid"),
            (self.raw.replace(b"0.103", b"0.104", 1), "Checksum"),
        ]:
            with self.subTest(message=message), self.assertRaisesRegex(ValueError, message):
                audit.catalog(bad)

    def test_manifest_drift_fails_before_either_output_is_written(self):
        for label, change in [
            ("revision", {"revision": "0" * 40}),
            ("unreviewed source", {"sources": {}}),
            ("changed study order", {"studies": self.catalog["studies"][::-1]}),
            ("pooled audit", {"audit": {}}),
        ]:
            with self.subTest(label=label), \
                    patch.object(audit, "catalog", return_value={**self.catalog, **change}), \
                    patch.object(Path, "write_bytes") as write, \
                    patch.object(sys, "argv", ["builder"]):
                with self.assertRaisesRegex(ValueError, "Checksum mismatch for reviewed catalog"):
                    audit.main()
                write.assert_not_called()

    def test_local_files_match_deterministic_build(self):
        first = audit.outputs(self.raw)
        self.assertEqual(first, audit.outputs(self.raw))
        for path, data in first.items():
            self.assertEqual(path.read_bytes(), data)
        self.assertEqual(json.loads(first[audit.CATALOG]), self.catalog)
        self.assertEqual(first[audit.BUNDLE], b"window.AUDIT_CATALOG = " + first[audit.CATALOG][:-1] + b";\n")


class BenchmarkCheckAssetTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name).resolve()
        self.extract = self.root / "source.csv"
        self.catalog = self.root / "catalog.json"
        self.bundle = self.root / "catalog.js"
        for path in (self.extract, self.catalog, self.bundle):
            path.write_bytes(path.name.encode("ascii"))
        paths = patch.multiple(audit, ROOT=self.root, EXTRACT=self.extract,
                               CATALOG=self.catalog, BUNDLE=self.bundle)
        paths.start()
        self.addCleanup(paths.stop)

    def test_check_detects_stale_output_without_writing_or_connecting(self):
        with patch.object(audit, "outputs", return_value={self.catalog: b"expected"}), \
                patch.object(audit, "urlopen") as network, \
                patch.object(Path, "write_bytes") as write, \
                patch.object(sys, "argv", ["builder", "--check"]):
            with self.assertRaisesRegex(ValueError, "Stale"):
                audit.main()
            network.assert_not_called()
            write.assert_not_called()

    def assert_refused_before_reading(self, path):
        with patch.object(Path, "read_bytes") as read, \
                patch.object(audit, "urlopen") as network, \
                patch.object(sys, "argv", ["builder", "--check"]):
            with self.assertRaisesRegex(ValueError, "non-regular benchmark asset: " + path.name):
                audit.main()
            read.assert_not_called()
            network.assert_not_called()

    def test_matching_linked_output_never_passes_check(self):
        with tempfile.TemporaryDirectory() as other:
            copy = Path(other) / self.catalog.name
            copy.write_bytes(self.catalog.read_bytes())
            self.catalog.unlink()
            try:
                self.catalog.symlink_to(copy)
            except OSError as error:
                self.skipTest(f"Creating symlinks is unavailable: {error}")
            self.assert_refused_before_reading(self.catalog)

    def test_missing_extract_is_rejected_before_any_reads(self):
        self.extract.unlink()
        self.assert_refused_before_reading(self.extract)

    @unittest.skipUnless(hasattr(os, "mkfifo"), "named pipes unavailable")
    def test_named_pipe_is_rejected_before_any_reads(self):
        self.bundle.unlink()
        os.mkfifo(self.bundle)
        self.assert_refused_before_reading(self.bundle)


if __name__ == "__main__":
    unittest.main()
