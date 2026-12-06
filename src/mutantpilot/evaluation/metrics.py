"""Metrics for judging a mutation-effect model.

A tool that prioritises variants is judged on its ranking, not on how close its
numbers are to the measured values, so rank correlation and top-of-the-list
metrics come first:

``spearman``
    Rank correlation over all held-out variants. This is the headline metric of
    the ProteinGym supervised benchmark, which makes published numbers directly
    comparable.
``ndcg``
    Normalised discounted cumulative gain, with the measured effect as the
    gain. It rewards putting genuinely high-fitness variants at the very top of
    the list.
``top_k_recall``
    Of the variants that really are the best ``k``, how many the model also put
    in its best ``k``. This is the question an experimentalist actually asks:
    if I can only test 10% of the library, how much of the good material do I
    find?
``precision_at_k`` and ``mean_top_k_true_score``
    How good the picks are: the share of the top ``k`` picks that are truly in
    the top ``k``, and the average measured effect of the picks.
``auc``
    Area under the ROC curve against the assay's own binary label, for assays
    that ship one.

Every function takes measured values and predictions as plain arrays, ignores
pairs where either is missing, and returns ``nan`` rather than raising when a
metric is undefined (for example a constant prediction).
"""

from __future__ import annotations

import numpy as np
from scipy import stats
from sklearn.metrics import roc_auc_score

#: The default fraction of a library an experimentalist might take forward.
DEFAULT_TOP_FRACTION = 0.1


def _clean(y_true, y_pred) -> tuple[np.ndarray, np.ndarray]:
    y_true = np.asarray(y_true, dtype=float).ravel()
    y_pred = np.asarray(y_pred, dtype=float).ravel()
    if y_true.shape != y_pred.shape:
        raise ValueError(f"Shape mismatch: {y_true.shape} vs {y_pred.shape}")
    keep = np.isfinite(y_true) & np.isfinite(y_pred)
    return y_true[keep], y_pred[keep]


def spearman(y_true, y_pred) -> float:
    """Spearman rank correlation."""

    y_true, y_pred = _clean(y_true, y_pred)
    if len(y_true) < 3 or np.ptp(y_true) == 0 or np.ptp(y_pred) == 0:
        return float("nan")
    return float(stats.spearmanr(y_true, y_pred).statistic)


def pearson(y_true, y_pred) -> float:
    """Pearson correlation."""

    y_true, y_pred = _clean(y_true, y_pred)
    if len(y_true) < 3 or np.ptp(y_true) == 0 or np.ptp(y_pred) == 0:
        return float("nan")
    return float(stats.pearsonr(y_true, y_pred).statistic)


def rmse(y_true, y_pred) -> float:
    y_true, y_pred = _clean(y_true, y_pred)
    if not len(y_true):
        return float("nan")
    return float(np.sqrt(np.mean((y_true - y_pred) ** 2)))


def _top_k(n: int, k: int | None, fraction: float) -> int:
    if k is not None:
        return max(1, min(int(k), n))
    return max(1, int(round(n * fraction)))


def _gains(y_true: np.ndarray) -> np.ndarray:
    """Scale measured effects to non-negative gains for NDCG."""

    span = np.ptp(y_true)
    if span == 0:
        return np.ones_like(y_true)
    return (y_true - y_true.min()) / span


def ndcg(y_true, y_pred, k: int | None = None, fraction: float = DEFAULT_TOP_FRACTION) -> float:
    """Normalised discounted cumulative gain of the predicted ranking.

    Measured effects are min-max scaled to ``[0, 1]`` so that they can serve as
    non-negative gains. ``k`` (or ``fraction`` of the variants) sets how deep
    the list is scored; the ideal ranking is scored to the same depth.
    """

    y_true, y_pred = _clean(y_true, y_pred)
    n = len(y_true)
    if n < 2:
        return float("nan")
    depth = _top_k(n, k, fraction)
    gains = _gains(y_true)
    discount = 1.0 / np.log2(np.arange(2, depth + 2))

    order = np.argsort(-y_pred, kind="stable")
    dcg = float(np.sum(gains[order][:depth] * discount))
    ideal = float(np.sum(np.sort(gains)[::-1][:depth] * discount))
    if ideal == 0:
        return float("nan")
    return dcg / ideal


def top_k_recall(
    y_true, y_pred, k: int | None = None, fraction: float = DEFAULT_TOP_FRACTION
) -> float:
    """Share of the truly best variants that the model also ranked best."""

    y_true, y_pred = _clean(y_true, y_pred)
    n = len(y_true)
    if n < 2:
        return float("nan")
    depth = _top_k(n, k, fraction)
    true_top = set(np.argsort(-y_true, kind="stable")[:depth].tolist())
    pred_top = set(np.argsort(-y_pred, kind="stable")[:depth].tolist())
    return len(true_top & pred_top) / depth


def precision_at_k(
    y_true, y_pred, k: int | None = None, fraction: float = DEFAULT_TOP_FRACTION
) -> float:
    """Share of the model's top picks that are truly in the top ``k``.

    With equal list depths this equals :func:`top_k_recall`; it is kept
    separate because the two come apart when the depths differ.
    """

    y_true, y_pred = _clean(y_true, y_pred)
    n = len(y_true)
    if n < 2:
        return float("nan")
    depth = _top_k(n, k, fraction)
    threshold = np.sort(y_true)[::-1][depth - 1]
    picks = np.argsort(-y_pred, kind="stable")[:depth]
    return float(np.mean(y_true[picks] >= threshold))


def mean_top_k_true_score(
    y_true, y_pred, k: int | None = None, fraction: float = DEFAULT_TOP_FRACTION
) -> float:
    """Average measured effect of the model's top picks."""

    y_true, y_pred = _clean(y_true, y_pred)
    n = len(y_true)
    if n < 1:
        return float("nan")
    depth = _top_k(n, k, fraction)
    picks = np.argsort(-y_pred, kind="stable")[:depth]
    return float(np.mean(y_true[picks]))


def top_k_enrichment(
    y_true, y_pred, k: int | None = None, fraction: float = DEFAULT_TOP_FRACTION
) -> float:
    """How much better the top picks are than the library average.

    Expressed in standard deviations of the measured effects, so it is
    comparable across assays with different units.
    """

    y_true, y_pred = _clean(y_true, y_pred)
    if len(y_true) < 2:
        return float("nan")
    spread = np.std(y_true)
    if spread == 0:
        return float("nan")
    return (mean_top_k_true_score(y_true, y_pred, k=k, fraction=fraction) - np.mean(y_true)) / spread


def auc(y_binary, y_pred) -> float:
    """ROC AUC against the assay's binary label."""

    y_binary = np.asarray(y_binary, dtype=float).ravel()
    y_pred = np.asarray(y_pred, dtype=float).ravel()
    keep = np.isfinite(y_binary) & np.isfinite(y_pred)
    y_binary, y_pred = y_binary[keep], y_pred[keep]
    if len(np.unique(y_binary)) < 2:
        return float("nan")
    return float(roc_auc_score(y_binary, y_pred))


#: Metric functions reported for every experiment, keyed by column name.
RANKING_METRICS = {
    "spearman": spearman,
    "pearson": pearson,
    "rmse": rmse,
    "ndcg_top10pct": lambda t, p: ndcg(t, p, fraction=0.1),
    "recall_top10pct": lambda t, p: top_k_recall(t, p, fraction=0.1),
    "precision_top10pct": lambda t, p: precision_at_k(t, p, fraction=0.1),
    "recall_top50": lambda t, p: top_k_recall(t, p, k=50),
    "enrichment_top10pct": lambda t, p: top_k_enrichment(t, p, fraction=0.1),
}


def evaluate(y_true, y_pred, y_binary=None) -> dict[str, float]:
    """Compute every reported metric for one set of predictions."""

    scores = {name: float(function(y_true, y_pred)) for name, function in RANKING_METRICS.items()}
    scores["n"] = int(len(_clean(y_true, y_pred)[0]))
    if y_binary is not None:
        scores["auc"] = auc(y_binary, y_pred)
    return scores
