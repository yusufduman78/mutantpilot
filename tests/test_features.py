"""Checks on amino-acid tables and the feature builder."""

from __future__ import annotations

import numpy as np
import pandas as pd
import pytest

from mutantpilot.data.assays import assay_metadata
from mutantpilot.features import FEATURE_GROUPS, SEQUENCE_ONLY_GROUPS, FeatureBuilder, group_of
from mutantpilot.features.aa_properties import (
    AMINO_ACIDS,
    SCALES,
    exchangeability,
    grantham_distance,
    substitution_matrix,
)
from mutantpilot.features.sequence import composition_entropy, window_residues

ASSAY = "CCDB_ECOLI_Tripathi_2016"


def _frame(n: int = 40) -> pd.DataFrame:
    meta = assay_metadata(ASSAY)
    rows = []
    rng = np.random.default_rng(0)
    for position in range(2, 2 + n):
        wt = meta.target_seq[position - 1]
        mut = rng.choice([a for a in AMINO_ACIDS if a != wt])
        rows.append(
            {
                "dms_id": ASSAY,
                "mutant": f"{wt}{position}{mut}",
                "wt_aa": wt,
                "position": position,
                "mut_aa": mut,
                "dms_score": float(rng.normal()),
            }
        )
    return pd.DataFrame(rows)


def test_scales_cover_all_amino_acids():
    for name, scale in SCALES.items():
        assert set(scale) == set(AMINO_ACIDS), name


def test_grantham_distance_matches_published_values():
    # Values from Grantham (1974), Table 2.
    assert grantham_distance("S", "R") == pytest.approx(110, abs=1)
    assert grantham_distance("L", "I") == pytest.approx(5, abs=1)
    assert grantham_distance("C", "W") == pytest.approx(215, abs=1)
    assert grantham_distance("A", "A") == pytest.approx(0, abs=1e-9)
    assert grantham_distance("D", "E") == grantham_distance("E", "D")


def test_blosum62_is_the_published_matrix():
    matrix = substitution_matrix("BLOSUM62")
    assert matrix[("W", "W")] == 11
    assert matrix[("C", "C")] == 9
    assert matrix[("D", "E")] == 2
    assert matrix[("W", "C")] == -2
    assert matrix[("A", "G")] == matrix[("G", "A")]


def test_exchangeability_orders_residues_sensibly():
    exch = exchangeability("BLOSUM62")
    # Tryptophan and cysteine are rarely exchanged; serine and alanine often are.
    assert exch["W"] < exch["S"]
    assert exch["C"] < exch["A"]


def test_window_helpers():
    assert window_residues("ABCDEFG", 1, 2) == "ABC"
    assert window_residues("ABCDEFG", 7, 2) == "EFG"
    assert window_residues("ABCDEFG", 4, 1) == "CDE"
    assert composition_entropy("AAAA") == pytest.approx(0.0)
    assert composition_entropy("AC") == pytest.approx(1.0)


def test_sequence_only_groups_need_no_fitting():
    frame = _frame()
    builder = FeatureBuilder(groups=SEQUENCE_ONLY_GROUPS)
    assert not builder.needs_fitting
    features = builder.transform(frame)
    assert len(features) == len(frame)
    assert features.notna().all().all()
    # Each requested group contributes at least one column.
    groups = {group_of(name) for name in features.columns}
    assert set(SEQUENCE_ONLY_GROUPS) <= groups


def test_site_statistics_require_fitting_and_flag_unseen_sites():
    frame = _frame()
    builder = FeatureBuilder(groups=("site_statistics",))
    with pytest.raises(RuntimeError):
        builder.transform(frame)

    train = frame.iloc[:20]
    test = frame.iloc[20:]
    builder.fit(train)
    train_features = builder.transform(train)
    test_features = builder.transform(test)

    assert train_features["site_was_measured_in_training"].eq(1).all()
    assert test_features["site_was_measured_in_training"].eq(0).all()
    # Unseen sites fall back to the training mean rather than producing NaNs.
    assert test_features["site_mean_effect"].eq(train["dms_score"].mean()).all()
    assert test_features["site_measured_count"].eq(0).all()


def test_site_statistics_summarise_the_training_fold():
    meta = assay_metadata(ASSAY)
    position = 5
    wt = meta.target_seq[position - 1]
    muts = [a for a in AMINO_ACIDS if a != wt][:3]
    train = pd.DataFrame(
        {
            "dms_id": ASSAY,
            "wt_aa": wt,
            "position": position,
            "mut_aa": muts,
            "dms_score": [-1.0, 0.0, 1.0],
        }
    )
    builder = FeatureBuilder(groups=("site_statistics",)).fit(train)
    features = builder.transform(train)
    assert features["site_mean_effect"].iloc[0] == pytest.approx(0.0)
    assert features["site_min_effect"].iloc[0] == pytest.approx(-1.0)
    assert features["site_max_effect"].iloc[0] == pytest.approx(1.0)
    assert features["site_measured_count"].iloc[0] == 3


def test_feature_columns_are_stable_across_calls():
    frame = _frame()
    builder = FeatureBuilder(groups=FEATURE_GROUPS).fit(frame)
    first = builder.transform(frame)
    second = builder.transform(frame.iloc[::-1])
    assert list(first.columns) == list(second.columns)
    assert np.isfinite(first.to_numpy()).all()


def test_unknown_group_is_rejected():
    with pytest.raises(ValueError):
        FeatureBuilder(groups=("identity", "not-a-group"))


def _many_variants_per_site(n_sites: int = 40, per_site: int = 6) -> pd.DataFrame:
    meta = assay_metadata(ASSAY)
    rng = np.random.default_rng(1)
    rows = []
    for position in range(2, 2 + n_sites):
        wt = meta.target_seq[position - 1]
        others = [a for a in AMINO_ACIDS if a != wt]
        for mut in rng.choice(others, size=per_site, replace=False):
            rows.append(
                {
                    "dms_id": ASSAY,
                    "wt_aa": wt,
                    "position": position,
                    "mut_aa": str(mut),
                    "dms_score": float(rng.normal()),
                }
            )
    return pd.DataFrame(rows)


def test_training_site_statistics_exclude_the_row_itself():
    """A training row must not see its own measurement in its site features."""

    frame = _many_variants_per_site()
    builder = FeatureBuilder(groups=("site_statistics",))
    out_of_fold = builder.fit_transform(frame)
    in_fold = builder.transform(frame)

    scores = frame["dms_score"].to_numpy()
    # Fitted and transformed on the same rows, the minimum at a position is
    # sometimes the row's own score; encoded out of fold it must not be.
    assert np.isclose(in_fold["site_min_effect"].to_numpy(), scores).any()
    assert not np.isclose(out_of_fold["site_min_effect"].to_numpy(), scores).any()
    assert not np.isclose(out_of_fold["site_max_effect"].to_numpy(), scores).any()


def test_some_training_sites_are_encoded_as_unmeasured():
    """The training table has to contain unseen sites, as the test table will."""

    frame = _many_variants_per_site()
    features = FeatureBuilder(groups=("site_statistics",)).fit_transform(frame)
    unseen = 1.0 - features["site_was_measured_in_training"].mean()
    assert 0.05 < unseen < 0.4
    assert features["site_measured_count"].min() == 0


def test_prediction_time_statistics_still_use_the_whole_fold():
    frame = _many_variants_per_site()
    builder = FeatureBuilder(groups=("site_statistics",))
    builder.fit_transform(frame)
    at_prediction_time = builder.transform(frame)
    assert at_prediction_time["site_was_measured_in_training"].min() == 1.0
