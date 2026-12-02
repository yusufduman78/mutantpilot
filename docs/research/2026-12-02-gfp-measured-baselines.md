# Baseline comparisons on published GFP measurements

2 December 2026 · [Issue #5](https://github.com/yusufduman78/mutantpilot/issues/5)

## Question and sources

For measured GFP variants with one amino acid substitution, does grouping training observations by the original amino acid, the replacement, or the pair reduce prediction error?

The experiment uses `mutant` and `DMS_score` from the pinned ProteinGym v0.1 copy of the Sarkisyan GFP assay. `DMS_score` is the fluorescence-derived experimental score. [Original study](https://doi.org/10.1038/nature17995) · [Pinned measurement file](https://huggingface.co/datasets/OATML-Markslab/ProteinGym_v0.1/blob/4a4a77b/ProteinGym_substitutions/GFP_AEQVI_Sarkisyan_2016.csv)

## Method and findings

Each method estimated fluorescence using a mean calculated on its training rows. The pair method uses the original-amino-acid mean when the pair is absent from training. An absent amino acid group uses the overall training mean.

- **Random variant split.** We sorted the 1,084 measured single substitutions by variant ID, shuffled them with `random.Random(42)`, and used 867 rows for training and 217 for testing. Two test variants used the pair fallback. A position can appear in both sets under this split.
- **Held-out positions.** We sorted the 233 positions covered by these variants, shuffled with the same seed, and assigned positions to five folds in turn. Each fold trained on four groups and tested on the fifth. The folds held out 47, 47, 47, 46, and 46 positions, covering 244, 204, 216, 205, and 215 test variants. Every variant contributed exactly one held-out error to the result, and 22 variants used the pair fallback.

| Information used to form the prediction | Random variant MAE | Held-out position MAE |
| --- | ---: | ---: |
| Overall training mean | 0.362372 | 0.375738 |
| Original amino acid | 0.323768 | 0.364138 |
| Replacement amino acid | 0.343989 | 0.354076 |
| Original and replacement pair | 0.299973 | 0.346192 |

The amino acid pair had the lowest error in both evaluations. In the held-out position test, its error was 2.23% lower than the best single-input method, which used the replacement amino acid. The held-out result gives each measured variant equal weight and applies to positions within this GFP assay.

Reproduce the table from the repository root with Python 3.9 or newer. The [script](../../scripts/reproduce_gfp_baselines.py) fetches the pinned file and checks its SHA-256 before reading the measurements.

```sh
python3 scripts/reproduce_gfp_baselines.py
```

## Follow-up

Match published ESM-1v scores by variant ID and compare rank agreement on the same measured test rows. ESM-1v scores use their own scale, so the mean absolute errors in this table apply to the four fluorescence-score predictors above.
