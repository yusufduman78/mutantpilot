"""Build the offline source and coverage evidence for the dataset explorer.

Every documented fact names the repository document that records it and the
exact sentence it comes from. Every locally checkable count is derived again
from the tracked files in results/. The build fails if a quoted sentence is
missing, if a documented total disagrees with the tracked results, or if the
documented exclusions do not add up. No data is downloaded and no model is run.
"""

import csv
import json
import re
from pathlib import Path
from statistics import median

from reproduce_cgregfp_comparison import MEASUREMENTS, PUBLISHED_SCORES
from reproduce_gfp_baselines import SOURCE_SHA256, SOURCE_URL
from reproduce_gfp_rank_comparison import GFP_SCORE_SHA256

ROOT = Path(__file__).resolve().parents[1]
OUTPUT = ROOT / "demo" / "explorer-sources.js"
ROWS_FILE = "results/gfp_rank_plot_inputs.csv"
FOLDS_FILE = "results/gfp_rank_vs_recovery.csv"
RANK_GAPS_FILE = "results/gfp_assay_rank_gaps.csv"
DECISION = "docs/decisions/gfp-reporter-assay.md"
AVGFP_AUDIT = "docs/research/2026-12-02-gfp-measured-baselines.md"
CGREGFP_AUDIT = "docs/research/2026-12-03-cgregfp-second-assay.md"
REPORT = "report/mutantpilot-report.md"
ORIGINAL_SPLIT_SEED = "42"
FOLDS = (1, 2, 3, 4, 5)
SCORE_DECIMALS = 6
SUBSTITUTION = re.compile(r"[A-Z]([1-9]\d*)[A-Z]")

STATUS_LABELS = {
    "verified": "Locally verified",
    "documented": "Documented upstream",
    "unavailable": "Unavailable",
}

# Each sentence must appear in the named document, ignoring line breaks.
QUOTES = {
    "avgfp_citation": (REPORT, "Sarkisyan, K. S., et al. *Local fitness landscape of the green "
                               "fluorescent protein*. Nature, 2016."),
    "cgregfp_citation": (REPORT, "Somermeyer, L. G., et al. *Heterogeneity of the GFP fitness "
                                 "landscape and data-driven protein design*. eLife, 2022."),
    "avgfp_release": (DECISION, "ProteinGym v0.1 at `4a4a77bf368cf1eb71e8d6d2c2c87bb466afa525`"),
    "avgfp_property": (AVGFP_AUDIT, "`DMS_score` is the fluorescence-derived experimental score."),
    "avgfp_aggregate": (AVGFP_AUDIT, "The ProteinGym file provides one aggregate score per variant."),
    "avgfp_source_rows": (AVGFP_AUDIT, "The source has 51,714 rows."),
    "avgfp_source_ids": (AVGFP_AUDIT, "All have a nonblank, unique variant ID and a finite score."),
    "avgfp_retained": (AVGFP_AUDIT, "The single-substitution filter keeps **1,084 rows at 233 GFP "
                                    "positions** and excludes 50,630 rows with multiple substitutions."),
    "avgfp_range": (AVGFP_AUDIT, "The retained scores span 1.298941 to 4.113576, with a median of 3.649322."),
    "avgfp_replicates": (AVGFP_AUDIT, "Barcode counts, within-genotype dispersion, and replicate "
                                      "identifiers are available at other stages of the original deposit."),
    "avgfp_matched": (AVGFP_AUDIT, "We matched `ESM1v_ensemble` to the same 1,084 measured variants by `mutant`."),
    "avgfp_overlap": (AVGFP_AUDIT, "Overlap with ESM-1v pretraining data is unverified."),
    "avgfp_file": (AVGFP_AUDIT, SOURCE_URL.replace("/resolve/", "/blob/")),
    "cgregfp_archive": (REPORT, "https://github.com/OATML-Markslab/ProteinNPT#step-1-download-the-proteinnpt-data-files"),
    "avgfp_hash": (AVGFP_AUDIT, "fetches the pinned file and checks its SHA-256 before reading the measurements."),
    "cgregfp_retained": (CGREGFP_AUDIT, "We used 1,169 measured cgreGFP single substitutions at 234 positions."),
    "cgregfp_property": (CGREGFP_AUDIT, "We used the curated `DMS_score` from the cgreGFP "
                                        "single-substitution member of the ProteinNPT archive"),
    "cgregfp_matched": (CGREGFP_AUDIT, "All 1,169 IDs matched."),
    "cgregfp_scale": (CGREGFP_AUDIT, "The quoted errors are on the curated cgreGFP score scale."),
    "cgregfp_hash": (CGREGFP_AUDIT, "It retrieves the two pinned cgreGFP members and verifies their SHA-256 hashes."),
    "cgregfp_release": (DECISION, "Pinned cgreGFP single-substitution member of the ProteinNPT release; "
                                  "curated `DMS_score` for the published fluorescence assay; "
                                  "ESM-1v from ProteinGym v1.1"),
}

LINKS = {
    "avgfp_audit": ("avGFP source audit", "../" + AVGFP_AUDIT + "#measurement-preparation"),
    "avgfp_rows": ("Measurement rows (CSV)", "../" + ROWS_FILE),
    "avgfp_scores": ("ESM-1v matching", "../" + AVGFP_AUDIT + "#rank-comparison-with-published-esm-1v-scores"),
    "cgregfp_audit": ("cgreGFP source audit", "../" + CGREGFP_AUDIT),
    "cgregfp_reproduce": ("cgreGFP reproduction", "../" + CGREGFP_AUDIT + "#reproduce"),
    "folds": ("Fold results (CSV)", "../" + FOLDS_FILE),
    "rank_gaps": ("Matched variants (CSV)", "../" + RANK_GAPS_FILE),
    "decision": ("Assay decision", "../" + DECISION),
}


def normalize(text):
    return " ".join(text.split())


def check_quotes(root=ROOT, quotes=QUOTES):
    """Return the documents in which each quoted sentence was found."""
    cache = {}
    for key, (path, sentence) in quotes.items():
        if path not in cache:
            cache[path] = normalize((root / path).read_text(encoding="utf-8"))
        if normalize(sentence) not in cache[path]:
            raise ValueError(f"{path} no longer states the documented {key} sentence.")


def read_rows(path):
    with path.open(encoding="utf-8", newline="") as file:
        return list(csv.DictReader(file))


def count_avgfp_rows(rows):
    """Count retained avGFP records, positions and folds from the tracked rows."""
    ids, positions, scores, folds = set(), {}, [], {}
    for row in rows:
        match = SUBSTITUTION.fullmatch(row.get("mutant") or "")
        if not match:
            raise ValueError(f"Invalid avGFP variant ID {row.get('mutant')!r}.")
        if row["mutant"] in ids:
            raise ValueError(f"Duplicate avGFP variant ID {row['mutant']}.")
        fold = int(row["fold"])
        if fold not in FOLDS:
            raise ValueError(f"Unexpected avGFP fold {fold}.")
        position = int(match.group(1))
        if positions.setdefault(position, fold) != fold:
            raise ValueError(f"avGFP position {position} appears in more than one test fold.")
        score = float(row["measured_score"])
        if score != score or score in (float("inf"), float("-inf")):
            raise ValueError(f"Non-finite avGFP score for {row['mutant']}.")
        ids.add(row["mutant"])
        scores.append(score)
        folds[fold] = folds.get(fold, 0) + 1
    if not scores:
        raise ValueError("No avGFP rows.")
    return {
        "records": len(ids),
        "positions": len(positions),
        "fold_records": [folds.get(fold, 0) for fold in FOLDS],
        "fold_positions": [sum(value == fold for value in positions.values()) for fold in FOLDS],
        "score_range": [round(min(scores), SCORE_DECIMALS), round(median(scores), SCORE_DECIMALS),
                        round(max(scores), SCORE_DECIMALS)],
    }


def fold_summaries(rows, assay):
    """Return the original-split fold totals recorded for one assay."""
    selected = [row for row in rows if row["assay"] == assay and row["seed"] == ORIGINAL_SPLIT_SEED]
    folds = sorted(int(row["fold"]) for row in selected)
    if tuple(folds) != FOLDS:
        raise ValueError(f"{assay} needs exactly one row per original fold, found {folds}.")
    summaries = []
    for row in sorted(selected, key=lambda row: int(row["fold"])):
        summary = {
            "fold": int(row["fold"]),
            "positions": int(row["test_positions"]),
            "records": int(row["test_variants"]),
            "training_positions": int(row["training_positions"]),
        }
        # Offsetting errors must not cancel out in the totals, so check every fold on its own.
        if not 0 < summary["positions"] <= summary["records"] or summary["training_positions"] <= 0:
            raise ValueError(f"{assay} fold {summary['fold']} has invalid record or position counts.")
        summaries.append(summary)
    return summaries


def matched_variants(rows):
    return {row["assay"]: int(row["matched_variants"]) for row in rows}


def require(condition, message):
    if not condition:
        raise ValueError(message)


def reconcile(documented, avgfp, cgregfp_folds, matched):
    """Fail when tracked results and documented totals disagree."""
    av = documented["avGFP"]
    require(avgfp["records"] == av["records"],
            f"avGFP rows hold {avgfp['records']} records, documentation says {av['records']}.")
    require(avgfp["positions"] == av["positions"],
            f"avGFP rows cover {avgfp['positions']} positions, documentation says {av['positions']}.")
    require(avgfp["score_range"] == av["score_range"],
            f"avGFP score range {avgfp['score_range']} differs from the documented {av['score_range']}.")
    require(av["source_rows"] - sum(item["count"] for item in av["exclusions"]) == av["records"],
            "Documented avGFP source rows minus exclusions do not equal the retained records.")

    cg = documented["cgreGFP"]
    records = sum(fold["records"] for fold in cgregfp_folds)
    positions = sum(fold["positions"] for fold in cgregfp_folds)
    require(records == cg["records"],
            f"cgreGFP folds hold {records} records, documentation says {cg['records']}.")
    require(positions == cg["positions"],
            f"cgreGFP folds cover {positions} positions, documentation says {cg['positions']}.")
    for fold in cgregfp_folds:
        require(fold["positions"] + fold["training_positions"] == cg["positions"],
                f"cgreGFP fold {fold['fold']} training and test positions do not cover the assay.")

    for assay, values in documented.items():
        require(matched.get(assay) == values["matched_scores"],
                f"{assay} matched ESM-1v count differs from {RANK_GAPS_FILE}.")


def documented_totals():
    """Return the totals stated in the documents quoted in QUOTES."""
    return {
        "avGFP": {
            "records": 1084,
            "positions": 233,
            "matched_scores": 1084,
            "source_rows": 51714,
            "exclusions": [{"reason": "Rows with multiple substitutions", "count": 50630}],
            "score_range": [1.298941, 3.649322, 4.113576],
        },
        "cgreGFP": {
            # The cgreGFP audit states no source row total and no exclusions.
            "records": 1169,
            "positions": 234,
            "matched_scores": 1169,
        },
    }


# Each documented total must be written, as formatted, in the sentence it comes from.
DOCUMENTED_IN = (
    ("avGFP", "records", "avgfp_retained"), ("avGFP", "positions", "avgfp_retained"),
    ("avGFP", "matched_scores", "avgfp_matched"), ("avGFP", "source_rows", "avgfp_source_rows"),
    ("cgreGFP", "records", "cgregfp_retained"), ("cgreGFP", "positions", "cgregfp_retained"),
    ("cgreGFP", "matched_scores", "cgregfp_matched"),
)


def check_documented_numbers(documented, quotes=QUOTES):
    """Fail if a documented total is not the number its quoted sentence states."""
    for assay, field, key in DOCUMENTED_IN:
        if f"{documented[assay][field]:,}" not in quotes[key][1]:
            raise ValueError(f"{assay} {field} is not stated in the {key} sentence.")
    for item in documented["avGFP"]["exclusions"]:
        if f"{item['count']:,}" not in quotes["avgfp_retained"][1]:
            raise ValueError("avGFP exclusion count is not stated in the audit sentence.")
    for value in documented["avGFP"]["score_range"]:
        if f"{value:.6f}" not in quotes["avgfp_range"][1]:
            raise ValueError("avGFP score range is not stated in the audit sentence.")


def link(*keys):
    return [{"label": LINKS[key][0], "href": LINKS[key][1]} for key in keys]


def check(check_id, label, status, detail, *evidence):
    if status not in STATUS_LABELS:
        raise ValueError(f"Unknown status {status!r}.")
    return {"id": check_id, "label": label, "status": status, "detail": detail, "evidence": link(*evidence)}


def short_hash(value):
    return value[:12]


def build_sources(root=ROOT):
    check_quotes(root)
    documented = documented_totals()
    check_documented_numbers(documented)
    avgfp = count_avgfp_rows(read_rows(root / ROWS_FILE))
    fold_rows = read_rows(root / FOLDS_FILE)
    cgregfp_folds = fold_summaries(fold_rows, "cgreGFP")
    avgfp_folds = fold_summaries(fold_rows, "avGFP")
    require([fold["records"] for fold in avgfp_folds] == avgfp["fold_records"],
            "avGFP rows and recorded fold totals disagree.")
    require([fold["positions"] for fold in avgfp_folds] == avgfp["fold_positions"],
            "avGFP rows and recorded fold positions disagree.")
    reconcile(documented, avgfp, cgregfp_folds, matched_variants(read_rows(root / RANK_GAPS_FILE)))

    return {
        "status_labels": STATUS_LABELS,
        "original_split_seed": int(ORIGINAL_SPLIT_SEED),
        "assays": {
            "avGFP": {
                "citation": {
                    "text": "Sarkisyan, K. S., et al. Local fitness landscape of the green fluorescent "
                            "protein. Nature, 2016.",
                    "href": "https://doi.org/10.1038/nature17995",
                },
                "release": "ProteinGym v0.1, revision 4a4a77b, file GFP_AEQVI_Sarkisyan_2016.csv "
                           f"(SHA-256 {short_hash(SOURCE_SHA256)}…). ESM-1v scores from the ProteinNPT "
                           f"data release (SHA-256 {short_hash(GFP_SCORE_SHA256)}…).",
                "release_href": SOURCE_URL.replace("/resolve/", "/blob/"),
                "property": "Fluorescence-derived DMS_score: one curated aggregate per variant from the "
                            "archived log-brightness measurements.",
                "access": "rows",
                "access_text": "Variant rows. The bundle carries every retained record with its variant ID, "
                               "original test fold, measured score and ESM-1v score.",
                "documented": documented["avGFP"],
                "evidence": link("avgfp_audit", "avgfp_rows", "decision"),
                "checks": [
                    check("records", "Retained records match the documented total", "verified",
                          "Counted from the bundled variant rows.", "avgfp_audit", "avgfp_rows"),
                    check("positions", "Measured positions match the documented total", "verified",
                          "Counted from the bundled variant rows.", "avgfp_audit", "avgfp_rows"),
                    check("folds", "Each position belongs to one test fold", "verified",
                          "Checked across the five original folds in the bundled rows.", "avgfp_rows"),
                    check("scores", "Each retained record has an ESM-1v score", "verified",
                          "Counted from the bundled rows. Matching to the published file is documented "
                          "upstream.", "avgfp_scores"),
                    check("range", "Measured score range matches the documented range", "verified",
                          "Recomputed from the loaded rows. The build also checks the measurement CSV.",
                          "avgfp_audit", "avgfp_rows"),
                    check("source", "Source rows and multi-substitution exclusions", "documented",
                          "51,714 source rows, 50,630 excluded. The pinned source file is not bundled.",
                          "avgfp_audit"),
                    check("source_ids", "No blank or duplicate IDs and no missing scores in the source",
                          "documented", "Recorded by the source audit for all 51,714 rows.", "avgfp_audit"),
                    check("hash", "Source file matches its pinned SHA-256", "documented",
                          "The reproduction script checks the hash after download.", "avgfp_audit"),
                    check("replicates", "Barcode counts and replicate dispersion", "unavailable",
                          "The curated file holds one aggregate per variant. Replicate-level data sit "
                          "in other stages of the original deposit and are not bundled.", "avgfp_audit"),
                    check("overlap", "Overlap with ESM-1v pretraining data", "unavailable",
                          "Not verified by the audit.", "avgfp_scores"),
                ],
            },
            "cgreGFP": {
                "citation": {
                    "text": "Somermeyer, L. G., et al. Heterogeneity of the GFP fitness landscape and "
                            "data-driven protein design. eLife, 2022.",
                    "href": "https://doi.org/10.7554/eLife.75842",
                },
                "release": "cgreGFP single-substitution member of the ProteinNPT data release "
                           f"(SHA-256 {short_hash(MEASUREMENTS[3])}…). ESM-1v scores from ProteinGym v1.1 "
                           f"(SHA-256 {short_hash(PUBLISHED_SCORES[3])}…).",
                "release_href": "https://github.com/OATML-Markslab/ProteinNPT#step-1-download-the-proteinnpt-data-files",
                "property": "Curated DMS_score for the published fluorescence assay, on its own score scale.",
                "access": "fold_summaries",
                "access_text": "Fold summaries only. The bundle carries held-out positions and test "
                               "measurement counts for the five original folds. Variant rows and scores "
                               "are not bundled.",
                "documented": documented["cgreGFP"],
                "folds": [{key: fold[key] for key in ("fold", "positions", "records")} for fold in cgregfp_folds],
                "evidence": link("cgregfp_audit", "folds", "decision"),
                "checks": [
                    check("records", "Retained records match the documented total", "verified",
                          "Summed from the bundled fold summaries, not from variant rows.",
                          "cgregfp_audit", "folds"),
                    check("positions", "Measured positions match the documented total", "verified",
                          "Summed from the bundled fold summaries, not from variant rows.",
                          "cgregfp_audit", "folds"),
                    check("scores", "Each retained record has an ESM-1v score", "documented",
                          "All 1,169 IDs matched in the audit. The bundle has no rows to recount.",
                          "cgregfp_audit", "rank_gaps"),
                    check("source_ids", "Unique single-substitution IDs and finite scores", "documented",
                          "The reproduction script stops if either check fails.", "cgregfp_reproduce"),
                    check("hash", "Source members match their pinned SHA-256", "documented",
                          "The reproduction script checks both hashes after download.", "cgregfp_reproduce"),
                    check("source", "Source rows and exclusions", "unavailable",
                          "The audit does not record a source row total or excluded records.",
                          "cgregfp_audit"),
                    check("rows", "Variant rows and score distribution", "unavailable",
                          "Not included in the bundled data.", "cgregfp_audit"),
                ],
            },
        },
    }


def render(sources):
    return (
        "// Generated by scripts/build_explorer_sources.py.\n"
        "// Documented source facts and locally derived coverage for the dataset explorer.\n"
        "window.GFP_SOURCES = "
        + json.dumps(sources, indent=2, ensure_ascii=False, allow_nan=False)
        + ";\n"
    )


if __name__ == "__main__":
    OUTPUT.write_text(render(build_sources()), encoding="utf-8", newline="\n")
