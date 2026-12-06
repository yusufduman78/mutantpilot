"""Load assay measurements into one tidy table per assay."""

from __future__ import annotations

import pandas as pd

from mutantpilot.data.assays import ASSAY_IDS, assay_metadata
from mutantpilot.data.download import FOLD_COLUMNS, download_assay
from mutantpilot.paths import raw_dir

#: The 20 standard amino acids, in the order used for one-hot features.
AMINO_ACIDS = "ACDEFGHIKLMNPQRSTVWY"

TIDY_COLUMNS = [
    "dms_id",
    "mutant",
    "wt_aa",
    "position",
    "mut_aa",
    "dms_score",
]


class MeasurementError(RuntimeError):
    """Raised when an assay file does not agree with the assay metadata."""


def _parse_mutants(frame: pd.DataFrame, assay: str) -> pd.DataFrame:
    tokens = frame["mutant"].astype(str)
    multiple = tokens.str.contains(":")
    if multiple.any():
        # The panel is a single-substitution benchmark; keep that guarantee explicit.
        frame = frame[~multiple].copy()
        tokens = frame["mutant"].astype(str)
    parsed = pd.DataFrame(
        {
            "dms_id": assay,
            "mutant": tokens.to_numpy(),
            "wt_aa": tokens.str[0].to_numpy(),
            "position": tokens.str[1:-1].astype(int).to_numpy(),
            "mut_aa": tokens.str[-1].to_numpy(),
            "dms_score": frame["DMS_score"].astype(float).to_numpy(),
        }
    )
    if "DMS_score_bin" in frame.columns:
        parsed["dms_score_bin"] = frame["DMS_score_bin"].astype(int).to_numpy()
    for column in FOLD_COLUMNS:
        if column in frame.columns:
            parsed[column] = frame[column].astype(int).to_numpy()
    return parsed


def load_assay(assay: str, download: bool = True) -> pd.DataFrame:
    """Return one assay as a tidy table of single substitutions.

    Columns: ``dms_id``, ``mutant``, ``wt_aa``, ``position``, ``mut_aa``,
    ``dms_score``, plus ``dms_score_bin`` and the ProteinGym ``fold_*`` columns
    when the source file carries them.

    The wild-type residue of every row is checked against the target sequence,
    so a mismatched file fails here rather than silently producing features for
    the wrong protein.
    """

    path = raw_dir() / f"{assay}.csv"
    if not path.exists():
        if not download:
            raise FileNotFoundError(
                f"{path} is missing. Run `mutantpilot download` to fetch the panel."
            )
        download_assay(assay)

    frame = pd.read_csv(path)
    parsed = _parse_mutants(frame, assay)

    meta = assay_metadata(assay)
    sequence = meta.target_seq
    out_of_range = parsed["position"].gt(len(sequence)) | parsed["position"].lt(1)
    if out_of_range.any():
        raise MeasurementError(
            f"{assay}: {int(out_of_range.sum())} mutations fall outside the target sequence"
        )
    expected = parsed["position"].map(lambda p: sequence[p - 1])
    mismatched = expected.to_numpy() != parsed["wt_aa"].to_numpy()
    if mismatched.any():
        example = parsed.loc[mismatched, "mutant"].iloc[0]
        raise MeasurementError(
            f"{assay}: wild-type residue disagrees with the target sequence "
            f"(for example {example})"
        )

    unknown = ~parsed["mut_aa"].isin(list(AMINO_ACIDS))
    if unknown.any():
        parsed = parsed[~unknown].copy()

    parsed = parsed.sort_values(["position", "mut_aa"], ignore_index=True)
    return parsed


def load_assays(
    assays: list[str] | tuple[str, ...] | None = None, download: bool = True
) -> dict[str, pd.DataFrame]:
    """Load several assays, keyed by assay id."""

    return {assay: load_assay(assay, download=download) for assay in (assays or ASSAY_IDS)}


def candidate_mutations(
    assay: str,
    positions: list[int] | None = None,
    exclude_wildtype: bool = True,
) -> pd.DataFrame:
    """Every single substitution of an assay's target, measured or not.

    This is what the ranking stage scores: a model trained on the measured
    variants is asked about the full mutational landscape of the protein.
    """

    meta = assay_metadata(assay)
    sequence = meta.target_seq
    chosen = positions or range(1, len(sequence) + 1)
    rows = []
    for position in chosen:
        wt = sequence[position - 1]
        for mut in AMINO_ACIDS:
            if exclude_wildtype and mut == wt:
                continue
            rows.append(
                {
                    "dms_id": assay,
                    "mutant": f"{wt}{position}{mut}",
                    "wt_aa": wt,
                    "position": position,
                    "mut_aa": mut,
                }
            )
    return pd.DataFrame(rows)
