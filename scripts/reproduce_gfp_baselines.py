"""Reproduce the measured-variant baseline comparison for one GFP assay."""

import argparse
import csv
import hashlib
import io
import random
import re
from collections import defaultdict
from math import isfinite
from statistics import mean, median
from urllib.request import urlopen


SOURCE_URL = (
    "https://huggingface.co/datasets/OATML-Markslab/ProteinGym_v0.1/resolve/4a4a77b/"
    "ProteinGym_substitutions/GFP_AEQVI_Sarkisyan_2016.csv"
)
SOURCE_SHA256 = "dcfe5eb754186eb9eb3a2fe7889d83d791640963a4512b55e91e3c3d4ac65eb2"
SINGLE_SUBSTITUTION = re.compile(r"[A-Z]\d+[A-Z]")
MULTIPLE_SUBSTITUTIONS = re.compile(r"[A-Z]\d+[A-Z](?::[A-Z]\d+[A-Z])+")
METHOD_NAMES = (
    "Overall training mean",
    "Original amino acid",
    "Replacement amino acid",
    "Original and replacement pair",
)


def measurement_rows():
    with urlopen(SOURCE_URL, timeout=30) as response:
        data = response.read()
    if hashlib.sha256(data).hexdigest() != SOURCE_SHA256:
        raise SystemExit("The downloaded GFP measurement file has an unexpected SHA-256.")

    return list(csv.DictReader(io.StringIO(data.decode("utf-8-sig"))))


def single_substitution_scores(rows):
    return sorted(
        (row["mutant"], float(row["DMS_score"]))
        for row in rows
        if SINGLE_SUBSTITUTION.fullmatch(row["mutant"])
    )


def measured_single_substitutions():
    return single_substitution_scores(measurement_rows())


def print_data_audit(rows):
    variant_ids = [row["mutant"] for row in rows]
    present_ids = [variant for variant in variant_ids if variant]
    measurements = single_substitution_scores(rows)
    scores = [score for _, score in measurements]
    print(f"Source rows: {len(rows)}")
    print(f"Blank variant IDs: {len(variant_ids) - len(present_ids)}")
    print(f"Duplicate nonblank ID rows beyond the first: {len(present_ids) - len(set(present_ids))}")
    invalid_scores = sum(
        not row["DMS_score"] or not isfinite(float(row["DMS_score"])) for row in rows
    )
    print(f"Missing or non-finite fluorescence scores: {invalid_scores}")
    multiple_count = sum(bool(MULTIPLE_SUBSTITUTIONS.fullmatch(variant)) for variant in variant_ids)
    print(f"Rows with multiple substitutions: {multiple_count}")
    position_count = len({position(variant) for variant, _ in measurements})
    print(f"Single-substitution rows at {position_count} positions: {len(scores)}")
    print(
        "Single-substitution scores, min / median / max: "
        f"{min(scores):.6f} / {median(scores):.6f} / {max(scores):.6f}"
    )


def means_by_group(training, group_for_variant):
    groups = defaultdict(list)
    for variant, score in training:
        groups[group_for_variant(variant)].append(score)
    return {group: mean(scores) for group, scores in groups.items()}


def baseline_predictions(training, test):
    overall_mean = mean(score for _, score in training)
    original_means = means_by_group(training, lambda variant: variant[0])
    replacement_means = means_by_group(training, lambda variant: variant[-1])
    pair_means = means_by_group(training, lambda variant: (variant[0], variant[-1]))

    predictions = []
    unseen_pairs = 0
    for variant, _ in test:
        original, replacement = variant[0], variant[-1]
        original_mean = original_means.get(original, overall_mean)
        replacement_mean = replacement_means.get(replacement, overall_mean)
        pair = (original, replacement)
        pair_mean = pair_means.get(pair, original_mean)
        unseen_pairs += pair not in pair_means

        predictions.append((overall_mean, original_mean, replacement_mean, pair_mean))
    return predictions, unseen_pairs


def baseline_errors(training, test):
    predictions, unseen_pairs = baseline_predictions(training, test)
    errors = {
        method: [abs(observed - values[index]) for (_, observed), values in zip(test, predictions)]
        for index, method in enumerate(METHOD_NAMES)
    }
    return errors, unseen_pairs


def position(variant):
    return int(variant[1:-1])


def position_folds(measurements, *, seed=42):
    positions = sorted({position(variant) for variant, _ in measurements})
    random.Random(seed).shuffle(positions)

    for fold in range(5):
        test_positions = set(positions[fold::5])
        training, test = [], []
        for measurement in measurements:
            if position(measurement[0]) in test_positions:
                test.append(measurement)
            else:
                training.append(measurement)
        yield training, test, len(test_positions)


def print_results(errors, unseen_pairs):
    print(f"Test variants that used the pair fallback: {unseen_pairs}")
    print("Mean absolute error on the test set")
    for method, absolute_errors in errors.items():
        print(f"{method}: {mean(absolute_errors):.6f}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--audit-data", action="store_true", help="summarize the pinned assay data")
    if parser.parse_args().audit_data:
        print_data_audit(measurement_rows())
        return

    measurements = measured_single_substitutions()
    shuffled = measurements.copy()
    random.Random(42).shuffle(shuffled)
    split = len(shuffled) * 4 // 5
    training, test = shuffled[:split], shuffled[split:]

    print("Random variant split")
    print(f"Training variants: {len(training)}")
    print(f"Test variants: {len(test)}")
    print_results(*baseline_errors(training, test))

    print("\nHeld-out position folds")
    pooled_errors = defaultdict(list)
    pooled_fallbacks = 0
    for fold, (training, test, test_position_count) in enumerate(position_folds(measurements), 1):
        print(
            f"Fold {fold}: {len(training)} training variants, {len(test)} test variants "
            f"at {test_position_count} held-out positions"
        )
        errors, unseen_pairs = baseline_errors(training, test)
        for method, absolute_errors in errors.items():
            pooled_errors[method].extend(absolute_errors)
        pooled_fallbacks += unseen_pairs
    print_results(pooled_errors, pooled_fallbacks)


if __name__ == "__main__":
    main()
