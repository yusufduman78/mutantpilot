# Baseline comparisons on published GFP measurements

2 December 2026 · [Issue #5](https://github.com/yusufduman78/mutantpilot/issues/5)

## Question and sources

For measured GFP variants with one amino acid substitution, does grouping training observations by the original amino acid, the replacement, or the pair reduce prediction error?

The experiment uses `mutant` and `DMS_score` from the pinned ProteinGym v0.1 copy of the Sarkisyan GFP assay. `DMS_score` is the fluorescence-derived experimental score. [Original study](https://doi.org/10.1038/nature17995) · [Pinned measurement file](https://huggingface.co/datasets/OATML-Markslab/ProteinGym_v0.1/blob/4a4a77b/ProteinGym_substitutions/GFP_AEQVI_Sarkisyan_2016.csv)

## Measurement preparation

| Field | Meaning and use |
| --- | --- |
| `mutant` | Variant ID. A colon separates changes in records with more than one substitution. We use this ID to filter the data and join measurements to published scores. |
| `DMS_score` | Fluorescence-derived aggregate for a variant. This is the experimental value used for evaluation. |
| `DMS_score_bin` | Thresholded label supplied by the benchmark. The analysis uses the continuous score. |

The source has 51,714 rows. All have a nonblank, unique variant ID and a finite score. The single-substitution filter keeps **1,084 rows at 233 GFP positions** and excludes 50,630 rows with multiple substitutions. The retained scores span 1.298941 to 4.113576, with a median of 3.649322. You can find the retained IDs and measurement scores in the `mutant` and `measured_score` columns of the [analysis table](../../results/gfp_rank_plot_inputs.csv).

The original deposit describes summary log-brightness values across barcodes sharing a genotype. The ProteinGym file provides one aggregate score per variant. Barcode counts, within-genotype dispersion, and replicate identifiers are available at other stages of the original deposit. This analysis uses the curated variant-level aggregates. [Experimental data deposit](https://figshare.com/articles/dataset/Local_fitness_landscape_of_the_green_fluorescent_protein/3102154)

```sh
python3 scripts/reproduce_gfp_baselines.py --audit-data
```

[Issue #4](https://github.com/yusufduman78/mutantpilot/issues/4)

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

## Rank comparison with published ESM-1v scores

We matched `ESM1v_ensemble` to the same 1,084 measured variants by `mutant`. The score file is the GFP single-substitution member of the ProteinNPT data release. Its IDs and scores exactly match the GFP single-substitution subset in ProteinGym v1.1. [ProteinNPT data release](https://github.com/OATML-Markslab/ProteinNPT#step-1-download-the-proteinnpt-data-files) · [ProteinGym releases](https://github.com/OATML-Markslab/ProteinGym#releases)

We used Spearman correlation to compare the ordering of predictions with the ordering of experimental scores. Each fold used the same held-out variants for both methods and gave tied scores their average rank. The final row weights each fold by its number of matched variants.

| Held-out position fold | Matched variants | Amino acid pair Spearman | ESM-1v Spearman |
| --- | ---: | ---: | ---: |
| 1 | 244/244 | 0.280663 | 0.101517 |
| 2 | 204/204 | 0.238935 | 0.054700 |
| 3 | 216/216 | 0.049195 | 0.156265 |
| 4 | 205/205 | 0.349052 | -0.016361 |
| 5 | 215/215 | 0.195609 | -0.050117 |
| Weighted mean | 1,084/1,084 | 0.222751 | 0.051248 |

The amino acid pair had higher rank agreement in four of five folds. The pair means learn from GFP measurements at the training positions, and ESM-1v provides a published sequence-model reference. Overlap with ESM-1v pretraining data is unverified. The comparison describes held-out positions within this GFP assay.

```sh
python3 scripts/reproduce_gfp_rank_comparison.py
```

## Where the two rankings disagree

Each dot is a measured GFP variant. The horizontal axis shows its experimental rank and the vertical axis shows its predicted rank. We map the lowest and highest ranks in each test fold to 0 and 100, using average ranks for ties. The same variants and scales appear in both panels. Variants with the same pair-mean prediction can form horizontal bands.

K3Q illustrates a disagreement in fold 3. Its measured rank was at the 87th percentile. The pair-mean method placed it at the 78th percentile, while ESM-1v placed it at the 18th. The plot uses published fluorescence point estimates. Each dot represents a rank within its own fold.

Using the absolute difference between measured and predicted percentiles, the pair mean was closer for 589 of 1,084 variants (54.3%), ESM-1v was closer for 494 (45.6%), and one tied. The mean distances were 28.48 and 32.25 percentile points, respectively. The plotting script reproduces these counts from the figure inputs.

![Observed and predicted rank percentiles for measured GFP variants](../../results/gfp_rank_comparison.png)

The [figure inputs](../../results/gfp_rank_plot_inputs.csv) retain the fold, variant ID, original scores, and percentiles for each point. Regenerate the CSV from the pinned measurements and scores, then render the PNG using Matplotlib 3.9.4. To redraw the checked-in CSV, run the plotting command on its own.

```sh
python3 scripts/reproduce_gfp_rank_comparison.py --export-plot-inputs
python3 -m pip install matplotlib==3.9.4
python3 scripts/plot_gfp_rank_comparison.py
```

[Issue #6](https://github.com/yusufduman78/mutantpilot/issues/6)
