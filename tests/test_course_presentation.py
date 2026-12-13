"""Standard-library validation tests for the CENG461 presentation and course docs."""

from __future__ import annotations

import csv
import json
from pathlib import Path
import re
import unittest
import xml.etree.ElementTree as ET
import zipfile


ROOT = Path(__file__).resolve().parents[1]
DECK_PATH = ROOT / "docs" / "MutantPilot-CENG461-Presentation.pptx"
OUTLINE_PATH = ROOT / "docs" / "course-presentation-outline.md"
REPORT_PATH = ROOT / "docs" / "course-report.md"
REHEARSAL_PATH = ROOT / "docs" / "course-rehearsal.md"
README_PATH = ROOT / "README.md"

EXPECTED_SLIDES = 12
EXPECTED_FIGURES = (
    ROOT / "results" / "gfp_rank_comparison.png",
    ROOT / "results" / "gfp_rank_vs_recovery.png",
    ROOT / "results" / "gfp_archived_sensitivity.png",
    ROOT / "results" / "gfp_training_size_comparison.png",
)
DEMO_IMAGES = ROOT / "docs" / "images" / "demo"
EXPECTED_GIFS = tuple(DEMO_IMAGES / f"{name}.gif" for name in ("benchmark-metrics", "disagreement-fold2", "history-reveal"))
DEMO_FLOWS = ("benchmark-metrics", "disagreement-fold2", "explorer-sources", "history-reveal")
MAX_GIF_BYTES = int(2.5 * 1024 * 1024)
MAX_DEMO_BYTES = 10 * 1024 * 1024
ERROR_STUDY = ROOT / "results" / "avgfp_error_estimate_splits.json"
ERROR_RECORDS = ROOT / "results" / "avgfp_error_estimate.csv"
PUBLISHED_SCORES = ROOT / "results" / "proteingym_gfp_published_scores.csv"
PREREGISTRATION_COMMIT = "34d3bf4"
DRAWING_NS = {"a": "http://schemas.openxmlformats.org/drawingml/2006/main"}


def extract_xml_text(archive: zipfile.ZipFile, member: str) -> str:
    root = ET.fromstring(archive.read(member))
    parts = [node.text for node in root.findall(".//a:t", DRAWING_NS) if node.text]
    return " ".join(parts)


def github_slug(heading: str) -> str:
    text = heading.strip().lower()
    text = re.sub(r"[`*_~]", "", text)
    text = re.sub(r"[^\w\s-]", "", text)
    text = re.sub(r"\s+", "-", text)
    return text


def heading_slugs(markdown_path: Path) -> set[str]:
    slugs: set[str] = set()
    for line in markdown_path.read_text(encoding="utf-8").splitlines():
        match = re.match(r"^#{1,6}\s+(.+?)\s*$", line)
        if match:
            slugs.add(github_slug(match.group(1)))
    return slugs


class CoursePresentationTests(unittest.TestCase):
    def test_pptx_archive_structure_and_slide_notes(self):
        self.assertTrue(DECK_PATH.is_file(), f"Missing presentation deck: {DECK_PATH}")
        with zipfile.ZipFile(DECK_PATH) as archive:
            names = set(archive.namelist())
            for required in (
                "[Content_Types].xml",
                "ppt/presentation.xml",
                "ppt/_rels/presentation.xml.rels",
            ):
                self.assertIn(required, names)

            slide_files = sorted(
                (n for n in names if re.fullmatch(r"ppt/slides/slide\d+\.xml", n)),
                key=lambda n: int(re.search(r"(\d+)", n).group(1)),
            )
            notes_files = sorted(
                (n for n in names if re.fullmatch(r"ppt/notesSlides/notesSlide\d+\.xml", n)),
                key=lambda n: int(re.search(r"(\d+)", n).group(1)),
            )
            self.assertEqual(len(slide_files), EXPECTED_SLIDES)
            self.assertEqual(len(notes_files), EXPECTED_SLIDES)

            all_slide_text: list[str] = []
            all_note_text: list[str] = []
            for idx, (slide_xml, note_xml) in enumerate(zip(slide_files, notes_files), start=1):
                slide_text = extract_xml_text(archive, slide_xml)
                note_text = extract_xml_text(archive, note_xml)
                self.assertGreater(len(slide_text), 40, f"Slide {idx} text unexpectedly short")
                self.assertGreater(len(note_text), 40, f"Slide {idx} speaker notes missing or short")
                all_slide_text.append(slide_text)
                all_note_text.append(note_text)

            combined = "\n".join(all_slide_text)
            combined_all = "\n".join(all_slide_text + all_note_text)
            for token in (
                "1,084",
                "1,169",
                "2,253",
                "3.110",
                "2.560",
                "2.566",
                "29/30",
                "11/30",
                "22/30",
                "17/30",
                "18/30",
                "10/30",
                "4.005",
                "2.568",
                "589",
                "494",
                "N121S",
                "Sarkisyan",
                "Somermeyer",
                "16c2399",
                "56 Verified",
                "50 Passed",
                "22 Passed",
                "0.279",
                "0.246",
                "34d3bf4",
                "0.103",
                "0.064",
                "Not run",
            ):
                self.assertIn(token, combined, f"Expected verified token missing from deck: {token}")
            self.assertNotIn("0f14a68", combined_all, "Stale revision 0f14a68 still present in deck or notes")
            self.assertNotIn("15c53a2", combined_all, "Stale revision 15c53a2 still present in deck or notes")
            for bad_phrase in (
                "both metrics improved in 22 of 30",
                "both metrics improve in 22 of 30",
                "both improved in 22 of 30",
            ):
                self.assertNotIn(
                    bad_phrase,
                    combined_all.lower(),
                    f"Incorrect cgreGFP joint count wording found in deck or notes: {bad_phrase}",
                )

    def test_embedded_figures_match_checked_in_pngs(self):
        expected_bytes = {path.name: path.read_bytes() for path in EXPECTED_FIGURES}
        with zipfile.ZipFile(DECK_PATH) as archive:
            media_pngs = [
                n for n in archive.namelist()
                if n.startswith("ppt/media/") and n.lower().endswith(".png")
            ]
            self.assertGreaterEqual(len(media_pngs), len(EXPECTED_FIGURES))
            embedded = set()
            for member in media_pngs:
                payload = archive.read(member)
                self.assertTrue(payload.startswith(b"\x89PNG\r\n\x1a\n"), f"Invalid PNG in {member}")
                embedded.add(payload)

        for name, payload in expected_bytes.items():
            self.assertIn(payload, embedded, f"Checked-in figure not embedded in deck: {name}")

    def test_demo_gifs_are_embedded_unchanged_and_within_size_limits(self):
        total = 0
        for name in DEMO_FLOWS:
            gif, poster = DEMO_IMAGES / f"{name}.gif", DEMO_IMAGES / f"{name}.png"
            self.assertTrue(poster.is_file(), f"Missing poster image: {poster.name}")
            payload = gif.read_bytes()
            self.assertTrue(payload.startswith((b"GIF87a", b"GIF89a")), f"Not a GIF: {gif.name}")
            self.assertLessEqual(len(payload), MAX_GIF_BYTES, f"{gif.name} is over the per-GIF limit")
            total += len(payload)
        self.assertLessEqual(total, MAX_DEMO_BYTES, "Demo GIFs exceed the total size limit")
        with zipfile.ZipFile(DECK_PATH) as archive:
            embedded = {archive.read(n) for n in archive.namelist() if n.startswith("ppt/media/") and n.lower().endswith(".gif")}
            notes = " ".join(
                extract_xml_text(archive, n) for n in archive.namelist()
                if re.fullmatch(r"ppt/notesSlides/notesSlide\d+\.xml", n)
            )
        for gif in EXPECTED_GIFS:
            self.assertIn(gif.read_bytes(), embedded, f"Demo GIF not embedded unchanged: {gif.name}")
            self.assertIn(f"docs/images/demo/{gif.stem}.png", notes, f"Fallback image for {gif.name} not named in notes")

    def test_error_study_and_published_numbers_match_results_files(self):
        summary = json.loads(ERROR_STUDY.read_text(encoding="utf-8"))
        primary = summary["primary"]
        report = REPORT_PATH.read_text(encoding="utf-8")
        with zipfile.ZipFile(DECK_PATH) as archive:
            deck = "\n".join(
                extract_xml_text(archive, n) for n in archive.namelist()
                if re.fullmatch(r"ppt/slides/slide\d+\.xml", n)
            )
        for fold in primary["folds"]:
            row = (f"| {fold['fold']} | {fold['n']} | {fold['constant']:.3f} | "
                   f"{fold['spread']:.3f} | {fold['outcome']} |")
            self.assertIn(row, report, f"Report fold row does not match the results file: {row}")
            for value in (f"{fold['constant']:.3f}", f"{fold['spread']:.3f}"):
                self.assertIn(value, deck)
        pooled = (f"{primary['pooled_constant']:.3f}", f"{primary['pooled_spread']:.3f}")
        self.assertIn(f"**{pooled[0]}** | **{pooled[1]}**", report)
        self.assertIn(f"{pooled[0]} → {pooled[1]}", deck)
        counts = primary["counts"]
        self.assertIn(f"**{counts['win']} wins, {counts['tie']} ties, {counts['loss']} losses**", report)
        self.assertTrue(primary["success"], "The report states the pre-registered rule was met")
        with ERROR_RECORDS.open(encoding="utf-8", newline="") as file:
            gaps = [float(r["constant_deviation"]) - float(r["spread_deviation"]) for r in csv.DictReader(file)]
        closer, further = sum(g > 0 for g in gaps), sum(g < 0 for g in gaps)
        sentence = f"closer than the constant for {closer} records and further for {further}"
        self.assertIn(sentence, report)
        self.assertIn(f"closer for {closer} records and further for {further}", deck)
        self.assertIn(PREREGISTRATION_COMMIT, report)
        with PUBLISHED_SCORES.open(encoding="utf-8", newline="") as file:
            published = {row["assay"]: row for row in csv.DictReader(file)}
        for assay in ("avGFP", "cgreGFP"):
            value = published[assay]["value"]
            self.assertIn(value, report)
            self.assertIn(value, deck)
            self.assertIn(f"{int(published[assay]['scored_records']):,}", report)

    def test_outline_headings_match_pptx_slide_titles(self):
        outline = OUTLINE_PATH.read_text(encoding="utf-8")
        outline_titles = re.findall(r"^##\s+\d+\.\s+(.+?)\s*$", outline, flags=re.MULTILINE)
        self.assertEqual(len(outline_titles), EXPECTED_SLIDES)

        with zipfile.ZipFile(DECK_PATH) as archive:
            for idx, title in enumerate(outline_titles, start=1):
                slide_text = extract_xml_text(archive, f"ppt/slides/slide{idx}.xml")
                self.assertIn(
                    title,
                    slide_text,
                    f"Outline slide {idx} title not found in pptx slide {idx}: {title}",
                )

    def test_course_deliverable_relative_links_and_anchors(self):
        deliverables = (README_PATH, REPORT_PATH, OUTLINE_PATH, REHEARSAL_PATH)
        link_pattern = re.compile(r"!?\[[^\]]*\]\(([^)]+)\)")
        for doc in deliverables:
            content = doc.read_text(encoding="utf-8")
            self.assertIn("MutantPilot-CENG461-Presentation.pptx", content, f"Deck not linked in {doc}")
            for raw_target in link_pattern.findall(content):
                target = raw_target.strip().split()[0]
                if target.startswith(("http://", "https://", "mailto:")):
                    continue
                path_part, _, anchor = target.partition("#")
                resolved = (doc.parent / path_part).resolve() if path_part else doc
                self.assertTrue(
                    resolved.exists(),
                    f"Broken relative link in {doc.relative_to(ROOT)}: {raw_target}",
                )
                if anchor and resolved.suffix.lower() == ".md":
                    self.assertIn(
                        anchor,
                        heading_slugs(resolved),
                        f"Broken anchor #{anchor} in {doc.relative_to(ROOT)} -> {resolved.relative_to(ROOT)}",
                    )


if __name__ == "__main__":
    unittest.main()
