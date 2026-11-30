"""Checks on the assay metadata and the measurement loader."""

from __future__ import annotations

import pandas as pd
import pytest

from mutantpilot.data import ASSAY_IDS, assay_metadata, load_assay
from mutantpilot.data.loader import AMINO_ACIDS, candidate_mutations
from mutantpilot.paths import raw_dir

SMALL_ASSAY = "CCDB_ECOLI_Tripathi_2016"


def _available(assay: str) -> bool:
    return (raw_dir() / f"{assay}.csv").exists()


requires_data = pytest.mark.skipif(
    not _available(SMALL_ASSAY), reason="assay files not downloaded (run `mutantpilot download`)"
)


def test_panel_is_unique_and_described():
    assert len(set(ASSAY_IDS)) == len(ASSAY_IDS)
    for assay in ASSAY_IDS:
        meta = assay_metadata(assay)
        assert meta.seq_len == len(meta.target_seq)
        assert meta.n_single_mutants > 0
        assert set(meta.target_seq) <= set(AMINO_ACIDS)


@requires_data
def test_loader_returns_tidy_single_substitutions():
    frame = load_assay(SMALL_ASSAY, download=False)
    meta = assay_metadata(SMALL_ASSAY)

    assert len(frame) == meta.n_single_mutants
    assert frame["dms_score"].notna().all()
    assert frame["position"].between(1, meta.seq_len).all()
    assert frame["mut_aa"].isin(list(AMINO_ACIDS)).all()
    assert (frame["wt_aa"] != frame["mut_aa"]).all()
    assert not frame["mutant"].duplicated().any()

    rebuilt = frame["wt_aa"] + frame["position"].astype(str) + frame["mut_aa"]
    assert (rebuilt == frame["mutant"]).all()

    expected_wt = frame["position"].map(lambda p: meta.target_seq[p - 1])
    assert (expected_wt == frame["wt_aa"]).all()


@requires_data
def test_published_cv_folds_are_balanced_and_grouped():
    frame = load_assay(SMALL_ASSAY, download=False)
    for column in ("fold_random_5", "fold_modulo_5", "fold_contiguous_5"):
        assert sorted(frame[column].unique()) == [0, 1, 2, 3, 4]

    # The position-based schemes must keep a position inside a single fold,
    # otherwise "unseen position" evaluation would leak.
    for column in ("fold_modulo_5", "fold_contiguous_5"):
        per_position = frame.groupby("position")[column].nunique()
        assert (per_position == 1).all()

    # The random scheme is expected to spread positions across folds.
    assert frame.groupby("position")["fold_random_5"].nunique().max() > 1


@requires_data
def test_every_panel_assay_loads():
    for assay in ASSAY_IDS:
        if not _available(assay):
            pytest.skip(f"{assay} not downloaded")
        frame = load_assay(assay, download=False)
        assert len(frame) == assay_metadata(assay).n_single_mutants
        assert isinstance(frame, pd.DataFrame)


def test_candidate_mutations_cover_the_whole_protein():
    meta = assay_metadata(SMALL_ASSAY)
    candidates = candidate_mutations(SMALL_ASSAY)
    assert len(candidates) == meta.seq_len * 19
    assert (candidates["wt_aa"] != candidates["mut_aa"]).all()
    assert candidates["position"].nunique() == meta.seq_len
