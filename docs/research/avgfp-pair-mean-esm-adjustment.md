# ESM-1v adjustment to the avGFP pair mean

Does a correction learned from published ESM-1v scores improve the shortlist produced by the amino acid pair mean? The primary comparison uses 25 selections per test fold. Budgets of 5 and 10, mean absolute error, and rank agreement provide secondary comparisons. [Issue #5](https://github.com/yusufduman78/mutantpilot/issues/5) · [Original budget evaluation](avgfp-retrospective-selection-budgets.md)

## Method

We used the same 1,084 previously measured avGFP single substitutions and five position-held-out folds. Each round refit the pair means and estimated one ESM-1v coefficient using the other four folds. Within each amino acid pair, we subtracted the training mean from both the fluorescence measurements and the published ESM-1v scores before fitting the coefficient. This estimates the association between the two scores within groups that share the same original-to-replacement amino acid change.

For a test variant, we added the fitted coefficient times its ESM-1v score's deviation from its training pair's mean ESM-1v score. A pair absent from training received the existing pair method's fallback with zero ESM adjustment. The fit uses the raw training measurements and published scores. The CSV's stored pair predictions are used for the reference comparison.

We reused the original brightness endpoint and scoring. A bright hit falls in the highest 10% of that fold's measured fluorescence scores, rounding the group size up. The benchmark averages over ties at both cutoffs. The random reference is the analytical expectation for uniform selection without replacement. All methods use the same evaluation rows, with published scores available for every row. [Pinned held-out comparison table](../../results/gfp_rank_plot_inputs.csv)

## Results

Bright hits are expected counts averaged across the five folds. Mean absolute error pools the held-out test rows. Spearman correlations are weighted by fold size.

| Method | Evaluation rows | Mean absolute error | Weighted Spearman | Bright hits at 5 | Bright hits at 10 | Bright hits at 25 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Pair mean | 1,084 | 0.346192 | 0.222751 | 0.800 | 1.100 | **3.110** |
| Pair mean + ESM-1v | 1,084 | 0.345448 | 0.239187 | 0.800 | **1.400** | 3.000 |
| Published ESM-1v | 1,084 | — | 0.051248 | 0.600 | 0.800 | 2.800 |
| Random | 1,084 | — | — | 0.512 | 1.024 | 2.560 |

At 25 selections per fold, the adjustment improved the shortlist in two folds and reduced bright hits in three. It slightly improved overall rank agreement and averaged 0.30 more bright hits at a budget of 10. The original pair mean produced the higher average at the primary budget of 25. The experiment illustrates how a higher correlation over the full ranking can accompany a lower hit count at the top.

The five folds had already been used to explore this assay. This is a descriptive result on those folds. Generalization to other assays and possible overlap with ESM-1v pretraining remain unverified. The existing demo continues to illustrate the original budget comparison.

## Reproduce

Run from the repository root with Python 3.9 or newer. The script checks the hash of the existing table and runs offline.

```sh
python3 scripts/evaluate_avgfp_pair_esm.py
```
