"""Compare MutantPilot's numbers with the published ProteinGym baselines.

ProteinGym publishes per-assay Spearman correlations for its supervised
baselines under the same three 5-fold schemes this project uses, so the
comparison needs no re-running of anyone else's model: the published table is
filtered to the 15 assays of the panel and lined up with our own results.

``data/reference/proteingym_supervised_spearman.csv`` is that filtered table,
taken from ``benchmarks/DMS_supervised/substitutions/Spearman`` in the
ProteinGym repository. The published models are:

* **One-Hot Encodings** - the representation closest to our own features, and
  the fair point of comparison for a model that uses no alignments and no
  protein language model;
* **ESM-1v / MSA Transformer / Tranception embeddings** - supervised models on
  top of protein language model or alignment-based representations;
* **ProteinNPT, Kermut** - the current top of that benchmark.

Any claim that MutantPilot "beats" a published model is therefore limited to
the same assays, the same folds, and the same metric; what it cannot match is
the information those models get from alignments and pretraining.
"""

from __future__ import annotations

import pandas as pd

from mutantpilot.paths import reference_dir

PUBLISHED_FILE = "proteingym_supervised_spearman.csv"

#: Published models shown in the report, in a readable order.
HIGHLIGHT_MODELS = (
    "One-Hot Encodings",
    "ESM-1v Embeddings",
    "MSA Transformer Embeddings",
    "Tranception Embeddings",
    "ProteinNPT",
    "Kermut",
)


def load_published(path: str | None = None) -> pd.DataFrame:
    """Load the published per-assay Spearman table."""

    file = reference_dir() / PUBLISHED_FILE if path is None else path
    frame = pd.read_csv(file)
    expected = {"DMS_id", "scheme", "published_model", "spearman"}
    missing = expected - set(frame.columns)
    if missing:
        raise ValueError(f"{file} is missing column(s) {sorted(missing)}")
    return frame


def published_summary(models: tuple[str, ...] | None = None) -> pd.DataFrame:
    """Mean published Spearman per model and scheme over the panel."""

    frame = load_published()
    if models:
        frame = frame[frame["published_model"].isin(models)]
    return frame.groupby(["published_model", "scheme"], as_index=False).agg(
        spearman_mean=pd.NamedAgg(column="spearman", aggfunc="mean"),
        spearman_std=pd.NamedAgg(column="spearman", aggfunc="std"),
        n_assays=pd.NamedAgg(column="spearman", aggfunc="count"),
    )


def compare_with_published(
    benchmark: pd.DataFrame,
    our_models: tuple[str, ...] = (
        "gbm_full",
        "gbm_sequence",
        "random_forest_sequence",
        "ridge_sequence",
        "ridge_identity",
    ),
    published_models: tuple[str, ...] = HIGHLIGHT_MODELS,
) -> pd.DataFrame:
    """Put our models and the published ones in one table.

    Both sides are averaged over folds within an assay first and over assays
    second, which is how the ProteinGym tables are built.
    """

    per_assay = (
        benchmark[benchmark["model"].isin(our_models)]
        .groupby(["model", "scheme", "dms_id"], as_index=False)["spearman"]
        .mean()
    )
    ours = per_assay.groupby(["model", "scheme"], as_index=False).agg(
        spearman_mean=pd.NamedAgg(column="spearman", aggfunc="mean"),
        spearman_std=pd.NamedAgg(column="spearman", aggfunc="std"),
        n_assays=pd.NamedAgg(column="spearman", aggfunc="count"),
    )
    ours["source"] = "mutantpilot"

    published = published_summary(published_models).rename(columns={"published_model": "model"})
    published["source"] = "proteingym (published)"

    combined = pd.concat([ours, published], ignore_index=True)
    return combined.sort_values(
        ["scheme", "spearman_mean"], ascending=[True, False], ignore_index=True
    )


def per_assay_comparison(
    benchmark: pd.DataFrame,
    our_model: str = "gbm_full",
    published_model: str = "One-Hot Encodings",
    scheme: str = "random",
) -> pd.DataFrame:
    """Assay-by-assay comparison of one of our models against a published one."""

    ours = (
        benchmark[(benchmark["model"] == our_model) & (benchmark["scheme"] == scheme)]
        .groupby("dms_id", as_index=False)["spearman"]
        .mean()
        .rename(columns={"spearman": "mutantpilot"})
    )
    published = load_published()
    published = published[
        (published["published_model"] == published_model) & (published["scheme"] == scheme)
    ][["DMS_id", "spearman"]].rename(columns={"DMS_id": "dms_id", "spearman": "published"})
    merged = ours.merge(published, on="dms_id", how="inner")
    merged["difference"] = merged["mutantpilot"] - merged["published"]
    merged["our_model"] = our_model
    merged["published_model"] = published_model
    merged["scheme"] = scheme
    return merged.sort_values("difference", ascending=False, ignore_index=True)
