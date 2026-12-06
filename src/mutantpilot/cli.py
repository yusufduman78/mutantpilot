"""Command line interface.

Every stage of the project is a subcommand, and each one writes its table to
``results/metrics`` so that a full reproduction is a short sequence of calls::

    mutantpilot download
    mutantpilot overview
    mutantpilot benchmark
    mutantpilot ablation
    mutantpilot curve
    mutantpilot transfer
    mutantpilot figures
    mutantpilot rank BLAT_ECOLX_Stiffler_2015 --top 20
"""

from __future__ import annotations

import argparse
import logging
import sys
from collections.abc import Sequence

import pandas as pd

from mutantpilot import __version__
from mutantpilot.data.assays import ASSAY_IDS
from mutantpilot.paths import ensure_dirs, metrics_dir

logger = logging.getLogger("mutantpilot")


def _write(frame: pd.DataFrame, name: str) -> str:
    ensure_dirs()
    path = metrics_dir() / name
    frame.to_csv(path, index=False)
    logger.info("Wrote %s (%d rows)", path, len(frame))
    return str(path)


def _assays(args) -> tuple[str, ...]:
    return tuple(args.assays) if args.assays else ASSAY_IDS


def _cmd_download(args) -> int:
    from mutantpilot.data.download import download_panel, download_reference

    if args.reference_only:
        print(download_reference(force=args.force))
        return 0
    records = download_panel(assays=_assays(args), force=args.force)
    for record in records:
        print(
            f"{record.assay:34s} {record.n_rows:6d} rows  "
            f"cv_folds={'yes' if record.has_cv_folds else 'no':3s}  "
            f"{record.source}"
        )
    return 0


def _cmd_overview(args) -> int:
    from mutantpilot.evaluation.experiments import assay_overview

    overview = assay_overview(_assays(args))
    print(overview.to_string(index=False))
    print(
        f"\n{len(overview)} assays, {overview['uniprot'].nunique()} proteins, "
        f"{overview['variants'].sum():,} measured substitutions"
    )
    _write(overview, "assay_overview.csv")
    return 0


def _cmd_benchmark(args) -> int:
    from mutantpilot.evaluation.experiments import run_benchmark, summarise_benchmark

    results = run_benchmark(
        assays=_assays(args),
        models=args.models or None,
        schemes=tuple(args.schemes),
        n_jobs=args.n_jobs,
    )
    _write(results, args.out)
    for metric in ("spearman", "ndcg_top10pct", "recall_top10pct"):
        summary = summarise_benchmark(results, metric=metric)
        _write(summary, args.out.replace(".csv", f"_summary_{metric}.csv"))
        if metric == "spearman":
            print(summary.round(3).to_string(index=False))
    return 0


def _cmd_ablation(args) -> int:
    from mutantpilot.evaluation.experiments import run_feature_ablation

    results = run_feature_ablation(
        assays=_assays(args),
        estimator_name=args.model,
        schemes=tuple(args.schemes),
        n_jobs=args.n_jobs,
    )
    _write(results, args.out)
    summary = (
        results.groupby(["scheme", "feature_set"], as_index=False)["spearman"]
        .mean()
        .sort_values(["scheme", "spearman"], ascending=[True, False])
    )
    print(summary.round(3).to_string(index=False))
    _write(summary, args.out.replace(".csv", "_summary.csv"))
    return 0


def _cmd_curve(args) -> int:
    from mutantpilot.evaluation.experiments import run_training_curve

    results = run_training_curve(
        assays=_assays(args), models=tuple(args.models), n_jobs=args.n_jobs
    )
    _write(results, args.out)
    summary = (
        results.groupby(["model", "train_fraction"], as_index=False)["spearman"]
        .mean()
        .sort_values(["model", "train_fraction"])
    )
    print(summary.round(3).to_string(index=False))
    _write(summary, args.out.replace(".csv", "_summary.csv"))
    return 0


def _cmd_transfer(args) -> int:
    from mutantpilot.evaluation.transfer import (
        pair_alignment_table,
        run_notable_pairs,
        run_transfer_matrix,
    )

    pairs = run_notable_pairs(model_name=args.model)
    _write(pairs, "transfer_notable_pairs.csv")
    _write(pair_alignment_table(), "transfer_pair_alignments.csv")
    print(
        pairs[["source", "target", "method", "relationship", "identity", "spearman"]]
        .round(3)
        .to_string(index=False)
    )
    if not args.pairs_only:
        matrix = run_transfer_matrix(assays=_assays(args), model_name=args.model)
        _write(matrix, "transfer_matrix.csv")
    return 0


def _cmd_holdout(args) -> int:
    from mutantpilot.ranking import hold_out_assay_ranking

    rows = [hold_out_assay_ranking(assay, model_name=args.model) for assay in _assays(args)]
    frame = pd.DataFrame(rows)
    print(frame.round(3).to_string(index=False))
    _write(frame, "holdout_novel_protein.csv")
    return 0


def _cmd_rank(args) -> int:
    from mutantpilot.ranking import rank_assay_mutations

    table = rank_assay_mutations(
        args.assay,
        model_name=args.model,
        top_n=args.top,
        only_unmeasured=args.unmeasured,
    )
    print(table.to_string(index=False))
    if args.out:
        _write(table, args.out)
    return 0


def _cmd_rank_sequence(args) -> int:
    from mutantpilot.ranking import rank_novel_protein

    sequence = args.sequence
    if args.fasta:
        records: list[list[str]] = []
        with open(args.fasta) as handle:
            for line in handle:
                line = line.strip()
                if not line:
                    continue
                if line.startswith(">"):
                    records.append([])
                elif records:
                    records[-1].append(line)
                else:
                    records.append([line])
        if len(records) > 1:
            print(
                f"{args.fasta} holds {len(records)} sequences; "
                "ranking needs one protein at a time",
                file=sys.stderr,
            )
            return 2
        sequence = "".join(records[0]) if records else ""
    if not sequence:
        print("Give --sequence or --fasta", file=sys.stderr)
        return 2
    table = rank_novel_protein(sequence, model_name=args.model, top_n=args.top)
    print(table.to_string(index=False))
    if args.out:
        _write(table, args.out)
    return 0


def _cmd_figures(args) -> int:
    from mutantpilot.viz import plots

    written = plots.render_all(assay=args.assay)
    for path in written:
        print(path)
    return 0


def _cmd_align(args) -> int:
    from mutantpilot.alignment import needleman_wunsch, smith_waterman
    from mutantpilot.data.assays import assay_metadata

    query = assay_metadata(args.query).target_seq if args.assays_as_input else args.query
    target = assay_metadata(args.target).target_seq if args.assays_as_input else args.target
    aligner = smith_waterman if args.local else needleman_wunsch
    alignment = aligner(query, target)
    print(
        f"mode={alignment.mode} score={alignment.score:.0f} "
        f"identity={alignment.identity:.3f} similarity={alignment.similarity():.3f} "
        f"gaps={alignment.n_gaps} length={alignment.length}"
    )
    print(alignment.format())
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="mutantpilot",
        description="Predict and prioritise the effects of protein point mutations.",
    )
    parser.add_argument("--version", action="version", version=f"mutantpilot {__version__}")
    parser.add_argument(
        "--quiet", action="store_true", help="only report warnings and errors"
    )
    subparsers = parser.add_subparsers(dest="command", required=True)

    def add_assays(sub):
        sub.add_argument(
            "--assays", nargs="+", metavar="DMS_ID", help="restrict to these assays"
        )

    def add_jobs(sub):
        sub.add_argument(
            "--n-jobs", type=int, default=-1, help="parallel worker processes (default: all cores)"
        )

    download = subparsers.add_parser("download", help="fetch assay measurements")
    add_assays(download)
    download.add_argument("--force", action="store_true", help="re-download existing files")
    download.add_argument(
        "--reference-only", action="store_true", help="only rebuild the assay metadata table"
    )
    download.set_defaults(func=_cmd_download)

    overview = subparsers.add_parser("overview", help="describe the assay panel")
    add_assays(overview)
    overview.set_defaults(func=_cmd_overview)

    benchmark = subparsers.add_parser("benchmark", help="cross-validate every model")
    add_assays(benchmark)
    add_jobs(benchmark)
    benchmark.add_argument("--models", nargs="+", help="restrict to these models")
    benchmark.add_argument(
        "--schemes",
        nargs="+",
        default=["random", "modulo", "contiguous"],
        help="split schemes to evaluate",
    )
    benchmark.add_argument("--out", default="benchmark.csv")
    benchmark.set_defaults(func=_cmd_benchmark)

    ablation = subparsers.add_parser("ablation", help="compare feature groups")
    add_assays(ablation)
    add_jobs(ablation)
    ablation.add_argument("--model", default="gbm_full")
    ablation.add_argument("--schemes", nargs="+", default=["random", "modulo"])
    ablation.add_argument("--out", default="feature_ablation.csv")
    ablation.set_defaults(func=_cmd_ablation)

    curve = subparsers.add_parser("curve", help="ranking quality against training size")
    add_assays(curve)
    add_jobs(curve)
    curve.add_argument(
        "--models",
        nargs="+",
        default=["baseline_blosum62", "ridge_sequence", "gbm_sequence", "gbm_full"],
    )
    curve.add_argument("--out", default="training_curve.csv")
    curve.set_defaults(func=_cmd_curve)

    transfer = subparsers.add_parser("transfer", help="train on one protein, rank another")
    add_assays(transfer)
    transfer.add_argument("--model", default="gbm_sequence")
    transfer.add_argument(
        "--pairs-only", action="store_true", help="skip the all-pairs transfer matrix"
    )
    transfer.set_defaults(func=_cmd_transfer)

    holdout = subparsers.add_parser(
        "holdout", help="rank a panel protein as if it had never been measured"
    )
    add_assays(holdout)
    holdout.add_argument("--model", default="gbm_sequence")
    holdout.set_defaults(func=_cmd_holdout)

    rank = subparsers.add_parser("rank", help="rank the mutations of an assay's target")
    rank.add_argument("assay")
    rank.add_argument("--model", default="gbm_full")
    rank.add_argument("--top", type=int, default=25)
    rank.add_argument(
        "--unmeasured", action="store_true", help="only mutations the assay did not measure"
    )
    rank.add_argument("--out", help="also write the table to results/metrics/<name>")
    rank.set_defaults(func=_cmd_rank)

    rank_sequence = subparsers.add_parser(
        "rank-sequence", help="rank the mutations of any protein sequence"
    )
    rank_sequence.add_argument("--sequence", help="protein sequence in one-letter code")
    rank_sequence.add_argument("--fasta", help="FASTA file holding one sequence")
    rank_sequence.add_argument("--model", default="gbm_sequence")
    rank_sequence.add_argument("--top", type=int, default=25)
    rank_sequence.add_argument("--out")
    rank_sequence.set_defaults(func=_cmd_rank_sequence)

    figures = subparsers.add_parser("figures", help="render every figure from the result tables")
    figures.add_argument(
        "--assay",
        default="BLAT_ECOLX_Stiffler_2015",
        help="assay used for the per-assay figures",
    )
    figures.set_defaults(func=_cmd_figures)

    align = subparsers.add_parser("align", help="align two sequences or two assay targets")
    align.add_argument("query")
    align.add_argument("target")
    align.add_argument("--local", action="store_true", help="Smith-Waterman instead of global")
    align.add_argument(
        "--assays-as-input",
        action="store_true",
        help="treat the arguments as assay ids and align their targets",
    )
    align.set_defaults(func=_cmd_align)

    return parser


def main(argv: Sequence[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    logging.basicConfig(
        level=logging.WARNING if args.quiet else logging.INFO,
        format="%(asctime)s %(levelname)s %(message)s",
    )
    return int(args.func(args) or 0)


if __name__ == "__main__":  # pragma: no cover
    raise SystemExit(main())
