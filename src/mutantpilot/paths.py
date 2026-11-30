"""Filesystem layout used by every stage of the pipeline.

All paths are derived from the repository root so that the package behaves the
same whether it is used from a checkout, a notebook, or the command line.
"""

from __future__ import annotations

import os
from pathlib import Path

_ENV_VAR = "MUTANTPILOT_ROOT"
_RESULTS_ENV_VAR = "MUTANTPILOT_RESULTS"


def repo_root() -> Path:
    """Return the project root.

    ``MUTANTPILOT_ROOT`` wins when it is set, which keeps tests and scratch
    runs away from the checkout. Otherwise the root is the directory that holds
    the installed package (``<root>/src/mutantpilot``).
    """

    override = os.environ.get(_ENV_VAR)
    if override:
        return Path(override).expanduser().resolve()
    return Path(__file__).resolve().parents[2]


def data_dir() -> Path:
    return repo_root() / "data"


def raw_dir() -> Path:
    """Downloaded assay measurements. Not tracked by git."""

    return data_dir() / "raw"


def reference_dir() -> Path:
    """Assay metadata that is small enough to keep in the repository."""

    return data_dir() / "reference"


def interim_dir() -> Path:
    """Cached feature matrices and other derived tables. Not tracked by git."""

    return data_dir() / "interim"


def results_dir() -> Path:
    """Where tables and figures are written.

    ``MUTANTPILOT_RESULTS`` redirects the output, which keeps a test run from
    overwriting the results committed to the repository.
    """

    override = os.environ.get(_RESULTS_ENV_VAR)
    if override:
        return Path(override).expanduser().resolve()
    return repo_root() / "results"


def metrics_dir() -> Path:
    return results_dir() / "metrics"


def figures_dir() -> Path:
    return results_dir() / "figures"


def ensure_dirs() -> None:
    """Create every directory the pipeline writes to."""

    for path in (raw_dir(), reference_dir(), interim_dir(), metrics_dir(), figures_dir()):
        path.mkdir(parents=True, exist_ok=True)
