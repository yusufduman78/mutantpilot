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

## Descriptive check

The archived predictions reproduce the observation in #58. Scores are ProteinGym `DMS_score` values
derived from fluorescence; the 1,084 retained records span 1.298941 to 4.113576 (median 3.649322).
Each fold was split at its own median range, and records equal to the median joined the lower group.

| Fold | Lower-range rows | Mean forest error | Higher-range rows | Mean forest error |
|---:|---:|---:|---:|---:|
| 1 | 122 | 0.173 | 122 | 0.492 |
| 2 | 102 | 0.289 | 102 | 0.594 |
| 3 | 108 | 0.143 | 108 | 0.490 |
| 4 | 103 | 0.205 | 102 | 0.482 |
| 5 | 108 | 0.229 | 107 | 0.354 |
| **Pooled** | **543** | **0.206** | **541** | **0.482** |

The higher-range group had the larger mean error in all five folds.

## Result

The pre-specified rule was met. The spread estimate had a lower pooled mean absolute deviation than
the constant, 0.246 against 0.279, and it won in all five outer folds: 5 wins, 0 ties, 0 losses.

| Outer fold | Held-out records | Constant | Spread estimate | Difference | Outcome |
|---:|---:|---:|---:|---:|---|
| 1 | 244 | 0.250 | 0.207 | −0.043 | win |
| 2 | 204 | 0.387 | 0.355 | −0.032 | win |
| 3 | 216 | 0.259 | 0.230 | −0.029 | win |
| 4 | 205 | 0.265 | 0.226 | −0.039 | win |
| 5 | 215 | 0.243 | 0.224 | −0.019 | win |
| **Pooled** | **1,084** | **0.279** | **0.246** | **−0.033** | |

Values are mean absolute deviations between estimated and observed absolute error, in `DMS_score`
units; lower is better. The pooled reduction is about 12% of the constant's deviation. The gain is
not uniform across records: the spread estimate was closer than the constant for 608 records and
further for 476.

Fitted on the inner records of each outer fold, the constant was between 0.132 and 0.170, the line's
intercept between 0.002 and 0.028, and its slope between 0.666 and 0.969. Per-fold values are in
`fitted` in the JSON file.

**Example.** A226D is in outer fold 1. The archived predictions of the three models span 0.303
units, and the random forest predicted 3.517. The fold 1 line turns that spread into an estimated
absolute error of 0.281. Read it as a median: for records with this much disagreement, about half
of the forest's predictions are expected to miss the measurement by more than 0.28 units, in either
direction, and half by less. The measured score was 3.263, so the forest missed by 0.254. The
constant would have estimated 0.155 for every record in this fold.

### Supplementary: standard deviation instead of range

The same comparison with the population standard deviation of the three predictions also won in
all five folds. This analysis was not used for the decision.

| Outer fold | Constant | SD estimate | Difference |
|---:|---:|---:|---:|
| 1 | 0.250 | 0.207 | −0.044 |
| 2 | 0.387 | 0.355 | −0.032 |
| 3 | 0.259 | 0.229 | −0.030 |
| 4 | 0.265 | 0.227 | −0.038 |
| 5 | 0.243 | 0.221 | −0.022 |
| **Pooled** | **0.279** | **0.246** | **−0.033** |

## What this does and does not show

This is **validation within one archival panel**, not independent replication. The estimator never
saw an outer-test record during fitting, and tests check that no outer-test position enters an inner
fit, inner prediction or calibration set. But the hypothesis came from these same 1,084 records, the
folds and model settings are the archived ones, and all records come from one avGFP assay. A new
assay, protein or split scheme could give a different result, and none was tested here.

Limitations:

- **Training size differs.** Inner predictions come from models fitted on three of the five folds;
  the archived outer-test predictions come from models fitted on four. In four of five outer folds
  the calibration records had a larger mean range and a larger mean forest error than the outer-test
  records (`mean_spread`, `mean_error` and `outer_test` in the JSON file). The fitted lines may
  therefore be miscalibrated for the outer test, although they still beat the constant.
- **Package versions.** This run used Python 3.13.18 with scikit-learn 1.9.1, numpy 2.5.3,
  pandas 3.0.5 and scipy 1.18.1, the versions pinned in `requirements-research.txt` and recorded in
  `versions` in the JSON file. Other versions can change the inner fits, while the outer-test
  predictions stay fixed in the archive, so the two sides could drift apart.
- **One error model.** Only the random forest's error was estimated, and the spread includes the
  random forest itself.
- **No uncertainty interval.** No p-value or confidence interval was computed, as pre-specified.

## Seeds and settings

- Outer and inner folds: the archived seed 42 position folds (fold sizes 244, 204, 216, 205 and 215
  records). No new split seed.
- Gradient boosting and random forest: `random_state=42`, as in `models()`.
- Quantile regression: `quantile=0.5`, `alpha=0`, `solver="highs"`.

## Reproduce

```sh
pip install -r requirements-research.txt
python scripts/evaluate_avgfp_error_estimate.py          # writes the two results files
python scripts/evaluate_avgfp_error_estimate.py --check  # reruns and compares within 1e-6
```

Results: [`results/avgfp_error_estimate.csv`](../../results/avgfp_error_estimate.csv) and
[`results/avgfp_error_estimate_splits.json`](../../results/avgfp_error_estimate_splits.json).
