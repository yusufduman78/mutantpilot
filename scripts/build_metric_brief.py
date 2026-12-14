"""Render the English projector handout from archived split-level summaries only.

Optional PDF dependency: reportlab 5.1.3. No models, raw records or network calls.
"""

import json
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
ARCHIVE = ROOT / "demo/metric-conflict-data.js"
SUMMARY = ROOT / "results/gfp_archived_sensitivity.json"
OUTPUT = ROOT / "docs/metric-brief.pdf"
SOURCE = "https://github.com/yusufduman78/mutantpilot/blob/d135f97c5ca8085ac0a9d20d80cdc8681f5c6c3d/demo/metric-conflict-data.js"


def evidence():
    """Check denominators and both margins before printing the paired counts."""
    payload = ARCHIVE.read_text(encoding="utf-8").split("window.METRIC_CONFLICT_DATA = ", 1)[1]
    data = json.loads(payload.strip().removesuffix(";"))
    summary = json.loads(SUMMARY.read_text(encoding="utf-8"))
    seeds = list(range(100, 130))
    if (data["original_split_seed"], data["selection_budget"], data["folds_per_split"],
            data["repeated_split_seeds"]) != (42, 25, 5, seeds):
        raise ValueError("Unexpected primary protocol")
    panels = {}
    for name in ("avGFP", "cgreGFP"):
        panel = data["assays"][name]
        rows = panel["repeats"]
        if sorted(row["seed"] for row in rows) != seeds:
            raise ValueError(f"Unexpected repeat IDs for {name}")
        if any(abs(row[key]) <= 1e-12 for row in rows for key in ("spearman", "hits")):
            raise ValueError("A tie requires a separate category")
        counts = Counter((r["spearman"] > 0, r["hits"] > 0) for r in rows)
        a, b, c, d = (counts[p] for p in [(True, True), (True, False), (False, True), (False, False)])
        for key, increased in (("spearman", a + b), ("hits", a + c)):
            margin = summary["paired_changes"][name][key]["repeats"]
            if (increased, len(rows) - increased, 0) != (margin["higher"], margin["lower"], margin["tied"]):
                raise ValueError(f"Inconsistent archived totals for {name} {key}")
        panels[name] = (a, b, c, d)
    return panels


def render():
    from reportlab.lib.colors import HexColor
    from reportlab.pdfgen.canvas import Canvas

    panels = evidence()
    page = Canvas(str(OUTPUT), pagesize=(1152, 648), invariant=1)
    page.setTitle("MutantPilot | When the two metrics disagree")
    page.setAuthor("MutantPilot | CENG461 Group 16")
    ink, green, muted, rust = "#132F28", "#155840", "#425E56", "#883C16"

    def text(x, y, value, size, color=ink, bold=False, center=False):
        page.setFillColor(HexColor(color))
        page.setFont("Helvetica-Bold" if bold else "Helvetica", size)
        (page.drawCentredString if center else page.drawString)(x, 648-y, value)

    def box(x, y, width, height, fill, radius=0):
        page.setFillColor(HexColor(fill))
        page.roundRect(x, 648-y-height, width, height, radius, stroke=0, fill=1)

    box(0, 0, 1152, 648, "#F6F6EF")
    text(44, 37, "MUTANTPILOT     /     CENG461     /     GROUP 16", 14, green, True)
    text(44, 90, "Does a better ranking recover more bright records?", 39, ink, True)
    text(44, 126, "Each cell counts five-fold splits comparing the ESM-1v adjustment against the original pair mean.", 20)
    text(44, 155, "Spearman measures ranking agreement. Hits count the brightest 10% recovered among 25 records per fold.", 18, muted)
    for x, (name, counts) in zip((44, 586), panels.items()):
        a, b, c, d = counts
        box(x, 181, 522, 300, "#FFFFFF", 12)
        text(x+20, 221, name, 27, ink, True)
        text(x+280, 219, f"{b+c} of 30 disagree", 20, rust, True)
        for col, label in enumerate(("More hits", "Fewer hits")):
            text(x+243+172*col, 260, label, 18, muted, True, True)
        for row, label in enumerate(("Higher Spearman", "Lower Spearman")):
            text(x+12, 314+76*row, label, 16, ink, True)
            for col in range(2):
                opposite = col != row
                box(x+160+172*col, 270+76*row, 166, 70, "#FAE4D1" if opposite else "#DDF0E6", 5)
                text(x+243+172*col, 317+76*row, str(counts[row*2+col]), 36,
                     rust if opposite else green, True, True)
        text(x+15, 456, f"Spearman rose in {a+b} splits. Hits rose in {a+c}. Both rose in {a}.", 18, ink)
    box(0, 508, 1152, 140, ink)
    text(44, 547, "The metrics can move in opposite directions.", 26, "#FFFFFF", True)
    text(44, 579, "Each panel reuses the same records across 30 partitions. These counts describe sensitivity to the split.", 18, "#E2F2E9")
    text(44, 618, "Seeds 100-129 only   /   Original split 42 excluded   /   No ties   /   Orange cells indicate opposite directions", 14, "#C9DED3")
    text(946, 618, "Source  /  d135f97", 15, "#FFFFFF", True)
    page.linkURL(SOURCE, (938, 20, 1108, 51), relative=0, thickness=0)
    page.save()


if __name__ == "__main__":
    render()
