# Does model disagreement predict random forest error on archived avGFP?

13 December 2026 · [#58](https://github.com/yusufduman78/mutantpilot/issues/58) · extends
[#55](https://github.com/yusufduman78/mutantpilot/issues/55)

## Question

Can the spread of three model predictions estimate how far a random forest fluorescence prediction is
likely to be from the archived measurement? The three models are the RidgeCV, gradient boosting and
random forest sequence-feature baselines in
[`scripts/evaluate_gfp_sequence_features.py`](../../scripts/evaluate_gfp_sequence_features.py),
scored on 1,084 avGFP single substitutions at 233 positions in five position-holdout folds.

## Pre-specified

This section was written and committed before the nested run. The rule is also a constant,
`SUCCESS_RULE`, in [`scripts/error_estimate_splits.py`](../../scripts/error_estimate_splits.py).
It was not changed after the results were seen.

**The hypothesis was chosen after inspecting these records.** The exploratory check in #58 used the
archived held-out predictions for all 1,084 records. The nested run below avoids reusing outer-test
records to fit the estimator, but it cannot remove that selection step: the same archive suggested
the hypothesis and now tests it.

- **Error:** absolute random forest error, `|random forest prediction − measured score|`, on the
  ProteinGym `DMS_score` scale.
- **Spread (primary):** range of the three predictions, maximum minus minimum. The population
  standard deviation of the three predictions is reported only in a supplementary table.
- **Estimators**, both fitted per outer fold on inner out-of-fold records only:
  - Constant: the median absolute error of the inner records.
  - Spread: `QuantileRegressor(quantile=0.5, alpha=0, solver="highs")` from scikit-learn, with the
    range as the only input. This is a median regression line, `estimate = intercept + slope × range`.
- **Inner folds:** for outer fold *k*, the four other archived folds. Each inner fold is predicted by
  the three models fitted on the remaining three training folds. No new split seed is drawn. Model
  settings and `random_state=42` are those of `models()`, unchanged.
- **Outer test:** the archived held-out predictions in
  [`results/gfp_sequence_feature_predictions.csv`](../../results/gfp_sequence_feature_predictions.csv).
- **Metric:** mean absolute deviation between estimated and observed absolute error, one score per
  held-out record, reported per outer fold and pooled over 1,084 records.
- **Fold outcome:** a win if the spread estimate has a lower fold mean deviation than the constant,
  a tie if the two differ by at most 1e-12, otherwise a loss.
- **Success rule:** the spread estimate has a lower pooled mean absolute deviation than the constant
  **and** wins in at least 4 of the 5 outer folds. Anything else is a negative result.
- No p-value is computed.

## Reproduce

```sh
pip install -r requirements-research.txt
python scripts/evaluate_avgfp_error_estimate.py          # writes the two results files
python scripts/evaluate_avgfp_error_estimate.py --check  # reruns and compares within 1e-6
```

Results: [`results/avgfp_error_estimate.csv`](../../results/avgfp_error_estimate.csv) and
[`results/avgfp_error_estimate_splits.json`](../../results/avgfp_error_estimate_splits.json).
