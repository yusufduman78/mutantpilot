"""Retrospective evaluation of sequence-only features on the measured GFP variants.

Runs on the analysis table already in this repository
(``results/gfp_rank_plot_inputs.csv``, 1,084 single-substitution records of the
Sarkisyan 2016 avGFP assay) and compares three orderings of the same held-out
variants, matched one to one by variant ID:

* a supervised model built only from properties of the substitution,
* the amino-acid-pair training mean recorded in that table,
* the published ESM-1v ensemble score recorded in that table.

Folds are the five held-out-position folds of that table, so no position is ever
shared between training and test. Nothing here is fetched from the network, and
no measurement is used as an input feature.

Usage::

    python3 scripts/evaluate_gfp_sequence_features.py
    python3 scripts/evaluate_gfp_sequence_features.py --write-predictions

Requires numpy, pandas, scipy and scikit-learn. Estimators are seeded and run
single-threaded, so one environment reproduces its own output exactly; small
differences across library versions are expected, and ``--check-predictions``
reports them against the committed table instead of overwriting it.
"""

from __future__ import annotations

import argparse
import hashlib
from io import BytesIO
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.stats import spearmanr
from sklearn.ensemble import GradientBoostingRegressor, RandomForestRegressor
from sklearn.linear_model import RidgeCV
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

from evaluate_avgfp_budget import SOURCE as ANALYSIS_TABLE, SOURCE_SHA256

REPO_ROOT = Path(__file__).resolve().parents[1]
PREDICTIONS_TABLE = REPO_ROOT / "results" / "gfp_sequence_feature_predictions.csv"

AMINO_ACIDS = "ACDEFGHIKLMNPQRSTVWY"

# avGFP (UniProt P42212) as distributed in the ProteinGym reference metadata for
# GFP_AEQVI_Sarkisyan_2016; 238 residues. Every variant ID in the analysis table
# is checked against this sequence before anything is fitted.
TARGET_SEQUENCE = (
    "MSKGEELFTGVVPILVELDGDVNGHKFSVSGEGEGDATYGKLTLKFICTTGKLPVPWPTL"
    "VTTLSYGVQCFSRYPDHMKQHDFFKSAMPEGYVQERTIFFKDDGNYKTRAEVKFEGDTLV"
    "NRIELKGIDFKEDGNILGHKLEYNYNSHNVYIMADKQKNGIKVNFKIRHNIEDGSVQLAD"
    "HYQQNTPIGDGPVLLPDNHYLSTQSALSKDPNEKRDHMVLLEFVTAAGITHGMDELYK"
)

# Grantham's three property scales and his published constants.
_GRANTHAM_COMPOSITION = {"A": 0, "C": 2.75, "D": 1.38, "E": 0.92, "F": 0, "G": 0.74, "H": 0.58, "I": 0, "K": 0.33, "L": 0, "M": 0, "N": 1.33, "P": 0.39, "Q": 0.89, "R": 0.65, "S": 1.42, "T": 0.71, "V": 0, "W": 0.13, "Y": 0.2}
_GRANTHAM_POLARITY = {"A": 8.1, "C": 5.5, "D": 13, "E": 12.3, "F": 5.2, "G": 9, "H": 10.4, "I": 5.2, "K": 11.3, "L": 4.9, "M": 5.7, "N": 11.6, "P": 8, "Q": 10.5, "R": 10.5, "S": 9.2, "T": 8.6, "V": 5.9, "W": 5.4, "Y": 6.2}
_GRANTHAM_VOLUME = {"A": 31, "C": 55, "D": 54, "E": 83, "F": 132, "G": 3, "H": 96, "I": 111, "K": 119, "L": 111, "M": 105, "N": 56, "P": 32.5, "Q": 85, "R": 124, "S": 32, "T": 61, "V": 84, "W": 170, "Y": 136}
_GRANTHAM_ALPHA, _GRANTHAM_BETA, _GRANTHAM_GAMMA, _GRANTHAM_RHO = 1.833, 0.1018, 0.000399, 50.723

# Published per-residue scales.
_HYDROPATHY = {"A": 1.8, "C": 2.5, "D": -3.5, "E": -3.5, "F": 2.8, "G": -0.4, "H": -3.2, "I": 4.5, "K": -3.9, "L": 3.8, "M": 1.9, "N": -3.5, "P": -1.6, "Q": -3.5, "R": -4.5, "S": -0.8, "T": -0.7, "V": 4.2, "W": -0.9, "Y": -1.3}
_VOLUME = {"A": 88.6, "C": 108.5, "D": 111.1, "E": 138.4, "F": 189.9, "G": 60.1, "H": 153.2, "I": 166.7, "K": 168.6, "L": 166.7, "M": 162.9, "N": 114.1, "P": 112.7, "Q": 143.8, "R": 173.4, "S": 89, "T": 116.1, "V": 140, "W": 227.8, "Y": 193.6}
_CHARGE = {"A": 0, "C": 0, "D": -1, "E": -1, "F": 0, "G": 0, "H": 0.1, "I": 0, "K": 1, "L": 0, "M": 0, "N": 0, "P": 0, "Q": 0, "R": 1, "S": 0, "T": 0, "V": 0, "W": 0, "Y": 0}
_FLEXIBILITY = {"A": 0.984, "C": 0.906, "D": 1.068, "E": 1.094, "F": 0.915, "G": 1.031, "H": 0.95, "I": 0.927, "K": 1.102, "L": 0.935, "M": 0.952, "N": 1.048, "P": 1.049, "Q": 1.037, "R": 1.008, "S": 1.046, "T": 0.997, "V": 0.931, "W": 0.904, "Y": 0.929}
_HELIX = {"A": 1.42, "C": 0.7, "D": 1.01, "E": 1.51, "F": 1.13, "G": 0.57, "H": 1, "I": 1.08, "K": 1.16, "L": 1.21, "M": 1.45, "N": 0.67, "P": 0.57, "Q": 1.11, "R": 0.98, "S": 0.77, "T": 0.83, "V": 1.06, "W": 1.08, "Y": 0.69}
_SHEET = {"A": 0.83, "C": 1.19, "D": 0.54, "E": 0.37, "F": 1.38, "G": 0.75, "H": 0.87, "I": 1.6, "K": 0.74, "L": 1.3, "M": 1.05, "N": 0.89, "P": 0.55, "Q": 1.1, "R": 0.93, "S": 0.75, "T": 1.19, "V": 1.7, "W": 1.37, "Y": 1.47}
_MAX_SASA = {"A": 129, "C": 167, "D": 193, "E": 223, "F": 240, "G": 104, "H": 224, "I": 197, "K": 236, "L": 201, "M": 224, "N": 195, "P": 159, "Q": 225, "R": 274, "S": 155, "T": 172, "V": 174, "W": 285, "Y": 263}
_WEIGHT = {"A": 89.09, "C": 121.16, "D": 133.1, "E": 147.13, "F": 165.19, "G": 75.07, "H": 155.16, "I": 131.17, "K": 146.19, "L": 131.17, "M": 149.21, "N": 132.12, "P": 115.13, "Q": 146.15, "R": 174.2, "S": 105.09, "T": 119.12, "V": 117.15, "W": 204.23, "Y": 181.19}

_SCALES = {
    "hydropathy": _HYDROPATHY,
    "volume": _VOLUME,
    "charge": _CHARGE,
    "flexibility": _FLEXIBILITY,
    "helix_propensity": _HELIX,
    "sheet_propensity": _SHEET,
    "max_sasa": _MAX_SASA,
    "weight": _WEIGHT,
}

# BLOSUM62, one row per residue in the order of AMINO_ACIDS.
_BLOSUM62_ROWS = {
    "A": "4 0 -2 -1 -2 0 -2 -1 -1 -1 -1 -2 -1 -1 -1 1 0 0 -3 -2",
    "C": "0 9 -3 -4 -2 -3 -3 -1 -3 -1 -1 -3 -3 -3 -3 -1 -1 -1 -2 -2",
    "D": "-2 -3 6 2 -3 -1 -1 -3 -1 -4 -3 1 -1 0 -2 0 -1 -3 -4 -3",
    "E": "-1 -4 2 5 -3 -2 0 -3 1 -3 -2 0 -1 2 0 0 -1 -2 -3 -2",
    "F": "-2 -2 -3 -3 6 -3 -1 0 -3 0 0 -3 -4 -3 -3 -2 -2 -1 1 3",
    "G": "0 -3 -1 -2 -3 6 -2 -4 -2 -4 -3 0 -2 -2 -2 0 -2 -3 -2 -3",
    "H": "-2 -3 -1 0 -1 -2 8 -3 -1 -3 -2 1 -2 0 0 -1 -2 -3 -2 2",
    "I": "-1 -1 -3 -3 0 -4 -3 4 -3 2 1 -3 -3 -3 -3 -2 -1 3 -3 -1",
    "K": "-1 -3 -1 1 -3 -2 -1 -3 5 -2 -1 0 -1 1 2 0 -1 -2 -3 -2",
    "L": "-1 -1 -4 -3 0 -4 -3 2 -2 4 2 -3 -3 -2 -2 -2 -1 1 -2 -1",
    "M": "-1 -1 -3 -2 0 -3 -2 1 -1 2 5 -2 -2 0 -1 -1 -1 1 -1 -1",
    "N": "-2 -3 1 0 -3 0 1 -3 0 -3 -2 6 -2 0 0 1 0 -3 -4 -2",
    "P": "-1 -3 -1 -1 -4 -2 -2 -3 -1 -3 -2 -2 7 -1 -2 -1 -1 -2 -4 -3",
    "Q": "-1 -3 0 2 -3 -2 0 -3 1 -2 0 0 -1 5 1 0 -1 -2 -2 -1",
    "R": "-1 -3 -2 0 -3 -2 0 -3 2 -2 -1 0 -2 1 5 -1 -1 -3 -3 -2",
    "S": "1 -1 0 0 -2 0 -1 -2 0 -2 -1 1 -1 0 -1 4 1 -2 -3 -2",
    "T": "0 -1 -1 -1 -2 -2 -2 -1 -1 -1 -1 0 -1 -1 -1 1 5 0 -2 -2",
    "V": "0 -1 -3 -2 -1 -3 -3 3 -2 1 1 -3 -2 -2 -3 -2 0 4 -3 -1",
    "W": "-3 -2 -4 -3 1 -2 -2 -3 -3 -2 -1 -4 -4 -2 -3 -3 -2 -3 11 2",
    "Y": "-2 -2 -3 -2 3 -3 2 -1 -2 -1 -1 -2 -3 -1 -2 -2 -2 -1 2 7",
}

_BLOSUM62 = {
    (wt, mut): float(score)
    for wt, row in _BLOSUM62_ROWS.items()
    for mut, score in zip(AMINO_ACIDS, row.split())
}

WINDOW = 5


def grantham_distance(wt: str, mut: str) -> float:
    """Grantham's chemical difference between two residues."""

    d_c = _GRANTHAM_COMPOSITION[wt] - _GRANTHAM_COMPOSITION[mut]
    d_p = _GRANTHAM_POLARITY[wt] - _GRANTHAM_POLARITY[mut]
    d_v = _GRANTHAM_VOLUME[wt] - _GRANTHAM_VOLUME[mut]
    return _GRANTHAM_RHO * float(
        np.sqrt(_GRANTHAM_ALPHA * d_c**2 + _GRANTHAM_BETA * d_p**2 + _GRANTHAM_GAMMA * d_v**2)
    )


def features(table: pd.DataFrame) -> pd.DataFrame:
    """Describe each substitution with numbers taken only from the sequence."""

    rows = []
    for wt, position, mut in zip(table["wt_aa"], table["position"], table["mut_aa"]):
        start, stop = max(0, position - 1 - WINDOW), min(len(TARGET_SEQUENCE), position + WINDOW)
        window = TARGET_SEQUENCE[start:stop]
        row: dict[str, float] = {}
        for residue in AMINO_ACIDS:
            row[f"wt_is_{residue}"] = float(wt == residue)
            row[f"mut_is_{residue}"] = float(mut == residue)
        row["blosum62"] = _BLOSUM62[(wt, mut)]
        row["blosum62_vs_self"] = _BLOSUM62[(wt, mut)] - _BLOSUM62[(wt, wt)]
        row["grantham_distance"] = grantham_distance(wt, mut)
        for name, scale in _SCALES.items():
            row[f"{name}_wt"] = scale[wt]
            row[f"{name}_delta"] = scale[mut] - scale[wt]
        row["position"] = float(position)
        row["relative_position"] = position / len(TARGET_SEQUENCE)
        row["distance_to_terminus"] = float(min(position - 1, len(TARGET_SEQUENCE) - position))
        row["window_hydropathy"] = float(np.mean([_HYDROPATHY[a] for a in window]))
        row["window_volume"] = float(np.mean([_VOLUME[a] for a in window]))
        row["window_flexibility"] = float(np.mean([_FLEXIBILITY[a] for a in window]))
        row["window_glycine_fraction"] = window.count("G") / len(window)
        row["window_charged_fraction"] = sum(_CHARGE[a] != 0 for a in window) / len(window)
        rows.append(row)
    return pd.DataFrame(rows, index=table.index)


def models() -> dict[str, object]:
    """The three estimators, each fitted on sequence features alone."""

    return {
        "ridge": make_pipeline(StandardScaler(), RidgeCV(alphas=np.logspace(-2, 3, 20))),
        "gradient_boosting": GradientBoostingRegressor(
            n_estimators=400, learning_rate=0.05, max_depth=3, subsample=0.8, random_state=42
        ),
        "random_forest": RandomForestRegressor(
            n_estimators=400, min_samples_leaf=2, random_state=42, n_jobs=1
        ),
    }


def load_table() -> pd.DataFrame:
    """Read the checked-in analysis table and parse its variant IDs."""

    data = ANALYSIS_TABLE.read_bytes()
    if hashlib.sha256(data).hexdigest() != SOURCE_SHA256:
        raise ValueError("Expected the pinned avGFP held-out comparison table.")
    table = pd.read_csv(BytesIO(data))
    parsed = table["mutant"].str.extract(r"^([A-Z])(\d+)([A-Z])$")
    if parsed.isna().any().any():
        raise ValueError("every variant ID must name one substitution")
    table["wt_aa"] = parsed[0]
    table["position"] = parsed[1].astype(int)
    table["mut_aa"] = parsed[2]
    wrong = [
        mutant
        for mutant, wt, position in zip(table["mutant"], table["wt_aa"], table["position"])
        if TARGET_SEQUENCE[position - 1] != wt
    ]
    if wrong:
        raise ValueError(f"variant IDs disagree with the target sequence: {wrong[:5]}")
    return table


def spearman(measured: pd.Series, predicted) -> float:
    return float(spearmanr(measured, predicted).statistic)


def evaluate_fold(table: pd.DataFrame, fold: int) -> pd.DataFrame:
    """Fit Emir's three estimators and return predictions for one archived fold."""

    test = table[table["fold"] == fold]
    train = table[table["fold"] != fold]
    if test.empty or train.empty:
        raise ValueError(f"fold {fold} must have training and test records")
    if set(test["position"]) & set(train["position"]):
        raise ValueError(f"fold {fold} shares positions with its training set")
    x_train, x_test = features(train), features(test)
    predictions = test[
        ["mutant", "fold", "position", "measured_score", "pair_mean", "esm1v_score"]
    ].copy()
    for name, estimator in models().items():
        estimator.fit(x_train, train["measured_score"])
        predictions[name] = estimator.predict(x_test)
    return predictions


def evaluate(table: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Score every variant once, from a model that never saw its position."""

    held_out = [evaluate_fold(table, fold) for fold in sorted(table["fold"].unique())]
    predictions = pd.concat(held_out, ignore_index=True)

    methods = [*models(), "pair_mean", "esm1v_score"]
    per_fold = []
    for fold, part in predictions.groupby("fold"):
        for method in methods:
            per_fold.append(
                {
                    "fold": int(fold),
                    "n": len(part),
                    "method": method,
                    "spearman": spearman(part["measured_score"], part[method]),
                }
            )
    summary = pd.DataFrame(per_fold)
    return predictions, summary


def report(predictions: pd.DataFrame, summary: pd.DataFrame) -> None:
    wide = summary.pivot(index="method", columns="fold", values="spearman")
    weights = summary.pivot(index="method", columns="fold", values="n")
    wide["weighted"] = (wide * weights).sum(axis=1) / weights.sum(axis=1)
    wide["pooled"] = [
        spearman(predictions["measured_score"], predictions[method]) for method in wide.index
    ]
    print(f"{len(predictions)} measured variants, {predictions['position'].nunique()} positions, "
          f"{predictions['fold'].nunique()} held-out-position folds")
    print("\nSpearman correlation with measured fluorescence")
    print(wide.sort_values("weighted", ascending=False).round(4).to_string())


def check(predictions: pd.DataFrame) -> None:
    """Compare this run with the committed table, and say where it differs."""

    committed = pd.read_csv(PREDICTIONS_TABLE)
    merged = predictions.merge(committed, on="mutant", suffixes=("", "_committed"))
    if len(merged) != len(committed) or len(merged) != len(predictions):
        raise ValueError("the committed table and this run cover different variants")
    print(f"\ncompared with the committed table ({len(merged)} variants)")
    for name in models():
        delta = (merged[name] - merged[f"{name}_committed"]).abs()
        print(f"  {name:18s} largest per-variant difference {delta.max():.2e}, "
              f"mean {delta.mean():.2e}")
    print("  library versions differing from the recorded environment move these "
          "values slightly; see the research note")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--write-predictions",
        action="store_true",
        help=f"write the per-variant table to {PREDICTIONS_TABLE.relative_to(REPO_ROOT)}",
    )
    parser.add_argument(
        "--check-predictions",
        action="store_true",
        help="compare this run with the committed per-variant table without changing it",
    )
    args = parser.parse_args()
    predictions, summary = evaluate(load_table())
    report(predictions, summary)
    if args.check_predictions:
        check(predictions)
    if args.write_predictions:
        predictions.to_csv(PREDICTIONS_TABLE, index=False)
        print(f"\nwrote {PREDICTIONS_TABLE.relative_to(REPO_ROOT)} ({len(predictions)} rows)")


if __name__ == "__main__":
    main()
