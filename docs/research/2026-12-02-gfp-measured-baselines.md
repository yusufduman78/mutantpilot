# Baseline comparisons on published GFP measurements

2 December 2026 · [Issue #5](https://github.com/yusufduman78/mutantpilot/issues/5)

## Question and sources

For measured GFP variants with one amino acid substitution, does grouping training observations by the original amino acid, the replacement, or the pair reduce prediction error?

The experiment uses `mutant` and `DMS_score` from the pinned ProteinGym v0.1 copy of the Sarkisyan GFP assay. `DMS_score` is the fluorescence-derived experimental score. [Original study](https://doi.org/10.1038/nature17995) · [Pinned measurement file](https://huggingface.co/datasets/OATML-Markslab/ProteinGym_v0.1/blob/4a4a77b/ProteinGym_substitutions/GFP_AEQVI_Sarkisyan_2016.csv)

## Method and findings

We sorted the 1,084 measured single substitutions by variant ID and shuffled with Python's `random.Random(42)`. All four methods used the first 867 rows for training and the last 217 for testing. Each group predicted the mean of its training measurements. For two test variants, the amino acid pair was absent from training, so we used the mean for the original amino acid. An absent amino acid group falls back to the overall training mean.

| Information used to form the prediction | Test mean absolute error |
| --- | ---: |
| Overall training mean | 0.362372 |
| Original amino acid | 0.323768 |
| Replacement amino acid | 0.343989 |
| Original and replacement pair | 0.299973 |

The pair had the lowest error in this split. Its mean absolute error was 7.35% lower than the original-amino-acid mean. This is an exploratory comparison within one GFP assay. A protein position can occur in both the training and test sets.

Reproduce the table from the repository root with Python 3.9 or newer. The [script](../../scripts/reproduce_gfp_baselines.py) fetches the pinned file and checks its SHA-256 before reading the measurements.

```sh
python3 scripts/reproduce_gfp_baselines.py
```

## Follow-up

Hold out whole GFP positions to check whether the improvement persists across positions. In a separate rank comparison, match published ESM-1v scores by variant ID and compare agreement on the same measured test rows. ESM-1v scores use their own scale, so the mean absolute errors in this table apply to the four fluorescence-score predictors above.
