"""Checks on mutation ranking and the published-baseline comparison."""

from __future__ import annotations

import numpy as np
import pandas as pd
import pytest

from mutantpilot.data.assays import assay_metadata
from mutantpilot.evaluation.published import (
    HIGHLIGHT_MODELS,
    compare_with_published,
    load_published,
    per_assay_comparison,
)
from mutantpilot.paths import raw_dir
from mutantpilot.ranking import pooled_training_table, rank_assay_mutations, rank_novel_protein

ASSAY = "CCDB_ECOLI_Tripathi_2016"
SECOND = "SUMO1_HUMAN_Weile_2017"

requires_data = pytest.mark.skipif(
    not (raw_dir() / f"{ASSAY}.csv").exists(),
    reason="assay files not downloaded (run `mutantpilot download`)",
)


@requires_data
def test_ranking_covers_the_whole_protein_and_is_sorted():
    meta = assay_metadata(ASSAY)
    table = rank_assay_mutations(ASSAY, model_name="ridge_sequence")
    assert len(table) == meta.seq_len * 19
    assert table["rank"].tolist() == list(range(1, len(table) + 1))
    assert table["predicted_effect"].is_monotonic_decreasing
    assert table["was_measured"].any() and not table["was_measured"].all()


@requires_data
def test_ranking_can_exclude_measured_variants():
    table = rank_assay_mutations(ASSAY, model_name="ridge_sequence", only_unmeasured=True, top_n=50)
    assert len(table) == 50
    assert not table["was_measured"].any()
    assert table["measured_effect"].isna().all()


@requires_data
def test_pooled_training_table_standardises_each_assay():
    pooled = pooled_training_table((ASSAY, SECOND))
    assert set(pooled["dms_id"]) == {ASSAY, SECOND}
    for _, group in pooled.groupby("dms_id"):
        assert group["dms_score"].mean() == pytest.approx(0.0, abs=1e-9)
        assert group["dms_score"].std() == pytest.approx(1.0, abs=1e-6)
    # The original values are kept for reference.
    assert "dms_score_raw" in pooled.columns


@requires_data
def test_pooled_training_table_can_exclude_an_assay():
    pooled = pooled_training_table((ASSAY, SECOND), exclude=(SECOND,))
    assert set(pooled["dms_id"]) == {ASSAY}


@requires_data
def test_novel_protein_ranking_works_on_an_unseen_sequence():
    sequence = assay_metadata(ASSAY).target_seq
    table = rank_novel_protein(
        sequence,
        name="holdout",
        model_name="ridge_sequence",
        source_assays=(ASSAY, SECOND),
        exclude=(ASSAY,),
        top_n=20,
    )
    assert len(table) == 20
    assert np.isfinite(table["predicted_effect"]).all()
    assert table["position"].between(1, len(sequence)).all()


def test_novel_protein_ranking_rejects_bad_sequences():
    with pytest.raises(ValueError):
        rank_novel_protein("ACDEFX" * 5)
    with pytest.raises(ValueError):
        rank_novel_protein("ACDEF")


def test_published_reference_covers_the_panel_and_schemes():
    published = load_published()
    assert set(published["scheme"]) == {"random", "modulo", "contiguous"}
    assert set(HIGHLIGHT_MODELS) <= set(published["published_model"])
    assert published["DMS_id"].nunique() == 15
    assert published["spearman"].between(-1, 1).all()


def test_comparison_puts_both_sources_in_one_table():
    benchmark = pd.DataFrame(
        {
            "model": ["gbm_full"] * 4,
            "scheme": ["random"] * 4,
            "dms_id": [ASSAY, ASSAY, SECOND, SECOND],
            "spearman": [0.5, 0.7, 0.4, 0.6],
        }
    )
    combined = compare_with_published(benchmark, our_models=("gbm_full",))
    ours = combined[combined["source"] == "mutantpilot"]
    assert len(ours) == 1
    # Folds are averaged inside an assay first, then across assays: (0.6 + 0.5) / 2.
    assert ours["spearman_mean"].iloc[0] == pytest.approx(0.55)
    # Every highlighted published model, under each of the three fold schemes.
    assert (combined["source"] == "proteingym (published)").sum() == len(HIGHLIGHT_MODELS) * 3


def test_per_assay_comparison_reports_differences():
    benchmark = pd.DataFrame(
        {
            "model": ["gbm_full"] * 2,
            "scheme": ["random"] * 2,
            "dms_id": [ASSAY, SECOND],
            "spearman": [0.8, 0.2],
        }
    )
    comparison = per_assay_comparison(benchmark)
    assert set(comparison["dms_id"]) == {ASSAY, SECOND}
    assert (
        comparison["difference"] == comparison["mutantpilot"] - comparison["published"]
    ).all()
