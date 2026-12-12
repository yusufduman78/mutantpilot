"""Train, evaluate, and export one retrospective study on the pinned avGFP archive."""

import argparse
from html import escape
from importlib.metadata import version
from pathlib import Path
from platform import python_version
from string import Template

from evaluate_avgfp_budget import BUDGETS, SOURCE_SHA256, expected_hits, top_weights
from evaluate_gfp_sequence_features import evaluate_fold, load_table, spearman


REPORT_TEMPLATE = Path(__file__).parent / "templates" / "avgfp-study.html"
METHODS = {
    "random_forest": "Random forest",
    "ridge": "RidgeCV",
    "gradient_boosting": "Gradient boosting",
    "pair_mean": "Amino-acid pair mean (archived)",
    "esm1v_score": "Published ESM-1v (archived)",
}


def render_study(table, predictions, fold, budget):
    observed = predictions["measured_score"]
    bright_slots = (len(observed) + 9) // 10
    relevance = top_weights(observed.tolist(), bright_slots)

    metric_rows = []
    for key, label in METHODS.items():
        scores = predictions[key]
        rank = spearman(observed, scores)
        hits = expected_hits(scores.tolist(), relevance, budget)
        metric_rows.append(f"<tr><th scope='row'>{label}</th><td>{rank:.4f}</td><td>{float(hits):.3f}</td></tr>")
    random = budget * bright_slots / len(observed)
    metric_rows.append(
        "<tr><th scope='row'>Random choice</th>"
        f"<td>—</td><td>{random:.3f}</td></tr>"
    )

    shortlist = predictions.assign(bright_credit=relevance).sort_values(
        ["random_forest", "mutant"], ascending=[False, True],
    ).head(budget)
    shortlist_rows = []
    reveal_rows = []
    for index, row in enumerate(shortlist.itertuples(), 1):
        label = f"<tr><td>{index}</td><th scope='row'>{escape(row.mutant)}</th>"
        shortlist_rows.append(f"{label}<td>{row.random_forest:.4f}</td></tr>")
        reveal_rows.append(f"{label}<td>{row.measured_score:.4f}</td><td>{float(row.bright_credit):.3f}</td></tr>")

    packages = ("numpy", "pandas", "scipy", "scikit-learn")
    environment = ", ".join([f"Python {python_version()}", *(f"{name} {version(name)}" for name in packages)])
    training = table[table["fold"] != fold]
    return Template(REPORT_TEMPLATE.read_text(encoding="utf-8")).substitute(
        fold=fold,
        budget=budget,
        fingerprint=SOURCE_SHA256,
        train_records=len(training),
        train_positions=training["position"].nunique(),
        test_records=len(predictions),
        test_positions=predictions["position"].nunique(),
        bright_slots=bright_slots,
        metrics="\n".join(metric_rows),
        shortlist="\n".join(shortlist_rows),
        measured="\n".join(reveal_rows),
        observed_hits=f"{sum(float(weight) for weight in shortlist.bright_credit):.3f}",
        environment=escape(environment),
    )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--fold", type=int, choices=range(1, 6), default=1)
    parser.add_argument("--budget", type=int, choices=BUDGETS, default=25)
    parser.add_argument("--output", type=Path, default=Path("avgfp-study.html"))
    args = parser.parse_args()

    if args.output.exists():
        parser.error("The output already exists. Choose a new path with --output.")

    try:
        table = load_table()
        print(f"Verified the pinned archive ({len(table):,} measured avGFP records).", flush=True)
        print(f"Fitting three models with fold {args.fold} held out.", flush=True)
        predictions = evaluate_fold(table, args.fold)
        report = render_study(table, predictions, args.fold, args.budget)
        with args.output.open("x", encoding="utf-8") as file:
            file.write(report)
    except (OSError, ValueError) as error:
        parser.exit(1, f"Study failed: {error}\n")
    print(f"Evaluated {len(predictions)} held-out records at budget {args.budget}.")
    print(f"Open {args.output.resolve()}")


if __name__ == "__main__":
    main()
