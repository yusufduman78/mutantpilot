"""Standard-library validation tests for the CENG461 presentation and course docs."""

from __future__ import annotations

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

EXPECTED_SLIDES = 10
EXPECTED_FIGURES = (
    ROOT / "results" / "gfp_rank_comparison.png",
    ROOT / "results" / "gfp_rank_vs_recovery.png",
    ROOT / "results" / "gfp_archived_sensitivity.png",
    ROOT / "results" / "gfp_training_size_comparison.png",
    ROOT / "docs" / "images" / "workspace-preview.png",
)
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
                "15c53a2",
                "92",
                "48",
                "41",
                "34",
                "17",
            ):
                self.assertIn(token, combined, f"Expected verified token missing from deck: {token}")
            self.assertNotIn("0f14a68", combined_all, "Stale revision 0f14a68 still present in deck or notes")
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
