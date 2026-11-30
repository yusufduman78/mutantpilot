"""Amino-acid property scales and substitution matrices.

Every scale is a published table, kept here as data so that feature values are
reproducible without a network call. Substitution matrices come from Biopython,
which ships the original NCBI matrices.

Sources
-------
hydropathy
    Kyte, J. & Doolittle, R. F. (1982). A simple method for displaying the
    hydropathic character of a protein. J. Mol. Biol. 157, 105-132.
volume
    Zamyatnin, A. A. (1972). Protein volume in solution. Prog. Biophys. Mol.
    Biol. 24, 107-123 (van der Waals volume, A^3).
grantham_composition / grantham_polarity / grantham_volume
    Grantham, R. (1974). Amino acid difference formula to help explain protein
    evolution. Science 185, 862-864.
helix_propensity / sheet_propensity / turn_propensity
    Chou, P. Y. & Fasman, G. D. (1978). Empirical predictions of protein
    conformation. Annu. Rev. Biochem. 47, 251-276.
flexibility
    Vihinen, M., Torkkila, E. & Riikonen, P. (1994). Accuracy of protein
    flexibility predictions. Proteins 19, 141-149 (average flexibility index).
max_sasa
    Tien, M. Z. et al. (2013). Maximum allowed solvent accessibilities of
    residues in proteins. PLoS ONE 8, e80635 (theoretical values, A^2).
molecular_weight
    Residue masses of the free amino acids (Da).
"""

from __future__ import annotations

import functools
import math

import numpy as np

AMINO_ACIDS = "ACDEFGHIKLMNPQRSTVWY"

HYDROPATHY = {
    "A": 1.8, "R": -4.5, "N": -3.5, "D": -3.5, "C": 2.5,
    "Q": -3.5, "E": -3.5, "G": -0.4, "H": -3.2, "I": 4.5,
    "L": 3.8, "K": -3.9, "M": 1.9, "F": 2.8, "P": -1.6,
    "S": -0.8, "T": -0.7, "W": -0.9, "Y": -1.3, "V": 4.2,
}

VOLUME = {
    "A": 88.6, "R": 173.4, "N": 114.1, "D": 111.1, "C": 108.5,
    "Q": 143.8, "E": 138.4, "G": 60.1, "H": 153.2, "I": 166.7,
    "L": 166.7, "K": 168.6, "M": 162.9, "F": 189.9, "P": 112.7,
    "S": 89.0, "T": 116.1, "W": 227.8, "Y": 193.6, "V": 140.0,
}

MOLECULAR_WEIGHT = {
    "A": 89.09, "R": 174.20, "N": 132.12, "D": 133.10, "C": 121.16,
    "Q": 146.15, "E": 147.13, "G": 75.07, "H": 155.16, "I": 131.17,
    "L": 131.17, "K": 146.19, "M": 149.21, "F": 165.19, "P": 115.13,
    "S": 105.09, "T": 119.12, "W": 204.23, "Y": 181.19, "V": 117.15,
}

#: Net side-chain charge at pH 7; histidine is partly protonated.
CHARGE = {
    "A": 0.0, "R": 1.0, "N": 0.0, "D": -1.0, "C": 0.0,
    "Q": 0.0, "E": -1.0, "G": 0.0, "H": 0.1, "I": 0.0,
    "L": 0.0, "K": 1.0, "M": 0.0, "F": 0.0, "P": 0.0,
    "S": 0.0, "T": 0.0, "W": 0.0, "Y": 0.0, "V": 0.0,
}

GRANTHAM_COMPOSITION = {
    "A": 0.00, "R": 0.65, "N": 1.33, "D": 1.38, "C": 2.75,
    "Q": 0.89, "E": 0.92, "G": 0.74, "H": 0.58, "I": 0.00,
    "L": 0.00, "K": 0.33, "M": 0.00, "F": 0.00, "P": 0.39,
    "S": 1.42, "T": 0.71, "W": 0.13, "Y": 0.20, "V": 0.00,
}

GRANTHAM_POLARITY = {
    "A": 8.1, "R": 10.5, "N": 11.6, "D": 13.0, "C": 5.5,
    "Q": 10.5, "E": 12.3, "G": 9.0, "H": 10.4, "I": 5.2,
    "L": 4.9, "K": 11.3, "M": 5.7, "F": 5.2, "P": 8.0,
    "S": 9.2, "T": 8.6, "W": 5.4, "Y": 6.2, "V": 5.9,
}

GRANTHAM_VOLUME = {
    "A": 31.0, "R": 124.0, "N": 56.0, "D": 54.0, "C": 55.0,
    "Q": 85.0, "E": 83.0, "G": 3.0, "H": 96.0, "I": 111.0,
    "L": 111.0, "K": 119.0, "M": 105.0, "F": 132.0, "P": 32.5,
    "S": 32.0, "T": 61.0, "W": 170.0, "Y": 136.0, "V": 84.0,
}

HELIX_PROPENSITY = {
    "A": 1.42, "R": 0.98, "N": 0.67, "D": 1.01, "C": 0.70,
    "Q": 1.11, "E": 1.51, "G": 0.57, "H": 1.00, "I": 1.08,
    "L": 1.21, "K": 1.16, "M": 1.45, "F": 1.13, "P": 0.57,
    "S": 0.77, "T": 0.83, "W": 1.08, "Y": 0.69, "V": 1.06,
}

SHEET_PROPENSITY = {
    "A": 0.83, "R": 0.93, "N": 0.89, "D": 0.54, "C": 1.19,
    "Q": 1.10, "E": 0.37, "G": 0.75, "H": 0.87, "I": 1.60,
    "L": 1.30, "K": 0.74, "M": 1.05, "F": 1.38, "P": 0.55,
    "S": 0.75, "T": 1.19, "W": 1.37, "Y": 1.47, "V": 1.70,
}

TURN_PROPENSITY = {
    "A": 0.66, "R": 0.95, "N": 1.56, "D": 1.46, "C": 1.19,
    "Q": 0.98, "E": 0.74, "G": 1.56, "H": 0.95, "I": 0.47,
    "L": 0.59, "K": 1.01, "M": 0.60, "F": 0.60, "P": 1.52,
    "S": 1.43, "T": 0.96, "W": 0.96, "Y": 1.14, "V": 0.50,
}

FLEXIBILITY = {
    "A": 0.984, "R": 1.008, "N": 1.048, "D": 1.068, "C": 0.906,
    "Q": 1.037, "E": 1.094, "G": 1.031, "H": 0.950, "I": 0.927,
    "L": 0.935, "K": 1.102, "M": 0.952, "F": 0.915, "P": 1.049,
    "S": 1.046, "T": 0.997, "W": 0.904, "Y": 0.929, "V": 0.931,
}

MAX_SASA = {
    "A": 129.0, "R": 274.0, "N": 195.0, "D": 193.0, "C": 167.0,
    "Q": 225.0, "E": 223.0, "G": 104.0, "H": 224.0, "I": 197.0,
    "L": 201.0, "K": 236.0, "M": 224.0, "F": 240.0, "P": 159.0,
    "S": 155.0, "T": 172.0, "W": 285.0, "Y": 263.0, "V": 174.0,
}

#: Side-chain hydrogen-bond donors and acceptors (heavy-atom counts).
HBOND_DONORS = {
    "A": 0, "R": 3, "N": 1, "D": 0, "C": 1, "Q": 1, "E": 0, "G": 0,
    "H": 1, "I": 0, "L": 0, "K": 1, "M": 0, "F": 0, "P": 0, "S": 1,
    "T": 1, "W": 1, "Y": 1, "V": 0,
}

HBOND_ACCEPTORS = {
    "A": 0, "R": 0, "N": 1, "D": 2, "C": 0, "Q": 1, "E": 2, "G": 0,
    "H": 1, "I": 0, "L": 0, "K": 0, "M": 1, "F": 0, "P": 0, "S": 1,
    "T": 1, "W": 0, "Y": 1, "V": 0,
}

AROMATIC = {aa: float(aa in "FWY") for aa in AMINO_ACIDS}
ALIPHATIC = {aa: float(aa in "AVLIMG") for aa in AMINO_ACIDS}
POLAR_UNCHARGED = {aa: float(aa in "STNQCY") for aa in AMINO_ACIDS}
CHARGED = {aa: float(aa in "DEKR") for aa in AMINO_ACIDS}
#: Kyte-Doolittle hydropathy above zero.
HYDROPHOBIC = {aa: float(HYDROPATHY[aa] > 0) for aa in AMINO_ACIDS}

#: Scales used to build "wild type", "mutant", and "difference" features.
SCALES: dict[str, dict[str, float]] = {
    "hydropathy": HYDROPATHY,
    "volume": VOLUME,
    "molecular_weight": MOLECULAR_WEIGHT,
    "charge": CHARGE,
    "polarity": GRANTHAM_POLARITY,
    "composition": GRANTHAM_COMPOSITION,
    "helix_propensity": HELIX_PROPENSITY,
    "sheet_propensity": SHEET_PROPENSITY,
    "turn_propensity": TURN_PROPENSITY,
    "flexibility": FLEXIBILITY,
    "max_sasa": MAX_SASA,
    "hbond_donors": {aa: float(v) for aa, v in HBOND_DONORS.items()},
    "hbond_acceptors": {aa: float(v) for aa, v in HBOND_ACCEPTORS.items()},
    "aromatic": AROMATIC,
    "aliphatic": ALIPHATIC,
    "polar_uncharged": POLAR_UNCHARGED,
    "charged": CHARGED,
}

#: Residue classes used for "does the mutation change the chemical class" features.
RESIDUE_CLASS = {
    **{aa: "hydrophobic" for aa in "AVLIMC"},
    **{aa: "aromatic" for aa in "FWY"},
    **{aa: "polar" for aa in "STNQ"},
    **{aa: "positive" for aa in "KRH"},
    **{aa: "negative" for aa in "DE"},
    "G": "small",
    "P": "proline",
}

# Grantham's constants, scaled so that the mean distance is 100.
_GRANTHAM_ALPHA = 1.833
_GRANTHAM_BETA = 0.1018
_GRANTHAM_GAMMA = 0.000399
_GRANTHAM_RHO = 50.723


def grantham_distance(wt: str, mut: str) -> float:
    """Grantham's chemical difference between two amino acids."""

    d_c = GRANTHAM_COMPOSITION[wt] - GRANTHAM_COMPOSITION[mut]
    d_p = GRANTHAM_POLARITY[wt] - GRANTHAM_POLARITY[mut]
    d_v = GRANTHAM_VOLUME[wt] - GRANTHAM_VOLUME[mut]
    return _GRANTHAM_RHO * math.sqrt(
        _GRANTHAM_ALPHA * d_c**2 + _GRANTHAM_BETA * d_p**2 + _GRANTHAM_GAMMA * d_v**2
    )


#: Substitution matrices loaded through Biopython.
SUBSTITUTION_MATRIX_NAMES = ("BLOSUM62", "BLOSUM45", "BLOSUM80", "PAM250", "PAM30")


@functools.lru_cache(maxsize=None)
def substitution_matrix(name: str) -> dict[tuple[str, str], float]:
    """Return a substitution matrix as a plain dictionary of residue pairs."""

    from Bio.Align import substitution_matrices  # imported lazily

    matrix = substitution_matrices.load(name)
    return {
        (a, b): float(matrix[a, b])
        for a in AMINO_ACIDS
        for b in AMINO_ACIDS
    }


@functools.lru_cache(maxsize=None)
def exchangeability(name: str = "BLOSUM62") -> dict[str, float]:
    """Mean substitution score of a residue against all other residues.

    A residue with a high value tolerates substitution in homologous proteins;
    a low value marks a residue that alignments rarely allow to change.
    """

    matrix = substitution_matrix(name)
    return {
        wt: float(np.mean([matrix[(wt, mut)] for mut in AMINO_ACIDS if mut != wt]))
        for wt in AMINO_ACIDS
    }
