"""Features that describe where a mutation sits in the protein sequence."""

from __future__ import annotations

import math
from collections import Counter

import numpy as np

from mutantpilot.features.aa_properties import (
    AMINO_ACIDS,
    AROMATIC,
    CHARGE,
    CHARGED,
    FLEXIBILITY,
    HYDROPATHY,
    HYDROPHOBIC,
    MAX_SASA,
    VOLUME,
)

#: Window half-widths used for local sequence composition.
DEFAULT_WINDOWS = (2, 7)


def window_residues(sequence: str, position: int, half_width: int) -> str:
    """Residues within ``half_width`` of a 1-based position, position included."""

    start = max(0, position - 1 - half_width)
    end = min(len(sequence), position + half_width)
    return sequence[start:end]


def composition_entropy(residues: str) -> float:
    """Shannon entropy (bits) of the residue composition of a sequence window."""

    if not residues:
        return 0.0
    counts = Counter(residues)
    total = sum(counts.values())
    return -sum((c / total) * math.log2(c / total) for c in counts.values())


def window_features(sequence: str, position: int, half_width: int) -> dict[str, float]:
    """Summarise the sequence neighbourhood of a position.

    The window describes the wild-type protein only, so these features are
    available for any candidate mutation, measured or not.
    """

    residues = window_residues(sequence, position, half_width)
    known = [r for r in residues if r in AMINO_ACIDS]
    if not known:
        return {}
    n = len(known)
    suffix = f"w{half_width}"
    return {
        f"window_{suffix}_hydropathy_mean": float(np.mean([HYDROPATHY[r] for r in known])),
        f"window_{suffix}_volume_mean": float(np.mean([VOLUME[r] for r in known])),
        f"window_{suffix}_flexibility_mean": float(np.mean([FLEXIBILITY[r] for r in known])),
        f"window_{suffix}_max_sasa_mean": float(np.mean([MAX_SASA[r] for r in known])),
        f"window_{suffix}_net_charge": float(sum(CHARGE[r] for r in known)),
        f"window_{suffix}_frac_hydrophobic": sum(HYDROPHOBIC[r] for r in known) / n,
        f"window_{suffix}_frac_charged": sum(CHARGED[r] for r in known) / n,
        f"window_{suffix}_frac_aromatic": sum(AROMATIC[r] for r in known) / n,
        f"window_{suffix}_frac_glycine": known.count("G") / n,
        f"window_{suffix}_frac_proline": known.count("P") / n,
        f"window_{suffix}_entropy": composition_entropy("".join(known)),
    }


def position_features(sequence: str, position: int) -> dict[str, float]:
    """Where the mutated residue sits along the chain."""

    length = len(sequence)
    from_n = position - 1
    from_c = length - position
    return {
        "position_relative": position / length,
        "position_from_nearest_terminus": float(min(from_n, from_c)),
        "position_relative_nearest_terminus": min(from_n, from_c) / length,
        "position_log_from_n_terminus": math.log1p(from_n),
        "position_log_from_c_terminus": math.log1p(from_c),
        "sequence_length": float(length),
    }
