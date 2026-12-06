"""Dot plots for comparing two protein sequences.

A dot plot marks every position pair whose local neighbourhoods are similar. It
is the quickest way to see whether two targets in the panel share a domain, and
it needs no alignment. Two scoring rules are supported:

``identity``
    A window matches when at least ``threshold`` of its residue pairs are
    identical.
``similarity``
    A window matches when its mean substitution-matrix score reaches
    ``threshold``, which also catches conservative substitutions.
"""

from __future__ import annotations

import numpy as np

from mutantpilot.features.aa_properties import substitution_matrix


def _encode(sequence: str, alphabet: str) -> np.ndarray:
    index = {aa: i for i, aa in enumerate(alphabet)}
    return np.array([index.get(aa, -1) for aa in sequence], dtype=int)


def dot_matrix(
    query: str,
    target: str,
    window: int = 1,
    threshold: float | None = None,
    method: str = "identity",
    matrix_name: str = "BLOSUM62",
) -> np.ndarray:
    """Return the dot-plot matrix of two sequences.

    The result has shape ``(len(query), len(target))``. With ``window=1`` and
    ``method="identity"`` it is the plain identity matrix; larger windows
    average the comparison over a diagonal run of ``window`` residue pairs,
    which suppresses isolated single-residue matches.
    """

    if window < 1:
        raise ValueError("window must be at least 1")
    if method not in {"identity", "similarity"}:
        raise ValueError("method must be 'identity' or 'similarity'")

    alphabet = "ACDEFGHIKLMNPQRSTVWY"
    q = _encode(query, alphabet)
    t = _encode(target, alphabet)

    if method == "identity":
        scores = (q[:, None] == t[None, :]) & (q[:, None] >= 0)
        scores = scores.astype(float)
        default_threshold = 1.0
    else:
        matrix = substitution_matrix(matrix_name)
        lookup = np.zeros((len(alphabet), len(alphabet)))
        for i, a in enumerate(alphabet):
            for j, b in enumerate(alphabet):
                lookup[i, j] = matrix[(a, b)]
        safe_q = np.where(q >= 0, q, 0)
        safe_t = np.where(t >= 0, t, 0)
        scores = lookup[np.ix_(safe_q, safe_t)]
        scores[q < 0, :] = 0.0
        scores[:, t < 0] = 0.0
        default_threshold = 1.0

    if window > 1:
        # Average each diagonal run of `window` comparisons.
        kernel = np.eye(window) / window
        from scipy.signal import convolve2d  # local import keeps module import cheap

        scores = convolve2d(scores, kernel, mode="same")

    cutoff = default_threshold if threshold is None else threshold
    return (scores >= cutoff).astype(float)


def diagonal_runs(matrix: np.ndarray, min_length: int = 5) -> list[tuple[int, int, int]]:
    """Find diagonal stretches of matches in a dot-plot matrix.

    Returns ``(query_start, target_start, length)`` triples with 1-based starts,
    longest first. Long diagonals are the shared regions of the two sequences.
    """

    runs: list[tuple[int, int, int]] = []
    n, m = matrix.shape
    for offset in range(-n + 1, m):
        diagonal = np.diagonal(matrix, offset=offset)
        length = 0
        for index, value in enumerate(np.append(diagonal, 0.0)):
            if value > 0:
                length += 1
                continue
            if length >= min_length:
                end = index - 1
                start = end - length + 1
                if offset >= 0:
                    runs.append((start + 1, start + offset + 1, length))
                else:
                    runs.append((start - offset + 1, start + 1, length))
            length = 0
    runs.sort(key=lambda run: run[2], reverse=True)
    return runs
