"""Smoke tests for the experiment loops and the transfer analysis."""

from __future__ import annotations

import numpy as np
import pytest

from mutantpilot.evaluation.experiments import (
    assay_overview,
    run_benchmark,
    run_feature_ablation,
    run_training_curve,
    summarise_benchmark,
)
from mutantpilot.evaluation.transfer import (
    align_targets,
    homologue_site_transfer,
    measurement_transfer,
    model_transfer,
)
from mutantpilot.paths import raw_dir

ASSAY = "CCDB_ECOLI_Tripathi_2016"
SECOND = "SUMO1_HUMAN_Weile_2017"
PAIR = ("BLAT_ECOLX_Firnberg_2014", "BLAT_ECOLX_Stiffler_2015")

requires_data = pytest.mark.skipif(
    not all((raw_dir() / f"{a}.csv").exists() for a in (ASSAY, SECOND, *PAIR)),
    reason="assay files not downloaded (run `mutantpilot download`)",
)

pytestmark = requires_data


def test_benchmark_covers_every_requested_combination():
    models = ("baseline_blosum62", "ridge_identity")
    results = run_benchmark(
        assays=(ASSAY, SECOND), models=models, schemes=("random",), n_jobs=1, verbose=0
    )
    assert len(results) == 2 * len(models) * 5  # two assays, five folds
    assert set(results["model"]) == set(models)
    assert results["spearman"].notna().all()
    # Held-out sets must not overlap within one assay and scheme.
    for assay in (ASSAY, SECOND):
        rows = results[(results["dms_id"] == assay) & (results["model"] == models[0])]
        assert rows["n_test"].sum() == rows["n_train"].iloc[0] + rows["n_test"].iloc[0]


def test_summary_averages_folds_then_assays():
    results = run_benchmark(
        assays=(ASSAY, SECOND),
        models=("baseline_blosum62",),
        schemes=("random",),
        n_jobs=1,
        verbose=0,
    )
    summary = summarise_benchmark(results)
    assert len(summary) == 1
    assert summary["n_assays"].iloc[0] == 2
    per_assay = results.groupby("dms_id")["spearman"].mean()
    assert summary["spearman_mean"].iloc[0] == pytest.approx(per_assay.mean())


def test_ablation_reports_one_row_per_feature_set():
    group_sets = {"identity": ("identity",), "substitution": ("substitution",)}
    results = run_feature_ablation(
        assays=(ASSAY,),
        estimator_name="ridge_full",
        group_sets=group_sets,
        schemes=("random",),
        n_jobs=1,
        verbose=0,
    )
    assert set(results["feature_set"]) == set(group_sets)
    assert len(results) == len(group_sets) * 5


def test_training_curve_improves_with_more_data():
    results = run_training_curve(
        assays=(ASSAY,),
        models=("ridge_sequence",),
        train_sizes=(0.05, 0.8),
        repeats=1,
        n_jobs=1,
        verbose=0,
    )
    by_size = results.groupby("train_fraction")["spearman"].mean()
    assert by_size.loc[0.8] > by_size.loc[0.05]


def test_assay_overview_describes_each_assay():
    overview = assay_overview((ASSAY, SECOND))
    assert list(overview["dms_id"]) == [ASSAY, SECOND]
    assert (overview["variants"] > 0).all()
    assert (overview["coverage_per_position"] > 1).all()


def test_identical_targets_align_perfectly():
    alignment = align_targets(*PAIR)
    assert alignment.identity == 1.0
    assert alignment.n_mapped_positions == alignment.aligned_length
    # The map is the identity map for two assays of the same protein.
    assert all(source == target for source, target in alignment.position_map.items())


def test_transfer_between_two_assays_of_one_protein_is_strong():
    measurement = measurement_transfer(*PAIR)
    site = homologue_site_transfer(*PAIR)
    model = model_transfer(*PAIR, model_name="ridge_sequence")
    assert measurement["spearman"] > 0.8
    assert site["spearman"] > 0.5
    assert model["spearman"] > 0.5
    assert measurement["n_matched_variants"] > 4000


def test_transfer_to_an_unrelated_protein_is_weak():
    result = measurement_transfer(ASSAY, "PTEN_HUMAN_Mighell_2018")
    assert np.isfinite(result["spearman"])
    assert result["spearman"] < 0.3
