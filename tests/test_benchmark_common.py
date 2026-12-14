"""Unit tests for scripts/benchmark_common.py shared benchmark primitives."""

import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

import benchmark_common as common


class Sha256Tests(unittest.TestCase):
    def test_sha256_hex_known_vector(self):
        # SHA-256 of the empty byte string.
        self.assertEqual(
            common.sha256_hex(b""),
            "e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855",
        )

    def test_verify_sha256_returns_digest_on_match(self):
        data = b"mutantpilot"
        digest = common.sha256_hex(data)
        self.assertEqual(common.verify_sha256(data, digest, label="unit"), digest)

    def test_verify_sha256_raises_on_mismatch(self):
        with self.assertRaises(RuntimeError) as ctx:
            common.verify_sha256(b"abc", "0" * 64, label="sample.csv")
        self.assertIn("SHA-256 mismatch for sample.csv", str(ctx.exception))


class ValidateSpecTests(unittest.TestCase):
    def test_accepts_entry_with_all_required_fields(self):
        spec = {"id": "x", "name": "X", "sha256": "ab" * 32}
        self.assertIs(common.validate_spec(spec, ("id", "name", "sha256")), spec)

    def test_rejects_missing_field(self):
        with self.assertRaises(ValueError):
            common.validate_spec({"id": "x"}, ("id", "name"))

    def test_rejects_empty_field(self):
        with self.assertRaises(ValueError):
            common.validate_spec({"id": "x", "name": "  "}, ("id", "name"))

    def test_rejects_invalid_digest(self):
        for value in ("ab", "z" * 64, 123, None):
            with self.subTest(value=value), self.assertRaises(ValueError):
                common.validate_spec({"sha256": value}, ("sha256",))

    def test_rejects_non_mapping(self):
        with self.assertRaises(ValueError):
            common.validate_spec(["not", "a", "dict"], ("id",))


class ValidateBenignTests(unittest.TestCase):
    def test_accepts_benign_human_transporter(self):
        spec = {
            "id": "S22A1",
            "name": "Oct1 organic cation transporter",
            "species": "Homo sapiens",
            "safety_class": "benign_human",
        }
        self.assertIs(common.validate_benign(spec), spec)

    def test_cytotoxic_substrate_text_is_not_rejected(self):
        # A benign transporter assay whose readout mentions a "cytotoxic
        # substrate" must pass: "cytotoxic" is not the whole word "toxin".
        spec = {
            "id": "S22A1",
            "name": "Oct1 cytotoxic-substrate uptake transporter",
            "species": "Homo sapiens",
            "safety_class": "benign_human",
        }
        self.assertIs(common.validate_benign(spec), spec)

    def test_rejects_unknown_safety_class(self):
        with self.assertRaises(ValueError):
            common.validate_benign({"id": "x", "safety_class": "unknown"})

    def test_rejects_pathogen_token(self):
        with self.assertRaises(ValueError):
            common.validate_benign(
                {
                    "id": "x",
                    "species": "a known human pathogen",
                    "safety_class": "benign_prokaryote",
                }
            )

    def test_rejects_toxin_and_amr_tokens(self):
        for field, text in (
            ("molecule_name", "bacterial toxin"),
            ("name", "antibiotic resistance gene"),
            ("name", "antimicrobial resistance marker"),
        ):
            with self.assertRaises(ValueError):
                common.validate_benign(
                    {"id": "x", field: text, "safety_class": "benign_prokaryote"}
                )


class NonPoolingGuardTests(unittest.TestCase):
    def test_accepts_exact_match_any_order(self):
        self.assertEqual(
            common.assert_assays_separated(["b", "a"], ("a", "b")),
            {"a", "b"},
        )

    def test_rejects_unexpected_assay(self):
        with self.assertRaises(ValueError) as ctx:
            common.assert_assays_separated(["a", "b", "pooled"], ("a", "b"))
        self.assertIn("unexpected", str(ctx.exception))

    def test_rejects_duplicate_assay(self):
        with self.assertRaisesRegex(ValueError, "Duplicate assay"):
            common.assert_assays_separated(["a", "b", "a"], ("a", "b"))

    def test_rejects_missing_assay(self):
        with self.assertRaises(ValueError) as ctx:
            common.assert_assays_separated(["a"], ("a", "b"))
        self.assertIn("missing", str(ctx.exception))


class EvaluatorManifestTests(unittest.TestCase):
    def test_invalid_metadata_is_rejected_before_loading(self):
        import build_evaluator_data as evaluator

        original = evaluator.ASSAY_SPECS
        for field, value in (
            ("id", "cgreGFP"), ("name", []), ("species", 1),
            ("safety_class", "benign_human"), ("member", "other.csv"),
            ("dms_id", "unapproved"), ("sha256", "0" * 64),
            ("range", "90-1"), ("range", "1-2-3"),
            ("range", f"1-{evaluator.PROTEINGYM_V13_SIZE}"),
            ("expected_positions", 0), ("expected_singles", True),
            ("expected_positions", 1085), ("expected_total_rows", 10),
            ("uncompressed_size", "100"),
        ):
            changed = dict(original["avGFP"], **{field: value})
            with self.subTest(field=field, value=value), self.assertRaises(ValueError):
                evaluator.validate_manifest(dict(original, avGFP=changed))

    def test_extra_input_is_rejected_before_summarizing(self):
        import build_evaluator_data as evaluator

        with self.assertRaisesRegex(ValueError, "unexpected"):
            evaluator.build_bundle_payload({"avGFP": [], "cgreGFP": [], "extra": []})


if __name__ == "__main__":
    unittest.main()
