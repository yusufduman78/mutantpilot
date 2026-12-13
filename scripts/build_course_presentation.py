"""Build the editable CENG461 PowerPoint deck for MutantPilot.

Requires ``python-pptx`` and ``Pillow`` (optional presentation-build tools). The tracked
deck was built with python-pptx 1.0.2 and Pillow 13.0.0. The demo GIFs come from
``scripts/record_demo_gifs.cjs`` and are embedded unchanged.
Run from the repository root::

    python3 scripts/build_course_presentation.py
"""

from __future__ import annotations

import argparse
from pathlib import Path
import sys

try:
    from PIL import Image
    from pptx import Presentation
    from pptx.dml.color import RGBColor
    from pptx.enum.shapes import MSO_SHAPE
    from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
    from pptx.util import Inches, Pt
except ImportError as exc:  # pragma: no cover - optional build dependency
    raise SystemExit(
        "Building the PowerPoint deck requires python-pptx and Pillow. "
        "Install them with: python3 -m pip install python-pptx Pillow"
    ) from exc


ROOT = Path(__file__).resolve().parents[1]
DEFAULT_OUTPUT = ROOT / "docs" / "MutantPilot-CENG461-Presentation.pptx"
VERIFIED_REVISION = "16c2399"
DEMO_IMAGES = ROOT / "docs" / "images" / "demo"

# Verification counts at the tested revision, shown on slides 1 and 11.
PYTHON_TESTS = 90
NODE_TESTS = 50
BROWSER_TESTS = 22
BUNDLED_FILES = 56
AUTOMATED_CHECKS = PYTHON_TESTS + NODE_TESTS + BROWSER_TESTS
FONT_FAMILY = "Calibri"

# Visual design tokens (high-contrast academic bioinformatics palette)
NAVY = RGBColor(0x0F, 0x29, 0x42)
NAVY_SOFT = RGBColor(0x1E, 0x3A, 0x5F)
TEAL = RGBColor(0x0D, 0x73, 0x77)
TEAL_LIGHT = RGBColor(0xE6, 0xF4, 0xF4)
AMBER = RGBColor(0xB4, 0x53, 0x09)
AMBER_LIGHT = RGBColor(0xFE, 0xF3, 0xC7)
SLATE_DARK = RGBColor(0x1E, 0x29, 0x3B)
SLATE_BODY = RGBColor(0x33, 0x41, 0x55)
SLATE_MUTED = RGBColor(0x64, 0x74, 0x8B)
BORDER = RGBColor(0xCB, 0xD5, 0xE1)
ROW_ALT = RGBColor(0xF1, 0xF5, 0xF9)
CANVAS = RGBColor(0xF8, 0xFA, 0xFC)
WHITE = RGBColor(0xFF, 0xFF, 0xFF)
SOFT_BLUE = RGBColor(0xE0, 0xF2, 0xFE)

SLIDE_WIDTH = Inches(13.333)
SLIDE_HEIGHT = Inches(7.5)
TOTAL_SLIDES = 12

SLIDE_TITLES = (
    "MutantPilot: Machine Learning-Based Protein Mutation Effect Prediction and Candidate Prioritization",
    "Motivation and Two Measured GFP Panels",
    "Evaluation Protocol: Held-Out Positions and Fixed-Budget Metrics",
    "Held-Out avGFP Baselines and Sequence-Feature Models",
    "Whole-List Ranking vs. Fixed-Budget Recovery Across Both Assays",
    "Sensitivity Across Repeated Splits and Fold 2 Disagreements",
    "Training-History Sensitivity Differs Across the Two Assays",
    "Does Model Disagreement Predict Prediction Error?",
    "What Generalizes and What Was Not Tested",
    "Offline Classroom Workspace and Live Demo Walkthrough",
    "Verification, Reproducibility, and Scope Boundary",
    "Conclusions, Practical Limitations, and Team Contributions",
)


def set_slide_bg(slide, color: RGBColor) -> None:
    fill = slide.background.fill
    fill.solid()
    fill.fore_color.rgb = color


def add_rect(
    slide,
    left: float,
    top: float,
    width: float,
    height: float,
    fill_color: RGBColor,
    line_color: RGBColor | None = None,
    line_pt: float = 0.75,
    rounded: bool = False,
):
    shape_type = MSO_SHAPE.ROUNDED_RECTANGLE if rounded else MSO_SHAPE.RECTANGLE
    shape = slide.shapes.add_shape(
        shape_type, Inches(left), Inches(top), Inches(width), Inches(height)
    )
    if rounded:
        shape.adjustments[0] = 0.04
    shape.fill.solid()
    shape.fill.fore_color.rgb = fill_color
    if line_color is None:
        shape.line.fill.background()
    else:
        shape.line.color.rgb = line_color
        shape.line.width = Pt(line_pt)
    return shape


def add_textbox(
    slide,
    left: float,
    top: float,
    width: float,
    height: float,
    text: str,
    font_size: float = 13,
    bold: bool = False,
    color: RGBColor = SLATE_BODY,
    align: PP_ALIGN = PP_ALIGN.LEFT,
    valign: MSO_ANCHOR = MSO_ANCHOR.TOP,
):
    box = slide.shapes.add_textbox(
        Inches(left), Inches(top), Inches(width), Inches(height)
    )
    tf = box.text_frame
    tf.word_wrap = True
    tf.vertical_anchor = valign
    tf.margin_left = Inches(0.04)
    tf.margin_right = Inches(0.04)
    tf.margin_top = Inches(0.02)
    tf.margin_bottom = Inches(0.02)
    p = tf.paragraphs[0]
    p.alignment = align
    run = p.add_run()
    run.text = text
    run.font.name = FONT_FAMILY
    run.font.size = Pt(font_size)
    run.font.bold = bold
    run.font.color.rgb = color
    return box


def add_bullets(
    slide,
    left: float,
    top: float,
    width: float,
    height: float,
    items: list[tuple[str, str]],
    font_size: float = 12.5,
    space_after: float = 7,
    bullet_color: RGBColor = TEAL,
):
    """Add formatted bullets with bold lead-in phrases."""
    box = slide.shapes.add_textbox(
        Inches(left), Inches(top), Inches(width), Inches(height)
    )
    tf = box.text_frame
    tf.word_wrap = True
    tf.margin_left = Inches(0.06)
    tf.margin_right = Inches(0.06)
    tf.margin_top = Inches(0.04)
    tf.margin_bottom = Inches(0.04)
    for idx, (lead, body) in enumerate(items):
        p = tf.paragraphs[0] if idx == 0 else tf.add_paragraph()
        p.space_after = Pt(space_after)
        p.line_spacing = 1.15

        r_mark = p.add_run()
        r_mark.text = "▸ "
        r_mark.font.name = FONT_FAMILY
        r_mark.font.size = Pt(font_size)
        r_mark.font.bold = True
        r_mark.font.color.rgb = bullet_color

        if lead:
            r_lead = p.add_run()
            r_lead.text = lead + " "
            r_lead.font.name = FONT_FAMILY
            r_lead.font.size = Pt(font_size)
            r_lead.font.bold = True
            r_lead.font.color.rgb = SLATE_DARK

        r_body = p.add_run()
        r_body.text = body
        r_body.font.name = FONT_FAMILY
        r_body.font.size = Pt(font_size)
        r_body.font.bold = False
        r_body.font.color.rgb = SLATE_BODY
    return box


def add_header_and_footer(
    slide,
    slide_num: int,
    kicker: str,
    title: str,
    citation_footer: str,
) -> None:
    set_slide_bg(slide, CANVAS)
    # Top accent bar
    add_rect(slide, 0.0, 0.0, 13.333, 0.08, TEAL)
    # Kicker
    add_textbox(slide, 0.55, 0.22, 9.0, 0.28, kicker.upper(), font_size=10, bold=True, color=TEAL)
    # Slide title
    add_textbox(slide, 0.55, 0.48, 12.2, 0.52, title, font_size=22, bold=True, color=NAVY)
    # Subtle rule
    add_rect(slide, 0.55, 1.05, 12.23, 0.015, BORDER)
    # Footer rule & labels
    add_rect(slide, 0.55, 7.05, 12.23, 0.012, BORDER)
    add_textbox(
        slide,
        0.55,
        7.10,
        10.7,
        0.28,
        f"MutantPilot · CENG461 Bioinformatics · Group 16 · {citation_footer}",
        font_size=9.5,
        color=SLATE_MUTED,
    )
    add_textbox(
        slide,
        11.6,
        7.10,
        1.18,
        0.28,
        f"{slide_num} / {TOTAL_SLIDES}",
        font_size=9.5,
        bold=True,
        color=NAVY,
        align=PP_ALIGN.RIGHT,
    )


def add_table(
    slide,
    left: float,
    top: float,
    width: float,
    height: float,
    headers: list[str],
    rows: list[list[str]],
    col_widths: list[float],
    font_size: float = 11,
    right_align_cols: set[int] | None = None,
    highlight_rows: set[int] | None = None,
):
    right_align_cols = right_align_cols or set()
    highlight_rows = highlight_rows or set()
    shape = slide.shapes.add_table(
        len(rows) + 1, len(headers), Inches(left), Inches(top), Inches(width), Inches(height)
    )
    table = shape.table
    for i, w in enumerate(col_widths):
        table.columns[i].width = Inches(w)

    def style_cell(cell, text: str, bg: RGBColor, fg: RGBColor, bold: bool, align: PP_ALIGN):
        cell.fill.solid()
        cell.fill.fore_color.rgb = bg
        cell.vertical_anchor = MSO_ANCHOR.MIDDLE
        cell.margin_left = Inches(0.08)
        cell.margin_right = Inches(0.08)
        cell.margin_top = Inches(0.04)
        cell.margin_bottom = Inches(0.04)
        tf = cell.text_frame
        tf.word_wrap = True
        p = tf.paragraphs[0]
        p.alignment = align
        run = p.add_run()
        run.text = text
        run.font.name = FONT_FAMILY
        run.font.size = Pt(font_size)
        run.font.bold = bold
        run.font.color.rgb = fg

    for c_idx, head in enumerate(headers):
        align = PP_ALIGN.RIGHT if c_idx in right_align_cols else PP_ALIGN.LEFT
        style_cell(table.cell(0, c_idx), head, NAVY, WHITE, True, align)

    for r_idx, row in enumerate(rows):
        if r_idx in highlight_rows:
            bg = TEAL_LIGHT
        else:
            bg = WHITE if r_idx % 2 == 0 else ROW_ALT
        for c_idx, val in enumerate(row):
            align = PP_ALIGN.RIGHT if c_idx in right_align_cols else PP_ALIGN.LEFT
            is_bold = (r_idx in highlight_rows) and (c_idx == 0 or c_idx in right_align_cols)
            fg = NAVY if r_idx in highlight_rows else SLATE_DARK
            style_cell(table.cell(r_idx + 1, c_idx), val, bg, fg, is_bold, align)

    return shape


def add_picture_card(
    slide,
    image_path: Path,
    left: float,
    top: float,
    width: float,
    height: float,
    caption: str,
) -> None:
    """Place an image inside a crisp white card while preserving aspect ratio."""
    if not image_path.is_file():
        raise FileNotFoundError(f"Required presentation figure not found: {image_path}")
    add_rect(slide, left, top, width, height, WHITE, line_color=BORDER, line_pt=0.85, rounded=True)
    caption_h = 0.42
    pad_x = 0.12
    pad_top = 0.10
    avail_w = width - 2 * pad_x
    avail_h = height - caption_h - pad_top - 0.06

    with Image.open(image_path) as im:
        img_w, img_h = im.size
    ratio = img_w / img_h
    if avail_w / avail_h > ratio:
        pic_h = avail_h
        pic_w = pic_h * ratio
    else:
        pic_w = avail_w
        pic_h = pic_w / ratio

    pic_left = left + pad_x + (avail_w - pic_w) / 2
    pic_top = top + pad_top + (avail_h - pic_h) / 2
    slide.shapes.add_picture(
        str(image_path), Inches(pic_left), Inches(pic_top), width=Inches(pic_w), height=Inches(pic_h)
    )
    add_textbox(
        slide,
        left + 0.12,
        top + height - caption_h,
        width - 0.24,
        caption_h - 0.04,
        caption,
        font_size=9.5,
        color=SLATE_MUTED,
        valign=MSO_ANCHOR.MIDDLE,
    )


def add_gif_card(slide, name: str, left: float, top: float, width: float, height: float, caption: str) -> None:
    """Embed an animated demo GIF unchanged; its final-state PNG is the fallback named in the notes."""
    add_picture_card(slide, DEMO_IMAGES / f"{name}.gif", left, top, width, height, caption)


def set_notes(slide, text: str) -> None:
    notes_slide = slide.notes_slide
    notes_slide.notes_text_frame.text = text.strip()


def add_kpi_card(
    slide,
    left: float,
    top: float,
    width: float,
    height: float,
    label: str,
    value: str,
    detail: str,
    accent: RGBColor = TEAL,
    value_size: float = 22,
    detail_size: float = 10.5,
) -> None:
    add_rect(slide, left, top, width, height, WHITE, line_color=BORDER, line_pt=0.85, rounded=True)
    add_rect(slide, left, top, 0.09, height, accent)
    add_textbox(slide, left + 0.20, top + 0.09, width - 0.28, 0.25, label.upper(), font_size=9.5, bold=True, color=accent)
    add_textbox(slide, left + 0.20, top + 0.34, width - 0.28, 0.42, value, font_size=value_size, bold=True, color=NAVY)
    add_textbox(slide, left + 0.20, top + 0.77, width - 0.28, height - 0.83, detail, font_size=detail_size, color=SLATE_BODY)


def build_presentation(output_path: Path = DEFAULT_OUTPUT) -> Path:
    prs = Presentation()
    prs.slide_width = SLIDE_WIDTH
    prs.slide_height = SLIDE_HEIGHT
    blank_layout = prs.slide_layouts[6]

    # ------------------------------------------------------------------
    # Slide 1: Title Slide
    # ------------------------------------------------------------------
    s1 = prs.slides.add_slide(blank_layout)
    set_slide_bg(s1, NAVY)
    add_rect(s1, 0.0, 0.0, 0.24, 7.5, TEAL)
    add_rect(s1, 0.24, 0.0, 13.093, 0.08, TEAL)
    # Course tag pill
    add_rect(s1, 0.85, 0.85, 4.45, 0.44, NAVY_SOFT, line_color=TEAL, line_pt=1.0, rounded=True)
    add_textbox(
        s1, 0.95, 0.90, 4.25, 0.34,
        "CENG461 BIOINFORMATICS  ·  FALL 2026  ·  GROUP 16",
        font_size=11, bold=True, color=TEAL_LIGHT, valign=MSO_ANCHOR.MIDDLE,
    )
    add_textbox(
        s1, 0.85, 1.55, 11.7, 1.95,
        SLIDE_TITLES[0],
        font_size=34, bold=True, color=WHITE,
    )
    add_textbox(
        s1, 0.85, 3.65, 10.8, 0.78,
        "Retrospective evaluation of whole-list ranking versus fixed-budget candidate recovery across 2,253 measured single substitutions in two GFP reporter assays.",
        font_size=16, color=SOFT_BLUE,
    )
    add_rect(s1, 0.85, 4.68, 11.6, 0.02, TEAL)

    # Authors & verified baseline strip
    add_textbox(
        s1, 0.85, 4.92, 7.5, 0.40,
        "Yusuf Duman  ·  Ahmet Emir Coşkun  ·  İshak Bedir Yorgancı",
        font_size=16, bold=True, color=WHITE,
    )
    add_textbox(
        s1, 0.85, 5.42, 7.8, 0.85,
        f"Source of truth: merged main branch (revision {VERIFIED_REVISION})\nDatasets: Sarkisyan et al. (Nature, 2016) avGFP & Somermeyer et al. (eLife, 2022) cgreGFP",
        font_size=12, color=BORDER,
    )

    # Right summary stat block
    add_rect(s1, 9.15, 4.92, 3.30, 1.75, NAVY_SOFT, line_color=TEAL, line_pt=1.0, rounded=True)
    add_textbox(s1, 9.35, 5.05, 2.95, 0.30, "VERIFIED SCOPE", font_size=10, bold=True, color=TEAL_LIGHT)
    add_textbox(
        s1, 9.35, 5.38, 2.95, 1.18,
        f"2,253 single substitutions\n2 GFP fluorescence panels\n7-page offline demo workspace\n{AUTOMATED_CHECKS} automated verification checks",
        font_size=11.5, color=WHITE,
    )
    set_notes(
        s1,
        "Open with the central problem: when a team can only review a fixed shortlist of protein mutations, "
        "how should we evaluate prediction methods? State clearly that MutantPilot evaluates archived fluorescence "
        "measurements from two GFP assays (1,084 avGFP and 1,169 cgreGFP single substitutions) frozen to verified "
        f"main revision {VERIFIED_REVISION}. Introduce all three Group 16 authors.",
    )

    # ------------------------------------------------------------------
    # Slide 2: Motivation and Two Measured GFP Panels
    # ------------------------------------------------------------------
    s2 = prs.slides.add_slide(blank_layout)
    add_header_and_footer(
        s2, 2, "Problem & Data Provenance", SLIDE_TITLES[1],
        "Sources: Sarkisyan et al. (Nature 2016); Somermeyer et al. (eLife 2022); ProteinGym / ProteinNPT",
    )
    # Motivation banner
    add_rect(s2, 0.55, 1.25, 12.23, 0.92, TEAL_LIGHT, line_color=TEAL, line_pt=0.9, rounded=True)
    add_textbox(
        s2, 0.78, 1.33, 11.8, 0.76,
        "Research Question: On held-out protein positions, do simple assay-trained amino-acid means or sequence-feature models beat published zero-shot ESM-1v scores—and does better overall rank correlation translate into more bright hits within a fixed 25-variant budget?",
        font_size=13.5, bold=True, color=NAVY, valign=MSO_ANCHOR.MIDDLE,
    )

    # Two assay cards side by side
    # Card A: avGFP
    add_rect(s2, 0.55, 2.40, 5.95, 3.35, WHITE, line_color=BORDER, line_pt=1.0, rounded=True)
    add_rect(s2, 0.55, 2.40, 5.95, 0.48, NAVY)
    add_textbox(s2, 0.75, 2.46, 5.55, 0.36, "Primary Panel: avGFP (Aequorea victoria)", font_size=14, bold=True, color=WHITE, valign=MSO_ANCHOR.MIDDLE)
    add_bullets(
        s2, 0.72, 3.00, 5.62, 2.65,
        [
            ("Matched single substitutions:", "1,084 variants across 233 positions (excluded 50,630 multi-substitutions from 51,714 rows)."),
            ("Source & readout:", "Sarkisyan et al. (Nature, 2016) via pinned ProteinGym v0.1 (4a4a77b); DMS_score range 1.30–4.11 (median 3.65)."),
            ("Zero-shot scores:", "1,084 / 1,084 matched to published ESM1v_ensemble by curated mutant ID."),
            ("Use in project:", "Primary baselines, sequence-feature models, local-context ablation, learning curve, and classroom demo."),
        ],
        font_size=12, space_after=6,
    )

    # Card B: cgreGFP
    add_rect(s2, 6.83, 2.40, 5.95, 3.35, WHITE, line_color=BORDER, line_pt=1.0, rounded=True)
    add_rect(s2, 6.83, 2.40, 5.95, 0.48, TEAL)
    add_textbox(s2, 7.03, 2.46, 5.55, 0.36, "Secondary Panel: cgreGFP (Clytia gregaria)", font_size=14, bold=True, color=WHITE, valign=MSO_ANCHOR.MIDDLE)
    add_bullets(
        s2, 7.00, 3.00, 5.62, 2.65,
        [
            ("Matched single substitutions:", "1,169 variants across 234 positions (every record nonblank, unique ID, finite DMS_score)."),
            ("Source & readout:", "Somermeyer et al. (eLife, 2022) via ProteinNPT single-substitution release; distinct fluorescence score scale."),
            ("Zero-shot scores:", "1,169 / 1,169 matched to published ProteinGym v1.1 ESM1v_ensemble scores."),
            ("Use in project:", "Independent second-assay check for rank vs. recovery divergence and partial-history learning curves."),
        ],
        font_size=12, space_after=6,
    )

    # Bottom scope note
    add_rect(s2, 0.55, 5.95, 12.23, 0.90, AMBER_LIGHT, line_color=AMBER, line_pt=0.85, rounded=True)
    add_textbox(
        s2, 0.78, 6.03, 11.8, 0.74,
        "Scope Discipline: Each assay retains its own measurement scale and trains only on its own held-in positions. All 2,253 evaluated records are archived single substitutions; the broader unmerged prototype in PR #8 is kept separate from verified main-branch evidence.",
        font_size=11.5, color=SLATE_DARK, valign=MSO_ANCHOR.MIDDLE,
    )
    set_notes(
        s2,
        "Walk through both panels side by side. Emphasize exact denominators: 1,084 avGFP variants at 233 positions "
        "(after removing 50,630 multi-substitution records from 51,714 rows) and 1,169 cgreGFP variants at 234 positions. "
        "Note that multiple substitutions can occur at the same position, and each panel keeps its own fluorescence scale. "
        "Cite Sarkisyan et al. (Nature, 2016), Somermeyer et al. (eLife, 2022), and docs/decisions/gfp-reporter-assay.md.",
    )

    # ------------------------------------------------------------------
    # Slide 3: Evaluation Protocol
    # ------------------------------------------------------------------
    s3 = prs.slides.add_slide(blank_layout)
    add_header_and_footer(
        s3, 3, "Experimental Design", SLIDE_TITLES[2],
        "Protocol: 5-fold whole-position splits (seed 42 + 30 repeats seeds 100–129); docs/course-report.md",
    )
    # 5-fold visual diagram
    add_rect(s3, 0.55, 1.26, 12.23, 1.72, WHITE, line_color=BORDER, line_pt=0.9, rounded=True)
    add_textbox(
        s3, 0.78, 1.36, 11.8, 0.34,
        "Position-Grouped Five-Fold Cross-Validation (Zero Position Leakage)",
        font_size=14, bold=True, color=NAVY,
    )
    fold_labels = [
        ("Fold 1 · Train", "47 pos · 244 var", False),
        ("Fold 2 · Train", "47 pos · 204 var", False),
        ("Fold 3 · TEST", "47 pos · 216 var", True),
        ("Fold 4 · Train", "46 pos · 205 var", False),
        ("Fold 5 · Train", "46 pos · 215 var", False),
    ]
    for i, (top_txt, sub_txt, is_test) in enumerate(fold_labels):
        x = 0.78 + i * 2.38
        bg = AMBER if is_test else TEAL_LIGHT
        fg = WHITE if is_test else NAVY
        sub_fg = WHITE if is_test else SLATE_BODY
        border_c = AMBER if is_test else TEAL
        add_rect(s3, x, 1.80, 2.22, 0.96, bg, line_color=border_c, line_pt=1.0, rounded=True)
        add_textbox(s3, x + 0.08, 1.88, 2.06, 0.36, top_txt, font_size=12.5, bold=True, color=fg, align=PP_ALIGN.CENTER)
        add_textbox(s3, x + 0.08, 2.26, 2.06, 0.36, sub_txt, font_size=10.5, color=sub_fg, align=PP_ALIGN.CENTER)

    # Two metric cards below
    add_rect(s3, 0.55, 3.20, 5.95, 3.60, WHITE, line_color=BORDER, line_pt=1.0, rounded=True)
    add_rect(s3, 0.55, 3.20, 5.95, 0.44, NAVY)
    add_textbox(s3, 0.75, 3.24, 5.55, 0.36, "Metric 1: Full-List Rank Agreement", font_size=13.5, bold=True, color=WHITE, valign=MSO_ANCHOR.MIDDLE)
    add_bullets(
        s3, 0.72, 3.78, 5.62, 2.85,
        [
            ("Weighted Spearman (ρ):", "Spearman rank correlation computed inside each held-out fold, weighted by fold variant count."),
            ("Tie handling:", "Equal scores receive average ranks inside each test fold."),
            ("What it measures:", "Ordering quality across the entire held-out fold—including dim and intermediate variants far below a shortlist cutoff."),
            ("Diagnostic view:", "Within-fold rank-percentile gap (0–100 scale) shows per-variant disagreement between predictors."),
        ],
        font_size=12, space_after=7,
    )

    add_rect(s3, 6.83, 3.20, 5.95, 3.60, WHITE, line_color=BORDER, line_pt=1.0, rounded=True)
    add_rect(s3, 6.83, 3.20, 5.95, 0.44, TEAL)
    add_textbox(s3, 7.03, 3.24, 5.55, 0.36, "Metric 2: Fixed-Budget Bright-Hit Recovery", font_size=13.5, bold=True, color=WHITE, valign=MSO_ANCHOR.MIDDLE)
    add_bullets(
        s3, 7.00, 3.78, 5.62, 2.85,
        [
            ("Bright hit definition:", "Top 10% brightest measured records in that test fold (bright slots = ceil(fold_size / 10))."),
            ("Budget & aggregation:", "25 selections per fold; mean bright hits gives all five folds equal weight."),
            ("Uniform tie-averaging:", "Benchmark averages uniformly over ties at both the measured brightness cutoff and prediction cutoff."),
            ("Matched random baseline:", "Expected random hits = 25 × bright_slots / fold_size (2.560 avGFP; 2.566 cgreGFP)."),
        ],
        font_size=12, space_after=7,
    )
    set_notes(
        s3,
        "Point to the five fold boxes (avGFP fold sizes shown: 244, 204, 216, 205, 215 variants across 233 positions). "
        "Explain why holding out whole positions prevents leaking site-level effects across train and test. Contrast the two "
        "endpoints: weighted Spearman rewards ordering across the entire fold, whereas fixed-budget recovery only counts "
        "bright variants inside the top 25 selections. Note exact tie-averaging and random expectation formula.",
    )

    # ------------------------------------------------------------------
    # Slide 4: Held-Out avGFP Baselines & Sequence-Feature Models
    # ------------------------------------------------------------------
    s4 = prs.slides.add_slide(blank_layout)
    add_header_and_footer(
        s4, 4, "Primary Assay Results (avGFP)", SLIDE_TITLES[3],
        f"Evidence: results/gfp_rank_plot_inputs.csv, gfp_sequence_feature_predictions.csv, avgfp_context_ablation.csv ({VERIFIED_REVISION})",
    )
    add_table(
        s4, 0.55, 1.24, 6.75, 3.65,
        headers=["Method (avGFP, n = 1,084)", "MAE", "Weighted ρ", "Hits @ 25"],
        rows=[
            ["Overall training mean", "0.3757", "—", "—"],
            ["Original amino acid mean", "0.3641", "—", "—"],
            ["Replacement amino acid mean", "0.3541", "—", "—"],
            ["Amino-acid pair mean", "0.3462", "0.2228", "3.110"],
            ["Published ESM-1v ensemble", "—", "0.0512", "2.800"],
            ["RidgeCV (67 seq. features)", "—", "0.2888", "Not in ablation"],
            ["Gradient boosting (67 seq.)", "—", "0.2829", "Not in ablation"],
            ["Random forest (67 seq.)", "—", "0.3174", "4.000"],
            ["Uniform random expectation", "—", "—", "2.560"],
        ],
        col_widths=[2.95, 1.05, 1.25, 1.50],
        font_size=10.5,
        right_align_cols={1, 2, 3},
        highlight_rows={3, 7},
    )
    # Local context ablation takeaway card under table
    add_rect(s4, 0.55, 5.08, 6.75, 1.78, WHITE, line_color=BORDER, line_pt=0.9, rounded=True)
    add_rect(s4, 0.55, 5.08, 0.09, 1.78, AMBER)
    add_textbox(s4, 0.76, 5.16, 6.40, 0.30, "LOCAL SEQUENCE-CONTEXT ABLATION (62 vs. 67 FEATURES)", font_size=10, bold=True, color=AMBER)
    add_bullets(
        s4, 0.72, 5.46, 6.45, 1.32,
        [
            ("Original split (seed 42):", "RF with 5 local-window features recovered 4.00 hits (ρ 0.3174) vs. 3.60 without context (ρ 0.3351)."),
            ("5 extra splits (seeds 100–104):", "Mean paired change was −0.12 hits on Windows (4.20 vs. 4.32) and 0.00 on independent macOS rerun (range −1.20 to +1.00). No consistent context gain."),
        ],
        font_size=10.5, space_after=4, bullet_color=AMBER,
    )

    add_picture_card(
        s4,
        ROOT / "results" / "gfp_rank_comparison.png",
        left=7.52, top=1.24, width=5.26, height=5.62,
        caption="Within-fold rank percentiles on avGFP (n = 1,084). Pair mean was closer to measured rank on 589 variants vs. 494 for ESM-1v and 1 tie (N121S).",
    )
    set_notes(
        s4,
        "Highlight two takeaways on avGFP (n = 1,084 held-out single substitutions, seed 42): "
        "(1) The simple training-only amino-acid pair mean cuts MAE by 7.9% vs overall mean (0.3462 vs 0.3757) and recovers "
        "3.110 bright hits per fold vs 2.800 for published ESM-1v and 2.560 for random selection. "
        "(2) Sequence-only models (67 features from UniProt P42212) raise Spearman further (Random forest 0.3174, 4.000 hits). "
        "Note the local-context ablation: the +0.40 hit bump on seed 42 did not hold across 5 additional splits (−0.12 Windows, 0.00 macOS rerun). "
        "Caveat: ESM-1v's low Spearman (0.0512) applies to this narrow bright-skewed single-substitution subset, not ESM-1v in general.",
    )

    # ------------------------------------------------------------------
    # Slide 5: Whole-List Ranking vs Fixed-Budget Recovery (Two Assays)
    # ------------------------------------------------------------------
    s5 = prs.slides.add_slide(blank_layout)
    add_header_and_footer(
        s5, 5, "Core Finding · Two Assays", SLIDE_TITLES[4],
        f"Evidence: results/gfp_rank_vs_recovery.csv & docs/research/2026-12-13-metric-direction-conflicts.md (#55 / PR #59, {VERIFIED_REVISION})",
    )
    # Top KPI strip
    add_kpi_card(
        s5, 0.55, 1.20, 3.92, 1.48,
        "avGFP · 30 Repeated Splits (n = 1,084)",
        "18/30 opposite (60%)",
        "Marginal: 29/30 ρ, 11/30 hits. Joint: 11/30 both up, 1/30 both down, 0 tied. Seed 42: +0.0164 ρ, −0.110 hits.",
        accent=AMBER,
        value_size=19,
        detail_size=9.5,
    )
    add_kpi_card(
        s5, 4.70, 1.20, 3.92, 1.48,
        "cgreGFP · 30 Repeated Splits (n = 1,169)",
        "17/30 both up (57%)",
        "Marginal: 22/30 ρ, 22/30 hits. Joint: 10/30 opposite (33%), 3/30 both down (10%), 0 tied. Seed 42: 0.000 tie.",
        accent=TEAL,
        value_size=19,
        detail_size=9.5,
    )
    add_kpi_card(
        s5, 8.85, 1.20, 3.93, 1.48,
        "Original Split (seed 42) & Conflict UI",
        "3.110 / 3.800 hits",
        "Pair mean vs. random (2.560 / 2.566). Joint vs. marginal panels shown live in demo/benchmark.html (PR #59).",
        accent=NAVY,
        value_size=19,
        detail_size=9.5,
    )

    # Left table: original split comparison
    add_table(
        s5, 0.55, 2.84, 4.45, 4.02,
        headers=["Assay & Method (seed 42)", "Weighted ρ", "Hits @ 25"],
        rows=[
            ["avGFP · Pair mean", "0.2228", "3.110"],
            ["avGFP · Pair mean + ESM-1v", "0.2392", "3.000"],
            ["avGFP · Published ESM-1v", "0.0512", "2.800"],
            ["avGFP · Random expectation", "—", "2.560"],
            ["cgreGFP · Pair mean", "0.3969", "3.800"],
            ["cgreGFP · Pair mean + ESM-1v", "0.4010", "3.800"],
            ["cgreGFP · Published ESM-1v", "0.0012", "3.200"],
            ["cgreGFP · Random expectation", "—", "2.566"],
        ],
        col_widths=[2.30, 1.00, 1.15],
        font_size=10,
        right_align_cols={1, 2},
        highlight_rows={1, 5},
    )

    add_picture_card(
        s5,
        ROOT / "results" / "gfp_rank_vs_recovery.png",
        left=5.15, top=2.84, width=4.05, height=4.02,
        caption="Paired changes (Adjusted minus Pair mean) across 30 reshuffled 5-fold position splits (seeds 100–129; seed 42 kept separate).",
    )
    add_gif_card(
        s5, "benchmark-metrics",
        left=9.38, top=2.84, width=3.40, height=4.02,
        caption="Live in Model benchmarks: both metrics, both assays, then Do the two metrics agree?",
    )
    set_notes(
        s5,
        "Walk through the paired-delta scatter plot (results/gfp_rank_vs_recovery.png) and the joint vs. marginal counts "
        "from docs/research/2026-12-13-metric-direction-conflicts.md (#55 / PR #59). Each point is one 5-fold position split "
        "comparing Pair mean + ESM-1v adjustment against the unadjusted Pair mean. On avGFP (n = 1,084), the adjustment raises "
        "weighted Spearman in 29 of 30 repeats (mean +0.0092) and bright hits in 11 of 30 (mean −0.107): jointly 11/30 both "
        "improve, 1/30 both decline, 18/30 (60%) move in opposite directions, and 0 are unchanged (seed 42 kept separate: "
        "+0.0164 Spearman, −0.110 hits, opposite). On cgreGFP (n = 1,169), distinguish marginal from joint counts carefully: "
        "Spearman improved in 22 of 30 splits and bright hits improved in 22 of 30 (mean +0.176 hits), while jointly only "
        "17 of 30 (57%) improved on both metrics together, 3 of 30 (10%) declined on both, and 10 of 30 (33%) moved in "
        "opposite directions, with 0 unchanged (seed 42 kept separate: +0.0041 Spearman, 0.000 hits tie). Mention the "
        "Do the two metrics agree? panel in demo/benchmark.html. Remind the audience that these 30 splits reuse the same "
        "archived variants, measuring split sensitivity rather than independent assays. The animation (docs/images/demo/"
        "benchmark-metrics.gif) shows the same switch in demo/benchmark.html; if it does not play, the final frame is "
        "docs/images/demo/benchmark-metrics.png.",
    )

    # ------------------------------------------------------------------
    # Slide 6: Sensitivity Across Splits & Fold 2 Disagreements
    # ------------------------------------------------------------------
    s6 = prs.slides.add_slide(blank_layout)
    add_header_and_footer(
        s6, 6, "Archived Sensitivity & Error Analysis", SLIDE_TITLES[5],
        f"Evidence: docs/research/gfp-archived-sensitivity.md (#33) & demo/disagreement.html (#34) at {VERIFIED_REVISION}",
    )
    add_picture_card(
        s6,
        ROOT / "results" / "gfp_archived_sensitivity.png",
        left=0.55, top=1.22, width=6.45, height=5.65,
        caption="Four-panel archived sensitivity summary: paired split deltas (30 repeats) and partial training-history spreads (50 draws) for avGFP and cgreGFP.",
    )

    # Right top: Sensitivity quartiles table (#33)
    add_textbox(s6, 7.22, 1.22, 5.56, 0.30, "REPEAT MEDIANS & CENTRAL 50% (Q1–Q3, n = 30 SPLITS)", font_size=10.5, bold=True, color=NAVY)
    add_table(
        s6, 7.22, 1.54, 5.56, 2.30,
        headers=["Assay / Metric", "Median", "Central 50%", "Up / Dn"],
        rows=[
            ["avGFP · Δρ", "+0.0084", "+0.0049 to +0.0121", "29 / 1"],
            ["avGFP · ΔHits@25", "−0.100", "−0.400 to +0.188", "11 / 19"],
            ["cgreGFP · Δρ", "+0.0009", "−0.0003 to +0.0021", "22 / 8"],
            ["cgreGFP · ΔHits@25", "+0.200", "−0.033 to +0.342", "22 / 8"],
        ],
        col_widths=[1.75, 0.96, 1.88, 0.97],
        font_size=10,
        right_align_cols={1, 3},
        highlight_rows={1},
    )

    # Right bottom: the Fold 2 case from Model disagreements (#34), recorded live
    add_gif_card(
        s6, "disagreement-fold2",
        left=7.22, top=4.02, width=5.56, height=2.85,
        caption="Fold 2 (n = 204): Pair mean leads on Spearman (0.2389 vs. 0.0547) and is closer on 117 vs. 87 records, yet ESM-1v recovers 5 bright hits vs. 3.",
    )
    set_notes(
        s6,
        "Use results/gfp_archived_sensitivity.png alongside the quartile table from Issue #33 and the Fold 2 disagreement "
        "case from Issue #34. Highlight that even on cgreGFP where medians are positive, both central 50% intervals cross zero. "
        "Then walk through Fold 2 (n = 204): Pair mean has 4x higher Spearman (0.2389 vs 0.0547) and beats ESM-1v on 117 vs 87 "
        "variants overall, yet ESM-1v places 5 bright hits inside the top 25 versus 3 for Pair mean. Mention the exact 589/494/1 "
        "(N121S) five-fold count verified in demo/disagreement.html. Why it happens: Spearman rewards mid-list ordering, while "
        "fixed-budget hits depend only on which bright variants cross the top-25 cutoff (random expectation 2.574 in Fold 2). "
        "The animation (docs/images/demo/disagreement-fold2.gif) clicks Compare fold 2 shortlists; if it does not play, the "
        "final frame is docs/images/demo/disagreement-fold2.png.",
    )

    # ------------------------------------------------------------------
    # Slide 7: Training-History Sensitivity Across Both Assays
    # ------------------------------------------------------------------
    s7 = prs.slides.add_slide(blank_layout)
    add_header_and_footer(
        s7, 7, "Learning Curves · 50 Subset Draws", SLIDE_TITLES[6],
        f"Evidence: results/avgfp_training_size.csv, cgregfp_training_size.csv & gfp_training_size_comparison.png ({VERIFIED_REVISION})",
    )
    add_picture_card(
        s7,
        ROOT / "results" / "gfp_training_size_comparison.png",
        left=0.55, top=1.24, width=7.10, height=4.42,
        caption="Fixed-budget bright hits at 25 selections across nested training fractions (50 seeds 1000–1049 for 10%/25%/50%; 1 deterministic run for 100%). Vertical bars show full observed range.",
    )
    add_table(
        s7, 7.85, 1.24, 4.93, 3.30,
        headers=["Train %", "avGFP Mean (Win)", "cgreGFP Mean (Win)"],
        rows=[
            ["10% (n=50)", "2.416  (19/50)", "3.803  (46/50)"],
            ["25% (n=50)", "2.568  (24/50)", "4.005  (50/50)"],
            ["50% (n=50)", "2.757  (28/50)", "4.037  (50/50)"],
            ["100% (n=1)", "3.110  (1/1)", "3.800  (1/1)"],
            ["Random", "2.560", "2.566"],
        ],
        col_widths=[1.25, 1.84, 1.84],
        font_size=10.5,
        right_align_cols={1, 2},
        highlight_rows={1},
    )
    # Key contrast callout below right table
    add_rect(s7, 7.85, 4.70, 4.93, 2.16, TEAL_LIGHT, line_color=TEAL, line_pt=0.9, rounded=True)
    add_textbox(s7, 8.03, 4.78, 4.60, 0.28, "SHARP CROSS-ASSAY CONTRAST AT 25% COVERAGE", font_size=10, bold=True, color=TEAL)
    add_bullets(
        s7, 7.98, 5.08, 4.68, 1.72,
        [
            ("avGFP:", "Mean 2.568 (median 2.500, range 1.400–4.247) sits right on random (2.560); only 24/50 draws beat random."),
            ("cgreGFP:", "Mean 4.005 (median 3.835, range 2.567–6.340) beats random (2.566) in 50/50 draws (+1.439 hits)."),
        ],
        font_size=11, space_after=5,
    )
    # Bottom methodological note under chart
    add_rect(s7, 0.55, 5.84, 7.10, 1.02, WHITE, line_color=BORDER, line_pt=0.85, rounded=True)
    add_textbox(
        s7, 0.72, 5.92, 6.76, 0.86,
        "Method Note: Both assays keep their original five held-out test folds fixed and vary only which training measurements are available (nested prefixes per seed). Spreads quantify training-subset sensitivity; full-history (100%) is a single deterministic evaluation with no resampling spread.",
        font_size=10.8, color=SLATE_BODY, valign=MSO_ANCHOR.MIDDLE,
    )
    set_notes(
        s7,
        "Explain the learning-curve comparison (results/gfp_training_size_comparison.png). Both assays use 50 training-subset "
        "seeds (1000–1049) at 10%, 25%, and 50% training coverage and 1 deterministic run at 100%, with budget 25 and fixed "
        "original test folds. At 25% training data, avGFP averages 2.568 bright hits (median 2.500, 24/50 above 2.560 random), "
        "while cgreGFP averages 4.005 (median 3.835, 50/50 above 2.566 random). Conclusion: data-efficiency curves must be "
        "tested per assay rather than assumed universal.",
    )

    # ------------------------------------------------------------------
    # Slide 8: Does Model Disagreement Predict Prediction Error? (#58)
    # ------------------------------------------------------------------
    s8n = prs.slides.add_slide(blank_layout)
    add_header_and_footer(
        s8n, 8, "Pre-Registered Error Study (avGFP)", SLIDE_TITLES[7],
        f"Evidence: results/avgfp_error_estimate_splits.json & docs/research/2026-12-13-avgfp-disagreement-error.md ({VERIFIED_REVISION})",
    )
    add_rect(s8n, 0.55, 1.22, 12.23, 0.80, TEAL_LIGHT, line_color=TEAL, line_pt=0.9, rounded=True)
    add_textbox(
        s8n, 0.78, 1.28, 11.8, 0.68,
        "Question: when RidgeCV, gradient boosting and the random forest disagree about a variant (range of the three predictions), "
        "is the forest likely to be further from the measurement—and does that beat one constant expected error?",
        font_size=12.5, bold=True, color=NAVY, valign=MSO_ANCHOR.MIDDLE,
    )
    add_textbox(s8n, 0.55, 2.18, 6.30, 0.28, "MEAN ABSOLUTE DEVIATION FROM OBSERVED ERROR (LOWER IS BETTER)", font_size=10, bold=True, color=NAVY)
    add_table(
        s8n, 0.55, 2.48, 6.30, 3.10,
        headers=["Outer fold", "Records", "Constant", "Spread estimate", "Outcome"],
        rows=[
            ["1", "244", "0.250", "0.207", "win"],
            ["2", "204", "0.387", "0.355", "win"],
            ["3", "216", "0.259", "0.230", "win"],
            ["4", "205", "0.265", "0.226", "win"],
            ["5", "215", "0.243", "0.224", "win"],
            ["Pooled", "1,084", "0.279", "0.246", "5 / 0 / 0"],
        ],
        col_widths=[1.20, 1.05, 1.20, 1.60, 1.25],
        font_size=10.5,
        right_align_cols={1, 2, 3},
        highlight_rows={5},
    )
    add_textbox(
        s8n, 0.55, 5.70, 6.30, 1.18,
        "Rule met: lower pooled deviation (0.279 → 0.246, about 12%) and wins in all 5 outer folds. "
        "Per record it is an average gain: the spread estimate was closer for 608 records and further for 476.",
        font_size=11, color=SLATE_BODY,
    )
    add_kpi_card(
        s8n, 7.10, 2.18, 5.68, 1.80,
        "Pre-registered before the run",
        "≥ 4 of 5 folds + lower pooled",
        "Commit 34d3bf4. Constant = median inner error. Spread estimate = median regression on the range (QuantileRegressor, quantile 0.5, alpha 0, HiGHS). No p-value.",
        accent=TEAL, value_size=17, detail_size=10,
    )
    add_kpi_card(
        s8n, 7.10, 4.12, 5.68, 1.30,
        "No outer-test leakage",
        "Nested position holdout",
        "Fitted only on inner out-of-fold predictions for outer-training positions; tests check every split.",
        accent=NAVY, value_size=17, detail_size=10,
    )
    add_rect(s8n, 7.10, 5.56, 5.68, 1.32, AMBER_LIGHT, line_color=AMBER, line_pt=0.85, rounded=True)
    add_bullets(
        s8n, 7.22, 5.60, 5.48, 1.26,
        [
            ("Within one panel:", "hypothesis chosen after viewing these records; not independent replication."),
            ("Scale gap:", "inner models train on 3 folds, outer on 4; calibration error was larger in 4 of 5 folds."),
        ],
        font_size=10.2, space_after=3, bullet_color=AMBER,
    )
    set_notes(
        s8n,
        "Motivation: in the archived avGFP predictions, splitting each fold at its median prediction range put 543 records at "
        "mean forest error 0.206 and 541 at 0.482, the same direction in all five folds. Because we saw that pattern first, we "
        "pre-registered a test (commit 34d3bf4) before running it: one constant expected error (the median inner error) against "
        "a median regression on the range, both fitted per outer fold only on inner out-of-fold predictions. The rule needed a "
        "lower pooled mean absolute deviation and wins in at least 4 of 5 folds; it was met, 0.279 to 0.246, 5 of 5 folds. "
        "Example: A226D in fold 1 has a range of 0.303, so the estimate is 0.281; the forest predicted 3.517 against a "
        "measured 3.263, an error of 0.254, while the constant said 0.155. Read 0.281 as a median: about half of records with "
        "that much disagreement miss by more. Limits: one archival panel, hypothesis seen before testing, 3-fold inner versus "
        "4-fold outer training, pinned package versions. Source: docs/research/2026-12-13-avgfp-disagreement-error.md.",
    )

    # ------------------------------------------------------------------
    # Slide 9: What Generalizes and What Was Not Tested (#54)
    # ------------------------------------------------------------------
    s9n = prs.slides.add_slide(blank_layout)
    add_header_and_footer(
        s9n, 9, "Scope of the Evidence", SLIDE_TITLES[8],
        f"Evidence: docs/research/2026-12-13-generalization-evidence.md; ProteinGym (Notin et al., NeurIPS 2023) at 144fe22 ({VERIFIED_REVISION})",
    )
    add_textbox(s9n, 0.55, 1.22, 6.55, 0.28, "WHAT EACH QUESTION WAS VALIDATED ON", font_size=10, bold=True, color=NAVY)
    add_table(
        s9n, 0.55, 1.52, 6.55, 3.55,
        headers=["Question", "Assays", "Repeats (same records)"],
        rows=[
            ["ESM-1v adjustment of the pair mean", "avGFP; cgreGFP", "Seed 42 + 30 splits"],
            ["Sequence-feature models vs. pair mean", "avGFP", "Seed 42 only"],
            ["Local sequence context", "avGFP", "Seed 42 + 5 splits"],
            ["Smaller training history", "avGFP; cgreGFP", "50 draws × 3 fractions"],
            ["Fit on one GFP, rank the other", "—", "Not run"],
        ],
        col_widths=[3.05, 1.55, 1.95],
        font_size=10.5,
        highlight_rows={4},
    )
    add_textbox(
        s9n, 0.55, 5.22, 6.55, 1.62,
        "Every fitted comparison trains and tests on the same protein; cgreGFP repeats the protocol with separate fits. "
        "Sequence-feature models are not evaluated on cgreGFP, and RidgeCV / gradient boosting hit counts are not reported.",
        font_size=11, color=SLATE_BODY,
    )
    add_textbox(s9n, 7.35, 1.22, 5.43, 0.28, "PUBLISHED ZERO-SHOT ESM-1v SPEARMAN, SIDE BY SIDE", font_size=10, bold=True, color=NAVY)
    add_table(
        s9n, 7.35, 1.52, 5.43, 1.55,
        headers=["Assay", "ProteinGym", "This archive"],
        rows=[
            ["avGFP", "0.103", "0.0512"],
            ["cgreGFP", "0.064", "0.0012"],
        ],
        col_widths=[1.83, 1.80, 1.80],
        font_size=11,
        right_align_cols={1, 2},
    )
    add_bullets(
        s9n, 7.35, 3.20, 5.43, 1.80,
        [
            ("Not pooled:", "ProteinGym ranks all 51,714 / 24,515 records in one list, mostly multiple substitutions."),
            ("This archive:", "1,084 / 1,169 single substitutions, ranked within held-out folds weighted by size."),
        ],
        font_size=10.8, space_after=4,
    )
    add_rect(s9n, 7.35, 5.12, 5.43, 1.74, AMBER_LIGHT, line_color=AMBER, line_pt=0.85, rounded=True)
    add_textbox(
        s9n, 7.52, 5.20, 5.10, 1.58,
        "Not shown: that a fitted model transfers to another protein. That needs a new cross-protein fit, "
        "which is out of scope. Both sources agree only that zero-shot ESM-1v ranks these two assays weakly (Spearman below 0.11).",
        font_size=11, color=SLATE_DARK, valign=MSO_ANCHOR.MIDDLE,
    )
    set_notes(
        s9n,
        "Answer the question 'does this generalize?' directly. Every fitted comparison trains and tests on the same protein; "
        "the cgreGFP study is a second within-panel study, not a transfer test, and no model was fitted on one GFP and scored on "
        "the other. The repeats (31 splits for the ESM-1v adjustment, 6 for local context, 50 training draws per fraction) reuse "
        "the same measured records, so they show split sensitivity, not independent replication. For an outside reference, "
        "ProteinGym (Notin et al., NeurIPS 2023, commit 144fe22) reports zero-shot ESM-1v Spearman 0.103 for avGFP and 0.064 "
        "for cgreGFP, beside our 0.0512 and 0.0012; they are not pooled because ProteinGym ranks all 51,714 and 24,515 records "
        "in one list while we rank single substitutions within folds. The full coverage tables are in the Does this result "
        "generalize? section of Model benchmarks.",
    )

    # ------------------------------------------------------------------
    # Slide 10: Offline Classroom Workspace & Live Demo Walkthrough
    # ------------------------------------------------------------------
    s8 = prs.slides.add_slide(blank_layout)
    add_header_and_footer(
        s8, 10, "Live Software Demonstration", SLIDE_TITLES[9],
        "Launch: python3 scripts/launch_workspace.py (Windows: py -3 ...) -> http://127.0.0.1:8000/demo/workspace.html",
    )
    # 4-step workflow boxes across top
    steps = [
        ("STEP 1", "Dataset Explorer", "Check 1,084 avGFP & 1,169 cgreGFP records and Source evidence (keep off-screen pre-prediction)."),
        ("STEP 2", "History Study", "Open fold 1 / fold 2 study, Load scenario, predict overlap, then Reveal measurements."),
        ("STEP 3", "Replay & Library", "Save studies (stale-tab guard, PR #52), export HTML (#35), preview Python studies (PR #51)."),
        ("STEP 4", "Benchmarks & Disagreements", "Open Do the two metrics agree? and Does this result generalize?, then Try fold 2."),
    ]
    for i, (num, heading, desc) in enumerate(steps):
        x = 0.55 + i * 3.12
        add_rect(s8, x, 1.20, 2.92, 1.46, WHITE, line_color=BORDER, line_pt=0.95, rounded=True)
        add_rect(s8, x, 1.20, 2.92, 0.34, TEAL if i % 2 == 0 else NAVY)
        add_textbox(s8, x + 0.10, 1.22, 2.72, 0.30, f"{num}  ·  {heading}", font_size=10.8, bold=True, color=WHITE, valign=MSO_ANCHOR.MIDDLE)
        add_textbox(s8, x + 0.12, 1.60, 2.68, 1.00, desc, font_size=10.2, color=SLATE_BODY)

    # Prepared scenario expected outputs table (bottom left)
    add_textbox(s8, 0.55, 2.78, 6.32, 0.26, "PREPARED CLASSROOM SCENARIOS (EXPECTED OUTCOMES)", font_size=10.2, bold=True, color=NAVY)
    add_table(
        s8, 0.55, 3.06, 6.32, 1.32,
        headers=["Scenario", "Hist A/B", "Shared", "Hits A/B", "Rand."],
        rows=[
            ["Fold 1 · 10 sel.", "84 / 840", "0 of 10", "0 / 1", "1.02"],
            ["Fold 2 · 25 sel.", "88 / 880", "3 of 25", "2 / 3", "2.57"],
        ],
        col_widths=[1.88, 1.15, 1.15, 1.16, 0.98],
        font_size=10.2,
        right_align_cols={1, 2, 3, 4},
        highlight_rows={1},
    )

    # Hardening & fallback card (middle left)
    add_rect(s8, 0.55, 4.50, 6.32, 1.48, WHITE, line_color=TEAL, line_pt=0.95, rounded=True)
    add_rect(s8, 0.55, 4.50, 0.09, 1.48, NAVY)
    add_bullets(
        s8, 0.72, 4.56, 6.08, 1.38,
        [
            ("Offline HTML & Shadow DOM (#35, PR #51):", "Export sealed/revealed handouts; preview standalone Python reports safely via demo/report-preview.js."),
            ("Stale-tab library guard (PR #52):", "study-library.js uses navigator.locks + updatedAt revision checks and Save as copy."),
            ("Single-fold vs. 5-fold:", "Single-fold demo breaks ties by variant ID; 5-fold benchmark tie-averages uniformly."),
        ],
        font_size=9.8, space_after=3,
    )

    # Bottom command strip (left)
    add_rect(s8, 0.55, 6.08, 6.32, 0.84, TEAL_LIGHT, line_color=TEAL, line_pt=0.9, rounded=True)
    add_textbox(s8, 0.72, 6.13, 6.00, 0.24, f"ONE-COMMAND LOCAL LAUNCH (STDLIB ONLY · {BUNDLED_FILES} BUNDLED FILES)", font_size=9.2, bold=True, color=TEAL)
    add_textbox(
        s8, 0.72, 6.37, 6.00, 0.50,
        "macOS/Linux: python3 scripts/launch_workspace.py   (--check)\nWindows:       py -3 scripts/launch_workspace.py   (--check)",
        font_size=10.2, bold=True, color=NAVY,
    )

    # Right: the Fold 2 history study, recorded offline in Chromium
    add_gif_card(
        s8, "history-reveal",
        left=7.05, top=2.78, width=5.73, height=4.14,
        caption="History study, Fold 2 · 25 selections: 3 of 25 shared; after Reveal measurements, 2 vs. 3 bright hits (random 2.57). Recorded offline.",
    )
    set_notes(
        s8,
        f"Run the live walkthrough from demo/workspace.html launched via scripts/launch_workspace.py ({BUNDLED_FILES} bundled files verified via --check). "
        "The interface targets a laptop or projector at 1280 px or wider; phone widths are not supported. "
        "First verify coverage in Dataset explorer before projecting if asking the class to guess. "
        "Click Open fold 1 study (Fold 1 · 10 selections, 84 vs 840 training rows): 0 of 10 choices overlap; Reveal measurements shows 0 vs 1 bright hit (random 1.02). "
        "Then open Fold 2 · 25 selections (88 vs 880 rows): 3 of 25 overlap; reveal shows 2 vs 3 bright hits (random 2.57). "
        "Point out stale-tab overwrite protection with Save as copy in Saved studies (PR #52), Open a generated Python study "
        "Shadow DOM preview on Workspace home (PR #51), and the Do the two metrics agree? conflict panels in Model benchmarks (PR #59). "
        "Explain why single-fold demo shortlists (ID tie-break) differ from 5-fold uniform tie-averaged benchmarks. "
        "If the browser fails, open the pre-exported offline HTML report (Issue #35). The animation on this slide "
        "(docs/images/demo/history-reveal.gif) shows the Fold 2 reveal; if it does not play, the final frame is "
        "docs/images/demo/history-reveal.png.",
    )

    # ------------------------------------------------------------------
    # Slide 11: Verification, Reproducibility & Architecture Scope
    # ------------------------------------------------------------------
    s9 = prs.slides.add_slide(blank_layout)
    add_header_and_footer(
        s9, 11, "Software Quality & Reproducibility", SLIDE_TITLES[10],
        f"Verified baseline: main revision {VERIFIED_REVISION} + GitHub Actions CI (Ubuntu, Windows, Chromium)",
    )
    add_kpi_card(s9, 0.55, 1.24, 2.88, 1.40, "Python Unit Tests", f"{PYTHON_TESTS} Passed", "Data bundles, splits, error study, generalization, launcher & deck checks.", accent=TEAL, value_size=21, detail_size=9.8)
    add_kpi_card(s9, 3.67, 1.24, 2.88, 1.40, "Node.js Logic Tests", f"{NODE_TESTS} Passed", "Study (20), disagreement (6), metric conflict (8), generalization (8), explorer sources (8).", accent=NAVY, value_size=21, detail_size=9.5)
    add_kpi_card(s9, 6.79, 1.24, 2.88, 1.40, "Offline Chromium E2E", f"{BROWSER_TESTS} Passed", "All 7 pages at 1280 px, zero network calls (1 test uses MUTANTPILOT_RESEARCH_PYTHON).", accent=TEAL, value_size=21, detail_size=9.5)
    add_kpi_card(s9, 9.91, 1.24, 2.87, 1.40, "Bundled Assets", f"{BUNDLED_FILES} Verified", "scripts/launch_workspace.py --check verifies every page, dataset & preview asset.", accent=NAVY, value_size=21, detail_size=9.8)

    # Verification table
    add_table(
        s9, 0.55, 2.84, 12.23, 2.75,
        headers=["Verification Layer", "Command", f"What It Proves ({AUTOMATED_CHECKS} Automated Checks Total)"],
        rows=[
            ["Asset & offline integrity", "python scripts/launch_workspace.py --check", f"All {BUNDLED_FILES} workspace HTML/JS/CSS/CSV/doc files present and non-empty at {VERIFIED_REVISION}."],
            ["Headline budget check", "python scripts/evaluate_avgfp_budget.py", "Reproduces 15.550 pair hits (3.110/fold) vs. 12.800 random (2.560/fold) offline."],
            ["Python & deck suite", "python -m unittest discover -s tests -v", f"{PYTHON_TESTS} tests: bundles, split independence, error-study results, launcher & .pptx."],
            ["JavaScript domain tests", "node --test tests/*.cjs", f"{NODE_TESTS} tests: scenarios, stale-tab guard, 589/494/1, conflicts, coverage labels."],
            ["Browser E2E & CI", "MUTANTPILOT_RESEARCH_PYTHON=python npm --prefix tests/browser test", f"{BROWSER_TESTS} Chromium tests (1280 px views, mismatch warning); Ubuntu+Windows CI."],
            ["Error-study rerun", "python scripts/evaluate_avgfp_error_estimate.py --check", "Refits the nested study (about a minute) and matches both result files within 1e-6."],
        ],
        col_widths=[2.25, 4.95, 5.03],
        font_size=9.4,
        highlight_rows={0, 5},
    )

    add_rect(s9, 0.55, 5.78, 12.23, 1.08, WHITE, line_color=BORDER, line_pt=0.9, rounded=True)
    add_rect(s9, 0.55, 5.78, 0.09, 1.08, TEAL)
    add_textbox(
        s9, 0.78, 5.86, 11.85, 0.92,
        "Reproducible Environment & Clean Scope: The browser workspace requires only standard-library Python 3.13 (or 3.9 locally) with zero package installs, and .gitattributes pins LF line endings for reproducible JS/CSV bundles on Windows and Linux. Research scripts verify SHA-256 checksums on pinned inputs with requirements-research.txt. Open prototype PR #8 remains unmerged and outside reported claims.",
        font_size=11.0, color=SLATE_BODY, valign=MSO_ANCHOR.MIDDLE,
    )
    set_notes(
        s9,
        f"Summarize how every number and interactive view is backed by {AUTOMATED_CHECKS} automated offline tests rather than manual spreadsheets. "
        f"Cite the exact counts at main revision {VERIFIED_REVISION} plus this deck update: {PYTHON_TESTS} Python unit tests (data bundles, "
        f"split independence for the error study, generalization and source-evidence checks, stdlib .pptx/link checks), {NODE_TESTS} Node.js "
        f"tests (20 study/library + 6 disagreement + 8 metric-conflict + 8 generalization + 8 explorer sources), {BROWSER_TESTS} offline "
        "Chromium Playwright tests (one enabled by MUTANTPILOT_RESEARCH_PYTHON for the standalone report preview), "
        f"{BUNDLED_FILES} bundled workspace files verified by launch_workspace.py --check, and the error-study rerun with --check. "
        "GitHub Actions CI runs on Ubuntu and Windows. Clarify that PR #8 is an unmerged prototype outside this scope.",
    )

    # ------------------------------------------------------------------
    # Slide 12: Conclusions, Practical Limitations & Team Contributions
    # ------------------------------------------------------------------
    s10 = prs.slides.add_slide(blank_layout)
    add_header_and_footer(
        s10, 12, "Synthesis & Attribution", SLIDE_TITLES[11],
        "Refs: Sarkisyan et al. (Nature 2016); Somermeyer et al. (eLife 2022); Meier et al. / ESM-1v (NeurIPS 2021)",
    )
    # Left top: Conclusions
    add_rect(s10, 0.55, 1.24, 6.00, 2.65, WHITE, line_color=TEAL, line_pt=1.0, rounded=True)
    add_rect(s10, 0.55, 1.24, 6.00, 0.40, TEAL)
    add_textbox(s10, 0.73, 1.28, 5.65, 0.32, "Key Conclusions", font_size=13, bold=True, color=WHITE, valign=MSO_ANCHOR.MIDDLE)
    add_bullets(
        s10, 0.70, 1.72, 5.70, 2.10,
        [
            ("Match metric to budget:", "Whole-list Spearman and fixed-budget bright-hit recovery diverged in 18/30 avGFP (60%) and 10/30 cgreGFP (33%) splits (cgreGFP jointly improved in 17/30, not 22/30)."),
            ("Report sensitivity, not one seed:", "Split reshuffling and partial-history draws reveal wide assay-dependent variation (e.g., 25% coverage in avGFP vs. cgreGFP)."),
            ("Disagreement flags likely errors, inside this panel:", "Prediction spread beat a constant error estimate in 5/5 pre-registered avGFP folds (0.279 → 0.246); not tested on another protein."),
            ("Reproducible, auditable workflow:", f"All findings, figures, and 7 classroom pages run offline with {AUTOMATED_CHECKS} automated checks."),
        ],
        font_size=10, space_after=3,
    )

    # Right top: Practical limitations
    add_rect(s10, 6.78, 1.24, 6.00, 2.65, WHITE, line_color=AMBER, line_pt=1.0, rounded=True)
    add_rect(s10, 6.78, 1.24, 6.00, 0.40, AMBER)
    add_textbox(s10, 6.96, 1.28, 5.65, 0.32, "Practical Scope & Limitations", font_size=13, bold=True, color=WHITE, valign=MSO_ANCHOR.MIDDLE)
    add_bullets(
        s10, 6.92, 1.72, 5.70, 2.10,
        [
            ("Retrospective single substitutions only:", "Scoped strictly to 1,084 avGFP and 1,169 cgreGFP records; 50,630 multi-mutant avGFP rows excluded."),
            ("Repeated splits reuse the same data:", "30 position splits and 50 training draws measure empirical sensitivity, not independent proteins; no model was tested across proteins."),
            ("No prospective lab claims:", "Unquantified ESM-1v pretraining overlap and aggregate point scores; any claim of wet-lab time, cost, or hit-rate savings requires separate prospective experiments."),
        ],
        font_size=10.8, space_after=4, bullet_color=AMBER,
    )

    # Bottom: Team Contributions
    add_rect(s10, 0.55, 4.10, 12.23, 2.75, WHITE, line_color=BORDER, line_pt=0.95, rounded=True)
    add_rect(s10, 0.55, 4.10, 12.23, 0.40, NAVY)
    add_textbox(s10, 0.75, 4.14, 11.80, 0.32, "Team Contributions (CENG461 Group 16 · Based on Merged Pull Requests)", font_size=12.5, bold=True, color=WHITE, valign=MSO_ANCHOR.MIDDLE)
    add_bullets(
        s10, 0.72, 4.58, 11.88, 2.18,
        [
            ("Yusuf Duman:", "Baseline comparisons & data audit (PR #9), CSV scenarios (PR #24), benchmarks view (PR #26), standalone runner (PR #28), workspace shell, library, Chromium harness, sensitivity summary, initial draft & launcher (PRs #38–#43), Shadow DOM report preview (PR #51), stale-tab guard (PR #52), metric-conflict panels (PR #59), explorer source coverage (PR #60), generalization evidence (PR #61), disagreement-error study (PR #63), interface redesign (PR #64)."),
            ("Ahmet Emir Coşkun:", "67-feature sequence modeling harness & pinned research environment (PR #14), plus independent macOS arm64 reproduction of the 30-fold sequence-context ablation (PR #15 review)."),
            ("İshak Bedir Yorgancı:", "Two-assay rank vs. recovery evaluation & context ablation (PR #15), training-size learning curves (PRs #16, #21), assay scope decision (PR #17), offline HTML export (PR #45), dataset explorer (PR #47), disagreement explainer (PR #48), workspace verification & final course deliverables/deck freeze (PRs #49–#50, Issue #37)."),
        ],
        font_size=10, space_after=3,
    )
    set_notes(
        s10,
        "Close with three clear, defensible conclusions and explicit practical limits. Emphasize that MutantPilot evaluates "
        "head-to-head retrospective prioritization on two measured GFP panels; prospective lab performance, time savings, or "
        "cost reductions require separate experimental evidence. Acknowledge all three authors' merged PR contributions and "
        "invite audience questions on position leakage, cutoff tie-breaking, random expectation, and repeated-split sensitivity.",
    )

    output_path.parent.mkdir(parents=True, exist_ok=True)
    prs.save(str(output_path))
    return output_path


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Build the MutantPilot CENG461 PowerPoint deck.")
    parser.add_argument(
        "--output",
        type=Path,
        default=DEFAULT_OUTPUT,
        help="Destination path for the .pptx file (default: docs/MutantPilot-CENG461-Presentation.pptx).",
    )
    args = parser.parse_args(argv)
    out = build_presentation(args.output)
    print(f"Wrote {out} ({TOTAL_SLIDES} slides)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
