"""Build and verify the published-model reporter evaluation bundle for MutantPilot.

Downloads only the pinned GFP CSV members from ProteinGym v1.3 via HTTP Range
requests (verified by SHA-256), aligns them against the tracked single-
substitution fluorescence benchmarks (avGFP and cgreGFP, kept strictly
separate), runs a leak-free 30-split position-grouped combiner audit, and
writes:
  - results/gfp_published_panel_summary.csv
  - results/gfp_combiner_audit.json
  - demo/evaluate-data.js

Run with `--refresh` to fetch pinned archives (optionally using `--cache-dir`)
and regenerate all tracked outputs. Run with `--check` for offline verification
of tracked outputs with zero network calls.
"""

import argparse
import bisect
import csv
import io
import json
import math
import re
import statistics
import sys
import zlib
from collections import Counter
from fractions import Fraction
from pathlib import Path
from urllib.request import Request, urlopen

SCRIPT_DIR = Path(__file__).resolve().parent
if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))

from evaluate_avgfp_budget import expected_hits, top_weights
from reproduce_gfp_baselines import (
    SINGLE_SUBSTITUTION,
    baseline_predictions,
    position,
    position_folds,
)
from reproduce_gfp_rank_comparison import PLOT_INPUTS, rank_percentiles, spearman

from benchmark_common import (
    assert_assays_separated,
    sha256_hex,
    validate_benign,
    validate_spec,
    verify_sha256,
)


REPO_ROOT = SCRIPT_DIR.parent
RESULTS_DIR = REPO_ROOT / "results"
DEMO_DIR = REPO_ROOT / "demo"

SUMMARY_CSV = RESULTS_DIR / "gfp_published_panel_summary.csv"
COMBINER_JSON = RESULTS_DIR / "gfp_combiner_audit.json"
BUNDLE_JS = DEMO_DIR / "evaluate-data.js"

PROTEINGYM_V13_URL = (
    "https://marks.hms.harvard.edu/proteingym/ProteinGym_v1.3/"
    "zero_shot_substitutions_scores.zip"
)
PROTEINGYM_V13_SIZE = 1911045703
PROTEINGYM_LEADERBOARD_REPO = "https://github.com/OATML-Markslab/ProteinGym"

BUDGETS = (10, 20, 50, 100)
COMBINER_SEEDS = (42, 100, 101, 102, 103, 104)
FOLDS_PER_SEED = 5
TOTAL_COMBINER_SPLITS = len(COMBINER_SEEDS) * FOLDS_PER_SEED
PRIMARY_CV_SEED = 42

GATE_SPEARMAN_MIN_GAIN = 0.01
GATE_HITS_MIN_GAIN = 0.5
GATE_MIN_WIN_RATE_PCT = 70.0
FLOAT_TOL = 1e-9

PRODUCT_CLAIM = (
    "Compare published model predictions against measured fluorescence on "
    "approved archived reporter benchmarks, see where models disagree or lose "
    "coverage, test whether combining scores helps on held-out splits, and "
    "export a clear offline report."
)

SAFETY_BOUNDARY = (
    "Approved, already-characterized, non-pathogenic fluorescent reporter "
    "single-substitution benchmarks only (avGFP and cgreGFP). No sequence "
    "uploads, no novel variant design, and no cross-assay pooling."
)

ASSAY_SPECS = {
    "avGFP": {
        "id": "avGFP",
        "name": "avGFP (Sarkisyan 2016)",
        "species": "Aequorea victoria",
        "dms_id": "GFP_AEQVI_Sarkisyan_2016",
        "uniprot_id": "GFP_AEQVI",
        "safety_class": "benign_reporter",
        "msa_depth_category": "Low",
        "readout": "Log-fluorescence brightness (FACS-seq, range 1.30-4.11; wild-type ~3.72)",
        "citation": (
            "Sarkisyan, K. S. et al. Local fitness landscape of the green "
            "fluorescent protein. Nature 533, 397-401 (2016)."
        ),
        "url": "https://doi.org/10.1038/nature17995",
        "member": "GFP_AEQVI_Sarkisyan_2016.csv",
        "range": "253686227-295193933",
        "uncompressed_size": 100611316,
        "sha256": "112f862df40720855e1d6df902b0797f14b52e1ca97192fc441ccbd3b8bc80b9",
        "expected_total_rows": 51714,
        "expected_singles": 1084,
        "expected_positions": 233,
    },
    "cgreGFP": {
        "id": "cgreGFP",
        "name": "cgreGFP (Somermeyer 2022)",
        "species": "Clytia gregaria",
        "dms_id": "D7PM05_CLYGR_Somermeyer_2022",
        "uniprot_id": "D7PM05_CLYGR",
        "safety_class": "benign_reporter",
        "msa_depth_category": "Low",
        "readout": "Fluorescence intensity (FACS-seq, range 590-37,083; separate linear assay scale)",
        "citation": (
            "Gonzalez Somermeyer, L. et al. Heterogeneity of the GFP fitness "
            "landscape and data-driven protein design. eLife 11, e75842 (2022)."
        ),
        "url": "https://doi.org/10.7554/eLife.75842",
        "member": "D7PM05_CLYGR_Somermeyer_2022.csv",
        "range": "183998550-203430048",
        "uncompressed_size": 47785791,
        "sha256": "ea5747bb7d85f97e18619ecd573adc8e37fc7c849f482664a9bb0091beb403bc",
        "expected_total_rows": 24515,
        "expected_singles": 1169,
        "expected_positions": 234,
    },
}

# Keep the reviewed source identity independent of editable display metadata.
APPROVED_SOURCES = {
    "avGFP": ("GFP_AEQVI_Sarkisyan_2016", "112f862df40720855e1d6df902b0797f14b52e1ca97192fc441ccbd3b8bc80b9"),
    "cgreGFP": ("D7PM05_CLYGR_Somermeyer_2022", "ea5747bb7d85f97e18619ecd573adc8e37fc7c849f482664a9bb0091beb403bc"),
}
APPROVED_ASSAYS = tuple(APPROVED_SOURCES)
_TEXT_FIELDS = (
    "id", "name", "species", "dms_id", "uniprot_id", "msa_depth_category",
    "readout", "citation", "url", "member", "range", "sha256", "safety_class",
)
_COUNT_FIELDS = ("uncompressed_size", "expected_total_rows", "expected_singles", "expected_positions")


def validate_manifest(specs):
    """Check the two archived source identities and metadata before any I/O."""
    assert_assays_separated(specs, APPROVED_ASSAYS, context="evaluator manifest")
    for key, spec in specs.items():
        validate_spec(spec, _TEXT_FIELDS + _COUNT_FIELDS)
        for field in _TEXT_FIELDS:
            if not isinstance(spec[field], str):
                raise ValueError(f"{key}: expected text for {field}")
        validate_benign(spec)
        if spec["id"] != key or spec["safety_class"] != "benign_reporter":
            raise ValueError(f"{key}: inconsistent reporter identity")
        if (spec["dms_id"], spec["sha256"]) != APPROVED_SOURCES[key]:
            raise ValueError(f"{key}: unapproved archive source")
        if spec["member"] != spec["dms_id"] + ".csv":
            raise ValueError(f"{key}: archive member differs from the dataset ID")
        interval = re.fullmatch(r"([0-9]+)-([0-9]+)", spec["range"])
        if not interval or not 0 <= int(interval[1]) <= int(interval[2]) < PROTEINGYM_V13_SIZE:
            raise ValueError(f"{key}: invalid archive range")
        for field in _COUNT_FIELDS:
            if type(spec[field]) is not int or spec[field] <= 0:
                raise ValueError(f"{key}: expected a positive integer for {field}")
        if not spec["expected_positions"] <= spec["expected_singles"] <= spec["expected_total_rows"]:
            raise ValueError(f"{key}: inconsistent record counts")


validate_manifest(ASSAY_SPECS)


# Verified directly from OATML-Markslab/ProteinGym main branch benchmarks
# (DMS_substitutions_{Spearman,Top_recall,NDCG}_DMS_level.csv), all variants
# including multi-mutant rows (51,714 avGFP; 24,515 cgreGFP).
PROTEINGYM_LEADERBOARD_ALL = {
    "avGFP": {
        "PoET": {"spearman": 0.714, "top_recall": 0.301, "ndcg": 0.936},
        "S3F_MSA": {"spearman": 0.735, "top_recall": 0.325, "ndcg": 0.937},
        "RSALOR": {"spearman": 0.737, "top_recall": 0.319, "ndcg": 0.941},
        "MSA_Transformer_ensemble": {"spearman": 0.661, "top_recall": 0.298, "ndcg": 0.915},
        "TranceptEVE_L": {"spearman": 0.706, "top_recall": 0.304, "ndcg": 0.931},
        "EVmutation": {"spearman": 0.644, "top_recall": 0.275, "ndcg": 0.907},
        "ESM-IF1": {"spearman": 0.713, "top_recall": 0.308, "ndcg": 0.923},
        "ESM3": {"spearman": 0.697, "top_recall": 0.307, "ndcg": 0.914},
        "SaProt_650M_AF2": {"spearman": 0.623, "top_recall": 0.262, "ndcg": 0.871},
        "ProSST-4096": {"spearman": 0.710, "top_recall": 0.266, "ndcg": 0.929},
        "ESM1v_ensemble": {"spearman": 0.103, "top_recall": 0.086, "ndcg": 0.472},
        "ESMC-600M": {"spearman": 0.130, "top_recall": 0.089, "ndcg": 0.487},
    },
    "cgreGFP": {
        "PoET": {"spearman": 0.687, "top_recall": 0.415, "ndcg": 0.828},
        "S3F_MSA": {"spearman": 0.584, "top_recall": 0.324, "ndcg": 0.702},
        "RSALOR": {"spearman": 0.686, "top_recall": 0.351, "ndcg": 0.801},
        "MSA_Transformer_ensemble": {"spearman": 0.657, "top_recall": 0.381, "ndcg": 0.789},
        "TranceptEVE_L": {"spearman": 0.618, "top_recall": 0.330, "ndcg": 0.753},
        "EVmutation": {"spearman": 0.625, "top_recall": 0.361, "ndcg": 0.771},
        "ESM-IF1": {"spearman": 0.505, "top_recall": 0.305, "ndcg": 0.611},
        "ESM3": {"spearman": 0.477, "top_recall": 0.298, "ndcg": 0.603},
        "SaProt_650M_AF2": {"spearman": 0.345, "top_recall": 0.198, "ndcg": 0.513},
        "ProSST-4096": {"spearman": 0.631, "top_recall": 0.317, "ndcg": 0.754},
        "ESM1v_ensemble": {"spearman": 0.064, "top_recall": 0.100, "ndcg": 0.328},
        "ESMC-600M": {"spearman": 0.054, "top_recall": 0.106, "ndcg": 0.326},
    },
}

CURATED_MODELS = (
    {
        "id": "PoET",
        "label": "PoET (200M)",
        "column": "PoET",
        "paradigm": "Homolog-conditioned autoregressive",
        "is_baseline": False,
        "uses_msa": True,
        "uses_structure": False,
        "year": 2023,
        "citation": "Truong Jr., T. & Bepler, T. PoET: A generative model of protein families as sequences-of-sequences. NeurIPS (2023).",
        "url": "https://papers.nips.cc/paper_files/paper/2023/hash/f4366126eba252699b280e8f93c0ab2f-Abstract-Conference.html",
    },
    {
        "id": "S3F_MSA",
        "label": "S3F-MSA",
        "column": "S3F_MSA",
        "paradigm": "Structure + surface + MSA hybrid",
        "is_baseline": False,
        "uses_msa": True,
        "uses_structure": True,
        "year": 2024,
        "citation": "Zhang, Z. et al. Multi-Scale Representation Learning for Protein Fitness Prediction. NeurIPS (2024).",
        "url": "https://github.com/DeepGraphLearning/S3F",
    },
    {
        "id": "RSALOR",
        "label": "RSALOR",
        "column": "RSALOR",
        "paradigm": "Structure RSA + MSA log-odds",
        "is_baseline": False,
        "uses_msa": True,
        "uses_structure": True,
        "year": 2025,
        "citation": "Tsishyn, M., Hermans, P., Rooman, M. & Pucci, F. Residue conservation and solvent accessibility are (almost) all you need for predicting mutational effects in proteins. Bioinformatics 41(6), btaf322 (2025).",
        "url": "https://doi.org/10.1093/bioinformatics/btaf322",
    },
    {
        "id": "MSA_Transformer_ensemble",
        "label": "MSA Transformer",
        "column": "MSA_Transformer_ensemble",
        "paradigm": "MSA masked language model",
        "is_baseline": False,
        "uses_msa": True,
        "uses_structure": False,
        "year": 2021,
        "citation": "Rao, R. et al. MSA Transformer. ICML (2021).",
        "url": "https://proceedings.mlr.press/v139/rao21a.html",
    },
    {
        "id": "TranceptEVE_L",
        "label": "TranceptEVE L",
        "column": "TranceptEVE_L",
        "paradigm": "Autoregressive + EVE MSA hybrid",
        "is_baseline": False,
        "uses_msa": True,
        "uses_structure": False,
        "year": 2022,
        "citation": "Notin, P. et al. TranceptEVE: Combining family-specific and family-agnostic models of protein sequences for improved fitness prediction. NeurIPS LMRL Workshop (2022).",
        "url": "https://doi.org/10.1101/2022.12.07.519495",
    },
    {
        "id": "EVmutation",
        "label": "EVmutation",
        "column": "EVmutation",
        "paradigm": "Potts evolutionary coupling (MSA)",
        "is_baseline": False,
        "uses_msa": True,
        "uses_structure": False,
        "year": 2017,
        "citation": "Hopf, T. A. et al. Mutation effects predicted from sequence co-variation. Nature Biotechnology 35, 128-135 (2017).",
        "url": "https://doi.org/10.1038/nbt.3769",
    },
    {
        "id": "ESM-IF1",
        "label": "ESM-IF1",
        "column": "ESM-IF1",
        "paradigm": "Structure-only inverse folding",
        "is_baseline": False,
        "uses_msa": False,
        "uses_structure": True,
        "year": 2022,
        "citation": "Hsu, C. et al. Learning inverse folding from millions of predicted structures. ICML (2022).",
        "url": "https://proceedings.mlr.press/v162/hsu22a.html",
    },
    {
        "id": "ESM3",
        "label": "ESM3 open (1.4B)",
        "column": "ESM3",
        "paradigm": "Multimodal sequence + structure pLM",
        "is_baseline": False,
        "uses_msa": False,
        "uses_structure": True,
        "year": 2025,
        "citation": "Hayes, T. et al. Simulating 500 million years of evolution with a language model. Science 387, 850-858 (2025).",
        "url": "https://doi.org/10.1126/science.ads0018",
    },
    {
        "id": "SaProt_650M_AF2",
        "label": "SaProt (650M)",
        "column": "SaProt_650M_AF2",
        "paradigm": "Structure-aware 3Di pLM",
        "is_baseline": False,
        "uses_msa": False,
        "uses_structure": True,
        "year": 2024,
        "citation": "Su, J. et al. SaProt: Protein Language Modeling with Structure-aware Vocabulary. ICLR (2024).",
        "url": "https://openreview.net/forum?id=6MRm3G4NiU",
    },
    {
        "id": "ProSST-4096",
        "label": "ProSST (K=4096)",
        "column": "ProSST-4096",
        "paradigm": "Structure-quantized pLM",
        "is_baseline": False,
        "uses_msa": False,
        "uses_structure": True,
        "year": 2024,
        "citation": "Li, M. et al. ProSST: Protein Language Modeling with Quantized Structure and Disentangled Attention. NeurIPS (2024).",
        "url": "https://openreview.net/forum?id=04P3mK36eP",
    },
    {
        "id": "ESM1v_ensemble",
        "label": "ESM-1v (ensemble)",
        "column": "ESM1v_ensemble",
        "paradigm": "Sequence-only masked pLM",
        "is_baseline": False,
        "uses_msa": False,
        "uses_structure": False,
        "year": 2021,
        "citation": "Meier, J. et al. Language models enable zero-shot prediction of the effects of mutations on protein function. NeurIPS (2021).",
        "url": "https://proceedings.neurips.cc/paper/2021/hash/f51338d736f95dd42427296047067694-Abstract.html",
    },
    {
        "id": "ESMC-600M",
        "label": "ESM-C (600M)",
        "column": "ESMC-600M",
        "paradigm": "Sequence-only masked pLM",
        "is_baseline": False,
        "uses_msa": False,
        "uses_structure": False,
        "year": 2024,
        "citation": "EvolutionaryScale Team. ESM Cambrian: Revealing the mysteries of proteins with unsupervised learning. Technical Report (2024).",
        "url": "https://www.evolutionaryscale.ai/blog/esm-cambrian",
    },
    {
        "id": "pair_mean",
        "label": "Pair mean (5-fold pos CV)",
        "column": "pair_mean",
        "paradigm": "Local assay baseline (position-grouped CV)",
        "is_baseline": True,
        "uses_msa": False,
        "uses_structure": False,
        "year": 2026,
        "citation": "MutantPilot local amino-acid substitution-pair mean baseline fit strictly on non-overlapping training residue positions (5-fold CV, seed=42).",
        "url": "scripts/reproduce_gfp_baselines.py",
    },
)

PUBLISHED_MODEL_IDS = tuple(m["id"] for m in CURATED_MODELS if not m["is_baseline"])
ALL_MODEL_IDS = tuple(m["id"] for m in CURATED_MODELS)

COMBINER_SPECS = (
    {
        "id": "top2_rank_avg",
        "label": "Top-2 equal rank average",
        "description": (
            "Average empirical-CDF rank percentiles (fit strictly on training "
            "positions) of the top 2 training-selected published models."
        ),
    },
    {
        "id": "top2_zscore_avg",
        "label": "Top-2 equal z-score average",
        "description": (
            "Average z-scores (mean/SD fit strictly on training positions) of "
            "the top 2 training-selected published models."
        ),
    },
    {
        "id": "top3_rank_avg",
        "label": "Top-3 equal rank average",
        "description": (
            "Average empirical-CDF rank percentiles (fit strictly on training "
            "positions) of the top 3 training-selected published models."
        ),
    },
    {
        "id": "top2_convex_grid",
        "label": "Top-2 convex grid blend",
        "description": (
            "Convex blend w*z1 + (1-w)*z2 (w in {0.0, 0.1, ..., 1.0}) tuned "
            "strictly to maximize training-split Spearman on top-2 models."
        ),
    },
    {
        "id": "best_plus_pair_grid",
        "label": "Best single + Pair mean blend",
        "description": (
            "Convex blend of the strongest training-selected published model "
            "and local Pair mean (tuned using inner position-grouped CV "
            "inside the training split only)."
        ),
    },
)

LANDSCAPE_AUDIT = {
    "proteingym_version": "v1.3",
    "total_dms_substitution_assays": 217,
    "leaderboard_models": 97,
    "downloadable_v13_models": 95,
    "missing_from_v13_zip": [
        {
            "model": "AIDO Protein-RAG (16B)",
            "avGFP_all_spearman": 0.696,
            "cgreGFP_all_spearman": 0.664,
            "note": "Listed on ProteinGym GitHub leaderboard CSVs but absent from ProteinGym_v1.3/zero_shot_substitutions_scores.zip.",
        },
        {
            "model": "Protriever",
            "avGFP_all_spearman": None,
            "cgreGFP_all_spearman": 0.674,
            "note": "Listed on ProteinGym GitHub leaderboard CSVs (missing/NaN on avGFP) and absent from ProteinGym_v1.3/zero_shot_substitutions_scores.zip.",
        },
    ],
    "fluorescent_reporters_in_proteingym": [
        {
            "short_name": "avGFP",
            "dms_id": "GFP_AEQVI_Sarkisyan_2016",
            "species": "Aequorea victoria",
            "total_variants": 51714,
            "single_substitutions": 1084,
            "positions": 233,
            "included_in_workspace": True,
            "status": "Included (approved archived reporter)",
        },
        {
            "short_name": "cgreGFP",
            "dms_id": "D7PM05_CLYGR_Somermeyer_2022",
            "species": "Clytia gregaria",
            "total_variants": 24515,
            "single_substitutions": 1169,
            "positions": 234,
            "included_in_workspace": True,
            "status": "Included (approved archived reporter)",
        },
        {
            "short_name": "amacGFP",
            "dms_id": "Q8WTC7_9CNID_Somermeyer_2022",
            "species": "Aequorea macrodactyla",
            "total_variants": 33510,
            "single_substitutions": 1201,
            "positions": 234,
            "included_in_workspace": False,
            "status": "Verified in ProteinGym v1.3; deferred to future expansion (#67)",
        },
        {
            "short_name": "ppluGFP2",
            "dms_id": "Q6WV12_9MAXI_Somermeyer_2022",
            "species": "Pontellina plumata",
            "total_variants": 31401,
            "single_substitutions": 1141,
            "positions": 220,
            "included_in_workspace": False,
            "status": "Verified in ProteinGym v1.3; deferred to future expansion (#67)",
        },
        {
            "short_name": "CreiLOV",
            "dms_id": "PHOT_CHLRE_Chen_2023",
            "species": "Chlamydomonas reinhardtii",
            "total_variants": 167529,
            "single_substitutions": 2122,
            "positions": 118,
            "included_in_workspace": False,
            "status": "Verified in ProteinGym v1.3 (flavin-binding LOV reporter); deferred to future expansion (#67)",
        },
    ],
}


def fetch_verified_member(spec, cache_dir=None):
    """Fetch a pinned ProteinGym v1.3 CSV member via HTTP Range and verify SHA-256."""
    cache_path = None
    if cache_dir is not None:
        cache_dir = Path(cache_dir)
        # Support either canonical member filename or v13_<assay>.csv
        for candidate in (cache_dir / spec["member"], cache_dir / f"v13_{spec['id']}.csv"):
            if candidate.exists():
                data = candidate.read_bytes()
                if sha256_hex(data) == spec["sha256"]:
                    return data
        cache_path = cache_dir / spec["member"]

    interval = spec["range"]
    request = Request(
        PROTEINGYM_V13_URL,
        headers={
            "Range": f"bytes={interval}",
            "User-Agent": "MutantPilot-Evaluator/1.0",
        },
    )
    with urlopen(request, timeout=120) as response:
        expected_range = f"bytes {interval}/{PROTEINGYM_V13_SIZE}"
        if response.status != 206 or response.headers.get("Content-Range") != expected_range:
            raise RuntimeError(
                f"Unexpected HTTP range response for {spec['member']}: "
                f"status={response.status}, content-range={response.headers.get('Content-Range')}"
            )
        raw = response.read()
    data = zlib.decompress(raw, -zlib.MAX_WBITS)
    if len(data) != spec["uncompressed_size"]:
        raise RuntimeError(
            f"Unexpected uncompressed size for {spec['member']}: "
            f"{len(data)} != {spec['uncompressed_size']}"
        )
    verify_sha256(data, spec["sha256"], label=spec["member"])
    if cache_path is not None:
        cache_path.parent.mkdir(parents=True, exist_ok=True)
        cache_path.write_bytes(data)
    return data


def parse_single_substitutions(spec, data):
    """Extract and validate all single-substitution rows from a verified v1.3 CSV."""
    reader = csv.DictReader(io.StringIO(data.decode("utf-8-sig")))
    fieldnames = reader.fieldnames or []
    for model in CURATED_MODELS:
        if not model["is_baseline"] and model["column"] not in fieldnames:
            raise ValueError(f"Missing column {model['column']} in {spec['member']}")

    total_rows = 0
    singles = []
    seen = set()
    for row in reader:
        total_rows += 1
        mutant = row["mutant"]
        if not SINGLE_SUBSTITUTION.fullmatch(mutant):
            continue
        if mutant in seen:
            raise ValueError(f"Duplicate single substitution {mutant} in {spec['id']}")
        seen.add(mutant)
        dms_score = float(row["DMS_score"])
        dms_bin = int(row["DMS_score_bin"])
        if not math.isfinite(dms_score) or dms_bin not in (0, 1):
            raise ValueError(f"Invalid measurement for {mutant} in {spec['id']}")
        scores = {}
        for model in CURATED_MODELS:
            if model["is_baseline"]:
                continue
            raw_val = row[model["column"]]
            val = float(raw_val)
            if not math.isfinite(val):
                raise ValueError(f"Non-finite score for {model['id']} on {mutant}")
            scores[model["id"]] = val
        singles.append({
            "mutant": mutant,
            "position": position(mutant),
            "measured_score": dms_score,
            "dms_score_bin": dms_bin,
            "scores": scores,
        })

    if total_rows != spec["expected_total_rows"]:
        raise ValueError(
            f"Expected {spec['expected_total_rows']} total rows in {spec['id']}, got {total_rows}"
        )
    if len(singles) != spec["expected_singles"]:
        raise ValueError(
            f"Expected {spec['expected_singles']} single substitutions in {spec['id']}, got {len(singles)}"
        )
    positions = {row["position"] for row in singles}
    if len(positions) != spec["expected_positions"]:
        raise ValueError(
            f"Expected {spec['expected_positions']} positions in {spec['id']}, got {len(positions)}"
        )
    singles.sort(key=lambda r: r["mutant"])
    return singles


def cross_check_avgfp_tracked(records):
    """Verify avGFP measurements and ESM-1v scores match tracked results/gfp_rank_plot_inputs.csv."""
    with PLOT_INPUTS.open(encoding="utf-8", newline="") as handle:
        tracked = list(csv.DictReader(handle))
    tracked_map = {
        row["mutant"]: (float(row["measured_score"]), float(row["esm1v_score"]), float(row["pair_mean"]), int(row["fold"]))
        for row in tracked
    }
    record_map = {row["mutant"]: row for row in records}
    if tracked_map.keys() != record_map.keys():
        raise ValueError("avGFP mutant IDs do not match tracked gfp_rank_plot_inputs.csv")
    for mutant, (meas, esm, pair_val, fold) in tracked_map.items():
        rec = record_map[mutant]
        if abs(rec["measured_score"] - meas) > FLOAT_TOL:
            raise ValueError(f"avGFP measured_score mismatch for {mutant}")
        if abs(rec["scores"]["ESM1v_ensemble"] - esm) > FLOAT_TOL:
            raise ValueError(f"avGFP ESM1v_ensemble mismatch for {mutant}")
        if abs(rec["scores"]["pair_mean"] - pair_val) > FLOAT_TOL:
            raise ValueError(f"avGFP pair_mean mismatch for {mutant}")
        if rec["fold"] != fold:
            raise ValueError(f"avGFP fold assignment mismatch for {mutant}")


def add_pair_mean_oof(records, seed=PRIMARY_CV_SEED):
    """Attach leakage-checked 5-fold position-grouped Pair mean scores and fold IDs."""
    measurements = [(row["mutant"], row["measured_score"]) for row in records]
    pair_oof = {}
    fold_map = {}
    for fold_idx, (training, test, _) in enumerate(position_folds(measurements, seed=seed), 1):
        tr_pos = {position(m) for m, _ in training}
        te_pos = {position(m) for m, _ in test}
        if not tr_pos.isdisjoint(te_pos):
            raise ValueError("Position leak detected in Pair mean CV split")
        preds, _ = baseline_predictions(training, test)
        for (mutant, _), values in zip(test, preds):
            pair_oof[mutant] = values[-1]
            fold_map[mutant] = fold_idx
    for row in records:
        row["fold"] = fold_map[row["mutant"]]
        row["scores"]["pair_mean"] = pair_oof[row["mutant"]]


def compute_tie_audit(values, budgets=BUDGETS):
    """Compute exact flat-score tie collapse metrics including Top-K boundary ties."""
    n = len(values)
    counts = Counter(values)
    unique_values = len(counts)
    max_tie_group = max(counts.values()) if counts else 0
    tied_variants = sum(c for c in counts.values() if c >= 2)
    tied_pct = round(100.0 * tied_variants / n, 2) if n else 0.0
    sorted_desc = sorted(values, reverse=True)
    boundary_ties = {}
    for k in budgets:
        if k > n:
            boundary_ties[str(k)] = 0
            continue
        cutoff = sorted_desc[k - 1]
        above = sum(v > cutoff for v in values)
        at_cut = counts[cutoff]
        boundary_ties[str(k)] = at_cut if (above < k and above + at_cut > k) else 0
    return {
        "unique_values": unique_values,
        "max_tie_group": max_tie_group,
        "tied_variants": tied_variants,
        "tied_pct": tied_pct,
        "boundary_ties": boundary_ties,
    }


def expected_mean_top_measured(predicted, measured, budget):
    """Expected mean measured fluorescence of Top-K picks under uniform tie-breaking."""
    weights = top_weights(predicted, budget)
    total = sum(float(w) * m for w, m in zip(weights, measured))
    return total / budget


def top_k_variant_ids(mutants, values, k):
    """Deterministic Top-K shortlist (score descending, mutant ID ascending on ties)."""
    order = sorted(range(len(mutants)), key=lambda i: (-values[i], mutants[i]))
    return [mutants[i] for i in order[:k]]


def summarize_assay(assay_id, records):
    """Compute all non-pooled per-assay summaries, overlaps, and top disagreements."""
    spec = ASSAY_SPECS[assay_id]
    n = len(records)
    mutants = [row["mutant"] for row in records]
    measured = [row["measured_score"] for row in records]
    bright_count = (n + 9) // 10
    relevance = top_weights(measured, bright_count)
    # Mark binary bright flag matching top-10% cutoff (strict >= cutoff)
    bright_cutoff = sorted(measured, reverse=True)[bright_count - 1]
    is_bright_flags = [1 if float(w) > 0 else 0 for w in relevance]

    random_expected = {
        str(k): round(float(Fraction(k * bright_count, n)), 4)
        for k in BUDGETS
    }

    model_summaries = {}
    shortlists_20 = {}
    shortlists_50 = {}
    rank_pcts = {}

    for model in CURATED_MODELS:
        mid = model["id"]
        vals = [row["scores"][mid] for row in records]
        rho = spearman(measured, vals)
        hits = {}
        hit_rate = {}
        enrichment = {}
        mean_top_meas = {}
        for k in BUDGETS:
            h = float(expected_hits(vals, relevance, k))
            rand_h = float(Fraction(k * bright_count, n))
            hits[str(k)] = round(h, 4)
            hit_rate[str(k)] = round(100.0 * h / k, 2)
            enrichment[str(k)] = round(h / rand_h, 3) if rand_h > 0 else 0.0
            mean_top_meas[str(k)] = round(expected_mean_top_measured(vals, measured, k), 4)

        ties = compute_tie_audit(vals)
        top20 = top_k_variant_ids(mutants, vals, 20)
        top50 = top_k_variant_ids(mutants, vals, 50)
        shortlists_20[mid] = set(top20)
        shortlists_50[mid] = set(top50)
        rank_pcts[mid] = rank_percentiles(vals)

        lb = PROTEINGYM_LEADERBOARD_ALL[assay_id].get(mid)
        model_summaries[mid] = {
            "model_id": mid,
            "label": model["label"],
            "paradigm": model["paradigm"],
            "is_baseline": model["is_baseline"],
            "uses_msa": model["uses_msa"],
            "uses_structure": model["uses_structure"],
            "matched_variants": n,
            "missing_variants": 0,
            "coverage_pct": 100.0,
            "single_spearman": round(rho, 6),
            "proteingym_all_spearman": lb["spearman"] if lb else None,
            "proteingym_all_top_recall": lb["top_recall"] if lb else None,
            "proteingym_all_ndcg": lb["ndcg"] if lb else None,
            "hits": hits,
            "hit_rate_pct": hit_rate,
            "enrichment": enrichment,
            "mean_measured_top": mean_top_meas,
            "ties": ties,
            "shortlist_top20": top20,
        }

    # Pairwise shortlist overlaps & inter-model Spearman
    overlap_20 = {
        m1: {m2: len(shortlists_20[m1] & shortlists_20[m2]) for m2 in ALL_MODEL_IDS}
        for m1 in ALL_MODEL_IDS
    }
    overlap_50 = {
        m1: {m2: len(shortlists_50[m1] & shortlists_50[m2]) for m2 in ALL_MODEL_IDS}
        for m1 in ALL_MODEL_IDS
    }
    pairwise_spearman = {}
    for m1 in ALL_MODEL_IDS:
        v1 = [row["scores"][m1] for row in records]
        pairwise_spearman[m1] = {}
        for m2 in ALL_MODEL_IDS:
            if m1 == m2:
                pairwise_spearman[m1][m2] = 1.0
            else:
                v2 = [row["scores"][m2] for row in records]
                pairwise_spearman[m1][m2] = round(spearman(v1, v2), 4)

    # Top 25 variant-level rank-percentile disagreements among strong models (Spearman >= 0.40)
    strong_models = [
        mid for mid in PUBLISHED_MODEL_IDS
        if model_summaries[mid]["single_spearman"] >= 0.40
    ]
    meas_pct = rank_percentiles(measured)
    disagreements = []
    for idx, row in enumerate(records):
        pcts = {mid: rank_pcts[mid][idx] for mid in strong_models}
        hi_m = max(pcts, key=pcts.get)
        lo_m = min(pcts, key=pcts.get)
        spread = pcts[hi_m] - pcts[lo_m]
        disagreements.append({
            "mutant": row["mutant"],
            "position": row["position"],
            "measured_score": round(row["measured_score"], 4),
            "measured_rank_pct": round(meas_pct[idx], 1),
            "is_bright_top10": bool(is_bright_flags[idx]),
            "rank_spread": round(spread, 1),
            "highest_model": hi_m,
            "highest_rank_pct": round(pcts[hi_m], 1),
            "lowest_model": lo_m,
            "lowest_rank_pct": round(pcts[lo_m], 1),
        })
    disagreements.sort(key=lambda d: (-d["rank_spread"], d["mutant"]))

    assay_obj = {
        "id": spec["id"],
        "name": spec["name"],
        "species": spec["species"],
        "dms_id": spec["dms_id"],
        "uniprot_id": spec["uniprot_id"],
        "msa_depth_category": spec["msa_depth_category"],
        "readout": spec["readout"],
        "citation": spec["citation"],
        "url": spec["url"],
        "variant_count": n,
        "position_count": spec["expected_positions"],
        "bright_count": bright_count,
        "bright_cutoff_score": round(bright_cutoff, 4),
        "dms_bin_functional_count": sum(r["dms_score_bin"] == 1 for r in records),
        "dms_bin_nonfunctional_count": sum(r["dms_score_bin"] == 0 for r in records),
        "random_expected_hits": random_expected,
        "measured_stats": {
            "min": round(min(measured), 4),
            "median": round(statistics.median(measured), 4),
            "mean": round(statistics.mean(measured), 4),
            "max": round(max(measured), 4),
        },
        "model_summaries": model_summaries,
        "pairwise_overlap": {"top20": overlap_20, "top50": overlap_50},
        "pairwise_spearman": pairwise_spearman,
        "strong_disagreement_models": strong_models,
        "top_disagreements": disagreements[:25],
        "variant_columns": [
            "mutant", "position", "measured_score", "is_bright_top10", "dms_score_bin", "fold",
        ],
        "variants": [
            [
                row["mutant"],
                row["position"],
                row["measured_score"],
                is_bright_flags[idx],
                row["dms_score_bin"],
                row["fold"],
            ]
            for idx, row in enumerate(records)
        ],
        "scores": {
            mid: [row["scores"][mid] for row in records]
            for mid in ALL_MODEL_IDS
        },
    }
    return assay_obj


def rank_pct_fit_transform(train_values, apply_values):
    """Map values to empirical CDF percentiles using ONLY training-split values."""
    sorted_train = sorted(train_values)
    n = len(sorted_train)
    return [
        (bisect.bisect_left(sorted_train, val) + bisect.bisect_right(sorted_train, val)) / (2.0 * n)
        for val in apply_values
    ]


def zscore_fit_transform(train_values, apply_values):
    """Standardize values using mean and population SD fit strictly on training split."""
    mu = statistics.mean(train_values)
    sd = statistics.pstdev(train_values)
    if sd == 0:
        return [0.0 for _ in apply_values]
    return [(val - mu) / sd for val in apply_values]


def evaluate_fold_metrics(observed, predicted):
    """Evaluate Spearman, Top-20 bright hits, and Top-50 bright hits on one test fold."""
    rho = spearman(observed, predicted)
    n = len(observed)
    bright_k = (n + 9) // 10
    relevance = top_weights(observed, bright_k)
    h20 = float(expected_hits(predicted, relevance, min(20, n)))
    h50 = float(expected_hits(predicted, relevance, min(50, n)))
    return rho, h20, h50


def evaluate_gate(mean_delta, win_rate_pct, mean_score, oracle_mean, min_gain):
    """Apply the predeclared held-out combiner acceptance gate."""
    beats_gain = mean_delta > min_gain + 1e-12
    beats_wins = win_rate_pct >= GATE_MIN_WIN_RATE_PCT - 1e-12
    beats_oracle = mean_score > oracle_mean + 1e-12
    passed = beats_gain and beats_wins and beats_oracle
    if passed:
        return (
            "PASS",
            "Keep",
            f"Beats training-selected single by {mean_delta:+.4f} (>{min_gain}), "
            f"wins {win_rate_pct:.1f}% (>=70%) of splits, and exceeds oracle single "
            f"by {mean_score - oracle_mean:+.4f}.",
        )
    reasons = []
    if not beats_gain:
        reasons.append(f"mean delta {mean_delta:+.4f} <= +{min_gain}")
    if not beats_wins:
        reasons.append(f"win rate {win_rate_pct:.1f}% < 70%")
    if not beats_oracle:
        reasons.append(f"does not beat oracle single ({mean_score - oracle_mean:+.4f})")
    return (
        "FAIL",
        "Do not combine — use strongest single model",
        "Failed gate: " + "; ".join(reasons) + ".",
    )


def run_combiner_audit_for_assay(assay_id, records):
    """Run the 30-split (6 seeds x 5 position folds) leak-free combiner audit."""
    measurements = [(row["mutant"], row["measured_score"]) for row in records]
    by_mutant = {row["mutant"]: row["scores"] for row in records}

    combiner_ids = [spec["id"] for spec in COMBINER_SPECS]
    combiner_scores = {cid: [] for cid in combiner_ids}
    selected_single_scores = []
    selected_models = Counter()
    oracle_scores = {mid: [] for mid in PUBLISHED_MODEL_IDS}

    # Metric-matched Top-20 diagnostic (selecting top models by training Top-20)
    mm_base_h20 = []
    mm_top2_rank_h20 = []
    mm_top2_z_h20 = []
    mm_top3_rank_h20 = []
    mm_selected = Counter()

    for seed in COMBINER_SEEDS:
        for fold_idx, (training, test, _) in enumerate(position_folds(measurements, seed=seed), 1):
            tr_positions = {position(m) for m, _ in training}
            te_positions = {position(m) for m, _ in test}
            if not tr_positions.isdisjoint(te_positions):
                raise ValueError(f"Position overlap leak in {assay_id} seed={seed} fold={fold_idx}")

            tr_obs = [score for _, score in training]
            te_obs = [score for _, score in test]

            # Primary selection criterion: rank all 12 curated published models strictly on training Spearman
            tr_ranked = sorted(
                (
                    (spearman(tr_obs, [by_mutant[m][mid] for m, _ in training]), mid)
                    for mid in PUBLISHED_MODEL_IDS
                ),
                key=lambda item: (-item[0], item[1]),
            )
            m1, m2, m3 = tr_ranked[0][1], tr_ranked[1][1], tr_ranked[2][1]
            selected_models[m1] += 1

            for mid in PUBLISHED_MODEL_IDS:
                oracle_scores[mid].append(
                    evaluate_fold_metrics(te_obs, [by_mutant[m][mid] for m, _ in test])
                )

            selected_single_scores.append(
                evaluate_fold_metrics(te_obs, [by_mutant[m][m1] for m, _ in test])
            )

            tr1 = [by_mutant[m][m1] for m, _ in training]
            te1 = [by_mutant[m][m1] for m, _ in test]
            tr2 = [by_mutant[m][m2] for m, _ in training]
            te2 = [by_mutant[m][m2] for m, _ in test]
            tr3 = [by_mutant[m][m3] for m, _ in training]
            te3 = [by_mutant[m][m3] for m, _ in test]

            r_te1 = rank_pct_fit_transform(tr1, te1)
            r_te2 = rank_pct_fit_transform(tr2, te2)
            r_te3 = rank_pct_fit_transform(tr3, te3)
            z_te1 = zscore_fit_transform(tr1, te1)
            z_te2 = zscore_fit_transform(tr2, te2)

            # 1. Top-2 equal rank average
            combiner_scores["top2_rank_avg"].append(
                evaluate_fold_metrics(te_obs, [0.5 * a + 0.5 * b for a, b in zip(r_te1, r_te2)])
            )
            # 2. Top-2 equal z-score average
            combiner_scores["top2_zscore_avg"].append(
                evaluate_fold_metrics(te_obs, [0.5 * a + 0.5 * b for a, b in zip(z_te1, z_te2)])
            )
            # 3. Top-3 equal rank average
            combiner_scores["top3_rank_avg"].append(
                evaluate_fold_metrics(te_obs, [(a + b + c) / 3.0 for a, b, c in zip(r_te1, r_te2, r_te3)])
            )
            # 4. Top-2 convex grid blend (fit strictly on training positions)
            z_tr1 = zscore_fit_transform(tr1, tr1)
            z_tr2 = zscore_fit_transform(tr2, tr2)
            best_w = 1.0
            best_rho = -2.0
            for wi in range(11):
                w = wi / 10.0
                cand = [w * a + (1.0 - w) * b for a, b in zip(z_tr1, z_tr2)]
                rho_tr = spearman(tr_obs, cand)
                if rho_tr > best_rho:
                    best_rho = rho_tr
                    best_w = w
            combiner_scores["top2_convex_grid"].append(
                evaluate_fold_metrics(te_obs, [best_w * a + (1.0 - best_w) * b for a, b in zip(z_te1, z_te2)])
            )
            # 5. Best single + local Pair mean (inner position-grouped CV strictly inside training)
            inner_pair = {}
            for itr, ite, _ in position_folds(training, seed=seed * 10 + fold_idx):
                ipreds, _ = baseline_predictions(itr, ite)
                for (mutant, _), vals in zip(ite, ipreds):
                    inner_pair[mutant] = vals[-1]
            tr_pair = [inner_pair[m] for m, _ in training]
            te_pair_preds, _ = baseline_predictions(training, test)
            te_pair = [vals[-1] for vals in te_pair_preds]
            z_tr_pair = zscore_fit_transform(tr_pair, tr_pair)
            z_te_pair = zscore_fit_transform(tr_pair, te_pair)
            best_wp = 1.0
            best_rhop = -2.0
            for wi in range(11):
                w = wi / 10.0
                cand = [w * a + (1.0 - w) * b for a, b in zip(z_tr1, z_tr_pair)]
                rho_tr = spearman(tr_obs, cand)
                if rho_tr > best_rhop:
                    best_rhop = rho_tr
                    best_wp = w
            combiner_scores["best_plus_pair_grid"].append(
                evaluate_fold_metrics(te_obs, [best_wp * a + (1.0 - best_wp) * b for a, b in zip(z_te1, z_te_pair)])
            )

            # Diagnostic: select top models by training Top-20 bright hits
            tr_rel = top_weights(tr_obs, (len(tr_obs) + 9) // 10)
            tr_h20_ranked = sorted(
                (
                    (float(expected_hits([by_mutant[m][mid] for m, _ in training], tr_rel, 20)), mid)
                    for mid in PUBLISHED_MODEL_IDS
                ),
                key=lambda item: (-item[0], item[1]),
            )
            h1, h2, h3 = tr_h20_ranked[0][1], tr_h20_ranked[1][1], tr_h20_ranked[2][1]
            mm_selected[h1] += 1
            mm_base_h20.append(evaluate_fold_metrics(te_obs, [by_mutant[m][h1] for m, _ in test])[1])
            htr1, hte1 = [by_mutant[m][h1] for m, _ in training], [by_mutant[m][h1] for m, _ in test]
            htr2, hte2 = [by_mutant[m][h2] for m, _ in training], [by_mutant[m][h2] for m, _ in test]
            htr3, hte3 = [by_mutant[m][h3] for m, _ in training], [by_mutant[m][h3] for m, _ in test]
            hr1 = rank_pct_fit_transform(htr1, hte1)
            hr2 = rank_pct_fit_transform(htr2, hte2)
            hr3 = rank_pct_fit_transform(htr3, hte3)
            hz1 = zscore_fit_transform(htr1, hte1)
            hz2 = zscore_fit_transform(htr2, hte2)
            mm_top2_rank_h20.append(evaluate_fold_metrics(te_obs, [0.5 * a + 0.5 * b for a, b in zip(hr1, hr2)])[1])
            mm_top2_z_h20.append(evaluate_fold_metrics(te_obs, [0.5 * a + 0.5 * b for a, b in zip(hz1, hz2)])[1])
            mm_top3_rank_h20.append(evaluate_fold_metrics(te_obs, [(a + b + c) / 3.0 for a, b, c in zip(hr1, hr2, hr3)])[1])

    metric_defs = (
        ("spearman", 0, GATE_SPEARMAN_MIN_GAIN),
        ("hits_top20", 1, GATE_HITS_MIN_GAIN),
        ("hits_top50", 2, GATE_HITS_MIN_GAIN),
    )

    oracle_best = {}
    train_selected_summary = {}
    for mkey, idx, _ in metric_defs:
        train_selected_summary[mkey] = round(
            statistics.mean(row[idx] for row in selected_single_scores), 4
        )
        best_mid = max(
            PUBLISHED_MODEL_IDS,
            key=lambda mid: statistics.mean(row[idx] for row in oracle_scores[mid]),
        )
        oracle_best[mkey] = {
            "model_id": best_mid,
            "value": round(statistics.mean(row[idx] for row in oracle_scores[best_mid]), 4),
        }

    combiners_out = {}
    for spec in COMBINER_SPECS:
        cid = spec["id"]
        metrics_out = {}
        for mkey, idx, min_gain in metric_defs:
            base_vals = [row[idx] for row in selected_single_scores]
            comb_vals = [row[idx] for row in combiner_scores[cid]]
            deltas = [c - b for c, b in zip(comb_vals, base_vals)]
            mean_score = statistics.mean(comb_vals)
            base_mean = statistics.mean(base_vals)
            mean_delta = statistics.mean(deltas)
            wins = sum(d > 1e-12 for d in deltas)
            losses = sum(d < -1e-12 for d in deltas)
            ties = len(deltas) - wins - losses
            win_rate = 100.0 * wins / len(deltas)
            oracle_mid = oracle_best[mkey]["model_id"]
            oracle_mean = statistics.mean(row[idx] for row in oracle_scores[oracle_mid])
            verdict, recommendation, reason = evaluate_gate(
                mean_delta, win_rate, mean_score, oracle_mean, min_gain
            )
            metrics_out[mkey] = {
                "mean_score": round(mean_score, 4),
                "baseline_mean": round(base_mean, 4),
                "mean_delta": round(mean_delta, 4),
                "wins": wins,
                "ties": ties,
                "losses": losses,
                "win_rate_pct": round(win_rate, 1),
                "oracle_model_id": oracle_mid,
                "oracle_mean": round(oracle_mean, 4),
                "delta_vs_oracle": round(mean_score - oracle_mean, 4),
                "verdict": verdict,
                "recommendation": recommendation,
                "reason": reason,
                "split_deltas": [round(d, 4) for d in deltas],
            }
        combiners_out[cid] = {
            "id": cid,
            "label": spec["label"],
            "description": spec["description"],
            "metrics": metrics_out,
        }

    # Summarize diagnostic metric-matched Top-20 check
    oracle_h20_mean = statistics.mean(
        row[1] for row in oracle_scores[oracle_best["hits_top20"]["model_id"]]
    )
    mm_out = {
        "selection_criterion": "training_hits_top20",
        "train_selected_model_counts": dict(mm_selected.most_common()),
        "train_selected_single_mean": round(statistics.mean(mm_base_h20), 4),
        "oracle_single_model": oracle_best["hits_top20"]["model_id"],
        "oracle_single_mean": round(oracle_h20_mean, 4),
        "combiners": {},
    }
    for cid, vals in (
        ("top2_rank_avg", mm_top2_rank_h20),
        ("top2_zscore_avg", mm_top2_z_h20),
        ("top3_rank_avg", mm_top3_rank_h20),
    ):
        deltas = [c - b for c, b in zip(vals, mm_base_h20)]
        wins = sum(d > 1e-12 for d in deltas)
        win_rate = 100.0 * wins / len(deltas)
        mv = statistics.mean(vals)
        md = statistics.mean(deltas)
        verdict, recommendation, reason = evaluate_gate(
            md, win_rate, mv, oracle_h20_mean, GATE_HITS_MIN_GAIN
        )
        mm_out["combiners"][cid] = {
            "mean_score": round(mv, 4),
            "mean_delta": round(md, 4),
            "wins": wins,
            "win_rate_pct": round(win_rate, 1),
            "delta_vs_oracle": round(mv - oracle_h20_mean, 4),
            "verdict": verdict,
            "recommendation": recommendation,
            "reason": reason,
        }

    return {
        "dms_id": ASSAY_SPECS[assay_id]["dms_id"],
        "matched_variants": len(records),
        "positions": ASSAY_SPECS[assay_id]["expected_positions"],
        "total_splits": TOTAL_COMBINER_SPLITS,
        "train_selected_model_counts": dict(selected_models.most_common()),
        "train_selected_single": train_selected_summary,
        "oracle_best_single": oracle_best,
        "combiners": combiners_out,
        "metric_matched_top20_sensitivity": mm_out,
    }


def build_combiner_audit(assay_records):
    """Build the full multi-assay (strictly non-pooled) combiner audit object."""
    return {
        "schema_version": "1.0",
        "archive_version": "ProteinGym v1.3",
        "protocol": {
            "split_type": "position_grouped_5fold",
            "seeds": list(COMBINER_SEEDS),
            "folds_per_seed": FOLDS_PER_SEED,
            "total_splits": TOTAL_COMBINER_SPLITS,
            "zero_shared_positions": True,
            "selection_criterion": "training_spearman",
            "bright_hit_definition": (
                "Top 10% measured DMS_score within each test fold "
                "(ceil(n * 0.10)), scored with uniform tie-breaking"
            ),
            "acceptance_gate": {
                "spearman_min_gain": GATE_SPEARMAN_MIN_GAIN,
                "hits_min_gain": GATE_HITS_MIN_GAIN,
                "min_win_rate_pct": GATE_MIN_WIN_RATE_PCT,
                "must_beat_oracle_single": True,
            },
            "combiners": list(COMBINER_SPECS),
        },
        "assays": {
            assay_id: run_combiner_audit_for_assay(assay_id, assay_records[assay_id])
            for assay_id in ("avGFP", "cgreGFP")
        },
    }


def build_summary_csv_rows(assays_payload):
    """Flatten per-assay model summaries into deterministic CSV rows."""
    fieldnames = (
        "assay", "dms_id", "model_id", "model_label", "paradigm", "is_baseline",
        "uses_msa", "uses_structure", "matched_variants", "missing_variants",
        "coverage_pct", "single_spearman", "proteingym_all_spearman",
        "proteingym_all_top_recall", "proteingym_all_ndcg",
        "hits_top10", "hits_top20", "hits_top50", "hits_top100",
        "hit_rate_top20_pct", "hit_rate_top50_pct",
        "enrichment_top20", "enrichment_top50",
        "mean_measured_top20", "mean_measured_top50",
        "unique_scores", "max_tie_group", "tied_variants", "tied_pct",
        "boundary_tie_top10", "boundary_tie_top20", "boundary_tie_top50",
        "boundary_tie_top100",
    )
    rows = []
    for assay_id in ("avGFP", "cgreGFP"):
        assay = assays_payload[assay_id]
        for mid in ALL_MODEL_IDS:
            s = assay["model_summaries"][mid]
            rows.append({
                "assay": assay_id,
                "dms_id": assay["dms_id"],
                "model_id": s["model_id"],
                "model_label": s["label"],
                "paradigm": s["paradigm"],
                "is_baseline": "true" if s["is_baseline"] else "false",
                "uses_msa": "true" if s["uses_msa"] else "false",
                "uses_structure": "true" if s["uses_structure"] else "false",
                "matched_variants": str(s["matched_variants"]),
                "missing_variants": str(s["missing_variants"]),
                "coverage_pct": f"{s['coverage_pct']:.2f}",
                "single_spearman": f"{s['single_spearman']:.6f}",
                "proteingym_all_spearman": "" if s["proteingym_all_spearman"] is None else f"{s['proteingym_all_spearman']:.3f}",
                "proteingym_all_top_recall": "" if s["proteingym_all_top_recall"] is None else f"{s['proteingym_all_top_recall']:.3f}",
                "proteingym_all_ndcg": "" if s["proteingym_all_ndcg"] is None else f"{s['proteingym_all_ndcg']:.3f}",
                "hits_top10": f"{s['hits']['10']:.4f}",
                "hits_top20": f"{s['hits']['20']:.4f}",
                "hits_top50": f"{s['hits']['50']:.4f}",
                "hits_top100": f"{s['hits']['100']:.4f}",
                "hit_rate_top20_pct": f"{s['hit_rate_pct']['20']:.2f}",
                "hit_rate_top50_pct": f"{s['hit_rate_pct']['50']:.2f}",
                "enrichment_top20": f"{s['enrichment']['20']:.3f}",
                "enrichment_top50": f"{s['enrichment']['50']:.3f}",
                "mean_measured_top20": f"{s['mean_measured_top']['20']:.4f}",
                "mean_measured_top50": f"{s['mean_measured_top']['50']:.4f}",
                "unique_scores": str(s["ties"]["unique_values"]),
                "max_tie_group": str(s["ties"]["max_tie_group"]),
                "tied_variants": str(s["ties"]["tied_variants"]),
                "tied_pct": f"{s['ties']['tied_pct']:.2f}",
                "boundary_tie_top10": str(s["ties"]["boundary_ties"]["10"]),
                "boundary_tie_top20": str(s["ties"]["boundary_ties"]["20"]),
                "boundary_tie_top50": str(s["ties"]["boundary_ties"]["50"]),
                "boundary_tie_top100": str(s["ties"]["boundary_ties"]["100"]),
            })
    return fieldnames, rows


def build_bundle_payload(assay_records):
    """Assemble the complete offline browser payload from verified assay records."""
    assert_assays_separated(assay_records, APPROVED_ASSAYS, context="evaluator input")
    assays_payload = {
        assay_id: summarize_assay(assay_id, assay_records[assay_id])
        for assay_id in ("avGFP", "cgreGFP")
    }
    combiner_audit = build_combiner_audit(assay_records)
    provenance = {
        "archive_url": PROTEINGYM_V13_URL,
        "archive_size_bytes": PROTEINGYM_V13_SIZE,
        "leaderboard_repo": PROTEINGYM_LEADERBOARD_REPO,
        "members": {
            assay_id: {
                "member": spec["member"],
                "byte_range": spec["range"],
                "uncompressed_size": spec["uncompressed_size"],
                "sha256": spec["sha256"],
                "total_rows": spec["expected_total_rows"],
                "single_substitutions": spec["expected_singles"],
                "positions": spec["expected_positions"],
            }
            for assay_id, spec in ASSAY_SPECS.items()
        },
    }
    return {
        "schema_version": "1.0",
        "product_claim": PRODUCT_CLAIM,
        "safety_boundary": SAFETY_BOUNDARY,
        "provenance": provenance,
        "landscape_audit": LANDSCAPE_AUDIT,
        "budgets": list(BUDGETS),
        "models": list(CURATED_MODELS),
        "assays": assays_payload,
        "combiner_audit": combiner_audit,
    }


def format_bundle_js(payload):
    """Render demo/evaluate-data.js as a deterministic browser + Node UMD bundle."""
    encoded = json.dumps(payload, separators=(",", ":"), allow_nan=False)
    return (
        "// Generated by scripts/build_evaluator_data.py.\n"
        "// Verified ProteinGym v1.3 single-substitution reporter panel (avGFP and cgreGFP).\n"
        "(function (globalScope) {\n"
        "  const data = " + encoded + ";\n"
        "  if (typeof module !== \"undefined\" && module.exports) {\n"
        "    module.exports = data;\n"
        "  }\n"
        "  if (globalScope) {\n"
        "    globalScope.MUTANTPILOT_EVALUATE_DATA = data;\n"
        "  }\n"
        "})(typeof window !== \"undefined\" ? window : globalThis);\n"
    )


def parse_bundle_js(text):
    """Extract the JSON payload from demo/evaluate-data.js without invoking Node."""
    match = re.search(r"const data = (\{.*\});\s*\n\s*if \(typeof module", text, flags=re.DOTALL)
    if not match:
        raise ValueError("Could not parse payload JSON from demo/evaluate-data.js")
    return json.loads(match.group(1))


def records_from_bundle(payload):
    """Reconstruct per-assay record lists from the embedded scores in evaluate-data.js."""
    assay_records = {}
    for assay_id in ("avGFP", "cgreGFP"):
        assay = payload["assays"][assay_id]
        variants = assay["variants"]
        scores = assay["scores"]
        recs = []
        for idx, row in enumerate(variants):
            mutant, pos, meas, _is_bright, dms_bin, fold = row
            recs.append({
                "mutant": mutant,
                "position": int(pos),
                "measured_score": float(meas),
                "dms_score_bin": int(dms_bin),
                "fold": int(fold),
                "scores": {mid: float(scores[mid][idx]) for mid in ALL_MODEL_IDS},
            })
        assay_records[assay_id] = recs
    return assay_records


def refresh(cache_dir=None):
    """Download pinned ProteinGym v1.3 members, recompute everything, and write outputs."""
    assay_records = {}
    for assay_id in ("avGFP", "cgreGFP"):
        spec = ASSAY_SPECS[assay_id]
        data = fetch_verified_member(spec, cache_dir=cache_dir)
        records = parse_single_substitutions(spec, data)
        add_pair_mean_oof(records)
        if assay_id == "avGFP":
            cross_check_avgfp_tracked(records)
        assay_records[assay_id] = records

    payload = build_bundle_payload(assay_records)
    fieldnames, csv_rows = build_summary_csv_rows(payload["assays"])

    RESULTS_DIR.mkdir(parents=True, exist_ok=True)
    with SUMMARY_CSV.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=fieldnames, lineterminator="\n")
        writer.writeheader()
        writer.writerows(csv_rows)

    COMBINER_JSON.write_text(
        json.dumps(payload["combiner_audit"], indent=2, allow_nan=False) + "\n",
        encoding="utf-8",
        newline="\n",
    )
    BUNDLE_JS.write_text(format_bundle_js(payload), encoding="utf-8", newline="\n")
    print(f"Wrote {SUMMARY_CSV} ({len(csv_rows)} rows)")
    print(f"Wrote {COMBINER_JSON}")
    print(f"Wrote {BUNDLE_JS} ({BUNDLE_JS.stat().st_size:,} bytes)")


def check_offline(summary_csv=SUMMARY_CSV, combiner_json=COMBINER_JSON, bundle_js=BUNDLE_JS):
    """Verify all tracked evaluator artifacts offline with zero network calls."""
    if not bundle_js.exists():
        raise ValueError(f"Missing bundle file: {bundle_js}")
    if not summary_csv.exists():
        raise ValueError(f"Missing summary CSV: {summary_csv}")
    if not combiner_json.exists():
        raise ValueError(f"Missing combiner audit JSON: {combiner_json}")

    bundle_text = bundle_js.read_text(encoding="utf-8")
    loaded_payload = parse_bundle_js(bundle_text)

    # 1. Verify strict non-pooling: only approved assays avGFP and cgreGFP
    assert_assays_separated(
        loaded_payload["assays"].keys(), APPROVED_ASSAYS, context="evaluator bundle"
    )

    # 2. Reconstruct raw records, re-verify Pair mean CV and avGFP tracked cross-check
    assay_records = records_from_bundle(loaded_payload)
    for assay_id, spec in ASSAY_SPECS.items():
        recs = assay_records[assay_id]
        if len(recs) != spec["expected_singles"]:
            raise ValueError(f"Unexpected {assay_id} variant count: {len(recs)}")
        if len({r["position"] for r in recs}) != spec["expected_positions"]:
            raise ValueError(f"Unexpected {assay_id} position count")
        # Recompute Pair mean strictly from measured scores to confirm no drift/leakage
        expected_pair = [r["scores"]["pair_mean"] for r in recs]
        expected_folds = [r["fold"] for r in recs]
        add_pair_mean_oof(recs)
        for idx, r in enumerate(recs):
            if abs(r["scores"]["pair_mean"] - expected_pair[idx]) > FLOAT_TOL:
                raise ValueError(f"Pair mean mismatch for {assay_id} {r['mutant']}")
            if r["fold"] != expected_folds[idx]:
                raise ValueError(f"Fold mismatch for {assay_id} {r['mutant']}")
    cross_check_avgfp_tracked(assay_records["avGFP"])

    # 3. Rebuild full payload, summary CSV, and combiner JSON offline and verify exact match
    rebuilt_payload = build_bundle_payload(assay_records)
    if rebuilt_payload != loaded_payload:
        raise ValueError("Tracked demo/evaluate-data.js does not match deterministic offline rebuild.")

    loaded_combiner = json.loads(combiner_json.read_text(encoding="utf-8"))
    if loaded_combiner != rebuilt_payload["combiner_audit"]:
        raise ValueError("Tracked results/gfp_combiner_audit.json does not match offline rebuild.")

    fieldnames, expected_rows = build_summary_csv_rows(rebuilt_payload["assays"])
    with summary_csv.open(encoding="utf-8", newline="") as handle:
        reader = csv.DictReader(handle)
        if tuple(reader.fieldnames or ()) != fieldnames:
            raise ValueError("Tracked results/gfp_published_panel_summary.csv header mismatch.")
        actual_rows = list(reader)
    if actual_rows != expected_rows:
        raise ValueError("Tracked results/gfp_published_panel_summary.csv rows do not match offline rebuild.")

    return rebuilt_payload


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument(
        "--refresh",
        action="store_true",
        help="Download pinned ProteinGym v1.3 GFP CSVs (with SHA-256 verification) and regenerate outputs.",
    )
    mode.add_argument(
        "--check",
        action="store_true",
        help="Verify tracked results and demo/evaluate-data.js offline without network access.",
    )
    parser.add_argument(
        "--cache-dir",
        type=Path,
        default=None,
        help="Optional local cache directory for verified ProteinGym v1.3 CSVs during --refresh.",
    )
    args = parser.parse_args()
    if args.refresh:
        refresh(cache_dir=args.cache_dir)
    else:
        payload = check_offline()
        print(
            "Offline check PASSED: "
            f"avGFP={payload['assays']['avGFP']['variant_count']} singles, "
            f"cgreGFP={payload['assays']['cgreGFP']['variant_count']} singles, "
            f"{len(payload['models'])} curated models, "
            f"{payload['combiner_audit']['protocol']['total_splits']} held-out combiner splits verified."
        )


if __name__ == "__main__":
    main()
