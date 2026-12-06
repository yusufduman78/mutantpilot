"""Every figure in the report, rendered from the result tables.

Each function reads a CSV written by the corresponding ``mutantpilot``
subcommand and writes one PNG into ``results/figures``. Figures that need a
model (the mutational landscape, the predicted-against-measured scatter) fit it
on the spot, which keeps the stored tables small.
"""

from __future__ import annotations

import numpy as np
import pandas as pd
from matplotlib import pyplot as plt
from matplotlib.lines import Line2D

from mutantpilot.data.assays import ASSAY_SHORT_NAMES
from mutantpilot.paths import figures_dir, metrics_dir
from mutantpilot.viz import style

#: Models shown in the headline figure, in reading order.
HEADLINE_MODELS = (
    "baseline_grantham",
    "baseline_blosum62",
    "ridge_identity",
    "baseline_site_mean",
    "ridge_sequence",
    "mlp_sequence",
    "random_forest_sequence",
    "gbm_sequence",
    "ridge_full",
    "mlp_full",
    "gbm_full",
)

SCHEME_LABELS = {
    "random": "Random folds\n(sites seen in training)",
    "modulo": "Held-out sites\n(every 5th position)",
    "contiguous": "Held-out regions\n(5 sequence blocks)",
}


def _read(name: str) -> pd.DataFrame | None:
    path = metrics_dir() / name
    if not path.exists():
        return None
    return pd.read_csv(path)


def _save(fig, name: str) -> str:
    figures_dir().mkdir(parents=True, exist_ok=True)
    path = figures_dir() / name
    fig.savefig(path)
    plt.close(fig)
    return str(path)


def _short(assay: str) -> str:
    return ASSAY_SHORT_NAMES.get(assay, assay)


def benchmark_by_scheme(name: str = "benchmark_spearman_by_scheme.png") -> str | None:
    """Mean Spearman per model, one panel per split scheme."""

    results = _read("benchmark.csv")
    if results is None:
        return None
    style.apply_style()
    per_assay = results.groupby(["model", "scheme", "dms_id"], as_index=False)["spearman"].mean()
    summary = per_assay.groupby(["model", "scheme"], as_index=False)["spearman"].mean()

    models = [m for m in HEADLINE_MODELS if m in set(summary["model"])]
    schemes = [s for s in ("random", "modulo", "contiguous") if s in set(summary["scheme"])]
    fig, axes = plt.subplots(1, len(schemes), figsize=(3.6 * len(schemes), 0.34 * len(models) + 1.8), sharey=True)
    axes = np.atleast_1d(axes)
    positions = np.arange(len(models))

    for index, (axis, scheme) in enumerate(zip(axes, schemes)):
        values = (
            summary[summary["scheme"] == scheme]
            .set_index("model")
            .reindex(models)["spearman"]
            .to_numpy()
        )
        colour = style.SERIES[index]
        axis.barh(positions, np.nan_to_num(values), color=colour, height=0.62, zorder=3)
        for y, value in zip(positions, values):
            if np.isnan(value):
                axis.text(0.01, y, "not applicable", va="center", fontsize=7, color=style.MUTED)
            else:
                axis.text(
                    value + 0.012,
                    y,
                    f"{value:.2f}",
                    va="center",
                    fontsize=7.5,
                    color=style.INK,
                )
        axis.set_title(SCHEME_LABELS.get(scheme, scheme), fontsize=9.5)
        axis.set_xlim(0, 1.0)
        axis.set_xlabel("Spearman (mean over 15 assays)")
        axis.grid(axis="y", visible=False)

    axes[0].set_yticks(positions)
    axes[0].set_yticklabels(models)
    axes[0].invert_yaxis()
    fig.suptitle(
        "Ranking held-out variants: every model, three ways of holding data out",
        x=0.0,
        ha="left",
        fontsize=12,
        fontweight="bold",
        color=style.INK,
    )
    fig.text(
        0.0,
        -0.04,
        "Site statistics are unavailable when whole positions are held out, so the site-mean "
        "baseline has no value there.",
        fontsize=8,
        color=style.INK_SECONDARY,
    )
    fig.tight_layout()
    return _save(fig, name)


def per_assay_heatmap(name: str = "benchmark_per_assay_heatmap.png") -> str | None:
    """Spearman for every model and assay, on the random-fold split."""

    results = _read("benchmark.csv")
    if results is None:
        return None
    style.apply_style()
    frame = results[results["scheme"] == "random"]
    table = (
        frame.groupby(["model", "dms_id"], as_index=False)["spearman"]
        .mean()
        .pivot(index="model", columns="dms_id", values="spearman")
    )
    models = [m for m in HEADLINE_MODELS if m in table.index]
    table = table.loc[models]
    table = table[table.mean().sort_values(ascending=False).index]

    fig, axis = plt.subplots(figsize=(1.0 + 0.62 * table.shape[1], 0.42 * table.shape[0] + 1.6))
    image = axis.imshow(table.to_numpy(), cmap=style.SEQUENTIAL, vmin=0, vmax=1, aspect="auto")
    axis.set_xticks(range(table.shape[1]))
    axis.set_xticklabels([_short(c) for c in table.columns], rotation=40, ha="right")
    axis.set_yticks(range(table.shape[0]))
    axis.set_yticklabels(table.index)
    axis.grid(visible=False)
    for row in range(table.shape[0]):
        for column in range(table.shape[1]):
            value = table.iat[row, column]
            if np.isnan(value):
                continue
            axis.text(
                column,
                row,
                f"{value:.2f}",
                ha="center",
                va="center",
                fontsize=6.5,
                color="#ffffff" if value > 0.55 else style.INK,
            )
    axis.set_title("Spearman per assay (random folds)")
    fig.colorbar(image, ax=axis, shrink=0.7, label="Spearman")
    fig.tight_layout()
    return _save(fig, name)


def feature_ablation(name: str = "feature_ablation.png") -> str | None:
    """What each feature group is worth, with and without unseen sites."""

    results = _read("feature_ablation.csv")
    if results is None:
        return None
    style.apply_style()
    summary = results.groupby(["feature_set", "scheme"], as_index=False)["spearman"].mean()
    order = (
        summary[summary["scheme"] == "random"]
        .sort_values("spearman")["feature_set"]
        .tolist()
    )
    schemes = [s for s in ("random", "modulo") if s in set(summary["scheme"])]
    positions = np.arange(len(order))
    height = 0.38

    fig, axis = plt.subplots(figsize=(7.4, 0.5 * len(order) + 1.8))
    for index, scheme in enumerate(schemes):
        values = (
            summary[summary["scheme"] == scheme]
            .set_index("feature_set")
            .reindex(order)["spearman"]
            .to_numpy()
        )
        axis.barh(
            positions + (index - 0.5) * height,
            np.nan_to_num(values),
            height=height - 0.04,
            color=style.SERIES[index],
            label=SCHEME_LABELS.get(scheme, scheme).replace("\n", " "),
            zorder=3,
        )
        for y, value in zip(positions + (index - 0.5) * height, values):
            if not np.isnan(value):
                axis.text(value + 0.01, y, f"{value:.2f}", va="center", fontsize=7, color=style.INK)
    axis.set_yticks(positions)
    axis.set_yticklabels(order)
    axis.set_xlim(0, 1.0)
    axis.set_xlabel("Spearman (mean over 15 assays)")
    axis.set_title("Gradient boosting on different feature groups")
    axis.grid(axis="y", visible=False)
    axis.legend(loc="lower right")
    fig.tight_layout()
    return _save(fig, name)


def training_curve(name: str = "training_curve.png") -> str | None:
    """How ranking quality grows with the number of measured variants."""

    results = _read("training_curve.csv")
    if results is None:
        return None
    style.apply_style()
    summary = results.groupby(["model", "train_fraction"], as_index=False)["spearman"].mean()
    fig, axis = plt.subplots(figsize=(6.6, 4.2))
    for index, (model, group) in enumerate(summary.groupby("model")):
        group = group.sort_values("train_fraction")
        colour = style.SERIES[index % len(style.SERIES)]
        axis.plot(group["train_fraction"] * 100, group["spearman"], color=colour, marker="o", label=model)
        last = group.iloc[-1]
        axis.annotate(
            model,
            (last["train_fraction"] * 100, last["spearman"]),
            textcoords="offset points",
            xytext=(6, 0),
            fontsize=8,
            color=style.INK,
            va="center",
        )
    axis.set_xscale("log")
    axis.set_xticks([1, 2, 5, 10, 20, 40, 80])
    axis.get_xaxis().set_major_formatter(plt.FuncFormatter(lambda v, _: f"{v:g}%"))
    axis.set_xlabel("Share of the assay used for training (log scale)")
    axis.set_ylabel("Spearman on the variants held back")
    axis.set_title("How many measurements a useful ranking needs")
    axis.set_xlim(0.8, 160)
    axis.legend(loc="lower right")
    fig.tight_layout()
    return _save(fig, name)


def mutational_landscape(
    assay: str = "BLAT_ECOLX_Stiffler_2015",
    model_name: str = "gbm_full",
    name: str | None = None,
) -> str:
    """Measured and predicted effects for every position and residue."""

    from mutantpilot.data import load_assay
    from mutantpilot.data.loader import AMINO_ACIDS, candidate_mutations
    from mutantpilot.models import build

    style.apply_style()
    measured = load_assay(assay)
    train = measured[measured["fold_random_5"] != 0] if "fold_random_5" in measured else measured
    predictor = build(model_name).fit(train)
    candidates = candidate_mutations(assay)
    candidates["prediction"] = predictor.predict(candidates)

    def grid(frame: pd.DataFrame, column: str) -> pd.DataFrame:
        return frame.pivot_table(index="mut_aa", columns="position", values=column).reindex(
            list(AMINO_ACIDS)
        )

    measured_grid = grid(measured, "dms_score")
    predicted_grid = grid(candidates, "prediction")
    predicted_grid = predicted_grid.reindex(columns=measured_grid.columns)

    limit = float(np.nanpercentile(np.abs(measured["dms_score"] - measured["dms_score"].median()), 98))
    centre = float(measured["dms_score"].median())

    fig, axes = plt.subplots(2, 1, figsize=(12, 6.4), sharex=True)
    for axis, data, title in (
        (axes[0], measured_grid, f"Measured effects - {_short(assay)}"),
        (axes[1], predicted_grid, f"Predicted effects - {model_name}"),
    ):
        image = axis.imshow(
            data.to_numpy(),
            # Reversed so that red marks damaging substitutions and blue marks
            # the tolerated ones.
            cmap=style.DIVERGING.reversed(),
            vmin=centre - limit,
            vmax=centre + limit,
            aspect="auto",
            interpolation="nearest",
        )
        axis.set_yticks(range(len(AMINO_ACIDS)))
        axis.set_yticklabels(list(AMINO_ACIDS), fontsize=6)
        axis.set_ylabel("Mutant residue")
        axis.set_title(title)
        axis.grid(visible=False)
        fig.colorbar(image, ax=axis, shrink=0.85, label="Effect")
    # Columns are the measured positions, which need not be contiguous, so the
    # ticks carry the real residue numbers rather than column indices.
    columns = list(measured_grid.columns)
    step = max(1, len(columns) // 12)
    ticks = list(range(0, len(columns), step))
    axes[1].set_xticks(ticks)
    axes[1].set_xticklabels([columns[i] for i in ticks])
    axes[1].set_xlabel("Residue position")
    fig.suptitle(
        "The same landscape, measured and predicted",
        x=0.0,
        ha="left",
        fontsize=12,
        fontweight="bold",
        color=style.INK,
    )
    fig.tight_layout()
    return _save(fig, name or f"mutational_landscape_{assay}.png")


def predicted_vs_measured(
    assay: str = "BLAT_ECOLX_Stiffler_2015",
    model_name: str = "gbm_full",
    name: str | None = None,
) -> str:
    """Held-out variants: prediction against measurement."""

    from mutantpilot.data import load_assay
    from mutantpilot.evaluation.metrics import spearman, top_k_recall
    from mutantpilot.models import build

    style.apply_style()
    frame = load_assay(assay)
    train = frame[frame["fold_random_5"] != 0]
    test = frame[frame["fold_random_5"] == 0].copy()
    test["prediction"] = build(model_name).fit(train).predict(test)

    rho = spearman(test["dms_score"], test["prediction"])
    recall = top_k_recall(test["dms_score"], test["prediction"], fraction=0.1)

    fig, axis = plt.subplots(figsize=(5.4, 5.0))
    axis.scatter(
        test["prediction"],
        test["dms_score"],
        s=9,
        color=style.SERIES[0],
        alpha=0.45,
        edgecolor="none",
    )
    threshold = test["dms_score"].quantile(0.9)
    axis.axhline(threshold, color=style.INK_SECONDARY, linewidth=1, linestyle="--")
    axis.text(
        0.98,
        threshold,
        "top 10% of measured variants ",
        transform=axis.get_yaxis_transform(),
        fontsize=7.5,
        color=style.INK_SECONDARY,
        va="bottom",
        ha="right",
    )
    axis.set_xlabel(f"Predicted effect ({model_name})")
    axis.set_ylabel("Measured effect")
    axis.set_title(f"{_short(assay)}: held-out fold")
    axis.text(
        0.03,
        0.03,
        f"Spearman {rho:.2f}\nTop-10% recall {recall:.2f}\n{len(test)} variants",
        transform=axis.transAxes,
        va="bottom",
        fontsize=9,
        color=style.INK,
    )
    fig.tight_layout()
    return _save(fig, name or f"predicted_vs_measured_{assay}.png")


def transfer_matrix(name: str = "transfer_matrix.png") -> str | None:
    """Train on one protein (row), rank another (column)."""

    results = _read("transfer_matrix.csv")
    if results is None:
        return None
    style.apply_style()
    table = results.pivot_table(index="source", columns="target", values="spearman")
    order = table.mean(axis=1).sort_values(ascending=False).index
    table = table.loc[order, order]

    fig, axis = plt.subplots(figsize=(1.6 + 0.6 * len(order), 1.4 + 0.52 * len(order)))
    image = axis.imshow(table.to_numpy(), cmap=style.SEQUENTIAL, vmin=0, vmax=0.8, aspect="auto")
    axis.set_xticks(range(len(order)))
    axis.set_xticklabels([_short(a) for a in table.columns], rotation=40, ha="right")
    axis.set_yticks(range(len(order)))
    axis.set_yticklabels([_short(a) for a in table.index])
    axis.grid(visible=False)
    for row in range(len(order)):
        for column in range(len(order)):
            value = table.iat[row, column]
            if np.isnan(value):
                axis.text(column, row, "-", ha="center", va="center", fontsize=7, color=style.MUTED)
                continue
            axis.text(
                column,
                row,
                f"{value:.2f}",
                ha="center",
                va="center",
                fontsize=6,
                color="#ffffff" if value > 0.45 else style.INK,
            )
    axis.set_title("Transfer between proteins: trained on the row, evaluated on the column")
    axis.set_xlabel("Evaluated on")
    axis.set_ylabel("Trained on")
    fig.colorbar(image, ax=axis, shrink=0.7, label="Spearman")
    fig.tight_layout()
    return _save(fig, name)


def comparison_with_published(name: str = "comparison_with_published.png") -> str | None:
    """Our models beside the published ProteinGym supervised baselines."""

    results = _read("benchmark.csv")
    if results is None:
        return None
    from mutantpilot.evaluation.published import compare_with_published

    style.apply_style()
    combined = compare_with_published(results)
    schemes = [s for s in ("random", "modulo", "contiguous") if s in set(combined["scheme"])]
    fig, axes = plt.subplots(
        1, len(schemes), figsize=(3.8 * len(schemes), 4.6), sharey=True
    )
    axes = np.atleast_1d(axes)
    order = (
        combined[combined["scheme"] == "random"]
        .sort_values("spearman_mean")["model"]
        .tolist()
    )
    positions = np.arange(len(order))
    colours = {"mutantpilot": style.SERIES[0], "proteingym (published)": style.SERIES[1]}

    for axis, scheme in zip(axes, schemes):
        frame = combined[combined["scheme"] == scheme].set_index("model").reindex(order)
        axis.barh(
            positions,
            frame["spearman_mean"].to_numpy(),
            color=[colours[s] for s in frame["source"]],
            height=0.62,
            zorder=3,
        )
        for y, value in zip(positions, frame["spearman_mean"]):
            if not np.isnan(value):
                axis.text(value + 0.012, y, f"{value:.2f}", va="center", fontsize=7, color=style.INK)
        axis.set_title(SCHEME_LABELS.get(scheme, scheme), fontsize=9.5)
        axis.set_xlim(0, 1.0)
        axis.set_xlabel("Spearman")
        axis.grid(axis="y", visible=False)

    axes[0].set_yticks(positions)
    axes[0].set_yticklabels(order)
    axes[-1].legend(
        handles=[
            Line2D([], [], marker="s", linestyle="", color=colour, label=label)
            for label, colour in colours.items()
        ],
        loc="lower right",
    )
    fig.suptitle(
        "MutantPilot against the published ProteinGym supervised baselines",
        x=0.0,
        ha="left",
        fontsize=12,
        fontweight="bold",
        color=style.INK,
    )
    fig.text(
        0.0,
        -0.03,
        "Same 15 assays, same published folds, same metric. The published models above one-hot "
        "encodings use alignments or pretrained protein language models; MutantPilot uses neither.",
        fontsize=8,
        color=style.INK_SECONDARY,
    )
    fig.tight_layout()
    return _save(fig, name)


def dot_plot(
    source: str = "TRPC_SACS2_Chan_2017",
    target: str = "TRPC_THEMA_Chan_2017",
    window: int = 8,
    threshold: float = 1.0,
    name: str = "dot_plot_orthologues.png",
) -> str:
    """Dot plot of two assay targets, with the global alignment path on top."""

    from mutantpilot.alignment import dot_matrix
    from mutantpilot.data.assays import assay_metadata
    from mutantpilot.evaluation.transfer import align_targets

    style.apply_style()
    source_meta = assay_metadata(source)
    target_meta = assay_metadata(target)
    matrix = dot_matrix(
        source_meta.target_seq,
        target_meta.target_seq,
        window=window,
        threshold=threshold,
        method="similarity",
    )
    alignment = align_targets(source, target)

    fig, axis = plt.subplots(figsize=(5.8, 5.6))
    rows, columns = np.nonzero(matrix)
    axis.scatter(columns, rows, s=1.6, color=style.SERIES[0], alpha=0.6, edgecolor="none")
    path = sorted(alignment.position_map.items())
    axis.plot(
        [t for _, t in path],
        [s for s, _ in path],
        color=style.SERIES[1],
        linewidth=1.0,
        linestyle="--",
        alpha=0.9,
        label="global alignment path",
    )
    axis.set_xlabel(f"{_short(target)} position")
    axis.set_ylabel(f"{_short(source)} position")
    axis.set_title(
        f"Dot plot, window {window}, mean BLOSUM62 score >= {threshold:g} "
        f"({alignment.identity:.0%} identity)"
    )
    axis.legend(loc="lower right")
    axis.grid(visible=False)
    fig.tight_layout()
    return _save(fig, name)


def recall_curves(
    assay: str = "BLAT_ECOLX_Stiffler_2015",
    models: tuple[str, ...] = ("baseline_blosum62", "ridge_sequence", "gbm_sequence", "gbm_full"),
    name: str | None = None,
) -> str:
    """Share of the best variants recovered as the shortlist grows."""

    from mutantpilot.data import load_assay
    from mutantpilot.evaluation.metrics import top_k_recall
    from mutantpilot.models import build

    style.apply_style()
    frame = load_assay(assay)
    train = frame[frame["fold_random_5"] != 0]
    test = frame[frame["fold_random_5"] == 0]
    fractions = np.array([0.01, 0.02, 0.05, 0.1, 0.15, 0.2, 0.3, 0.5])

    fig, axis = plt.subplots(figsize=(6.4, 4.4))
    axis.plot(fractions * 100, fractions, color=style.MUTED, linestyle="--", linewidth=1.2, label="random picking")
    for index, model_name in enumerate(models):
        predictions = build(model_name).fit(train).predict(test)
        recalls = [
            top_k_recall(test["dms_score"], predictions, fraction=float(f)) for f in fractions
        ]
        colour = style.SERIES[index % len(style.SERIES)]
        axis.plot(fractions * 100, recalls, color=colour, marker="o", label=model_name)
    axis.set_xlabel("Share of the held-out library tested (%)")
    axis.set_ylabel("Share of the truly best variants found")
    axis.set_title(f"{_short(assay)}: what a limited experimental budget recovers")
    axis.legend(loc="upper left")
    fig.tight_layout()
    return _save(fig, name or f"recall_curves_{assay}.png")


def render_all(assay: str = "BLAT_ECOLX_Stiffler_2015") -> list[str]:
    """Render every figure whose inputs are present."""

    written: list[str] = []
    for function in (
        benchmark_by_scheme,
        per_assay_heatmap,
        feature_ablation,
        training_curve,
        transfer_matrix,
        comparison_with_published,
    ):
        path = function()
        if path:
            written.append(path)
    written.append(mutational_landscape(assay=assay))
    written.append(predicted_vs_measured(assay=assay))
    written.append(recall_curves(assay=assay))
    written.append(dot_plot())
    return written
