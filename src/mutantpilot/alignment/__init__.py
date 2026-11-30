"""Pairwise sequence alignment and dot plots."""

from mutantpilot.alignment.dotplot import diagonal_runs, dot_matrix
from mutantpilot.alignment.pairwise import (
    Alignment,
    align,
    needleman_wunsch,
    smith_waterman,
)

__all__ = [
    "Alignment",
    "align",
    "needleman_wunsch",
    "smith_waterman",
    "dot_matrix",
    "diagonal_runs",
]
