import hashlib
import io
from pathlib import Path
import re
import shutil
import sys
import tempfile
import unittest
from zipfile import ZipFile

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))

from package_audit import ASSETS, PINS, ROOT, STATIC_EVIDENCE_PINS, build_archive


class AuditPackageTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory(prefix="MutantPilot audit ")
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        for name in ASSETS:
            (self.root / name).parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(ROOT / name, self.root / name)

    def test_reproducible_allowlist_and_checksums(self):
        (self.root / "demo/private.txt").write_bytes(b"must not be shipped")
        data = build_archive(self.root)
        self.assertEqual(data, build_archive(ROOT))
        names = {
            "demo/audit.html", "demo/reporter-panel.html", "demo/reporter-source-tables.html",
            "demo/reporter-tape-av-gfp.html", "demo/reporter-combingym-eqfp611.html",
            "demo/styles.css", "demo/audit.css",
            "demo/audit-ui.js", "demo/audit-guide.js", "demo/audit-catalog.js",
            "results/benchmark_extract.csv", "results/benchmark_catalog.json",
            "docs/benchmark-audit-quickstart.md",
            "docs/research/2026-12-14-benchmark-audit-landscape.md",
            "MutantPilot-V2-Ac.html", "START-HERE.txt", "SHA256SUMS",
        }
        with ZipFile(io.BytesIO(data)) as archive:
            self.assertIsNone(archive.testzip())
            self.assertCountEqual(archive.namelist(), ["MutantPilot-Audit/" + name for name in names])
            archive.extractall(self.root / "unpacked")
        bundle = self.root / "unpacked/MutantPilot-Audit"
        lines = (bundle / "SHA256SUMS").read_text(encoding="utf-8").splitlines()
        expected = [
            f"{hashlib.sha256((bundle / name).read_bytes()).hexdigest()}  {name}"
            for name in sorted(names - {"SHA256SUMS"})
        ]
        self.assertEqual(lines, expected)
        entry = (bundle / "MutantPilot-V2-Ac.html").read_text(encoding="utf-8")
        self.assertIn('content="0; url=demo/audit.html"', entry)
        self.assertIn('href="demo/audit.html"', entry)
        for name in [*PINS, *STATIC_EVIDENCE_PINS]:
            self.assertEqual((bundle / name).read_bytes(), (ROOT / name).read_bytes())
        self.assertIn("Audit only", (bundle / "demo/audit.html").read_text(encoding="utf-8"))
        self.assertEqual((self.root / "demo/audit.html").read_bytes(), (ROOT / "demo/audit.html").read_bytes())

    def test_offline_link_preflight_rejects_broken_static_links(self):
        cases = (
            ("docs/benchmark-audit-quickstart.md", b"[Missing](../demo/absent.html)", "target not in"),
            ("docs/benchmark-audit-quickstart.md", b"[Wrong](#absent)", "fragment not found"),
            ("demo/audit.html", b"""<link rel="stylesheet" href="https://example.invalid/style.css">""",
             "not a relative bundled link"),
            ("demo/audit.html", b"""<a href='../../private.txt'>Escape</a>""", "target not in"),
            ("demo/audit.html", b"""<a href='#absent'>Bad skip link</a>""", "fragment not found"),
            ("demo/audit.html", b"""<a href='/%2Fworkspace.html'>Absolute link</a>""", "not a relative bundled link"),
        )
        for name, content, error in cases:
            with self.subTest(content=content):
                path = self.root / name
                original = path.read_bytes()
                try:
                    path.write_bytes(original + b"\n" + content + b"\n")
                    with self.assertRaisesRegex(ValueError, f"Invalid offline link in {name}: .*{error}"):
                        build_archive(self.root)
                finally:
                    path.write_bytes(original)

    def test_changed_provenance_is_rejected_before_packaging(self):
        for name in [*PINS, *STATIC_EVIDENCE_PINS]:
            with self.subTest(name=name):
                path = self.root / name
                path.write_bytes(b"changed")
                with self.assertRaisesRegex(ValueError, "checksum mismatch"):
                    build_archive(self.root)
                shutil.copyfile(ROOT / name, path)

    def test_static_appendix_one_cell_drift_is_rejected_before_packaging(self):
        name = "demo/reporter-source-tables.html"
        fixture = self.root / name
        before = fixture.read_bytes()
        changed, count = re.subn(rb"<td>-?[0-9.]+</td>", b"<td>0.123456</td>", before, count=1)
        self.assertEqual(count, 1)
        self.assertNotEqual(changed, before)
        fixture.write_bytes(changed)
        with self.assertRaisesRegex(ValueError, "Frozen static evidence checksum mismatch"):
            build_archive(self.root)

    def test_eqfp611_literal_zero_drift_is_rejected_before_packaging(self):
        fixture = self.root / "demo/reporter-combingym-eqfp611.html"
        original = fixture.read_bytes()
        changed, count = re.subn(rb"(<td[^>]*>)0(?:\.0+)?(</td>)",
                                 rb"\g<1>Unreported\g<2>", original)
        self.assertEqual(count, 1)
        fixture.write_bytes(changed)
        with self.assertRaisesRegex(ValueError, "Frozen static evidence checksum mismatch"):
            build_archive(self.root)

    def test_eqfp611_ndcg_source_digest_drift_is_rejected_before_packaging(self):
        fixture = self.root / "demo/reporter-combingym-eqfp611.html"
        original = fixture.read_bytes()
        ndcg_digest = b"7bd7f8e68abcbb9cee10a9faa04eb2c362ecac205830051a0e8f93b2c6c43712"
        self.assertIn(ndcg_digest, original)
        fixture.write_bytes(original.replace(ndcg_digest, b"0" * 64, 1))
        with self.assertRaisesRegex(ValueError, "Frozen static evidence checksum mismatch"):
            build_archive(self.root)

    def test_missing_audit_page_is_rejected(self):
        (self.root / "demo/audit.html").unlink()
        with self.assertRaisesRegex(ValueError, "demo/audit.html"):
            build_archive(self.root)

    def test_missing_reporter_panel_is_rejected(self):
        (self.root / "demo/reporter-panel.html").unlink()
        with self.assertRaisesRegex(ValueError, "demo/reporter-panel.html"):
            build_archive(self.root)

    def test_missing_reporter_source_tables_is_rejected(self):
        (self.root / "demo/reporter-source-tables.html").unlink()
        with self.assertRaisesRegex(ValueError, "demo/reporter-source-tables.html"):
            build_archive(self.root)
