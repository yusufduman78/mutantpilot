"""Needleman-Wunsch and Smith-Waterman alignment with affine gap penalties.

The project needs pairwise alignment for two concrete jobs: reporting how
similar two targets are, and mapping a residue position in one protein onto the
equivalent position in a homologue so that a model trained on one orthologue
can be tested on the other. Both are implemented here rather than shelled out,
so the scoring scheme and the position mapping are explicit and testable.

The implementation is the standard Gotoh formulation: three dynamic-programming
matrices (match, gap in sequence 1, gap in sequence 2) so that a gap of length
``k`` costs ``open + k * extend`` instead of ``k * open``.
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np

from mutantpilot.features.aa_properties import substitution_matrix

GAP = "-"
_NEG_INF = -1e18


@dataclass(frozen=True)
class Alignment:
    """The result of aligning two sequences."""

    score: float
    aligned_query: str
    aligned_target: str
    #: 1-based start of the alignment in each sequence.
    query_start: int
    target_start: int
    mode: str

    @property
    def length(self) -> int:
        return len(self.aligned_query)

    @property
    def n_identities(self) -> int:
        return sum(
            1
            for a, b in zip(self.aligned_query, self.aligned_target)
            if a == b and a != GAP
        )

    @property
    def n_gaps(self) -> int:
        return sum(
            1
            for a, b in zip(self.aligned_query, self.aligned_target)
            if a == GAP or b == GAP
        )

    @property
    def identity(self) -> float:
        """Fraction of aligned columns that hold the same residue."""

        return self.n_identities / self.length if self.length else 0.0

    def similarity(self, matrix_name: str = "BLOSUM62") -> float:
        """Fraction of aligned residue pairs with a positive substitution score."""

        matrix = substitution_matrix(matrix_name)
        pairs = [
            (a, b)
            for a, b in zip(self.aligned_query, self.aligned_target)
            if a != GAP and b != GAP
        ]
        if not pairs:
            return 0.0
        return sum(1 for a, b in pairs if matrix[(a, b)] > 0) / len(pairs)

    def position_map(self) -> dict[int, int]:
        """Map 1-based query positions to 1-based target positions.

        Columns where either sequence has a gap are left out, so a position
        that has no counterpart simply does not appear in the mapping.
        """

        mapping: dict[int, int] = {}
        query_position = self.query_start - 1
        target_position = self.target_start - 1
        for a, b in zip(self.aligned_query, self.aligned_target):
            if a != GAP:
                query_position += 1
            if b != GAP:
                target_position += 1
            if a != GAP and b != GAP:
                mapping[query_position] = target_position
        return mapping

    def format(self, width: int = 60) -> str:
        """A readable three-line alignment block."""

        lines = []
        for start in range(0, self.length, width):
            chunk_query = self.aligned_query[start : start + width]
            chunk_target = self.aligned_target[start : start + width]
            ruler = "".join(
                "|" if a == b and a != GAP else (" " if GAP in (a, b) else ".")
                for a, b in zip(chunk_query, chunk_target)
            )
            lines.extend([chunk_query, ruler, chunk_target, ""])
        return "\n".join(lines).rstrip()


def _score_matrices(
    query: str,
    target: str,
    matrix: dict[tuple[str, str], float],
    gap_open: float,
    gap_extend: float,
    local: bool,
) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    n, m = len(query), len(target)
    # M: ends in a match; X: gap in target (query consumed); Y: gap in query.
    match = np.full((n + 1, m + 1), _NEG_INF)
    gap_target = np.full((n + 1, m + 1), _NEG_INF)
    gap_query = np.full((n + 1, m + 1), _NEG_INF)
    match[0, 0] = 0.0

    if local:
        match[:, 0] = 0.0
        match[0, :] = 0.0
    else:
        for i in range(1, n + 1):
            gap_target[i, 0] = -gap_open - (i - 1) * gap_extend
        for j in range(1, m + 1):
            gap_query[0, j] = -gap_open - (j - 1) * gap_extend

    for i in range(1, n + 1):
        qi = query[i - 1]
        for j in range(1, m + 1):
            s = matrix[(qi, target[j - 1])]
            best_previous = max(match[i - 1, j - 1], gap_target[i - 1, j - 1], gap_query[i - 1, j - 1])
            value = best_previous + s
            match[i, j] = max(value, 0.0) if local else value

            gap_target[i, j] = max(
                match[i - 1, j] - gap_open,
                gap_target[i - 1, j] - gap_extend,
                gap_query[i - 1, j] - gap_open,
            )
            gap_query[i, j] = max(
                match[i, j - 1] - gap_open,
                gap_query[i, j - 1] - gap_extend,
                gap_target[i, j - 1] - gap_open,
            )
    return match, gap_target, gap_query


def _traceback(
    query: str,
    target: str,
    matrices: tuple[np.ndarray, np.ndarray, np.ndarray],
    matrix: dict[tuple[str, str], float],
    gap_open: float,
    gap_extend: float,
    local: bool,
) -> Alignment:
    match, gap_target, gap_query = matrices
    n, m = len(query), len(target)

    if local:
        i, j = np.unravel_index(int(np.argmax(match)), match.shape)
        score = float(match[i, j])
        state = "M"
    else:
        i, j = n, m
        candidates = {"M": match[i, j], "X": gap_target[i, j], "Y": gap_query[i, j]}
        state = max(candidates, key=candidates.get)
        score = float(candidates[state])

    aligned_query: list[str] = []
    aligned_target: list[str] = []

    while i > 0 or j > 0:
        if local and state == "M" and match[i, j] <= 0:
            break
        if state == "M":
            if i == 0 or j == 0:
                state = "Y" if i == 0 else "X"
                continue
            s = matrix[(query[i - 1], target[j - 1])]
            current = match[i, j]
            aligned_query.append(query[i - 1])
            aligned_target.append(target[j - 1])
            previous = current - s
            i, j = i - 1, j - 1
            if np.isclose(previous, match[i, j]):
                state = "M"
            elif np.isclose(previous, gap_target[i, j]):
                state = "X"
            elif np.isclose(previous, gap_query[i, j]):
                state = "Y"
            else:
                state = "M"  # local alignment start
        elif state == "X":
            aligned_query.append(query[i - 1])
            aligned_target.append(GAP)
            current = gap_target[i, j]
            i -= 1
            if np.isclose(current, gap_target[i, j] - gap_extend):
                state = "X"
            elif np.isclose(current, gap_query[i, j] - gap_open):
                state = "Y"
            else:
                state = "M"
        else:  # state == "Y"
            aligned_query.append(GAP)
            aligned_target.append(target[j - 1])
            current = gap_query[i, j]
            j -= 1
            if np.isclose(current, gap_query[i, j - 0] - gap_extend) and j > 0:
                state = "Y"
            elif np.isclose(current, gap_target[i, j] - gap_open):
                state = "X"
            else:
                state = "M"

    aligned_query.reverse()
    aligned_target.reverse()
    return Alignment(
        score=score,
        aligned_query="".join(aligned_query),
        aligned_target="".join(aligned_target),
        query_start=i + 1,
        target_start=j + 1,
        mode="local" if local else "global",
    )


def align(
    query: str,
    target: str,
    matrix_name: str = "BLOSUM62",
    gap_open: float = 11.0,
    gap_extend: float = 1.0,
    local: bool = False,
) -> Alignment:
    """Align two protein sequences.

    Parameters
    ----------
    local:
        ``False`` runs Needleman-Wunsch (global), ``True`` runs Smith-Waterman
        (local).
    gap_open, gap_extend:
        Positive penalties. A gap of length ``k`` costs
        ``gap_open + (k - 1) * gap_extend``. The defaults are BLAST's protein
        defaults for BLOSUM62.
    """

    if not query or not target:
        raise ValueError("Both sequences must be non-empty")
    matrix = substitution_matrix(matrix_name)
    matrices = _score_matrices(query, target, matrix, gap_open, gap_extend, local)
    return _traceback(query, target, matrices, matrix, gap_open, gap_extend, local)


def needleman_wunsch(query: str, target: str, **kwargs) -> Alignment:
    """Global alignment."""

    return align(query, target, local=False, **kwargs)


def smith_waterman(query: str, target: str, **kwargs) -> Alignment:
    """Local alignment."""

    return align(query, target, local=True, **kwargs)
