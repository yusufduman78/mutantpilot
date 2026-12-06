"""Checks on the alignment and dot-plot implementations."""

from __future__ import annotations

import numpy as np
import pytest

from mutantpilot.alignment import diagonal_runs, dot_matrix, needleman_wunsch, smith_waterman
from mutantpilot.features.aa_properties import substitution_matrix


def test_identical_sequences_align_without_gaps():
    sequence = "MKTAYIAKQRQISFVKSHFSRQ"
    alignment = needleman_wunsch(sequence, sequence)
    assert alignment.aligned_query == sequence
    assert alignment.aligned_target == sequence
    assert alignment.identity == 1.0
    assert alignment.n_gaps == 0

    matrix = substitution_matrix("BLOSUM62")
    assert alignment.score == pytest.approx(sum(matrix[(a, a)] for a in sequence))


def test_global_alignment_recovers_a_single_insertion():
    reference = "HEAGAWGHEE"
    with_insertion = "HEAGAWGHEKE"
    alignment = needleman_wunsch(with_insertion, reference)
    assert alignment.length == 11
    assert alignment.aligned_target.count("-") == 1
    assert alignment.aligned_query.replace("-", "") == with_insertion
    assert alignment.aligned_target.replace("-", "") == reference


def test_affine_gaps_prefer_one_long_gap_over_several_short_ones():
    query = "AAAAKLMNPQRAAAA"
    target = "AAAAAAAA"
    affine = needleman_wunsch(query, target, gap_open=11, gap_extend=1)
    # One block of gaps, not several.
    stretches = [s for s in affine.aligned_target.split("A") if s]
    assert len(stretches) == 1
    assert len(stretches[0]) == 7


def test_local_alignment_finds_the_shared_segment():
    shared = "WKQAGHILMNPQ"
    query = "DDDDD" + shared + "EEE"
    target = "KKK" + shared + "RRRRRR"
    alignment = smith_waterman(query, target)
    assert shared in alignment.aligned_query
    assert alignment.identity == 1.0
    assert alignment.query_start == 6
    assert alignment.target_start == 4
    assert alignment.mode == "local"


def _rescore(alignment, gap_open: float = 11.0, gap_extend: float = 1.0) -> float:
    """Score an alignment from its aligned strings, independently of the DP code."""

    matrix = substitution_matrix("BLOSUM62")
    score = 0.0
    in_gap = False
    for a, b in zip(alignment.aligned_query, alignment.aligned_target):
        if a == "-" or b == "-":
            score -= gap_extend if in_gap else gap_open
            in_gap = True
        else:
            score += matrix[(a, b)]
            in_gap = False
    return score


def test_reported_score_matches_the_returned_alignment():
    pairs = [
        ("HEAGAWGHEE", "PAWHEAE"),
        ("MKTAYIAKQRQISFVKSHFSRQ", "MKTAYIAKQRQISFVKSHFSRQLEER"),
        ("KVFGRCELAAAMKRHGLDNYRGYSLG", "KVFERCELARTLKRLGMDGYRGISLA"),
    ]
    for query, target in pairs:
        for aligner in (needleman_wunsch, smith_waterman):
            alignment = aligner(query, target)
            assert _rescore(alignment) == pytest.approx(alignment.score)


def test_scores_match_biopython():
    """Cross-check the dynamic programming against an independent implementation."""

    bio_align = pytest.importorskip("Bio.Align")
    pairs = [
        ("HEAGAWGHEE", "PAWHEAE"),
        ("KVFGRCELAAAMKRHGLDNYRGYSLG", "KVFERCELARTLKRLGMDGYRGISLA"),
        ("MSIQHFRVALIPFFAAFCLPVFA", "MSIQHFRVALIPFFCLPVFAHHH"),
    ]
    for mode, aligner in (("global", needleman_wunsch), ("local", smith_waterman)):
        reference = bio_align.PairwiseAligner()
        reference.substitution_matrix = bio_align.substitution_matrices.load("BLOSUM62")
        reference.open_gap_score = -11
        reference.extend_gap_score = -1
        reference.mode = mode
        for query, target in pairs:
            assert aligner(query, target).score == pytest.approx(reference.score(query, target))


def test_position_map_shifts_with_the_offset():
    reference = "HEAGAWGHEE"
    alignment = needleman_wunsch("KK" + reference, reference)
    mapping = alignment.position_map()
    # The two extra residues at the front shift every position by two.
    assert mapping[3] == 1
    assert mapping[12] == 10
    assert 1 not in mapping


def test_similarity_counts_conservative_substitutions():
    alignment = needleman_wunsch("KVFGRCELAA", "RVFGKCELAA")
    assert alignment.identity == pytest.approx(0.8)
    # K/R is a conservative substitution, so similarity is higher than identity.
    assert alignment.similarity() > alignment.identity


def test_dot_matrix_marks_identities():
    matrix = dot_matrix("ACDE", "ACDE", window=1)
    assert np.array_equal(matrix, np.eye(4))

    matrix = dot_matrix("ACDE", "XXACDEXX", window=1)
    assert matrix.shape == (4, 8)
    assert matrix[0, 2] == 1.0


def test_windowed_dot_matrix_suppresses_isolated_matches():
    query = "AKLMNPQRSTA"
    target = "CKLMNPQRSTC"
    isolated = dot_matrix("AC", "CA", window=1)
    assert isolated.sum() == 2  # two isolated matches

    windowed = dot_matrix(query, target, window=4, threshold=1.0)
    runs = diagonal_runs(windowed, min_length=4)
    assert runs
    assert runs[0][2] >= 4


def test_diagonal_runs_reports_positions():
    matrix = np.zeros((10, 10))
    for i in range(3, 8):
        matrix[i, i] = 1.0
    runs = diagonal_runs(matrix, min_length=3)
    assert runs[0] == (4, 4, 5)


def test_similarity_dot_plot_uses_the_substitution_matrix():
    # Conservative substitutions (K/R, I/L) still score above zero.
    matrix = dot_matrix("KI", "RL", window=1, threshold=1.0, method="similarity")
    assert matrix[0, 0] == 1.0
    assert matrix[1, 1] == 1.0


def test_empty_input_is_rejected():
    with pytest.raises(ValueError):
        needleman_wunsch("", "ACDE")
    with pytest.raises(ValueError):
        dot_matrix("ACDE", "ACDE", window=0)
