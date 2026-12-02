"""Compare rank agreement for already-measured single substitutions of GFP."""

import csv
import hashlib
import io
import zlib
from itertools import groupby
from math import fsum, isfinite, sqrt
from urllib.request import Request, urlopen

from reproduce_gfp_baselines import (
    baseline_predictions,
    measured_single_substitutions,
    position_folds,
)


ESM_ARCHIVE_URL = "https://marks.hms.harvard.edu/ProteinNPT/ProteinNPT_data.zip"
# The raw DEFLATE payload of the Sarkisyan GFP single-substitution CSV.
GFP_SCORE_RANGE = "270254894-270325260"
GFP_SCORE_SHA256 = "220518dd85e3a73cba9cc2ad48806aebb7ebfd5f538ba6cd0ae4d7bc9681df6c"


def published_esm_scores(measured_ids):
    request = Request(ESM_ARCHIVE_URL, headers={"Range": f"bytes={GFP_SCORE_RANGE}"})
    with urlopen(request, timeout=30) as response:
        expected = f"bytes {GFP_SCORE_RANGE}/1856582685"
        if response.status != 206 or response.headers.get("Content-Range") != expected:
            raise SystemExit("The server did not return the expected GFP interval.")
        data = zlib.decompress(response.read(), -zlib.MAX_WBITS)
    if hashlib.sha256(data).hexdigest() != GFP_SCORE_SHA256:
        raise SystemExit("The published GFP scores have an unexpected SHA-256.")

    scores = {}
    rows = csv.DictReader(io.StringIO(data.decode("utf-8-sig")))
    for row in rows:
        variant = row["mutant"]
        value = row["ESM1v_ensemble"]
        if variant in measured_ids and value and isfinite(float(value)):
            if variant in scores:
                raise SystemExit(f"Duplicate published score for {variant}.")
            scores[variant] = float(value)
    return scores


def centered_ranks(values):
    order = sorted(range(len(values)), key=values.__getitem__)
    ranks = [0.0] * len(values)
    center = (len(values) + 1) / 2
    offset = 0
    for _, tied in groupby(order, key=values.__getitem__):
        tied_indices = list(tied)
        rank = offset + (len(tied_indices) + 1) / 2
        for index in tied_indices:
            ranks[index] = rank - center
        offset += len(tied_indices)
    return ranks


def spearman(observed, predicted):
    x = centered_ranks(observed)
    y = centered_ranks(predicted)
    scale = sqrt(fsum(rank * rank for rank in x) * fsum(rank * rank for rank in y))
    if scale == 0:
        raise ValueError("Spearman correlation requires ranks that vary in both columns.")
    return fsum(left * right for left, right in zip(x, y)) / scale


def compare_ranks(measurements, published_scores):
    comparisons = []
    for fold, (training, test, _) in enumerate(position_folds(measurements), 1):
        predictions, _ = baseline_predictions(training, test)
        matched = [
            (observed, pair_prediction, published_scores[variant])
            for (variant, observed), (_, _, _, pair_prediction) in zip(test, predictions)
            if variant in published_scores
        ]
        observed, pair_predictions, esm_predictions = zip(*matched)
        pair_rho = spearman(observed, pair_predictions)
        esm_rho = spearman(observed, esm_predictions)
        comparisons.append((len(matched), pair_rho, esm_rho))
        print(f"{fold}: {len(matched)}/{len(test)}, {pair_rho:.6f}, {esm_rho:.6f}")

    count = sum(matched for matched, _, _ in comparisons)
    pair_mean = fsum(matched * rho for matched, rho, _ in comparisons) / count
    esm_mean = fsum(matched * rho for matched, _, rho in comparisons) / count
    print(f"Matched measured variants: {count}/{len(measurements)}")
    print(f"Weighted mean Spearman: pair mean {pair_mean:.6f}, ESM-1v {esm_mean:.6f}")


def main():
    measurements = measured_single_substitutions()
    scores = published_esm_scores({variant for variant, _ in measurements})
    print("Fold: matched/test variants, pair mean Spearman, ESM-1v Spearman")
    compare_ranks(measurements, scores)


if __name__ == "__main__":
    main()
