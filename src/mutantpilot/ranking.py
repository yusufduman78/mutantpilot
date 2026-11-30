"""Turn a trained model into a ranked list of mutations to try next.

Two situations are supported.

**A protein with some measurements.** :func:`rank_assay_mutations` trains on
everything measured in that assay and then scores every single substitution of
the protein, including the ones nobody measured. The ranking is what the
project is for: an experimental team with capacity for a few dozen constructs
gets the candidates most likely to help, and the measured variants stay in the
table as a sanity check that the model agrees with known results.

**A protein with no measurements.** :func:`rank_novel_protein` pools every
assay in the panel into one training set and scores an arbitrary sequence.
Because assays are measured in different units, each assay's scores are
standardised before pooling, so the pooled model learns the shape of a
mutational landscape rather than one assay's scale.
"""

from __future__ import annotations

from collections.abc import Sequence

import numpy as np
import pandas as pd

from mutantpilot.data import load_assay
from mutantpilot.data.assays import ASSAY_IDS, assay_metadata
from mutantpilot.data.loader import AMINO_ACIDS, candidate_mutations
from mutantpilot.models import build

QUERY_ID = "query"


def pooled_training_table(
    assays: Sequence[str] = ASSAY_IDS, exclude: Sequence[str] = ()
) -> pd.DataFrame:
    """Pool several assays into one training table on a common scale.

    Each assay's measured effects are standardised to zero mean and unit
    variance, which is the only way to put growth rates, fluorescence, and
    melting temperatures in the same regression target.
    """

    frames = []
    for assay in assays:
        if assay in exclude:
            continue
        frame = load_assay(assay)
        spread = frame["dms_score"].std()
        frame = frame.assign(
            dms_score_raw=frame["dms_score"],
            dms_score=(frame["dms_score"] - frame["dms_score"].mean()) / (spread or 1.0),
        )
        frames.append(frame)
    if not frames:
        raise ValueError("No assays left to train on")
    return pd.concat(frames, ignore_index=True)


def _rank_table(frame: pd.DataFrame, predictions: np.ndarray) -> pd.DataFrame:
    table = frame.copy()
    table["predicted_effect"] = predictions
    table["percentile"] = (
        table["predicted_effect"].rank(pct=True).mul(100).round(1)
    )
    table = table.sort_values("predicted_effect", ascending=False, ignore_index=True)
    table.insert(0, "rank", np.arange(1, len(table) + 1))
    return table


def rank_assay_mutations(
    assay: str,
    model_name: str = "gbm_full",
    top_n: int | None = None,
    positions: Sequence[int] | None = None,
    only_unmeasured: bool = False,
) -> pd.DataFrame:
    """Rank every single substitution of an assay's target protein.

    The model is trained on all measured variants of that assay. Rows carry the
    measured effect where one exists, so the table can be read both as a
    prediction for untested mutations and as a check against tested ones.
    """

    measured = load_assay(assay)
    predictor = build(model_name).fit(measured)
    candidates = candidate_mutations(assay, positions=list(positions) if positions else None)
    candidates = candidates.merge(
        measured[["mutant", "dms_score"]].rename(columns={"dms_score": "measured_effect"}),
        on="mutant",
        how="left",
    )
    candidates["was_measured"] = candidates["measured_effect"].notna()
    if only_unmeasured:
        candidates = candidates[~candidates["was_measured"]].reset_index(drop=True)

    table = _rank_table(candidates, predictor.predict(candidates))
    columns = [
        "rank",
        "mutant",
        "position",
        "wt_aa",
        "mut_aa",
        "predicted_effect",
        "percentile",
        "was_measured",
        "measured_effect",
    ]
    table = table[columns]
    return table.head(top_n) if top_n else table


def rank_novel_protein(
    sequence: str,
    name: str = QUERY_ID,
    model_name: str = "gbm_sequence",
    source_assays: Sequence[str] = ASSAY_IDS,
    exclude: Sequence[str] = (),
    top_n: int | None = None,
    positions: Sequence[int] | None = None,
) -> pd.DataFrame:
    """Rank the mutations of a protein the project has no measurements for.

    Predictions are in standardised units (standard deviations of a typical
    assay's spread), because the pooled training data has no single scale.
    """

    sequence = sequence.strip().upper()
    unknown = sorted(set(sequence) - set(AMINO_ACIDS))
    if unknown:
        raise ValueError(f"Sequence contains non-standard residues: {unknown}")
    if len(sequence) < 10:
        raise ValueError("Sequence is too short to describe a protein")

    training = pooled_training_table(source_assays, exclude=exclude)
    predictor = build(model_name, sequences={name: sequence}).fit(training)

    chosen = positions or range(1, len(sequence) + 1)
    rows = [
        {
            "dms_id": name,
            "mutant": f"{sequence[position - 1]}{position}{mut}",
            "wt_aa": sequence[position - 1],
            "position": position,
            "mut_aa": mut,
        }
        for position in chosen
        for mut in AMINO_ACIDS
        if mut != sequence[position - 1]
    ]
    candidates = pd.DataFrame(rows)
    table = _rank_table(candidates, predictor.predict(candidates))
    table = table[
        ["rank", "mutant", "position", "wt_aa", "mut_aa", "predicted_effect", "percentile"]
    ]
    return table.head(top_n) if top_n else table


def hold_out_assay_ranking(
    assay: str,
    model_name: str = "gbm_sequence",
    top_fraction: float = 0.05,
) -> dict[str, float]:
    """Check the novel-protein route against measurements that exist.

    The target protein is removed from the pooled training set - not just the
    assay, but every assay of the same protein, since the panel contains two
    assays of beta-lactamase - and the sequence is then ranked as if it had
    never been measured. The picks are compared with the measurements that were
    held back, which is the honest version of the "brand new protein" claim.

    The result also records the identity of the closest protein still in the
    training set, because a close relative left in makes the task easier.
    """

    from mutantpilot.alignment import needleman_wunsch

    measured = load_assay(assay)
    meta = assay_metadata(assay)
    same_protein = tuple(
        other
        for other in ASSAY_IDS
        if assay_metadata(other).uniprot_id == meta.uniprot_id
    )
    remaining = [a for a in ASSAY_IDS if a not in same_protein]
    closest = max(
        (
            (needleman_wunsch(meta.target_seq, assay_metadata(a).target_seq).identity, a)
            for a in remaining
        ),
        default=(float("nan"), ""),
    )
    ranking = rank_novel_protein(
        meta.target_seq,
        name=f"holdout_{assay}",
        model_name=model_name,
        exclude=same_protein,
    )
    merged = ranking.merge(measured[["mutant", "dms_score"]], on="mutant", how="inner")
    from mutantpilot.evaluation.metrics import spearman, top_k_enrichment, top_k_recall

    depth = max(1, int(round(len(merged) * top_fraction)))
    picks = merged.nlargest(depth, "predicted_effect")
    return {
        "dms_id": assay,
        "model": model_name,
        "n_training_assays_excluded": len(same_protein),
        "closest_training_protein": closest[1],
        "closest_training_identity": round(float(closest[0]), 3),
        "n_evaluated": len(merged),
        "spearman": spearman(merged["dms_score"], merged["predicted_effect"]),
        f"recall_top{int(top_fraction * 100)}pct": top_k_recall(
            merged["dms_score"], merged["predicted_effect"], fraction=top_fraction
        ),
        f"enrichment_top{int(top_fraction * 100)}pct": top_k_enrichment(
            merged["dms_score"], merged["predicted_effect"], fraction=top_fraction
        ),
        "mean_measured_effect_of_picks": float(picks["dms_score"].mean()),
        "mean_measured_effect_overall": float(merged["dms_score"].mean()),
    }
