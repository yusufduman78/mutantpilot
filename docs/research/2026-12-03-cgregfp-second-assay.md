# A second assay check using measured cgreGFP

3 December 2026 · [Issue #3](https://github.com/yusufduman78/mutantpilot/issues/3)

## Question and sources

Does the same evaluation give similar rank agreement on a separate fluorescent protein assay? We used 1,169 measured cgreGFP single substitutions at 234 positions. cgreGFP is the fluorescent reporter from *Clytia gregaria* studied by Somermeyer et al. We used the curated `DMS_score` from the cgreGFP single-substitution member of the ProteinNPT archive and matched the published ProteinGym v1.1 ESM-1v scores by benchmark `mutant` ID. All 1,169 IDs matched. [Original study](https://doi.org/10.7554/eLife.75842) · [Assay metadata](https://github.com/OATML-Markslab/ProteinGym/blob/PG_v1.3/reference_files/DMS_substitutions.csv) · [ProteinGym releases](https://github.com/OATML-Markslab/ProteinGym#releases)

## Method and findings

We grouped the cgreGFP positions into five folds using the same seed and procedure as the avGFP analysis. The pair mean learned entirely from published cgreGFP measurements at the other positions in its training folds. We evaluated both methods on the same test variants and averaged their within-fold Spearman correlations, weighting by the number of variants per fold. [Earlier avGFP methods](2026-12-02-gfp-measured-baselines.md)

| Assay | Matched measured variants | Pair mean Spearman | Published ESM-1v Spearman | Folds with higher pair agreement |
| --- | ---: | ---: | ---: | ---: |
| avGFP | 1,084 | 0.222751 | 0.051248 | 4/5 |
| cgreGFP | 1,169 | 0.396939 | 0.001169 | 5/5 |

Within cgreGFP, the pair mean also had the lowest mean absolute error of the four mean-based methods. It went from 9,414.74 score units for the overall training mean to 8,033.40 for the pair mean. The quoted errors are on the curated cgreGFP score scale.

The repeat shows the same direction of rank advantage in these two measured reporter assays. Each pair model used measurements from the assay it was evaluated on. The experiment measures performance on held-out positions within each assay.

## How far the predicted ranks were from the measurements

For each variant, we took the absolute gap between its predicted and measured rank percentiles within its test fold. We averaged these gaps across variants. Smaller distances mean predictions closer to the measured ranks.

| Assay | Pair mean average gap | ESM-1v average gap | Pair mean closer | ESM-1v closer | Ties |
| --- | ---: | ---: | ---: | ---: | ---: |
| avGFP | 28.48 | 32.25 | 589 | 494 | 1 |
| cgreGFP | 24.31 | 33.06 | 692 | 473 | 4 |

The pair mean was closer for 692 of 1,169 cgreGFP variants (59.2%). Its average gap was 8.74 percentile points lower than ESM-1v's in this assay. The average pair-mean gap was still about 24 percentile points. [Figure inputs](../../results/gfp_assay_rank_gaps.csv)

![Average predicted-rank gap for two measured GFP assays](../../results/gfp_assay_rank_gaps.png)

## Reproduce

Run the cgreGFP comparison from the repository root with Python 3.9 or newer. It retrieves the two pinned cgreGFP members and verifies their SHA-256 hashes. The export also reads the [checked-in avGFP ranks](../../results/gfp_rank_plot_inputs.csv). With Matplotlib 3.9.4, the plotting command renders the exported summary.

```sh
python3 scripts/reproduce_cgregfp_comparison.py --export-rank-gaps
python3 -m pip install matplotlib==3.9.4
python3 scripts/plot_gfp_assay_rank_gaps.py
```
