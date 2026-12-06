"""Metrics, splits, and the experiment loops that produce the results tables."""

from mutantpilot.evaluation.metrics import (
    RANKING_METRICS,
    auc,
    evaluate,
    ndcg,
    pearson,
    precision_at_k,
    rmse,
    spearman,
    top_k_enrichment,
    top_k_recall,
)
from mutantpilot.evaluation.splits import (
    DEFAULT_SCHEMES,
    PUBLISHED_SCHEMES,
    SplitError,
    describe_split,
    iter_splits,
    training_curve_splits,
)

__all__ = [
    "RANKING_METRICS",
    "auc",
    "evaluate",
    "ndcg",
    "pearson",
    "precision_at_k",
    "rmse",
    "spearman",
    "top_k_enrichment",
    "top_k_recall",
    "DEFAULT_SCHEMES",
    "PUBLISHED_SCHEMES",
    "SplitError",
    "describe_split",
    "iter_splits",
    "training_curve_splits",
]
