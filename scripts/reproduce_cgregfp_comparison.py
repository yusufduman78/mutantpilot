"""Reproduce the second-assay comparison on already-measured cgreGFP variants."""

import argparse
import csv
import hashlib
import io
import zlib
from collections import defaultdict
from math import fsum, isfinite
from statistics import mean
from urllib.request import Request, urlopen

from reproduce_gfp_baselines import (
    METHOD_NAMES, SINGLE_SUBSTITUTION, baseline_predictions, position, position_folds,
)
from reproduce_gfp_rank_comparison import PLOT_INPUTS, rank_percentiles, spearman


# Only the two cgreGFP CSV members are read from the public archives.
MEASUREMENTS = (
    "https://marks.hms.harvard.edu/ProteinNPT/ProteinNPT_data.zip",
    "163192689-163217133", 1856582685,
    "ab69fb8643411b68e95f5077b83fa40916f3b363744fb76f2f1eb2cce13791fa",
)
PUBLISHED_SCORES = (
    "https://marks.hms.harvard.edu/proteingym/ProteinGym_v1.1/zero_shot_substitutions_scores.zip",
    "923995943-925883917", 2793377083,
    "952d499bea4e74b55f82187495121c1c863e4f52db2fc01d5dcca60baa2de3c7",
)
RANK_GAP_SUMMARY = PLOT_INPUTS.with_name("gfp_assay_rank_gaps.csv")


def read_member(url, interval, archive_size, sha256):
    request = Request(url, headers={"Range": f"bytes={interval}"})
    with urlopen(request, timeout=40) as response:
        expected_range = f"bytes {interval}/{archive_size}"
        if response.status != 206 or response.headers.get("Content-Range") != expected_range:
            raise SystemExit("The server did not return the expected cgreGFP interval.")
        data = zlib.decompress(response.read(), -zlib.MAX_WBITS)
    if hashlib.sha256(data).hexdigest() != sha256:
        raise SystemExit("The cgreGFP file has an unexpected SHA-256.")
    return list(csv.DictReader(io.StringIO(data.decode("utf-8-sig"))))


def rank_gaps(measured, pair, esm):
    return [
        (abs(actual - pair_rank), abs(actual - esm_rank))
        for actual, pair_rank, esm_rank in zip(measured, pair, esm)
    ]


def summarize_rank_gaps(gaps):
    pair_gaps, esm_gaps = zip(*gaps)
    tolerance = 1e-9  # Match the avGFP plot's tie rule.
    pair_closer = sum(pair + tolerance < esm for pair, esm in gaps)
    esm_closer = sum(esm + tolerance < pair for pair, esm in gaps)
    ties = len(gaps) - pair_closer - esm_closer
    return mean(pair_gaps), mean(esm_gaps), pair_closer, esm_closer, ties


def export_rank_gap_summary(cgre_gaps):
    with PLOT_INPUTS.open(encoding="utf-8", newline="") as file:
        avgfp_rows = list(csv.DictReader(file))
    avgfp_gaps = rank_gaps(
        (float(row["measured_rank_percentile"]) for row in avgfp_rows),
        (float(row["pair_rank_percentile"]) for row in avgfp_rows),
        (float(row["esm1v_rank_percentile"]) for row in avgfp_rows),
    )
    with RANK_GAP_SUMMARY.open("w", encoding="utf-8", newline="") as file:
        writer = csv.writer(file, lineterminator="\n")
        writer.writerow((
            "assay", "matched_variants", "pair_mean_rank_gap", "esm1v_mean_rank_gap",
            "pair_closer", "esm1v_closer", "ties",
        ))
        for assay, gaps in (("avGFP", avgfp_gaps), ("cgreGFP", cgre_gaps)):
            pair_gap, esm_gap, pair_closer, esm_closer, ties = summarize_rank_gaps(gaps)
            writer.writerow((assay, len(gaps), f"{pair_gap:.6f}", f"{esm_gap:.6f}",
                             pair_closer, esm_closer, ties))


def load_cgregfp():
    measured = sorted(
        (row["mutant"], float(row["DMS_score"])) for row in read_member(*MEASUREMENTS)
    )
    measured_ids = {variant for variant, _ in measured}
    matched = [
        (row["mutant"], float(row["Ensemble_ESM1v"])) for row in read_member(*PUBLISHED_SCORES)
        if row["mutant"] in measured_ids
    ]
    scores = dict(matched)
    if len(measured) != 1169 or len(measured_ids) != len(measured):
        raise SystemExit("Expected 1,169 unique measured single substitutions.")
    if not all(SINGLE_SUBSTITUTION.fullmatch(variant) for variant in measured_ids):
        raise SystemExit("Expected cgreGFP single-substitution IDs.")
    if len(matched) != len(scores) or scores.keys() != measured_ids:
        raise SystemExit("Expected one published score per measured variant.")
    if not all(isfinite(score) for _, score in measured + matched):
        raise SystemExit("Expected finite measured and predicted scores.")
    return measured, scores


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--export-rank-gaps", action="store_true", help="save the two-assay summary")
    args = parser.parse_args()
    measured, scores = load_cgregfp()

    errors = defaultdict(list)
    fold_correlations = []
    cgre_gaps = []
    tested = set()
    print("Fold: held-out positions, matched variants, pair mean Spearman, ESM-1v Spearman")
    for fold, (training, test, position_count) in enumerate(position_folds(measured), 1):
        test_ids = {variant for variant, _ in test}
        training_positions = {position(variant) for variant, _ in training}
        if not tested.isdisjoint(test_ids) or not training_positions.isdisjoint(map(position, test_ids)):
            raise SystemExit("Overlapping held-out variants or positions.")
        tested.update(test_ids)

        predictions, _ = baseline_predictions(training, test)
        observed = [score for _, score in test]
        pair = [values[-1] for values in predictions]
        esm = [scores[variant] for variant, _ in test]
        pair_rho = spearman(observed, pair)
        esm_rho = spearman(observed, esm)
        cgre_gaps.extend(rank_gaps(
            rank_percentiles(observed), rank_percentiles(pair), rank_percentiles(esm),
        ))
        fold_correlations.append((len(test), pair_rho, esm_rho))
        for index, method in enumerate(METHOD_NAMES):
            errors[method].extend(
                abs(actual - values[index]) for actual, values in zip(observed, predictions)
            )
        print(f"{fold}: {position_count}, {len(test)}, {pair_rho:.6f}, {esm_rho:.6f}")

    if tested != scores.keys():
        raise SystemExit("Some measured variants are missing from the test folds.")
    pair_mean = fsum(count * rho for count, rho, _ in fold_correlations) / len(tested)
    esm_mean = fsum(count * rho for count, _, rho in fold_correlations) / len(tested)
    print(f"Tested {len(tested):,} variants at {len({position(variant) for variant in tested})} positions.")
    print(f"Weighted mean Spearman: pair mean {pair_mean:.6f}, ESM-1v {esm_mean:.6f}")
    for method, absolute_errors in errors.items():
        print(f"{method} MAE: {mean(absolute_errors):.6f}")
    pair_gap, esm_gap, pair_closer, esm_closer, ties = summarize_rank_gaps(cgre_gaps)
    print(f"Mean absolute rank gap: pair mean {pair_gap:.6f}, ESM-1v {esm_gap:.6f}")
    print(f"Closer to measured rank: pair mean {pair_closer}, ESM-1v {esm_closer}, ties {ties}")
    if args.export_rank_gaps:
        export_rank_gap_summary(cgre_gaps)


if __name__ == "__main__":
    main()
