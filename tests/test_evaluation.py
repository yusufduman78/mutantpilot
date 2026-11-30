"""Checks on metrics, splits, and the model wrapper."""

from __future__ import annotations

import numpy as np
import pandas as pd
import pytest

from mutantpilot.data import load_assay
from mutantpilot.evaluation import metrics
from mutantpilot.evaluation.splits import (
    SplitError,
    describe_split,
    iter_splits,
    training_curve_splits,
)
from mutantpilot.models import build
from mutantpilot.paths import raw_dir

ASSAY = "CCDB_ECOLI_Tripathi_2016"

requires_data = pytest.mark.skipif(
    not (raw_dir() / f"{ASSAY}.csv").exists(),
    reason="assay files not downloaded (run `mutantpilot download`)",
)


def test_spearman_is_rank_based():
    y = np.array([1.0, 2.0, 3.0, 4.0])
    assert metrics.spearman(y, y) == pytest.approx(1.0)
    assert metrics.spearman(y, -y) == pytest.approx(-1.0)
    # A monotone transform of the prediction cannot change a rank correlation.
    assert metrics.spearman(y, np.exp(y)) == pytest.approx(1.0)
    assert np.isnan(metrics.spearman(y, np.ones_like(y)))


def test_ndcg_rewards_putting_the_best_variants_first():
    y_true = np.array([5.0, 4.0, 3.0, 2.0, 1.0, 0.0])
    perfect = metrics.ndcg(y_true, y_true, k=3)
    reversed_order = metrics.ndcg(y_true, -y_true, k=3)
    assert perfect == pytest.approx(1.0)
    assert reversed_order < perfect
    assert 0.0 <= reversed_order <= 1.0


def test_top_k_recall_and_precision():
    y_true = np.arange(10, dtype=float)
    # A model that ranks the top two correctly but muddles the rest.
    y_pred = np.array([0, 1, 2, 3, 4, 5, 6, 7, 9, 8], dtype=float)
    assert metrics.top_k_recall(y_true, y_pred, k=2) == pytest.approx(1.0)
    assert metrics.precision_at_k(y_true, y_pred, k=2) == pytest.approx(1.0)
    assert metrics.top_k_recall(y_true, -y_true, k=2) == pytest.approx(0.0)
    # Half of the true top four are found when only two of them are ranked high.
    y_pred = np.array([9, 8, 2, 3, 4, 5, 6, 7, 1, 0], dtype=float)
    assert metrics.top_k_recall(y_true, y_pred, k=4) == pytest.approx(0.5)


def test_enrichment_is_zero_for_a_random_ranking():
    rng = np.random.default_rng(0)
    y_true = rng.normal(size=4000)
    y_pred = rng.normal(size=4000)
    assert abs(metrics.top_k_enrichment(y_true, y_pred, fraction=0.1)) < 0.2
    assert metrics.top_k_enrichment(y_true, y_true, fraction=0.1) > 1.0


def test_auc_and_evaluate_report_every_metric():
    y_true = np.array([0.1, 0.4, 0.8, 1.2, 2.0, 2.4])
    y_pred = y_true + 0.05
    y_bin = (y_true > 1.0).astype(int)
    assert metrics.auc(y_bin, y_pred) == pytest.approx(1.0)
    scores = metrics.evaluate(y_true, y_pred, y_binary=y_bin)
    for key in ("spearman", "ndcg_top10pct", "recall_top10pct", "rmse", "auc", "n"):
        assert key in scores
    assert scores["n"] == 6


def test_metrics_ignore_missing_values():
    y_true = np.array([1.0, np.nan, 3.0, 4.0, 5.0, 6.0])
    y_pred = np.array([1.0, 2.0, np.nan, 4.0, 5.0, 6.0])
    assert metrics.spearman(y_true, y_pred) == pytest.approx(1.0)
    assert metrics.evaluate(y_true, y_pred)["n"] == 4


@requires_data
def test_published_splits_hold_out_whole_positions_where_expected():
    frame = load_assay(ASSAY, download=False)

    for name, train, test in iter_splits(frame, "modulo"):
        summary = describe_split(frame, train, test)
        assert summary["fraction_test_positions_seen"] == 0.0, name

    seen_fractions = [
        describe_split(frame, train, test)["fraction_test_positions_seen"]
        for _, train, test in iter_splits(frame, "random")
    ]
    assert min(seen_fractions) > 0.9

    for _name, train, test in iter_splits(frame, "contiguous"):
        assert describe_split(frame, train, test)["fraction_test_positions_seen"] == 0.0


@requires_data
def test_every_variant_is_held_out_exactly_once_per_scheme():
    frame = load_assay(ASSAY, download=False)
    for scheme in ("random", "modulo", "contiguous", "position_group"):
        held_out = np.concatenate([test for _, _, test in iter_splits(frame, scheme)])
        assert len(held_out) == len(frame)
        assert len(np.unique(held_out)) == len(frame)


def test_missing_published_folds_raise_a_clear_error():
    frame = pd.DataFrame(
        {"dms_id": "x", "wt_aa": "A", "position": [1, 2, 3], "mut_aa": "G", "dms_score": 0.0}
    )
    with pytest.raises(SplitError):
        list(iter_splits(frame, "random"))


@requires_data
def test_training_curve_splits_grow():
    frame = load_assay(ASSAY, download=False)
    sizes = [len(train) for _, train, _ in training_curve_splits(frame, train_sizes=(0.1, 0.5))]
    assert sizes[0] < sizes[-1]


@requires_data
def test_zero_shot_baseline_needs_no_training_data():
    frame = load_assay(ASSAY, download=False)
    predictor = build("baseline_blosum62")
    # Fitting on one row must not change what a zero-shot model predicts.
    first = predictor.fit(frame.head(5)).predict(frame)
    second = build("baseline_blosum62").fit(frame).predict(frame)
    assert np.allclose(first, second)
    assert metrics.spearman(frame["dms_score"], first) > 0.1


@requires_data
def test_supervised_model_learns_something_on_held_out_variants():
    frame = load_assay(ASSAY, download=False)
    train = frame[frame["fold_random_5"] != 0]
    test = frame[frame["fold_random_5"] == 0]

    predictor = build("gbm_full").fit(train)
    predictions = predictor.predict(test)
    assert len(predictions) == len(test)
    assert metrics.spearman(test["dms_score"], predictions) > 0.3

    importance = predictor.feature_importance()
    assert importance is not None and len(importance) > 20


@requires_data
def test_models_can_score_unmeasured_mutations():
    from mutantpilot.data.loader import candidate_mutations

    frame = load_assay(ASSAY, download=False)
    candidates = candidate_mutations(ASSAY)
    predictor = build("gbm_sequence").fit(frame)
    predictions = predictor.predict(candidates)
    assert len(predictions) == len(candidates)
    assert np.isfinite(predictions).all()
