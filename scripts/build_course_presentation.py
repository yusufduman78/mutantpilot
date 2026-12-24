"""Build the editable CENG461 PowerPoint deck for MutantPilot.

Requires ``python-pptx`` and ``Pillow`` (optional presentation-build tools).
The demo GIFs come from ``scripts/record_demo_gifs.cjs`` and are embedded
unchanged; the UI screenshot comes from ``docs/images/ui-after/workspace.png``.
Run from the repository root::

    python3 scripts/build_course_presentation.py
"""

from __future__ import annotations

import argparse
from pathlib import Path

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
UI_IMAGES = ROOT / "docs" / "images" / "ui-after"

FONT_FAMILY = "Calibri"

# Visual design tokens (high-contrast academic bioinformatics palette)
NAVY = RGBColor(0x0F, 0x29, 0x42)
NAVY_SOFT = RGBColor(0x19, 0x38, 0x57)
TEAL = RGBColor(0x0D, 0x73, 0x77)
TEAL_LIGHT = RGBColor(0xE6, 0xF4, 0xF4)
TEAL_MID = RGBColor(0xB2, 0xDF, 0xDB)
AMBER = RGBColor(0xB4, 0x53, 0x09)
AMBER_LIGHT = RGBColor(0xFE, 0xF3, 0xC7)
SLATE_DARK = RGBColor(0x1E, 0x29, 0x3B)
SLATE_BODY = RGBColor(0x33, 0x41, 0x55)
SLATE_MUTED = RGBColor(0x64, 0x74, 0x8B)
BORDER = RGBColor(0xCB, 0xD5, 0xE1)
BORDER_SOFT = RGBColor(0xE2, 0xE8, 0xF0)
ROW_ALT = RGBColor(0xF1, 0xF5, 0xF9)
CANVAS = RGBColor(0xF8, 0xFA, 0xFC)
WHITE = RGBColor(0xFF, 0xFF, 0xFF)
SOFT_BLUE = RGBColor(0xE0, 0xF2, 0xFE)

SLIDE_WIDTH = Inches(13.333)
SLIDE_HEIGHT = Inches(7.5)
TOTAL_SLIDES = 12

PROGRESS_SECTIONS = (
    "Problem",
    "Related work",
    "Approach",
    "Product",
    "Results",
)

SLIDE_TITLES = (
    "MutantPilot: Protein Mutation Prioritization Under Fixed Budgets",
    "The Core Problem: Ranking Whole Lists vs. Picking 25",
    "Related Work and Exact Project Scope",
    "Evaluation Design: Held-Out Positions and Two Metrics",
    "Finished Product: Offline Classroom Workspace",
    "Interactive Demo: Sealed History Studies and Live Benchmarks",
    "Held-Out Baselines: Assay Signals Beat Zero-Shot ESM-1v",
    "Core Finding: Better Full-List Ranking Often Loses Bright Hits",
    "Inside the Tradeoff: Split Sensitivity and Fold 2 Inversion",
    "Training-History Sensitivity Depends Strongly on the Assay",
    "Model Disagreement Flags Error — Within One Panel Only",
    "Conclusions, Limitations, and Team Contributions",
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
    radius: float = 0.035,
):
    shape_type = MSO_SHAPE.ROUNDED_RECTANGLE if rounded else MSO_SHAPE.RECTANGLE
    shape = slide.shapes.add_shape(
        shape_type, Inches(left), Inches(top), Inches(width), Inches(height)
    )
    shape.shadow.inherit = False
    if rounded:
        shape.adjustments[0] = radius
    shape.fill.solid()
    shape.fill.fore_color.rgb = fill_color
    if line_color is None:
        shape.line.fill.background()
    else:
        shape.line.color.rgb = line_color
        shape.line.width = Pt(line_pt)
    return shape


def add_arrow_right(
    slide,
    left: float,
    top: float,
    width: float,
    height: float,
    fill_color: RGBColor = TEAL,
):
    shape = slide.shapes.add_shape(
        MSO_SHAPE.RIGHT_ARROW, Inches(left), Inches(top), Inches(width), Inches(height)
    )
    shape.shadow.inherit = False
    shape.fill.solid()
    shape.fill.fore_color.rgb = fill_color
    shape.line.fill.background()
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
    italic: bool = False,
    color: RGBColor = SLATE_BODY,
    align: PP_ALIGN = PP_ALIGN.LEFT,
    valign: MSO_ANCHOR = MSO_ANCHOR.TOP,
    line_spacing: float = 1.15,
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
    for idx, line in enumerate(text.split("\n")):
        p = tf.paragraphs[0] if idx == 0 else tf.add_paragraph()
        p.alignment = align
        p.line_spacing = line_spacing
        run = p.add_run()
        run.text = line
        run.font.name = FONT_FAMILY
        run.font.size = Pt(font_size)
        run.font.bold = bold
        run.font.italic = italic
        run.font.color.rgb = color
    return box


def add_bullets(
    slide,
    left: float,
    top: float,
    width: float,
    height: float,
    items: list[tuple[str, str]],
    font_size: float = 13,
    space_after: float = 8,
    bullet_color: RGBColor = TEAL,
    line_spacing: float = 1.16,
):
    """Add formatted bullets with bold lead-in phrases."""
    box = slide.shapes.add_textbox(
        Inches(left), Inches(top), Inches(width), Inches(height)
    )
    tf = box.text_frame
    tf.word_wrap = True
    tf.margin_left = Inches(0.05)
    tf.margin_right = Inches(0.05)
    tf.margin_top = Inches(0.03)
    tf.margin_bottom = Inches(0.03)
    for idx, (lead, body) in enumerate(items):
        p = tf.paragraphs[0] if idx == 0 else tf.add_paragraph()
        p.space_after = Pt(space_after)
        p.line_spacing = line_spacing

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


def add_progress_marker(slide, active_section: str) -> None:
    """Render a subtle, consistent section progress trail in the top-right header."""
    if active_section not in PROGRESS_SECTIONS:
        raise ValueError(f"Unknown progress section: {active_section}")

    # Compact pill/label strip aligned cleanly to right margin (x = 12.78)
    widths = {
        "Problem": 0.92,
        "Related work": 1.24,
        "Approach": 0.98,
        "Product": 0.88,
        "Results": 0.86,
    }
    sep_w = 0.16
    total_w = sum(widths[s] for s in PROGRESS_SECTIONS) + sep_w * (len(PROGRESS_SECTIONS) - 1)
    cursor_x = 12.78 - total_w
    y = 0.16
    h = 0.28

    for idx, sec in enumerate(PROGRESS_SECTIONS):
        w = widths[sec]
        is_active = sec == active_section
        if is_active:
            add_rect(
                slide,
                cursor_x,
                y,
                w,
                h,
                TEAL_LIGHT,
                line_color=TEAL,
                line_pt=0.85,
                rounded=True,
                radius=0.35,
            )
            add_textbox(
                slide,
                cursor_x,
                y,
                w,
                h,
                sec,
                font_size=9.5,
                bold=True,
                color=TEAL,
                align=PP_ALIGN.CENTER,
                valign=MSO_ANCHOR.MIDDLE,
            )
        else:
            add_textbox(
                slide,
                cursor_x,
                y,
                w,
                h,
                sec,
                font_size=9.5,
                bold=False,
                color=SLATE_MUTED,
                align=PP_ALIGN.CENTER,
                valign=MSO_ANCHOR.MIDDLE,
            )
        cursor_x += w
        if idx < len(PROGRESS_SECTIONS) - 1:
            add_textbox(
                slide,
                cursor_x,
                y,
                sep_w,
                h,
                "·",
                font_size=10,
                bold=True,
                color=BORDER,
                align=PP_ALIGN.CENTER,
                valign=MSO_ANCHOR.MIDDLE,
            )
            cursor_x += sep_w


def add_header_and_footer(
    slide,
    slide_num: int,
    section: str,
    title: str,
    footer_note: str = "",
) -> None:
    set_slide_bg(slide, CANVAS)
    # Top accent bar
    add_rect(slide, 0.0, 0.0, 13.333, 0.065, TEAL)
    # Section kicker (left) + progress marker trail (right)
    add_textbox(
        slide,
        0.55,
        0.18,
        5.5,
        0.26,
        section.upper(),
        font_size=9.5,
        bold=True,
        color=TEAL,
        valign=MSO_ANCHOR.MIDDLE,
    )
    add_progress_marker(slide, section)

    # Slide title
    add_textbox(
        slide,
        0.55,
        0.48,
        12.23,
        0.54,
        title,
        font_size=23,
        bold=True,
        color=NAVY,
        valign=MSO_ANCHOR.MIDDLE,
    )
    # Subtle rule
    add_rect(slide, 0.55, 1.07, 12.23, 0.014, BORDER)

    # Footer rule & labels
    add_rect(slide, 0.55, 7.03, 12.23, 0.012, BORDER)
    footer_left = "MutantPilot · CENG461 Bioinformatics · Group 16"
    if footer_note:
        footer_left = f"{footer_left} · {footer_note}"
    add_textbox(
        slide,
        0.55,
        7.08,
        10.8,
        0.28,
        footer_left,
        font_size=9.5,
        color=SLATE_MUTED,
        valign=MSO_ANCHOR.MIDDLE,
    )
    add_textbox(
        slide,
        11.65,
        7.08,
        1.13,
        0.28,
        f"{slide_num} / {TOTAL_SLIDES}",
        font_size=9.5,
        bold=True,
        color=NAVY,
        align=PP_ALIGN.RIGHT,
        valign=MSO_ANCHOR.MIDDLE,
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
    font_size: float = 11.5,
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
        cell.margin_left = Inches(0.09)
        cell.margin_right = Inches(0.09)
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
    caption: str = "",
    caption_h: float = 0.44,
    pad: float = 0.10,
) -> None:
    """Place an image inside a crisp white card while preserving aspect ratio."""
    if not image_path.is_file():
        raise FileNotFoundError(f"Required presentation figure not found: {image_path}")
    add_rect(slide, left, top, width, height, WHITE, line_color=BORDER, line_pt=0.85, rounded=True, radius=0.025)
    effective_caption_h = caption_h if caption else 0.0
    avail_w = width - 2 * pad
    avail_h = height - effective_caption_h - 2 * pad

    with Image.open(image_path) as im:
        img_w, img_h = im.size
    ratio = img_w / img_h
    if avail_w / avail_h > ratio:
        pic_h = avail_h
        pic_w = pic_h * ratio
    else:
        pic_w = avail_w
        pic_h = pic_w / ratio

    pic_left = left + pad + (avail_w - pic_w) / 2
    pic_top = top + pad + (avail_h - pic_h) / 2
    slide.shapes.add_picture(
        str(image_path), Inches(pic_left), Inches(pic_top), width=Inches(pic_w), height=Inches(pic_h)
    )
    if caption:
        add_rect(slide, left + 0.14, top + height - effective_caption_h, width - 0.28, 0.01, BORDER_SOFT)
        add_textbox(
            slide,
            left + 0.14,
            top + height - effective_caption_h + 0.03,
            width - 0.28,
            effective_caption_h - 0.05,
            caption,
            font_size=10,
            color=SLATE_MUTED,
            valign=MSO_ANCHOR.MIDDLE,
            line_spacing=1.1,
        )


def add_gif_card(
    slide,
    name: str,
    left: float,
    top: float,
    width: float,
    height: float,
    caption: str = "",
    caption_h: float = 0.46,
) -> None:
    """Embed an animated demo GIF unchanged; its final-state PNG is the fallback named in notes."""
    add_picture_card(slide, DEMO_IMAGES / f"{name}.gif", left, top, width, height, caption, caption_h=caption_h)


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
    value_size: float = 21,
    detail_size: float = 11,
) -> None:
    add_rect(slide, left, top, width, height, WHITE, line_color=BORDER, line_pt=0.85, rounded=True, radius=0.04)
    add_rect(slide, left, top, 0.09, height, accent)
    add_textbox(slide, left + 0.22, top + 0.10, width - 0.32, 0.24, label.upper(), font_size=9.5, bold=True, color=accent)
    add_textbox(slide, left + 0.22, top + 0.35, width - 0.32, 0.42, value, font_size=value_size, bold=True, color=NAVY)
    add_textbox(slide, left + 0.22, top + 0.80, width - 0.32, height - 0.88, detail, font_size=detail_size, color=SLATE_BODY)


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
    add_rect(s1, 0.0, 0.0, 0.22, 7.5, TEAL)
    add_rect(s1, 0.22, 0.0, 13.113, 0.07, TEAL)

    # Course badge
    add_rect(s1, 0.85, 0.90, 4.75, 0.42, NAVY_SOFT, line_color=TEAL, line_pt=1.0, rounded=True, radius=0.25)
    add_textbox(
        s1,
        0.95,
        0.93,
        4.55,
        0.36,
        "CENG461 BIOINFORMATICS  ·  FALL 2026  ·  GROUP 16",
        font_size=11,
        bold=True,
        color=TEAL_LIGHT,
        valign=MSO_ANCHOR.MIDDLE,
    )

    # Title
    add_textbox(
        s1,
        0.85,
        1.65,
        11.6,
        1.55,
        SLIDE_TITLES[0],
        font_size=36,
        bold=True,
        color=WHITE,
        line_spacing=1.12,
    )

    # One-line motivating question
    add_textbox(
        s1,
        0.85,
        3.38,
        10.8,
        0.78,
        "When a lab can only test 25 protein mutations, does a better full-list ranking actually recover more bright variants?",
        font_size=18,
        color=SOFT_BLUE,
        line_spacing=1.22,
    )

    add_rect(s1, 0.85, 4.46, 11.6, 0.02, TEAL)

    # Authors
    add_textbox(
        s1,
        0.85,
        4.76,
        7.8,
        0.44,
        "Yusuf Duman  ·  Ahmet Emir Coşkun  ·  İshak Bedir Yorgancı",
        font_size=17,
        bold=True,
        color=WHITE,
    )
    add_textbox(
        s1,
        0.85,
        5.28,
        7.8,
        0.75,
        "Retrospective single-substitution evaluation across two GFP fluorescence panels\nDatasets: Sarkisyan et al. (Nature, 2016) & Somermeyer et al. (eLife, 2022)",
        font_size=12.5,
        color=BORDER,
        line_spacing=1.3,
    )

    # Three clean anchor stat pills on the right
    stats = [
        ("2,253", "Single substitutions"),
        ("2", "GFP assays"),
        ("25", "Fixed shortlist budget"),
    ]
    for idx, (num, lbl) in enumerate(stats):
        y = 4.72 + idx * 0.70
        add_rect(s1, 9.20, y, 3.25, 0.56, NAVY_SOFT, line_color=TEAL, line_pt=0.9, rounded=True, radius=0.18)
        add_textbox(s1, 9.30, y + 0.05, 0.92, 0.46, num, font_size=19, bold=True, color=TEAL_LIGHT, align=PP_ALIGN.RIGHT, valign=MSO_ANCHOR.MIDDLE)
        add_textbox(s1, 10.36, y + 0.05, 2.00, 0.46, lbl, font_size=12, color=WHITE, valign=MSO_ANCHOR.MIDDLE)

    set_notes(
        s1,
        "Open with the central question: when a lab can only test a fixed shortlist of 25 protein mutations, does a "
        "better whole-list ranking actually recover more bright variants? State clearly that MutantPilot is a "
        "retrospective evaluation of 2,253 measured single substitutions across two GFP fluorescence panels "
        "(1,084 avGFP and 1,169 cgreGFP). Introduce Group 16 authors: Yusuf Duman, Ahmet Emir Coşkun, and "
        f"İshak Bedir Yorgancı. Provenance pointer (off-slide): results frozen to verified main revision {VERIFIED_REVISION}.",
    )

    # ------------------------------------------------------------------
    # Slide 2: Problem — First Principles (Input -> Resolve -> Output)
    # ------------------------------------------------------------------
    s2 = prs.slides.add_slide(blank_layout)
    add_header_and_footer(
        s2,
        2,
        "Problem",
        SLIDE_TITLES[1],
        "Sources: Sarkisyan et al. (Nature, 2016); Somermeyer et al. (eLife, 2022)",
    )

    # One-sentence core problem definition
    add_rect(s2, 0.55, 1.28, 12.23, 0.80, TEAL_LIGHT, line_color=TEAL, line_pt=1.0, rounded=True, radius=0.06)
    add_textbox(
        s2,
        0.82,
        1.32,
        11.70,
        0.72,
        "Core problem: Scoring models by whole-list rank correlation can hide poor top-25 shortlist recovery under fixed budgets.",
        font_size=15,
        bold=True,
        color=NAVY,
        valign=MSO_ANCHOR.MIDDLE,
    )

    # 3-stage pipeline: Input -> Resolve -> Useful Output
    stage_w = 3.74
    arrow_w = 0.34
    gap = 0.08
    stage_y = 2.34
    stage_h = 3.68
    stages = [
        (
            "1",
            "WHAT GOES IN",
            NAVY,
            "Two GFP single-substitution panels",
            [
                ("avGFP:", "1,084 variants across 233 positions (50,630 multi-mutants excluded)."),
                ("cgreGFP:", "1,169 variants across 234 positions on its own scale."),
                ("Zero-shot scores:", "2,253 / 2,253 matched to published ESM-1v."),
            ],
        ),
        (
            "2",
            "WHAT NEEDS RESOLVING",
            TEAL,
            "Rank unseen positions under a cap",
            [
                ("No site leakage:", "Predict brightness on protein positions never seen in training."),
                ("Fixed budget:", "Pick only 25 candidates per held-out fold, not the full list."),
                ("Metric check:", "Test whether higher Spearman yields more bright picks."),
            ],
        ),
        (
            "3",
            "WHAT A USEFUL OUTPUT LOOKS LIKE",
            NAVY_SOFT,
            "Actionable shortlists & uncertainty",
            [
                ("Beat chance:", "Recover more top-10% bright hits than random (2.560 avGFP; 2.566 cgreGFP)."),
                ("Show sensitivity:", "Expose variation across splits and smaller histories."),
                ("Flag errors:", "Indicate when model disagreement signals higher error."),
            ],
        ),
    ]

    for idx, (num, badge, header_c, subhead, bullets) in enumerate(stages):
        x = 0.55 + idx * (stage_w + arrow_w + 2 * gap)
        add_rect(s2, x, stage_y, stage_w, stage_h, WHITE, line_color=BORDER, line_pt=0.95, rounded=True, radius=0.03)
        add_rect(s2, x, stage_y, stage_w, 0.50, header_c)
        add_textbox(
            s2,
            x + 0.16,
            stage_y + 0.06,
            stage_w - 0.32,
            0.38,
            f"{num}  ·  {badge}",
            font_size=11.5,
            bold=True,
            color=WHITE,
            valign=MSO_ANCHOR.MIDDLE,
        )
        add_textbox(
            s2,
            x + 0.18,
            stage_y + 0.62,
            stage_w - 0.36,
            0.34,
            subhead,
            font_size=13.5,
            bold=True,
            color=NAVY,
        )
        add_bullets(
            s2,
            x + 0.14,
            stage_y + 1.04,
            stage_w - 0.28,
            stage_h - 1.14,
            bullets,
            font_size=12.8,
            space_after=11,
            bullet_color=TEAL if idx != 2 else AMBER,
        )
        if idx < 2:
            add_arrow_right(
                s2,
                x + stage_w + gap,
                stage_y + stage_h / 2 - 0.18,
                arrow_w,
                0.36,
                fill_color=TEAL_MID,
            )

    # Bottom plain takeaway bar
    add_rect(s2, 0.55, 6.24, 12.23, 0.60, ROW_ALT, line_color=BORDER, line_pt=0.8, rounded=True, radius=0.08)
    add_textbox(
        s2,
        0.80,
        6.28,
        11.73,
        0.52,
        "Each assay keeps its own fluorescence scale and trains only on its own held-in positions — never pooled across proteins.",
        font_size=12.5,
        bold=True,
        color=SLATE_DARK,
        valign=MSO_ANCHOR.MIDDLE,
    )

    set_notes(
        s2,
        "Start from first principles. Define the core problem in one sentence: when screening capacity is capped at 25 "
        "variants, global rank correlation can mislead shortlist decisions. Walk left to right through Input, Resolution, "
        "and Useful Output. Exact dataset counts: avGFP (Sarkisyan et al., Nature 2016) has 1,084 single substitutions "
        "across 233 positions after excluding 50,630 multi-substitutions from 51,714 rows; cgreGFP (Somermeyer et al., "
        "eLife 2022) has 1,169 single substitutions across 234 positions; 2,253 total, every one matched to published "
        "ESM1v_ensemble scores. Random bright-hit expectations at budget 25 are 2.560 (avGFP) and 2.566 (cgreGFP). "
        "Provenance pointer: docs/decisions/gfp-reporter-assay.md.",
    )

    # ------------------------------------------------------------------
    # Slide 3: Related Work and Exact Project Scope
    # ------------------------------------------------------------------
    s3 = prs.slides.add_slide(blank_layout)
    add_header_and_footer(
        s3,
        3,
        "Related work",
        SLIDE_TITLES[2],
        "Verified citations: Nature 2016 · NeurIPS 2021 · eLife 2022 · Nat. Biotechnol. 2022 · NeurIPS 2023",
    )

    # Left: 5 concise verified literature entries
    add_textbox(s3, 0.55, 1.22, 7.65, 0.30, "DIRECTLY RELEVANT LITERATURE", font_size=10.5, bold=True, color=NAVY)
    lit_items = [
        ("Sarkisyan et al. (Nature, 2016)", "Measured the avGFP deep mutational scanning fluorescence landscape (primary panel)."),
        ("Somermeyer et al. (eLife, 2022)", "Measured the cgreGFP fluorescence landscape (independent second GFP assay)."),
        ("Meier et al. (NeurIPS, 2021)", "Introduced ESM-1v for zero-shot mutation scoring from protein language models."),
        ("Hsu et al. (Nat. Biotechnol., 2022)", "Showed simple evolutionary + assay-labeled models rival complex architectures."),
        ("Notin et al. (NeurIPS, 2023)", "Built ProteinGym to standardize zero-shot and supervised fitness benchmarks."),
    ]
    for idx, (cite, desc) in enumerate(lit_items):
        y = 1.58 + idx * 1.06
        add_rect(s3, 0.55, y, 7.65, 0.94, WHITE, line_color=BORDER, line_pt=0.85, rounded=True, radius=0.05)
        add_rect(s3, 0.55, y, 0.08, 0.94, TEAL if idx % 2 == 0 else NAVY)
        add_textbox(s3, 0.78, y + 0.10, 7.25, 0.30, cite, font_size=13, bold=True, color=NAVY)
        add_textbox(s3, 0.78, y + 0.44, 7.25, 0.42, desc, font_size=12, color=SLATE_BODY)

    # Right: Explicit Claims vs Non-Claims
    add_textbox(s3, 8.48, 1.22, 4.30, 0.30, "PROJECT BOUNDARY", font_size=10.5, bold=True, color=NAVY)

    # Card 1: What we claim
    add_rect(s3, 8.48, 1.58, 4.30, 2.38, WHITE, line_color=TEAL, line_pt=1.0, rounded=True, radius=0.04)
    add_rect(s3, 8.48, 1.58, 4.30, 0.44, TEAL)
    add_textbox(s3, 8.66, 1.63, 3.94, 0.34, "What MutantPilot Evaluates", font_size=13, bold=True, color=WHITE, valign=MSO_ANCHOR.MIDDLE)
    add_bullets(
        s3,
        8.62,
        2.12,
        4.02,
        1.76,
        [
            ("Retrospective single mutations:", "Head-to-head ranking and top-25 bright-hit recovery."),
            ("Two separate GFP panels:", "Within-assay fits on avGFP and cgreGFP."),
            ("Sensitivity & uncertainty:", "Repeated splits, smaller histories, and error spread."),
        ],
        font_size=11.5,
        space_after=6,
        bullet_color=TEAL,
    )

    # Card 2: What we do NOT claim
    add_rect(s3, 8.48, 4.16, 4.30, 2.60, AMBER_LIGHT, line_color=AMBER, line_pt=1.0, rounded=True, radius=0.04)
    add_rect(s3, 8.48, 4.16, 4.30, 0.44, AMBER)
    add_textbox(s3, 8.66, 4.21, 3.94, 0.34, "What MutantPilot Does NOT Claim", font_size=13, bold=True, color=WHITE, valign=MSO_ANCHOR.MIDDLE)
    add_bullets(
        s3,
        8.62,
        4.70,
        4.02,
        1.98,
        [
            ("Cross-protein transfer:", "Not run — no model trained on one GFP and scored on the other."),
            ("Wet-lab savings:", "No prospective lab hit-rate, time, or cost claims."),
            ("Multi-mutant epistasis:", "50,630 multi-substitution rows excluded."),
        ],
        font_size=11.5,
        space_after=7,
        bullet_color=AMBER,
    )

    set_notes(
        s3,
        "Place MutantPilot in the protein-fitness literature and state our scope boundary explicitly. Full verified citations:\n"
        "1. Sarkisyan, K. S. et al. Local fitness landscape of the green fluorescent protein. Nature 533, 397–401 (2016). DOI: 10.1038/nature17995.\n"
        "2. Somermeyer, L. G. et al. Heterogeneity of the GFP fitness landscape and data-driven protein design. eLife 11, e75842 (2022). DOI: 10.7554/eLife.75842.\n"
        "3. Meier, J., Rao, R., Verkuil, R., Liu, J., Sercu, T. & Rives, A. Language models enable zero-shot prediction of the effects of mutations on protein function. NeurIPS (2021).\n"
        "4. Hsu, C., Nisonoff, H., Fannjiang, C. & Listgarten, J. Learning protein fitness models from evolutionary and assay-labeled data. Nature Biotechnology 40, 1114–1122 (2022). DOI: 10.1038/s41587-021-01146-5.\n"
        "5. Notin, P. et al. ProteinGym: Large-Scale Benchmarks for Protein Fitness Prediction and Design. NeurIPS Datasets & Benchmarks (2023).\n"
        "Emphasize how Hsu et al. (2022) showed that simple assay-labeled baselines combined with evolutionary signals are strong benchmarks — motivating our pair-mean + ESM-1v and sequence-feature evaluation under fixed screening budgets. Make crystal clear what we do NOT claim: no cross-protein transfer (Not run), no prospective wet-lab gains, and no multi-mutant epistasis.",
    )

    # ------------------------------------------------------------------
    # Slide 4: Approach — Evaluation Protocol & Model Ladder
    # ------------------------------------------------------------------
    s4 = prs.slides.add_slide(blank_layout)
    add_header_and_footer(
        s4,
        4,
        "Approach",
        SLIDE_TITLES[3],
        "Protocol: 5-fold whole-position splits (seed 42 + 30 repeats seeds 100–129)",
    )

    # Top diagram: 5-fold whole-position holdout
    add_rect(s4, 0.55, 1.24, 12.23, 1.66, WHITE, line_color=BORDER, line_pt=0.9, rounded=True, radius=0.03)
    add_textbox(
        s4,
        0.78,
        1.34,
        11.8,
        0.34,
        "Whole-Position 5-Fold Cross-Validation (Zero Site Leakage Between Train and Test)",
        font_size=14,
        bold=True,
        color=NAVY,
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
        add_rect(s4, x, 1.78, 2.22, 0.92, bg, line_color=border_c, line_pt=1.0, rounded=True, radius=0.08)
        add_textbox(s4, x + 0.08, 1.85, 2.06, 0.36, top_txt, font_size=13, bold=True, color=fg, align=PP_ALIGN.CENTER)
        add_textbox(s4, x + 0.08, 2.24, 2.06, 0.34, sub_txt, font_size=11, color=sub_fg, align=PP_ALIGN.CENTER)

    # Middle: Two metric cards
    add_rect(s4, 0.55, 3.12, 5.96, 2.42, WHITE, line_color=BORDER, line_pt=0.95, rounded=True, radius=0.03)
    add_rect(s4, 0.55, 3.12, 5.96, 0.46, NAVY)
    add_textbox(s4, 0.76, 3.17, 5.54, 0.36, "Metric 1 · Whole-List Rank Agreement (Weighted ρ)", font_size=13.5, bold=True, color=WHITE, valign=MSO_ANCHOR.MIDDLE)
    add_bullets(
        s4,
        0.72,
        3.70,
        5.62,
        1.76,
        [
            ("Full-fold Spearman:", "Computed inside each held-out fold, weighted by fold size."),
            ("Tie handling:", "Equal scores receive average ranks."),
            ("What it rewards:", "Ordering across all variants — including dim ones below rank 25."),
        ],
        font_size=13,
        space_after=10,
    )

    add_rect(s4, 6.82, 3.12, 5.96, 2.42, WHITE, line_color=BORDER, line_pt=0.95, rounded=True, radius=0.03)
    add_rect(s4, 6.82, 3.12, 5.96, 0.46, TEAL)
    add_textbox(s4, 7.03, 3.17, 5.54, 0.36, "Metric 2 · Fixed-Budget Recovery (Bright Hits @ 25)", font_size=13.5, bold=True, color=WHITE, valign=MSO_ANCHOR.MIDDLE)
    add_bullets(
        s4,
        6.99,
        3.70,
        5.62,
        1.76,
        [
            ("Bright hit:", "Top 10% brightest measured variants in that fold (rounded up)."),
            ("Shortlist cutoff:", "25 picks per fold, uniform tie-averaging, equal fold weight."),
            ("Random baseline:", "2.560 hits (avGFP) and 2.566 hits (cgreGFP) per fold."),
        ],
        font_size=13,
        space_after=10,
    )

    # Bottom: Compact 4-model ladder
    add_textbox(s4, 0.55, 5.80, 12.23, 0.26, "MODELS COMPARED ON IDENTICAL FOLDS", font_size=10, bold=True, color=NAVY)
    models = [
        ("Training Means", "Overall, WT, mutant & amino-acid pair mean"),
        ("Pair Mean + ESM-1v", "Linear ESM-1v adjustment centered on pair mean"),
        ("Zero-Shot ESM-1v", "Published evolutionary scores (no assay fit)"),
        ("67 Sequence Features", "RidgeCV, Gradient Boosting & Random Forest (avGFP)"),
    ]
    for idx, (m_title, m_desc) in enumerate(models):
        x = 0.55 + idx * 3.10
        add_rect(s4, x, 6.08, 2.93, 0.80, WHITE, line_color=BORDER, line_pt=0.85, rounded=True, radius=0.06)
        add_rect(s4, x, 6.08, 0.07, 0.80, TEAL if idx % 2 == 0 else NAVY)
        add_textbox(s4, x + 0.16, 6.13, 2.68, 0.26, m_title, font_size=11.2, bold=True, color=NAVY)
        add_textbox(s4, x + 0.16, 6.40, 2.68, 0.42, m_desc, font_size=10, color=SLATE_BODY)

    set_notes(
        s4,
        "Explain why holding out whole protein positions (avGFP fold sizes: 244, 204, 216, 205, 215 variants across 233 "
        "positions; cgreGFP: 1,169 variants across 234 positions) prevents leaking site-level effects across train and "
        "test. Contrast the two metrics: weighted Spearman rewards ordering across the full fold, whereas fixed-budget "
        "recovery counts only top-10% bright hits (ceil(fold_size / 10)) inside the top 25 picks with uniform "
        "tie-averaging. Matched random expectation is 25 * bright_slots / fold_size (2.560 avGFP; 2.566 cgreGFP). "
        "Introduce the four model families evaluated on identical folds: training means (overall, wild-type, replacement, "
        "pair mean), Pair mean + linear ESM-1v adjustment, zero-shot published ESM-1v, and 67-feature sequence-only "
        "models (RidgeCV, Gradient Boosting, Random Forest from UniProt P42212 on avGFP).",
    )

    # ------------------------------------------------------------------
    # Slide 5: Finished Product — Offline Classroom Workspace
    # ------------------------------------------------------------------
    s5 = prs.slides.add_slide(blank_layout)
    add_header_and_footer(
        s5,
        5,
        "Product",
        SLIDE_TITLES[4],
        "Interactive desktop browser workspace — runs completely offline with zero network calls",
    )

    # Left hero visual: real redesigned workspace screenshot (1280x1303, ratio ~0.98)
    add_picture_card(
        s5,
        UI_IMAGES / "workspace.png",
        left=0.55,
        top=1.22,
        width=6.00,
        height=5.64,
        caption="MutantPilot Workspace home: guided 3-step presenter flow across seven offline views.",
        caption_h=0.42,
        pad=0.08,
    )

    # Right: Clean 3-pillar product overview
    add_textbox(s5, 6.82, 1.24, 5.96, 0.34, "BUILT FOR LIVE REPRODUCIBLE EXPLORATION", font_size=11, bold=True, color=TEAL)

    pillars = [
        (
            "1",
            "Inspect Data & Provenance",
            "Filter all 1,084 avGFP variants, review cgreGFP fold summaries (1,169 records), and verify source checks.",
            NAVY,
        ),
        (
            "2",
            "Run Sealed History Studies",
            "Compare shortlists built from small vs. full training pools while keeping held-out fluorescence hidden until reveal.",
            TEAL,
        ),
        (
            "3",
            "Explore Benchmarks & Disagreements",
            "Toggle Spearman vs. top-25 hits across both assays, inspect split conflicts, and export standalone HTML handouts.",
            NAVY_SOFT,
        ),
    ]
    for idx, (num, heading, body, accent) in enumerate(pillars):
        y = 1.72 + idx * 1.38
        add_rect(s5, 6.82, y, 5.96, 1.22, WHITE, line_color=BORDER, line_pt=0.9, rounded=True, radius=0.04)
        add_rect(s5, 7.00, y + 0.39, 0.44, 0.44, accent, rounded=True, radius=0.25)
        add_textbox(s5, 7.00, y + 0.39, 0.44, 0.44, num, font_size=14, bold=True, color=WHITE, align=PP_ALIGN.CENTER, valign=MSO_ANCHOR.MIDDLE)
        add_textbox(s5, 7.60, y + 0.16, 5.02, 0.34, heading, font_size=14, bold=True, color=NAVY)
        add_textbox(s5, 7.60, y + 0.52, 5.02, 0.62, body, font_size=12, color=SLATE_BODY)

    # Bottom reliability pill
    add_rect(s5, 6.82, 5.92, 5.96, 0.94, TEAL_LIGHT, line_color=TEAL, line_pt=0.9, rounded=True, radius=0.05)
    add_textbox(
        s5,
        7.04,
        5.99,
        5.52,
        0.80,
        "Classroom-ready & offline: Runs locally via standard Python with zero external dependencies, supports saving/reopening studies, and exports self-contained HTML handouts.",
        font_size=12,
        bold=True,
        color=NAVY,
        valign=MSO_ANCHOR.MIDDLE,
    )

    set_notes(
        s5,
        "Showcase the finished product using the real Workspace screenshot (docs/images/ui-after/workspace.png). "
        "Walk through the three guided steps visible on screen: (1) Dataset explorer with Source evidence checks "
        "(keep off-screen before class predictions so outcomes stay hidden), (2) Prepared history studies for Fold 1 "
        "and Fold 2, and (3) Model benchmarks, Model disagreements, Selection replay, Saved studies, and standalone "
        "Python report preview. Reproducibility / launch pointers (off-slide): launch locally with "
        "`python3 scripts/launch_workspace.py` (Windows: `py -3 scripts/launch_workspace.py`) at 1280 px or wider, "
        "and verify bundled assets with `--check`. See docs/course-rehearsal.md for the live presenter checklist.",
    )

    # ------------------------------------------------------------------
    # Slide 6: Interactive Demo — Sealed Shortlists & Live Benchmarks
    # ------------------------------------------------------------------
    s6 = prs.slides.add_slide(blank_layout)
    add_header_and_footer(
        s6,
        6,
        "Product",
        SLIDE_TITLES[5],
        "Recorded live from the offline MutantPilot workspace",
    )

    # Left: History study animated GIF (960x540, 16:9)
    add_gif_card(
        s6,
        "history-reveal",
        left=0.55,
        top=1.24,
        width=5.96,
        height=3.92,
        caption="History study · Fold 2 (25 picks): compare 10% vs. 100% history, then reveal.",
        caption_h=0.44,
    )

    # Right: Model benchmarks animated GIF (960x540, 16:9)
    add_gif_card(
        s6,
        "benchmark-metrics",
        left=6.82,
        top=1.24,
        width=5.96,
        height=3.92,
        caption="Model benchmarks: switch Spearman vs. Hits @ 25 and open split conflicts.",
        caption_h=0.44,
    )

    # Bottom left summary card: Prepared scenario numbers
    add_rect(s6, 0.55, 5.34, 5.96, 1.52, WHITE, line_color=BORDER, line_pt=0.9, rounded=True, radius=0.04)
    add_rect(s6, 0.55, 5.34, 0.08, 1.52, TEAL)
    add_textbox(s6, 0.78, 5.42, 5.56, 0.28, "PREPARED CLASSROOM SCENARIOS", font_size=10, bold=True, color=TEAL)
    add_bullets(
        s6,
        0.74,
        5.74,
        5.62,
        1.06,
        [
            ("Fold 1 · 10 picks:", "84 vs. 840 train → 0 of 10 shared; 0 vs. 1 hit (random 1.02)."),
            ("Fold 2 · 25 picks:", "88 vs. 880 train → 3 of 25 shared; 2 vs. 3 hits (random 2.57)."),
        ],
        font_size=11.5,
        space_after=8,
    )

    # Bottom right summary card: Benchmark & export workflow
    add_rect(s6, 6.82, 5.34, 5.96, 1.52, WHITE, line_color=BORDER, line_pt=0.9, rounded=True, radius=0.04)
    add_rect(s6, 6.82, 5.34, 0.08, 1.52, NAVY)
    add_textbox(s6, 7.05, 5.42, 5.56, 0.28, "WHY THIS DEMO MATTERS", font_size=10, bold=True, color=NAVY)
    add_bullets(
        s6,
        7.01,
        5.74,
        5.62,
        1.06,
        [
            ("Sealed reveal:", "Audience predicts shortlist overlap before bright hits appear."),
            ("Honest single-fold view:", "Replay breaks ties by ID; 5-fold benchmark tie-averages."),
        ],
        font_size=11.5,
        space_after=8,
        bullet_color=NAVY,
    )

    set_notes(
        s6,
        "Walk through the two embedded live recordings from the offline workspace.\n"
        "Left animation (docs/images/demo/history-reveal.gif; static fallback: docs/images/demo/history-reveal.png): "
        "shows the Fold 2 · 25 selections scenario (88 vs. 880 training rows). Only 3 of 25 selections overlap; "
        "after clicking Reveal measurements, History A recovers 2 bright hits and History B recovers 3 (random 2.57). "
        "In Fold 1 · 10 selections (84 vs. 840 rows), 0 of 10 overlap and reveal gives 0 vs. 1 bright hit (random 1.02).\n"
        "Right animation (docs/images/demo/benchmark-metrics.gif; static fallback: docs/images/demo/benchmark-metrics.png): "
        "shows toggling between Weighted Spearman and Bright hits at 25 across avGFP and cgreGFP, then opening "
        "Do the two metrics agree? and Does this result generalize?.\n"
        "Note on fallback: presenters can export sealed or revealed standalone HTML handouts directly from the workspace. "
        "Also note that single-fold demo replays resolve score ties by variant ID, whereas the 5-fold benchmark averages "
        "uniformly over cutoff ties.",
    )

    # ------------------------------------------------------------------
    # Slide 7: Results — Held-Out avGFP Baselines & Sequence Models
    # ------------------------------------------------------------------
    s7 = prs.slides.add_slide(blank_layout)
    add_header_and_footer(
        s7,
        7,
        "Results",
        SLIDE_TITLES[6],
        "avGFP held-out positions (n = 1,084; original 5-fold split, seed 42)",
    )

    # Left: Compact baseline comparison table
    add_textbox(s7, 0.55, 1.22, 5.75, 0.28, "avGFP HELD-OUT PERFORMANCE (SEED 42, n = 1,084)", font_size=10.2, bold=True, color=NAVY)
    add_table(
        s7,
        0.55,
        1.54,
        5.75,
        3.56,
        headers=["Method", "MAE", "Spearman ρ", "Hits @ 25"],
        rows=[
            ["Overall training mean", "0.3757", "—", "—"],
            ["Amino-acid pair mean", "0.3462", "0.2228", "3.110"],
            ["Published ESM-1v", "—", "0.0512", "2.800"],
            ["RidgeCV (67 seq.)", "—", "0.2888", "—"],
            ["Gradient boosting (67)", "—", "0.2829", "—"],
            ["Random forest (67 seq.)", "—", "0.3174", "4.000"],
            ["Random expectation", "—", "—", "2.560"],
        ],
        col_widths=[2.40, 0.95, 1.20, 1.20],
        font_size=11,
        right_align_cols={1, 2, 3},
        highlight_rows={1, 5},
    )

    # Two concise callouts below table
    add_rect(s7, 0.55, 5.26, 5.75, 1.58, WHITE, line_color=BORDER, line_pt=0.9, rounded=True, radius=0.04)
    add_rect(s7, 0.55, 5.26, 0.08, 1.58, TEAL)
    add_bullets(
        s7,
        0.74,
        5.36,
        5.42,
        1.40,
        [
            ("7.9% lower MAE:", "Pair mean drops error from 0.3757 to 0.3462 and beats zero-shot ESM-1v on both metrics."),
            ("Local-window ablation:", "Adding 5 local-context features gave no consistent hit gain across 5 extra splits (mean −0.12; 0.00 on rerun)."),
        ],
        font_size=11.5,
        space_after=6,
    )

    # Right: Large crisp rank comparison scatter figure (1620x1062, ratio 1.53)
    add_picture_card(
        s7,
        ROOT / "results" / "gfp_rank_comparison.png",
        left=6.52,
        top=1.22,
        width=6.26,
        height=5.62,
        caption="Within-fold rank percentiles on avGFP (n = 1,084). Pair mean was closer to measured rank on 589 variants vs. 494 for ESM-1v (1 tie: N121S).",
        caption_h=0.52,
        pad=0.10,
    )

    set_notes(
        s7,
        "Highlight two core results on avGFP (n = 1,084 held-out single substitutions, seed 42):\n"
        "1. A simple training-only amino-acid pair mean cuts MAE by 7.9% relative to the overall training mean "
        "(0.3462 vs. 0.3757; original AA mean 0.3641, replacement AA mean 0.3541) and reaches 0.2228 weighted Spearman "
        "and 3.110 bright hits at 25, outperforming published zero-shot ESM-1v (0.0512 Spearman, 2.800 hits) and "
        "random expectation (2.560 hits).\n"
        "2. Sequence-only models (67 features from UniProt P42212) raise Spearman further: RidgeCV 0.2888, Gradient "
        "boosting 0.2829 (hits not in the RF ablation table), and Random forest 0.3174 Spearman / 4.000 bright hits.\n"
        "3. Local sequence-context ablation (62 vs. 67 features): the +0.40 hit bump on seed 42 (4.00 vs. 3.60) did not "
        "hold across 5 additional splits (mean −0.12 hits on Windows, 0.00 on independent macOS rerun, range −1.20 to +1.00).\n"
        "Caveat: ESM-1v's low Spearman (0.0512) applies to this narrow single-substitution panel, not ESM-1v in general. "
        "Provenance: results/gfp_rank_plot_inputs.csv, gfp_sequence_feature_predictions.csv, avgfp_context_ablation.csv.",
    )

    # ------------------------------------------------------------------
    # Slide 8: Core Finding — Ranking vs. Recovery Across Both Assays
    # ------------------------------------------------------------------
    s8 = prs.slides.add_slide(blank_layout)
    add_header_and_footer(
        s8,
        8,
        "Results",
        SLIDE_TITLES[7],
        "30 repeated 5-fold position splits (Pair mean + ESM-1v minus Pair mean; seed 42 kept separate)",
    )

    # Top row: Two clear KPI cards (one per assay)
    add_kpi_card(
        s8,
        0.55,
        1.22,
        5.98,
        1.48,
        "avGFP · 30 Repeated Splits (n = 1,084)",
        "18/30 opposite directions (60%)",
        "Spearman up in 29/30 (median +0.0084) · Hits @ 25 up in only 11/30 (median −0.100). Joint: 11/30 both up, 1/30 both down.",
        accent=AMBER,
        value_size=20,
        detail_size=11,
    )
    add_kpi_card(
        s8,
        6.80,
        1.22,
        5.98,
        1.48,
        "cgreGFP · 30 Repeated Splits (n = 1,169)",
        "17/30 both improve jointly (57%)",
        "Marginal: 22/30 Spearman, 22/30 hits (mean +0.176). Joint: 17/30 both up, 10/30 opposite (33%), 3/30 both down (10%).",
        accent=TEAL,
        value_size=20,
        detail_size=11,
    )

    # Bottom left: Large crisp paired-delta chart (1655x864, ratio 1.92)
    add_picture_card(
        s8,
        ROOT / "results" / "gfp_rank_vs_recovery.png",
        left=0.55,
        top=2.88,
        width=8.05,
        height=3.98,
        caption="Paired changes (Pair mean + ESM-1v minus Pair mean) across 30 reshuffled 5-fold position splits; diamond marks original split (seed 42).",
        caption_h=0.44,
        pad=0.08,
    )

    # Bottom right: Crisp takeaway card + seed 42 reference
    add_rect(s8, 8.82, 2.88, 3.96, 3.98, WHITE, line_color=BORDER, line_pt=0.95, rounded=True, radius=0.04)
    add_rect(s8, 8.82, 2.88, 3.96, 0.44, NAVY)
    add_textbox(s8, 9.00, 2.93, 3.60, 0.34, "What the Scatter Shows", font_size=13, bold=True, color=WHITE, valign=MSO_ANCHOR.MIDDLE)
    add_bullets(
        s8,
        8.98,
        3.46,
        3.66,
        3.26,
        [
            ("Marginal ≠ joint:", "In cgreGFP, each metric improves in 22/30 splits, yet both rise together in 17/30."),
            ("Why they diverge:", "Reordering dim variants boosts Spearman without moving bright hits into the top 25."),
            ("Seed 42 (separate):", "avGFP +0.0164 ρ / −0.110 hits (3.110 → 3.000); cgreGFP +0.0041 ρ / 0.000 tie (3.800)."),
            ("Sensitivity scope:", "30 splits reuse the same variants — measuring split sensitivity, not new assays."),
        ],
        font_size=11.3,
        space_after=7,
    )

    set_notes(
        s8,
        "This is the central empirical finding of the project. Walk through results/gfp_rank_vs_recovery.png: each dot "
        "is one 5-fold position split comparing Pair mean + ESM-1v adjustment against unadjusted Pair mean (seeds 100–129; "
        "seed 42 shown separately as the orange diamond).\n"
        "On avGFP (n = 1,084): adding ESM-1v improves Spearman in 29/30 splits (median +0.0084, mean +0.0092) but "
        "improves bright hits at 25 in only 11/30 (median −0.100, mean −0.107). Jointly: 11/30 both improve, 1/30 both "
        "decline, 18/30 (60%) move in opposite directions, 0 unchanged. Seed 42: +0.0164 Spearman, −0.110 hits (opposite).\n"
        "On cgreGFP (n = 1,169): be precise about marginal vs. joint counts — Spearman improves in 22/30 and hits improve "
        "in 22/30 (mean +0.176 hits), while jointly 17/30 (57%) improve on both, 10/30 (33%) move in opposite directions, "
        "and 3/30 (10%) decline on both (0 unchanged; seed 42: +0.0041 Spearman, 0.000 hits tie). Never conflate the "
        "marginal 22/30 with joint improvement.\n"
        "Remind listeners that these 30 splits reuse the same archived variants, measuring split sensitivity rather than "
        "independent proteins. Provenance: results/gfp_rank_vs_recovery.csv & docs/research/2026-12-13-metric-direction-conflicts.md.",
    )

    # ------------------------------------------------------------------
    # Slide 9: Inside the Tradeoff — Sensitivity & Fold 2 Disagreement
    # ------------------------------------------------------------------
    s9 = prs.slides.add_slide(blank_layout)
    add_header_and_footer(
        s9,
        9,
        "Results",
        SLIDE_TITLES[8],
        "Four-panel archived sensitivity & avGFP Fold 2 shortlist inversion (n = 204)",
    )

    # Left: Large crisp 4-panel sensitivity chart (1890x1332, ratio 1.42)
    add_picture_card(
        s9,
        ROOT / "results" / "gfp_archived_sensitivity.png",
        left=0.55,
        top=1.22,
        width=6.78,
        height=5.64,
        caption="Spread across 30 position splits (A–B) and 50 training draws (C–D). Even in cgreGFP, central 50% intervals for split deltas cross zero.",
        caption_h=0.48,
        pad=0.08,
    )

    # Right top: Live Fold 2 disagreement UI recording (960x540, 16:9)
    add_gif_card(
        s9,
        "disagreement-fold2",
        left=7.54,
        top=1.22,
        width=5.24,
        height=3.44,
        caption="Model disagreements view · avGFP Fold 2 (n = 204).",
        caption_h=0.38,
    )

    # Right bottom: Crisp Fold 2 mechanism card
    add_rect(s9, 7.54, 4.82, 5.24, 2.04, WHITE, line_color=AMBER, line_pt=1.0, rounded=True, radius=0.04)
    add_rect(s9, 7.54, 4.82, 0.09, 2.04, AMBER)
    add_textbox(s9, 7.78, 4.90, 4.86, 0.30, "CONCRETE CASE: FOLD 2 INVERSION (n = 204)", font_size=10.5, bold=True, color=AMBER)
    add_bullets(
        s9,
        7.74,
        5.22,
        4.92,
        1.56,
        [
            ("4× higher Spearman:", "Pair mean leads 0.2389 vs. 0.0547 and is closer on 117 vs. 87 variants in Fold 2."),
            ("Yet fewer bright hits:", "Published ESM-1v recovers 5 bright hits vs. 3 for Pair mean (random 2.574)."),
            ("Across all 5 folds:", "Pair mean closer on 589 vs. 494 variants (1 tie: N121S)."),
        ],
        font_size=11.3,
        space_after=5,
        bullet_color=AMBER,
    )

    set_notes(
        s9,
        "Pair the four-panel archived sensitivity summary (results/gfp_archived_sensitivity.png) with a concrete "
        "single-fold mechanism from Model disagreements (docs/images/demo/disagreement-fold2.gif; static fallback: "
        "docs/images/demo/disagreement-fold2.png).\n"
        "On the left: repeat medians and central 50% (Q1–Q3) across 30 splits — avGFP Δρ median +0.0084 (+0.0049 to "
        "+0.0121), ΔHits −0.100 (−0.400 to +0.188); cgreGFP Δρ median +0.0009 (−0.0003 to +0.0021), ΔHits +0.200 "
        "(−0.033 to +0.342). Notice that even in cgreGFP where medians are positive, both central 50% intervals cross zero.\n"
        "On the right: Fold 2 (n = 204) makes the divergence tangible. Pair mean has more than 4× higher Spearman "
        "(0.2389 vs. 0.0547) and is closer to measured rank on 117 vs. 87 variants, yet ESM-1v places 5 bright hits "
        "inside the top 25 vs. 3 for Pair mean (random expectation 2.574). Across all 5 avGFP folds (n = 1,084), Pair "
        "mean is closer on 589 variants vs. 494 for ESM-1v, with 1 exact tie (N121S). Provenance: docs/research/gfp-archived-sensitivity.md.",
    )

    # ------------------------------------------------------------------
    # Slide 10: Training-History Sensitivity Across Both Assays
    # ------------------------------------------------------------------
    s10 = prs.slides.add_slide(blank_layout)
    add_header_and_footer(
        s10,
        10,
        "Results",
        SLIDE_TITLES[9],
        "50 nested training-subset draws per fraction (fixed test folds; budget 25)",
    )

    # Left: Large crisp learning-curve comparison (1710x864, ratio 1.98)
    add_picture_card(
        s10,
        ROOT / "results" / "gfp_training_size_comparison.png",
        left=0.55,
        top=1.24,
        width=7.48,
        height=4.48,
        caption="Mean bright hits at 25 across nested training fractions (50 draws at 10%/25%/50%; 1 deterministic run at 100%). Bars show full observed range.",
        caption_h=0.50,
        pad=0.08,
    )

    # Bottom left methodological note
    add_rect(s10, 0.55, 5.88, 7.48, 0.96, WHITE, line_color=BORDER, line_pt=0.85, rounded=True, radius=0.04)
    add_textbox(
        s10,
        0.75,
        5.95,
        7.08,
        0.82,
        "Protocol note: Both panels hold their original 5 test folds fixed and vary only the available training measurements. Vertical bars quantify sensitivity to which historical records were measured.",
        font_size=11.5,
        color=SLATE_BODY,
        valign=MSO_ANCHOR.MIDDLE,
    )

    # Right top: Compact summary table
    add_textbox(s10, 8.24, 1.24, 4.54, 0.28, "MEAN HITS @ 25 (DRAWS ABOVE RANDOM)", font_size=10, bold=True, color=NAVY)
    add_table(
        s10,
        8.24,
        1.56,
        4.54,
        2.92,
        headers=["Train %", "avGFP", "cgreGFP"],
        rows=[
            ["10% (n=50)", "2.416 (19/50)", "3.803 (46/50)"],
            ["25% (n=50)", "2.568 (24/50)", "4.005 (50/50)"],
            ["50% (n=50)", "2.757 (28/50)", "4.037 (50/50)"],
            ["100% (n=1)", "3.110 (1/1)", "3.800 (1/1)"],
            ["Random", "2.560", "2.566"],
        ],
        col_widths=[1.28, 1.63, 1.63],
        font_size=10.8,
        right_align_cols={1, 2},
        highlight_rows={1},
    )

    # Right bottom: Sharp 25% coverage contrast callout
    add_rect(s10, 8.24, 4.66, 4.54, 2.18, TEAL_LIGHT, line_color=TEAL, line_pt=0.95, rounded=True, radius=0.04)
    add_textbox(s10, 8.44, 4.76, 4.16, 0.28, "SHARP CONTRAST AT 25% COVERAGE", font_size=10.2, bold=True, color=TEAL)
    add_bullets(
        s10,
        8.40,
        5.08,
        4.22,
        1.68,
        [
            ("avGFP:", "Averages 2.568 hits — virtually tied with 2.560 random (only 24/50 draws above random)."),
            ("cgreGFP:", "Averages 4.005 hits — beats 2.566 random in 50/50 draws (+1.439 hits)."),
        ],
        font_size=11.5,
        space_after=7,
    )

    set_notes(
        s10,
        "Walk through results/gfp_training_size_comparison.png. Both assays keep their original five test folds fixed and "
        "draw 50 nested training subsets (seeds 1000–1049) at 10%, 25%, and 50%, plus 1 deterministic 100% run.\n"
        "Highlight the stark divergence at 25% training coverage: avGFP averages 2.568 bright hits (median 2.500, "
        "range 1.400–4.247), sitting right on its 2.560 random expectation with only 24/50 draws above random. By contrast, "
        "cgreGFP averages 4.005 bright hits (median 3.835, range 2.567–6.340), beating its 2.566 random expectation in "
        "all 50/50 draws (+1.439 hits). Takeaway: data-efficiency curves are assay-dependent and must be tested per panel. "
        "Provenance: results/avgfp_training_size.csv & results/cgregfp_training_size.csv.",
    )

    # ------------------------------------------------------------------
    # Slide 11: Disagreement-Error Study & Generalization Boundary
    # ------------------------------------------------------------------
    s11 = prs.slides.add_slide(blank_layout)
    add_header_and_footer(
        s11,
        11,
        "Results",
        SLIDE_TITLES[10],
        "Pre-registered avGFP nested holdout & ProteinGym (Notin et al., NeurIPS 2023) side-by-side reference",
    )

    # Left: Disagreement-error study results
    add_textbox(s11, 0.55, 1.22, 6.20, 0.28, "PRE-REGISTERED ERROR STUDY · avGFP NESTED HOLDOUT", font_size=10.2, bold=True, color=NAVY)
    add_textbox(
        s11,
        0.55,
        1.52,
        6.20,
        0.52,
        "Does the spread of RidgeCV, Gradient Boosting, and Random Forest predictions estimate Random Forest error better than one constant?",
        font_size=11.8,
        bold=True,
        color=SLATE_DARK,
    )
    add_table(
        s11,
        0.55,
        2.14,
        6.20,
        3.22,
        headers=["Outer fold", "Records", "Constant", "Spread est.", "Outcome"],
        rows=[
            ["1", "244", "0.250", "0.207", "win"],
            ["2", "204", "0.387", "0.355", "win"],
            ["3", "216", "0.259", "0.230", "win"],
            ["4", "205", "0.265", "0.226", "win"],
            ["5", "215", "0.243", "0.224", "win"],
            ["Pooled", "1,084", "0.279", "0.246", "5 / 5 wins"],
        ],
        col_widths=[1.12, 1.00, 1.25, 1.43, 1.40],
        font_size=11,
        right_align_cols={1, 2, 3},
        highlight_rows={5},
    )
    add_rect(s11, 0.55, 5.52, 6.20, 1.32, TEAL_LIGHT, line_color=TEAL, line_pt=0.9, rounded=True, radius=0.04)
    add_textbox(
        s11,
        0.75,
        5.58,
        5.82,
        1.20,
        "Rule met (~12% lower error): Pooled MAD drops 0.279 → 0.246 and wins all 5/5 folds (median regression on prediction range). Average gain: closer for 608 records and further for 476.",
        font_size=11.5,
        bold=True,
        color=NAVY,
        valign=MSO_ANCHOR.MIDDLE,
    )

    # Right top: Outside reference (ProteinGym, not pooled)
    add_textbox(s11, 7.04, 1.22, 5.74, 0.28, "OUTSIDE REFERENCE · ZERO-SHOT ESM-1v SPEARMAN (NOT POOLED)", font_size=10, bold=True, color=NAVY)
    add_table(
        s11,
        7.04,
        1.54,
        5.74,
        1.64,
        headers=["Assay", "ProteinGym (all)", "This archive (singles)"],
        rows=[
            ["avGFP", "0.103", "0.0512"],
            ["cgreGFP", "0.064", "0.0012"],
        ],
        col_widths=[1.54, 2.05, 2.15],
        font_size=11.5,
        right_align_cols={1, 2},
    )
    add_textbox(
        s11,
        7.04,
        3.28,
        5.74,
        0.84,
        "Different scopes: ProteinGym ranks all 51,714 / 24,515 variants in one list (mostly multi-mutants). Both confirm weak zero-shot ESM-1v ranking here (ρ < 0.11).",
        font_size=11.2,
        color=SLATE_BODY,
    )

    # Right bottom: Generalization & scope boundary card
    add_rect(s11, 7.04, 4.26, 5.74, 2.58, AMBER_LIGHT, line_color=AMBER, line_pt=1.0, rounded=True, radius=0.04)
    add_rect(s11, 7.04, 4.26, 5.74, 0.44, AMBER)
    add_textbox(s11, 7.22, 4.31, 5.38, 0.34, "What Generalizes vs. What Was Not Tested", font_size=13, bold=True, color=WHITE, valign=MSO_ANCHOR.MIDDLE)
    add_bullets(
        s11,
        7.20,
        4.80,
        5.42,
        1.94,
        [
            ("One panel only:", "Disagreement-error rule validated inside avGFP only; hypothesis was motivated by these records."),
            ("Cross-protein transfer:", "Not run — every fitted model trains and tests within the same GFP assay."),
            ("Sequence models on cgreGFP:", "Not evaluated; cgreGFP repeats only the pair-mean and training-size studies."),
        ],
        font_size=11.3,
        space_after=6,
        bullet_color=AMBER,
    )

    set_notes(
        s11,
        "Cover two closely linked evidence-quality questions cleanly: uncertainty estimation and generalization boundaries.\n"
        "Left: Pre-registered disagreement-error study on avGFP (nested position holdout, rule committed before run at "
        "commit 34d3bf4; required lower pooled MAD and >= 4/5 outer-fold wins). Constant = median inner absolute error; "
        "Spread estimate = median regression (QuantileRegressor, q=0.5, alpha=0, HiGHS) on the range of RidgeCV, Gradient "
        "Boosting, and Random Forest predictions, fitted strictly on inner out-of-fold predictions. Result: pooled MAD "
        "fell from 0.279 to 0.246 (~12% lower), winning 5/5 folds (fold 1: 0.250->0.207; fold 2: 0.387->0.355; fold 3: "
        "0.259->0.230; fold 4: 0.265->0.226; fold 5: 0.243->0.224). Per record: closer for 608 records, further for 476. "
        "Example: A226D (fold 1) has range 0.303 -> spread estimate 0.281 vs. observed error 0.254 (constant 0.155). "
        "Caveat: validated inside one archival panel, inner models train on 3 folds vs. outer on 4.\n"
        "Right: Published ProteinGym (Notin et al., NeurIPS 2023, commit 144fe22) zero-shot ESM-1v Spearman is 0.103 "
        "(avGFP) and 0.064 (cgreGFP) across all 51,714 and 24,515 variants (mostly multi-mutants), shown side-by-side "
        "with our single-substitution held-out values (0.0512 and 0.0012) — never pooled. Cross-protein transfer "
        "(fitting on one GFP and ranking the other) was Not run. Provenance: results/avgfp_error_estimate_splits.json, "
        "docs/research/2026-12-13-avgfp-disagreement-error.md, docs/research/2026-12-13-generalization-evidence.md.",
    )

    # ------------------------------------------------------------------
    # Slide 12: Conclusions, Limitations & Team Contributions
    # ------------------------------------------------------------------
    s12 = prs.slides.add_slide(blank_layout)
    add_header_and_footer(
        s12,
        12,
        "Results",
        SLIDE_TITLES[11],
        "Thank you · Questions welcome",
    )

    # Top left: Key Conclusions
    add_rect(s12, 0.55, 1.24, 5.98, 2.94, WHITE, line_color=TEAL, line_pt=1.0, rounded=True, radius=0.04)
    add_rect(s12, 0.55, 1.24, 5.98, 0.44, TEAL)
    add_textbox(s12, 0.74, 1.29, 5.60, 0.34, "Key Takeaways", font_size=13.5, bold=True, color=WHITE, valign=MSO_ANCHOR.MIDDLE)
    add_bullets(
        s12,
        0.72,
        1.82,
        5.64,
        2.26,
        [
            ("Match metric to budget:", "Spearman and top-25 bright-hit recovery conflicted in 18/30 avGFP and 10/30 cgreGFP splits (17/30 joint cgreGFP wins)."),
            ("Report assay sensitivity:", "At 25% training history, cgreGFP beat random in 50/50 draws while avGFP sat near chance (24/50)."),
            ("Use spread to flag risk:", "Model disagreement cut error-prediction MAD from 0.279 → 0.246 across 5/5 avGFP folds."),
        ],
        font_size=12.2,
        space_after=9,
        bullet_color=TEAL,
    )

    # Top right: Explicit Limitations
    add_rect(s12, 6.80, 1.24, 5.98, 2.94, WHITE, line_color=AMBER, line_pt=1.0, rounded=True, radius=0.04)
    add_rect(s12, 6.80, 1.24, 5.98, 0.44, AMBER)
    add_textbox(s12, 6.99, 1.29, 5.60, 0.34, "Practical Limitations", font_size=13.5, bold=True, color=WHITE, valign=MSO_ANCHOR.MIDDLE)
    add_bullets(
        s12,
        6.97,
        1.82,
        5.64,
        2.26,
        [
            ("Single substitutions only:", "Scoped to 2,253 measured records; 50,630 multi-mutant avGFP rows excluded."),
            ("No cross-protein transfer:", "Repeated splits measure empirical sensitivity within each GFP panel; cross-protein transfer was not run."),
            ("No prospective lab claims:", "Unquantified ESM-1v pretraining overlap; wet-lab hit, time, or cost gains require new experiments."),
        ],
        font_size=12.2,
        space_after=9,
        bullet_color=AMBER,
    )

    # Bottom: Team Contributions (exact approved role statements from report/mutantpilot-report.md)
    add_rect(s12, 0.55, 4.38, 12.23, 2.48, WHITE, line_color=BORDER, line_pt=0.95, rounded=True, radius=0.04)
    add_rect(s12, 0.55, 4.38, 12.23, 0.42, NAVY)
    add_textbox(s12, 0.76, 4.42, 11.80, 0.34, "Team Contributions · CENG461 Group 16", font_size=13, bold=True, color=WHITE, valign=MSO_ANCHOR.MIDDLE)
    add_bullets(
        s12,
        0.74,
        4.92,
        11.86,
        1.86,
        [
            ("Yusuf Duman:", "Researched and prepared the experimental data, examined sequence features, and took part in model development and evaluation."),
            ("Ahmet Emir Coşkun:", "Researched variant representation and prediction methods, and developed and compared models."),
            ("İshak Bedir Yorgancı:", "Developed the ranking and evaluation methods and visualized the results."),
            ("All three members:", "Took part in data selection, model experiments, and interpreting the results."),
        ],
        font_size=12,
        space_after=6,
        bullet_color=TEAL,
    )

    set_notes(
        s12,
        "Close with three clear, defensible takeaways and explicit scope boundaries. Emphasize that MutantPilot evaluates "
        "retrospective fixed-budget prioritization across two measured GFP assays, and that prospective wet-lab gains "
        "require separate experimental validation. Reproducibility note (off-slide): every figure, table, and offline "
        f"workspace page is backed by automated Python, Node.js, and Chromium checks at verified main revision {VERIFIED_REVISION} "
        "(see report/mutantpilot-report.md and docs/course-rehearsal.md). Acknowledge all three Group 16 members and invite "
        "questions on position leakage, tie-breaking, repeated-split sensitivity, and generalization.",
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
