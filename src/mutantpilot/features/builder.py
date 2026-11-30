"""Turn substitutions into a numeric feature matrix.

Features are grouped so that experiments can switch groups on and off and
report what each one is worth:

``identity``
    One-hot encoding of the wild-type and the mutant residue. This is the
    representation the ProteinGym supervised benchmark calls "one-hot".
``substitution``
    Scores from substitution matrices (BLOSUM45/62/80, PAM30/250), Grantham's
    chemical distance, and how exchangeable each residue is on average. These
    carry the evolutionary signal of the alignment matrices from the course
    material into a mutation-effect model.
``physchem``
    Wild-type value, mutant value, and signed and absolute change for 17
    published amino-acid scales, plus flags for the chemical changes that
    usually matter (charge gained or lost, proline or glycine introduced,
    buried-to-polar swaps).
``position``
    Where the residue sits along the chain and how far it is from a terminus.
``window``
    Composition of the wild-type sequence around the mutated residue.
``site_statistics``
    How tolerant the mutated position looked *in the training data*: mean,
    spread, and count of measured effects at that site, and the average effect
    of the incoming residue elsewhere in the protein. These features are fitted
    on the training fold only; at prediction time an unseen site falls back to
    the training-set average and is flagged, so the group can be compared
    honestly against splits that hold whole positions out.

Only ``site_statistics`` needs fitting; every other group is a pure function of
the sequence and the substitution, which is what makes it possible to score
mutations that were never measured.
"""

from __future__ import annotations

from dataclasses import dataclass, field

import numpy as np
import pandas as pd
from sklearn.model_selection import KFold

from mutantpilot.data.assays import assay_metadata
from mutantpilot.features.aa_properties import (
    AMINO_ACIDS,
    CHARGE,
    HYDROPATHY,
    RESIDUE_CLASS,
    SCALES,
    SUBSTITUTION_MATRIX_NAMES,
    exchangeability,
    grantham_distance,
    substitution_matrix,
)
from mutantpilot.features.sequence import DEFAULT_WINDOWS, position_features, window_features

FEATURE_GROUPS = (
    "identity",
    "substitution",
    "physchem",
    "position",
    "window",
    "site_statistics",
)

#: Inner folds used to encode the training fold's own site statistics, and the
#: share of training sites encoded as if they had never been measured (see
#: ``FeatureBuilder.fit_transform``).
SITE_STATISTICS_INNER_FOLDS = 5
UNSEEN_SITE_FRACTION = 0.2

#: Groups that depend only on the sequence and the substitution.
SEQUENCE_ONLY_GROUPS = tuple(g for g in FEATURE_GROUPS if g != "site_statistics")


def _identity_features(frame: pd.DataFrame) -> pd.DataFrame:
    out = {}
    for aa in AMINO_ACIDS:
        out[f"wt_is_{aa}"] = (frame["wt_aa"] == aa).astype(float)
        out[f"mut_is_{aa}"] = (frame["mut_aa"] == aa).astype(float)
    return pd.DataFrame(out, index=frame.index)


def _substitution_features(frame: pd.DataFrame) -> pd.DataFrame:
    wt = frame["wt_aa"].to_numpy()
    mut = frame["mut_aa"].to_numpy()
    out: dict[str, np.ndarray] = {}
    for name in SUBSTITUTION_MATRIX_NAMES:
        matrix = substitution_matrix(name)
        key = name.lower()
        out[key] = np.array([matrix[(w, m)] for w, m in zip(wt, mut)], dtype=float)
        # How much worse the substitution scores than keeping the residue.
        out[f"{key}_vs_self"] = np.array(
            [matrix[(w, m)] - matrix[(w, w)] for w, m in zip(wt, mut)], dtype=float
        )
    exch = exchangeability("BLOSUM62")
    out["blosum62_exchangeability_wt"] = np.array([exch[w] for w in wt], dtype=float)
    out["blosum62_exchangeability_mut"] = np.array([exch[m] for m in mut], dtype=float)
    out["grantham_distance"] = np.array(
        [grantham_distance(w, m) for w, m in zip(wt, mut)], dtype=float
    )
    return pd.DataFrame(out, index=frame.index)


def _physchem_features(frame: pd.DataFrame) -> pd.DataFrame:
    wt = frame["wt_aa"]
    mut = frame["mut_aa"]
    out: dict[str, np.ndarray] = {}
    for name, scale in SCALES.items():
        wt_values = wt.map(scale).to_numpy(dtype=float)
        mut_values = mut.map(scale).to_numpy(dtype=float)
        out[f"wt_{name}"] = wt_values
        out[f"mut_{name}"] = mut_values
        out[f"delta_{name}"] = mut_values - wt_values
        out[f"abs_delta_{name}"] = np.abs(mut_values - wt_values)

    wt_class = wt.map(RESIDUE_CLASS)
    mut_class = mut.map(RESIDUE_CLASS)
    wt_charge = wt.map(CHARGE).to_numpy(dtype=float)
    mut_charge = mut.map(CHARGE).to_numpy(dtype=float)
    wt_hydro = wt.map(HYDROPATHY).to_numpy(dtype=float)
    mut_hydro = mut.map(HYDROPATHY).to_numpy(dtype=float)

    out["same_residue_class"] = (wt_class == mut_class).to_numpy(dtype=float)
    out["charge_introduced"] = ((wt_charge == 0) & (mut_charge != 0)).astype(float)
    out["charge_removed"] = ((wt_charge != 0) & (mut_charge == 0)).astype(float)
    out["charge_reversed"] = (wt_charge * mut_charge < 0).astype(float)
    out["to_proline"] = (mut == "P").to_numpy(dtype=float)
    out["from_proline"] = (wt == "P").to_numpy(dtype=float)
    out["to_glycine"] = (mut == "G").to_numpy(dtype=float)
    out["from_glycine"] = (wt == "G").to_numpy(dtype=float)
    out["to_cysteine"] = (mut == "C").to_numpy(dtype=float)
    out["from_cysteine"] = (wt == "C").to_numpy(dtype=float)
    out["hydrophobic_to_polar"] = ((wt_hydro > 0) & (mut_hydro <= 0)).astype(float)
    out["polar_to_hydrophobic"] = ((wt_hydro <= 0) & (mut_hydro > 0)).astype(float)
    return pd.DataFrame(out, index=frame.index)


def _position_and_window_features(
    frame: pd.DataFrame,
    sequences: dict[str, str],
    groups: tuple[str, ...],
    windows: tuple[int, ...],
) -> pd.DataFrame:
    rows: list[dict[str, float]] = []
    for assay, position in zip(frame["dms_id"], frame["position"]):
        sequence = sequences[assay]
        row: dict[str, float] = {}
        if "position" in groups:
            row.update(position_features(sequence, int(position)))
        if "window" in groups:
            for half_width in windows:
                row.update(window_features(sequence, int(position), half_width))
        rows.append(row)
    return pd.DataFrame(rows, index=frame.index)


@dataclass
class SiteStatistics:
    """Training-fold summaries of how tolerant each site and residue looked."""

    position_mean: dict[tuple[str, int], float] = field(default_factory=dict)
    position_std: dict[tuple[str, int], float] = field(default_factory=dict)
    position_count: dict[tuple[str, int], float] = field(default_factory=dict)
    position_min: dict[tuple[str, int], float] = field(default_factory=dict)
    position_max: dict[tuple[str, int], float] = field(default_factory=dict)
    mut_aa_mean: dict[tuple[str, str], float] = field(default_factory=dict)
    wt_aa_mean: dict[tuple[str, str], float] = field(default_factory=dict)
    assay_mean: dict[str, float] = field(default_factory=dict)
    assay_std: dict[str, float] = field(default_factory=dict)

    @classmethod
    def fit(cls, frame: pd.DataFrame, target: str = "dms_score") -> SiteStatistics:
        stats = cls()
        for assay, group in frame.groupby("dms_id", sort=False):
            stats.assay_mean[assay] = float(group[target].mean())
            stats.assay_std[assay] = float(group[target].std(ddof=0) or 0.0)
            by_position = group.groupby("position")[target]
            for position, value in by_position.mean().items():
                stats.position_mean[(assay, int(position))] = float(value)
            for position, value in by_position.std(ddof=0).fillna(0.0).items():
                stats.position_std[(assay, int(position))] = float(value)
            for position, value in by_position.count().items():
                stats.position_count[(assay, int(position))] = float(value)
            for position, value in by_position.min().items():
                stats.position_min[(assay, int(position))] = float(value)
            for position, value in by_position.max().items():
                stats.position_max[(assay, int(position))] = float(value)
            for residue, value in group.groupby("mut_aa")[target].mean().items():
                stats.mut_aa_mean[(assay, str(residue))] = float(value)
            for residue, value in group.groupby("wt_aa")[target].mean().items():
                stats.wt_aa_mean[(assay, str(residue))] = float(value)
        return stats

    def transform(self, frame: pd.DataFrame) -> pd.DataFrame:
        assays = frame["dms_id"].to_numpy()
        positions = frame["position"].to_numpy()
        keys = list(zip(assays, positions.astype(int)))
        fallback_mean = np.array([self.assay_mean.get(a, 0.0) for a in assays], dtype=float)
        fallback_std = np.array([self.assay_std.get(a, 0.0) for a in assays], dtype=float)

        seen = np.array([float(k in self.position_mean) for k in keys])
        out = {
            "site_mean_effect": np.array(
                [self.position_mean.get(k, m) for k, m in zip(keys, fallback_mean)], dtype=float
            ),
            "site_effect_spread": np.array(
                [self.position_std.get(k, s) for k, s in zip(keys, fallback_std)], dtype=float
            ),
            "site_measured_count": np.array(
                [self.position_count.get(k, 0.0) for k in keys], dtype=float
            ),
            "site_min_effect": np.array(
                [self.position_min.get(k, m) for k, m in zip(keys, fallback_mean)], dtype=float
            ),
            "site_max_effect": np.array(
                [self.position_max.get(k, m) for k, m in zip(keys, fallback_mean)], dtype=float
            ),
            "mut_residue_mean_effect": np.array(
                [
                    self.mut_aa_mean.get((a, m), f)
                    for a, m, f in zip(assays, frame["mut_aa"], fallback_mean)
                ],
                dtype=float,
            ),
            "wt_residue_mean_effect": np.array(
                [
                    self.wt_aa_mean.get((a, w), f)
                    for a, w, f in zip(assays, frame["wt_aa"], fallback_mean)
                ],
                dtype=float,
            ),
            "site_was_measured_in_training": seen,
        }
        return pd.DataFrame(out, index=frame.index)


class FeatureBuilder:
    """Build the feature matrix for a set of substitutions.

    Parameters
    ----------
    groups:
        Which feature groups to include. Defaults to every group.
    windows:
        Half-widths of the sequence windows used by the ``window`` group.
    """

    def __init__(
        self,
        groups: tuple[str, ...] | list[str] = FEATURE_GROUPS,
        windows: tuple[int, ...] = DEFAULT_WINDOWS,
        sequences: dict[str, str] | None = None,
    ) -> None:
        unknown = [g for g in groups if g not in FEATURE_GROUPS]
        if unknown:
            raise ValueError(f"Unknown feature group(s) {unknown}. Known: {FEATURE_GROUPS}")
        self.groups = tuple(groups)
        self.windows = tuple(windows)
        #: Sequences for targets that are not assays of the panel, keyed by the
        #: value used in the ``dms_id`` column. Lets the builder score a protein
        #: the project has no measurements for.
        self.sequences = dict(sequences or {})
        self.site_statistics_: SiteStatistics | None = None
        self.feature_names_: list[str] | None = None

    @property
    def needs_fitting(self) -> bool:
        return "site_statistics" in self.groups

    def fit(self, frame: pd.DataFrame, target: str = "dms_score") -> FeatureBuilder:
        """Fit the training-dependent groups on a training fold."""

        if self.needs_fitting:
            if target not in frame.columns:
                raise ValueError(
                    "site_statistics features need measured effects; "
                    f"column '{target}' is missing"
                )
            self.site_statistics_ = SiteStatistics.fit(frame, target=target)
        return self

    def transform(self, frame: pd.DataFrame) -> pd.DataFrame:
        """Build features for the given substitutions."""

        required = {"dms_id", "wt_aa", "position", "mut_aa"}
        missing = required - set(frame.columns)
        if missing:
            raise ValueError(f"Input is missing column(s) {sorted(missing)}")

        sequences = {
            name: self.sequences[name]
            if name in self.sequences
            else assay_metadata(name).target_seq
            for name in frame["dms_id"].unique()
        }
        blocks: list[pd.DataFrame] = []
        if "identity" in self.groups:
            blocks.append(_identity_features(frame))
        if "substitution" in self.groups:
            blocks.append(_substitution_features(frame))
        if "physchem" in self.groups:
            blocks.append(_physchem_features(frame))
        if "position" in self.groups or "window" in self.groups:
            blocks.append(
                _position_and_window_features(frame, sequences, self.groups, self.windows)
            )
        if "site_statistics" in self.groups:
            if self.site_statistics_ is None:
                raise RuntimeError(
                    "site_statistics features were requested but the builder is not fitted; "
                    "call fit() on the training fold first"
                )
            blocks.append(self.site_statistics_.transform(frame))

        features = pd.concat(blocks, axis=1)
        features = features.astype(float)
        if self.feature_names_ is None:
            self.feature_names_ = list(features.columns)
        else:
            features = features[self.feature_names_]
        if not np.isfinite(features.to_numpy()).all():
            bad = features.columns[~np.isfinite(features.to_numpy()).all(axis=0)].tolist()
            raise ValueError(f"Non-finite feature values in {bad}")
        return features

    def fit_transform(self, frame: pd.DataFrame, target: str = "dms_score") -> pd.DataFrame:
        """Fit on a training fold and return that fold's own features.

        The ``site_statistics`` group is encoded out of fold here. Fitting and
        transforming the same rows would put a row's own measured value into
        its features - ``site_min_effect`` can equal the label outright at a
        position measured once - so the estimator would learn a relationship
        that cannot hold for a held-out variant.

        Two kinds of out-of-fold encoding are mixed, so that the training
        table resembles the tables the model is later asked to score:

        * a random :data:`UNSEEN_SITE_FRACTION` of the training *positions* is
          encoded from the other positions only, so those rows look
          unmeasured, as every test row does when whole positions are held
          out;
        * the remaining rows are encoded by an inner K-fold over variants, so
          the position has been measured, but not by the row itself.

        The statistics kept for prediction are still fitted on the whole fold.
        """

        self.fit(frame, target=target)
        features = self.transform(frame)
        if not self.needs_fitting or len(frame) < 2 * SITE_STATISTICS_INNER_FOLDS:
            return features

        site_columns = [c for c in features.columns if group_of(c) == "site_statistics"]
        column_index = [features.columns.get_loc(c) for c in site_columns]

        def encode(fit_mask: np.ndarray, encode_mask: np.ndarray) -> None:
            if not fit_mask.any() or not encode_mask.any():
                return
            stats = SiteStatistics.fit(frame[fit_mask], target=target)
            encoded = stats.transform(frame[encode_mask])[site_columns].to_numpy()
            features.iloc[np.flatnonzero(encode_mask), column_index] = encoded

        sites = pd.MultiIndex.from_arrays([frame["dms_id"], frame["position"]])
        unique_sites = sites.unique()
        order = np.random.default_rng(0).permutation(len(unique_sites))
        n_hidden = int(len(unique_sites) * UNSEEN_SITE_FRACTION)
        hidden = sites.isin(unique_sites[order[:n_hidden]])
        encode(~hidden, hidden)

        inner = KFold(SITE_STATISTICS_INNER_FOLDS, shuffle=True, random_state=0)
        for fit_rows, _ in inner.split(frame):
            fit_mask = np.zeros(len(frame), dtype=bool)
            fit_mask[fit_rows] = True
            encode(fit_mask, ~fit_mask & ~hidden)
        return features


def group_of(feature_name: str) -> str:
    """Best-effort mapping from a feature name back to its group."""

    if feature_name.startswith(("wt_is_", "mut_is_")):
        return "identity"
    if feature_name.startswith(("blosum", "pam", "grantham")):
        return "substitution"
    if feature_name.startswith("position_") or feature_name == "sequence_length":
        return "position"
    if feature_name.startswith("window_"):
        return "window"
    if feature_name.startswith(("site_", "mut_residue_", "wt_residue_")):
        return "site_statistics"
    return "physchem"
