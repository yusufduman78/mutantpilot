"""Does a model trained on one protein say anything useful about another?

This is the question that decides whether a tool like MutantPilot is of any use
on a protein nobody has scanned yet. Three transfers are measured:

:func:`measurement_transfer`
    No model at all: take the measured effect of the *same* substitution in a
    related protein, found through a global alignment, and use it directly as
    the prediction. This is the ceiling that any transfer method is competing
    with, and it only exists for related targets.
:func:`homologue_site_transfer`
    Use how tolerant the *aligned position* was in the related protein,
    averaged over all substitutions measured there. This needs the homologue's
    measurements but not the same substitution.
:func:`model_transfer`
    Train a supervised model on one assay and apply it to another with no
    retraining, using only sequence-derived features. Run over every ordered
    pair, this says how much of what a model learns is about proteins in
    general rather than about the one it was trained on.
"""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass

import numpy as np
import pandas as pd

from mutantpilot.alignment import needleman_wunsch
from mutantpilot.data import load_assay
from mutantpilot.data.assays import ASSAY_IDS, assay_metadata
from mutantpilot.evaluation.metrics import evaluate, spearman
from mutantpilot.models import build

#: Pairs worth reporting on their own: the same protein measured twice, two
#: orthologues of one enzyme, and an unrelated pair as a control.
NOTABLE_PAIRS: tuple[tuple[str, str, str], ...] = (
    (
        "BLAT_ECOLX_Firnberg_2014",
        "BLAT_ECOLX_Stiffler_2015",
        "same protein, two assays",
    ),
    (
        "TRPC_SACS2_Chan_2017",
        "TRPC_THEMA_Chan_2017",
        "orthologues of one enzyme",
    ),
    (
        "SUMO1_HUMAN_Weile_2017",
        "UBC9_HUMAN_Weile_2017",
        "same pathway, unrelated sequences",
    ),
    (
        "CCDB_ECOLI_Tripathi_2016",
        "PTEN_HUMAN_Mighell_2018",
        "unrelated control",
    ),
)


@dataclass(frozen=True)
class PairAlignment:
    """A global alignment between two assay targets, with its position map."""

    source: str
    target: str
    identity: float
    similarity: float
    score: float
    aligned_length: int
    n_mapped_positions: int
    position_map: dict[int, int]


def align_targets(source: str, target: str, matrix_name: str = "BLOSUM62") -> PairAlignment:
    """Align two assay targets and keep the position correspondence."""

    source_meta = assay_metadata(source)
    target_meta = assay_metadata(target)
    alignment = needleman_wunsch(
        source_meta.target_seq, target_meta.target_seq, matrix_name=matrix_name
    )
    mapping = alignment.position_map()
    return PairAlignment(
        source=source,
        target=target,
        identity=alignment.identity,
        similarity=alignment.similarity(matrix_name),
        score=alignment.score,
        aligned_length=alignment.length,
        n_mapped_positions=len(mapping),
        position_map=mapping,
    )


def _matched_variants(source: str, target: str) -> tuple[pd.DataFrame, PairAlignment]:
    """Variants of the target that have an aligned counterpart in the source."""

    alignment = align_targets(source, target)
    source_frame = load_assay(source)
    target_frame = load_assay(target)

    # Map source positions onto target positions, then join on (position, mutant residue).
    source_frame = source_frame.assign(
        mapped_position=source_frame["position"].map(alignment.position_map)
    ).dropna(subset=["mapped_position"])
    source_frame["mapped_position"] = source_frame["mapped_position"].astype(int)

    merged = target_frame.merge(
        source_frame[["mapped_position", "mut_aa", "dms_score"]].rename(
            columns={"mapped_position": "position", "dms_score": "source_score"}
        ),
        on=["position", "mut_aa"],
        how="inner",
    )
    return merged, alignment


def measurement_transfer(source: str, target: str) -> dict:
    """Predict a variant's effect with the same substitution in a relative."""

    merged, alignment = _matched_variants(source, target)
    row = {
        "source": source,
        "target": target,
        "method": "measurement_transfer",
        "identity": round(alignment.identity, 3),
        "n_matched_variants": len(merged),
    }
    if len(merged) < 10:
        row.update({"spearman": float("nan"), "n": len(merged)})
        return row
    row.update(evaluate(merged["dms_score"].to_numpy(), merged["source_score"].to_numpy()))
    return row


def homologue_site_transfer(source: str, target: str) -> dict:
    """Predict from how tolerant the aligned position was in the relative."""

    alignment = align_targets(source, target)
    source_frame = load_assay(source)
    target_frame = load_assay(target)

    site_mean = source_frame.groupby("position")["dms_score"].mean()
    # Expressed in standard deviations so the two assays' units do not matter.
    site_z = (site_mean - site_mean.mean()) / (site_mean.std() or 1.0)

    inverse = {t: s for s, t in alignment.position_map.items()}
    predictions = (
        target_frame["position"].map(inverse).map(site_z).to_numpy(dtype=float)
    )
    keep = np.isfinite(predictions)
    row = {
        "source": source,
        "target": target,
        "method": "homologue_site_transfer",
        "identity": round(alignment.identity, 3),
        "n_matched_variants": int(keep.sum()),
    }
    if keep.sum() < 10:
        row.update({"spearman": float("nan"), "n": int(keep.sum())})
        return row
    row.update(
        evaluate(target_frame["dms_score"].to_numpy()[keep], predictions[keep])
    )
    return row


def model_transfer(
    source: str,
    target: str,
    model_name: str = "gbm_sequence",
    source_predictor=None,
) -> dict:
    """Train on one assay, predict another, with no retraining."""

    predictor = source_predictor or build(model_name).fit(load_assay(source))
    target_frame = load_assay(target)
    predictions = predictor.predict(target_frame)
    alignment = align_targets(source, target)
    row = {
        "source": source,
        "target": target,
        "method": f"model_transfer:{model_name}",
        "identity": round(alignment.identity, 3),
        "n_matched_variants": len(target_frame),
    }
    row.update(evaluate(target_frame["dms_score"].to_numpy(), predictions))
    return row


def run_transfer_matrix(
    assays: Sequence[str] = ASSAY_IDS, model_name: str = "gbm_sequence"
) -> pd.DataFrame:
    """Every ordered pair: train on one assay, rank another.

    The diagonal is left out, since training and testing on the same assay is
    what the cross-validated benchmark already measures.
    """

    rows = []
    for source in assays:
        predictor = build(model_name).fit(load_assay(source))
        for target in assays:
            if source == target:
                continue
            rows.append(model_transfer(source, target, model_name, source_predictor=predictor))
    return pd.DataFrame(rows)


def run_notable_pairs(
    pairs: Sequence[tuple[str, str, str]] = NOTABLE_PAIRS,
    model_name: str = "gbm_sequence",
) -> pd.DataFrame:
    """Compare all three transfer routes on the pairs worth discussing."""

    rows = []
    for source, target, relationship in pairs:
        for direction in ((source, target), (target, source)):
            a, b = direction
            for function in (measurement_transfer, homologue_site_transfer):
                row = function(a, b)
                row["relationship"] = relationship
                rows.append(row)
            row = model_transfer(a, b, model_name)
            row["relationship"] = relationship
            rows.append(row)
    return pd.DataFrame(rows)


def pair_alignment_table(
    pairs: Sequence[tuple[str, str, str]] = NOTABLE_PAIRS,
) -> pd.DataFrame:
    """How related each reported pair actually is."""

    rows = []
    for source, target, relationship in pairs:
        alignment = align_targets(source, target)
        rows.append(
            {
                "source": source,
                "target": target,
                "relationship": relationship,
                "alignment_score": alignment.score,
                "identity": round(alignment.identity, 3),
                "similarity": round(alignment.similarity, 3),
                "aligned_length": alignment.aligned_length,
                "mapped_positions": alignment.n_mapped_positions,
            }
        )
    return pd.DataFrame(rows)


def within_assay_reference(assay: str, model_name: str = "gbm_sequence") -> float:
    """Spearman of the same model trained on the assay itself (random folds).

    Used as the yardstick a transferred model is compared against.
    """

    frame = load_assay(assay)
    if "fold_random_5" not in frame.columns:
        raise ValueError(f"{assay} has no published random folds")
    scores = []
    for fold in sorted(frame["fold_random_5"].unique()):
        train = frame[frame["fold_random_5"] != fold]
        test = frame[frame["fold_random_5"] == fold]
        predictor = build(model_name).fit(train)
        scores.append(spearman(test["dms_score"], predictor.predict(test)))
    return float(np.mean(scores))
