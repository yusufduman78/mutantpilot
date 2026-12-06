"""The experiment loops that produce the result tables.

Three questions are asked of every model:

:func:`run_benchmark`
    How well does it rank held-out variants, per assay and per split scheme?
:func:`run_feature_ablation`
    Which feature groups actually carry the signal?
:func:`run_training_curve`
    How many measurements does a useful ranking need?

All three return long-form tables - one row per (assay, model, scheme, fold) -
so that aggregation and plotting stay separate from the fitting.
"""

from __future__ import annotations

import logging
import time
from collections.abc import Iterable, Sequence

import pandas as pd
from joblib import Parallel, delayed, parallel_config

from mutantpilot.data import load_assay
from mutantpilot.data.assays import ASSAY_IDS, assay_metadata
from mutantpilot.evaluation.metrics import evaluate
from mutantpilot.evaluation.splits import (
    DEFAULT_SCHEMES,
    describe_split,
    iter_splits,
    training_curve_splits,
)
from mutantpilot.features import FEATURE_GROUPS, SEQUENCE_ONLY_GROUPS
from mutantpilot.models import MODEL_REGISTRY, ModelSpec, Predictor, build, model_spec

logger = logging.getLogger(__name__)


def _single_threaded_models() -> None:
    """Keep each worker process to one thread.

    The experiment loops fit hundreds of models in parallel. If every fit also
    used every core, the two levels would oversubscribe the machine and the run
    would get slower rather than faster, so a worker asks its models for one
    thread each.
    """

    import mutantpilot.models.zoo as zoo

    zoo.INNER_N_JOBS = 1


def _run_jobs(function, jobs, n_jobs: int, verbose: int) -> list[dict]:
    """Run fitting jobs in worker processes, one thread per worker."""

    if n_jobs == 1:
        _single_threaded_models()
        return [function(*job) for job in jobs]
    with parallel_config(backend="loky", inner_max_num_threads=1):
        return Parallel(n_jobs=n_jobs, verbose=verbose)(delayed(function)(*job) for job in jobs)

#: Feature group sets compared in the ablation, in increasing order of richness.
ABLATION_GROUP_SETS: dict[str, tuple[str, ...]] = {
    "identity": ("identity",),
    "substitution": ("substitution",),
    "physchem": ("physchem",),
    "position_window": ("position", "window"),
    "site_statistics": ("site_statistics",),
    "identity_substitution": ("identity", "substitution"),
    "sequence_only": SEQUENCE_ONLY_GROUPS,
    "sequence_minus_position": ("identity", "substitution", "physchem"),
    "all": FEATURE_GROUPS,
}


def _fit_and_score(
    frame: pd.DataFrame,
    model_name: str,
    fold_name: str,
    train_index,
    test_index,
    scheme: str,
) -> dict:
    _single_threaded_models()
    train = frame.iloc[train_index]
    test = frame.iloc[test_index]
    started = time.perf_counter()
    predictor = build(model_name).fit(train)
    predictions = predictor.predict(test)
    row = {
        "dms_id": str(frame["dms_id"].iloc[0]),
        "model": model_name,
        "model_kind": model_spec(model_name).kind,
        "scheme": scheme,
        "fold": fold_name,
        "fit_seconds": round(time.perf_counter() - started, 3),
    }
    row.update(
        evaluate(
            test["dms_score"].to_numpy(),
            predictions,
            y_binary=test["dms_score_bin"].to_numpy() if "dms_score_bin" in test else None,
        )
    )
    row.update(describe_split(frame, train_index, test_index))
    return row


def run_benchmark(
    assays: Sequence[str] = ASSAY_IDS,
    models: Sequence[str] | None = None,
    schemes: Sequence[str] = DEFAULT_SCHEMES,
    n_jobs: int = -1,
    verbose: int = 5,
) -> pd.DataFrame:
    """Cross-validate every model on every assay under every split scheme."""

    models = list(models or MODEL_REGISTRY)
    jobs = []
    for assay in assays:
        frame = load_assay(assay)
        for scheme in schemes:
            for fold_name, train_index, test_index in iter_splits(frame, scheme):
                for model_name in models:
                    jobs.append((frame, model_name, fold_name, train_index, test_index, scheme))

    logger.info("Benchmark: %d assays, %d models, %d fits", len(assays), len(models), len(jobs))
    rows = _run_jobs(_fit_and_score, jobs, n_jobs, verbose)
    return pd.DataFrame(rows)


def summarise_benchmark(results: pd.DataFrame, metric: str = "spearman") -> pd.DataFrame:
    """Average a benchmark table over folds, then over assays.

    Averaging in two steps keeps a large assay from dominating the headline
    number, which is how the ProteinGym benchmark reports its results.
    """

    per_assay = (
        results.groupby(["model", "model_kind", "scheme", "dms_id"], as_index=False)[metric]
        .mean()
        .rename(columns={metric: f"{metric}_assay_mean"})
    )
    column = f"{metric}_assay_mean"
    summary = per_assay.groupby(["model", "model_kind", "scheme"], as_index=False).agg(
        **{
            f"{metric}_mean": pd.NamedAgg(column=column, aggfunc="mean"),
            f"{metric}_median": pd.NamedAgg(column=column, aggfunc="median"),
            f"{metric}_std": pd.NamedAgg(column=column, aggfunc="std"),
            f"{metric}_min": pd.NamedAgg(column=column, aggfunc="min"),
            f"{metric}_max": pd.NamedAgg(column=column, aggfunc="max"),
            "n_assays": pd.NamedAgg(column=column, aggfunc="count"),
        }
    )
    return summary.sort_values(
        ["scheme", f"{metric}_mean"], ascending=[True, False], ignore_index=True
    )


def _ablation_spec(name: str, groups: tuple[str, ...], estimator_name: str) -> ModelSpec:
    base = model_spec(estimator_name)
    return ModelSpec(
        name=f"{estimator_name}__{name}",
        feature_groups=groups,
        estimator=base.estimator,
        kind="ablation",
        description=f"{estimator_name} restricted to feature groups {groups}",
    )


def _ablation_job(
    frame: pd.DataFrame,
    group_name: str,
    groups: tuple[str, ...],
    estimator_name: str,
    scheme: str,
    fold_name: str,
    train_index,
    test_index,
) -> dict:
    _single_threaded_models()
    spec = _ablation_spec(group_name, groups, estimator_name)
    train = frame.iloc[train_index]
    test = frame.iloc[test_index]
    predictor = Predictor(spec).fit(train)
    predictions = predictor.predict(test)
    row = {
        "dms_id": str(frame["dms_id"].iloc[0]),
        "estimator": estimator_name,
        "feature_set": group_name,
        "n_groups": len(groups),
        "scheme": scheme,
        "fold": fold_name,
    }
    row.update(evaluate(test["dms_score"].to_numpy(), predictions))
    return row


def run_feature_ablation(
    assays: Sequence[str] = ASSAY_IDS,
    estimator_name: str = "gbm_full",
    group_sets: dict[str, tuple[str, ...]] | None = None,
    schemes: Sequence[str] = ("random", "modulo"),
    n_jobs: int = -1,
    verbose: int = 5,
) -> pd.DataFrame:
    """Re-fit one estimator on different feature groups."""

    group_sets = group_sets or ABLATION_GROUP_SETS
    jobs = []
    for assay in assays:
        frame = load_assay(assay)
        for scheme in schemes:
            for fold_name, train_index, test_index in iter_splits(frame, scheme):
                for group_name, groups in group_sets.items():
                    jobs.append(
                        (
                            frame,
                            group_name,
                            groups,
                            estimator_name,
                            scheme,
                            fold_name,
                            train_index,
                            test_index,
                        )
                    )
    logger.info("Ablation: %d fits", len(jobs))
    rows = _run_jobs(_ablation_job, jobs, n_jobs, verbose)
    return pd.DataFrame(rows)


def _curve_job(
    frame: pd.DataFrame,
    model_name: str,
    fold_name: str,
    train_index,
    test_index,
) -> dict:
    _single_threaded_models()
    train = frame.iloc[train_index]
    test = frame.iloc[test_index]
    predictor = build(model_name).fit(train)
    predictions = predictor.predict(test)
    fraction, repeat = fold_name.replace("train_frac", "").split("_rep")
    row = {
        "dms_id": str(frame["dms_id"].iloc[0]),
        "model": model_name,
        "train_fraction": float(fraction),
        "repeat": int(repeat),
        "n_train": len(train_index),
    }
    row.update(evaluate(test["dms_score"].to_numpy(), predictions))
    return row


def run_training_curve(
    assays: Sequence[str] = ASSAY_IDS,
    models: Sequence[str] = ("baseline_blosum62", "ridge_sequence", "gbm_sequence", "gbm_full"),
    train_sizes: tuple[float, ...] = (0.01, 0.02, 0.05, 0.1, 0.2, 0.4, 0.8),
    repeats: int = 3,
    n_jobs: int = -1,
    verbose: int = 5,
) -> pd.DataFrame:
    """Measure ranking quality as a function of how much data was measured."""

    jobs = []
    for assay in assays:
        frame = load_assay(assay)
        for fold_name, train_index, test_index in training_curve_splits(
            frame, train_sizes=train_sizes, repeats=repeats
        ):
            for model_name in models:
                jobs.append((frame, model_name, fold_name, train_index, test_index))
    logger.info("Training curve: %d fits", len(jobs))
    rows = _run_jobs(_curve_job, jobs, n_jobs, verbose)
    return pd.DataFrame(rows)


def assay_overview(assays: Iterable[str] = ASSAY_IDS) -> pd.DataFrame:
    """A table describing the panel, for the README and the report."""

    rows = []
    for assay in assays:
        meta = assay_metadata(assay)
        frame = load_assay(assay)
        rows.append(
            {
                "dms_id": assay,
                "protein": meta.short_name,
                "uniprot": meta.uniprot_id,
                "organism": meta.source_organism,
                "taxon": meta.taxon,
                "assay": meta.selection_assay,
                "measures": meta.selection_type,
                "length": meta.seq_len,
                "variants": len(frame),
                "positions": frame["position"].nunique(),
                "coverage_per_position": round(len(frame) / frame["position"].nunique(), 2),
                "score_mean": round(float(frame["dms_score"].mean()), 3),
                "score_std": round(float(frame["dms_score"].std()), 3),
                "reference": f"{meta.first_author} et al. ({meta.year})",
            }
        )
    return pd.DataFrame(rows)
