"""The command line interface wires the stages together."""

from __future__ import annotations

import pytest

from mutantpilot.cli import build_parser, main
from mutantpilot.paths import metrics_dir, raw_dir

ASSAY = "CCDB_ECOLI_Tripathi_2016"

requires_data = pytest.mark.skipif(
    not (raw_dir() / f"{ASSAY}.csv").exists(),
    reason="assay files not downloaded (run `mutantpilot download`)",
)


def test_every_subcommand_is_reachable():
    parser = build_parser()
    expected = {
        "download",
        "overview",
        "benchmark",
        "ablation",
        "curve",
        "transfer",
        "holdout",
        "rank",
        "rank-sequence",
        "figures",
        "align",
    }
    actions = [a for a in parser._actions if getattr(a, "choices", None)]
    commands = set(actions[0].choices)
    assert expected <= commands


def test_parser_rejects_an_unknown_command():
    with pytest.raises(SystemExit):
        build_parser().parse_args(["not-a-command"])


@requires_data
def test_overview_writes_its_table(capsys):
    assert main(["--quiet", "overview", "--assays", ASSAY]) == 0
    assert (metrics_dir() / "assay_overview.csv").exists()
    assert ASSAY in capsys.readouterr().out


@requires_data
def test_rank_prints_a_ranking(capsys):
    assert main(["--quiet", "rank", ASSAY, "--model", "ridge_sequence", "--top", "5"]) == 0
    output = capsys.readouterr().out
    assert "predicted_effect" in output
    assert len(output.strip().splitlines()) == 6  # header plus five rows


@requires_data
def test_align_reports_identity(capsys):
    assert (
        main(
            [
                "--quiet",
                "align",
                "BLAT_ECOLX_Firnberg_2014",
                "BLAT_ECOLX_Stiffler_2015",
                "--assays-as-input",
            ]
        )
        == 0
    )
    assert "identity=1.000" in capsys.readouterr().out


def test_rank_sequence_needs_a_sequence(capsys):
    assert main(["--quiet", "rank-sequence"]) == 2


def test_rank_sequence_rejects_a_multi_record_fasta(tmp_path, capsys):
    fasta = tmp_path / "two.fasta"
    fasta.write_text(">one\nMKTAYIAKQRQ\n>two\nMKTAYIAKQRQ\n")
    assert main(["--quiet", "rank-sequence", "--fasta", str(fasta)]) == 2
    assert "2 sequences" in capsys.readouterr().err
