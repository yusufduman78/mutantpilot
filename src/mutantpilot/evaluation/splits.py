"""How the measured variants are split into training and held-out sets.

The split decides which question an experiment answers, so MutantPilot reports
every result under several of them:

``random``
    ProteinGym's ``fold_random_5``: variants are shuffled across five folds, so
    a held-out variant usually has siblings at the same position in training.
    This matches "I have measured part of my library and want the rest ranked".
``modulo``
    ProteinGym's ``fold_modulo_5``: whole positions go to one fold
    (``position % 5``), spread along the chain. A held-out position is never
    seen in training.
``contiguous``
    ProteinGym's ``fold_contiguous_5``: five consecutive blocks of the
    sequence. The hardest of the three, because whole regions are unseen.
``position_group``
    Our own grouped 5-fold over positions, used when a file carries no
    published folds.
``training_curve``
    Train on a growing random sample and rank everything else, which shows how
    many measurements a useful ranking needs.

Each splitter yields ``(name, train_index, test_index)`` triples over the rows
of a tidy assay table.
"""

from __future__ import annotations

from collections.abc import Iterator

import numpy as np
import pandas as pd
from sklearn.model_selection import GroupKFold, KFold

PUBLISHED_SCHEMES = {
    "random": "fold_random_5",
    "modulo": "fold_modulo_5",
    "contiguous": "fold_contiguous_5",
}

DEFAULT_SCHEMES = ("random", "modulo", "contiguous")


class SplitError(RuntimeError):
    """Raised when a requested split cannot be built from the data at hand."""


def published_folds(frame: pd.DataFrame, scheme: str) -> Iterator[tuple[str, np.ndarray, np.ndarray]]:
    """Iterate over ProteinGym's published 5-fold assignments."""

    if scheme not in PUBLISHED_SCHEMES:
        raise SplitError(f"Unknown published scheme '{scheme}'. Known: {sorted(PUBLISHED_SCHEMES)}")
    column = PUBLISHED_SCHEMES[scheme]
    if column not in frame.columns:
        raise SplitError(
            f"Column '{column}' is not in this assay file, so the published "
            f"'{scheme}' folds are unavailable; use 'position_group' instead."
        )
    folds = frame[column].to_numpy()
    positions = np.arange(len(frame))
    for fold in sorted(np.unique(folds)):
        test = positions[folds == fold]
        train = positions[folds != fold]
        if len(test) == 0 or len(train) == 0:
            continue
        yield f"{scheme}_fold{int(fold)}", train, test


def position_group_folds(
    frame: pd.DataFrame, n_splits: int = 5, seed: int = 0
) -> Iterator[tuple[str, np.ndarray, np.ndarray]]:
    """Grouped folds that keep every position inside a single fold."""

    groups = frame["position"].to_numpy()
    if len(np.unique(groups)) < n_splits:
        raise SplitError("Not enough distinct positions for grouped folds")
    splitter = GroupKFold(n_splits=n_splits)
    for index, (train, test) in enumerate(splitter.split(frame, groups=groups)):
        yield f"position_group_fold{index}", train, test


def random_folds(
    frame: pd.DataFrame, n_splits: int = 5, seed: int = 0
) -> Iterator[tuple[str, np.ndarray, np.ndarray]]:
    """Plain shuffled folds, for files without published assignments."""

    splitter = KFold(n_splits=n_splits, shuffle=True, random_state=seed)
    for index, (train, test) in enumerate(splitter.split(frame)):
        yield f"random_kfold{index}", train, test


def iter_splits(
    frame: pd.DataFrame, scheme: str, n_splits: int = 5, seed: int = 0
) -> Iterator[tuple[str, np.ndarray, np.ndarray]]:
    """Dispatch to the requested splitting scheme."""

    if scheme in PUBLISHED_SCHEMES:
        yield from published_folds(frame, scheme)
    elif scheme == "position_group":
        yield from position_group_folds(frame, n_splits=n_splits, seed=seed)
    elif scheme == "random_kfold":
        yield from random_folds(frame, n_splits=n_splits, seed=seed)
    else:
        raise SplitError(f"Unknown scheme '{scheme}'")


def training_curve_splits(
    frame: pd.DataFrame,
    train_sizes: tuple[float, ...] = (0.02, 0.05, 0.1, 0.2, 0.4, 0.8),
    seed: int = 0,
    repeats: int = 3,
) -> Iterator[tuple[str, np.ndarray, np.ndarray]]:
    """Train on a growing random sample, test on everything held back."""

    rng = np.random.default_rng(seed)
    n = len(frame)
    positions = np.arange(n)
    for fraction in train_sizes:
        size = max(10, int(round(n * fraction)))
        if size >= n:
            continue
        for repeat in range(repeats):
            shuffled = rng.permutation(positions)
            train, test = shuffled[:size], shuffled[size:]
            yield f"train_frac{fraction:g}_rep{repeat}", train, test


def describe_split(frame: pd.DataFrame, train: np.ndarray, test: np.ndarray) -> dict[str, float]:
    """Summarise how much a split shares between training and held-out data."""

    train_positions = set(frame.iloc[train]["position"].tolist())
    test_positions = set(frame.iloc[test]["position"].tolist())
    shared = train_positions & test_positions
    return {
        "n_train": len(train),
        "n_test": len(test),
        "test_positions": len(test_positions),
        "test_positions_seen_in_training": len(shared & test_positions),
        "fraction_test_positions_seen": (
            len(shared & test_positions) / len(test_positions) if test_positions else float("nan")
        ),
    }
