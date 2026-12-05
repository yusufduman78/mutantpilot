# Selection budgets on measured avGFP variants

Retrospective evaluation of the 1,084 single substitutions in the existing avGFP test table. [Issue #5](https://github.com/yusufduman78/mutantpilot/issues/5) · [Original avGFP benchmark](2026-12-02-gfp-measured-baselines.md)

## Question and method

With room for 5, 10, or 25 selections per test fold, how many of the brightest measured variants would the amino acid pair mean and the published ESM-1v scores identify? We reused the five position-held-out folds and their recorded predictions. Each fold defined its bright group as the top 10% of measured fluorescence scores, rounding the group size up. Predictions determined selection order. The measured scores supplied the evaluation labels.

We used the exact expected number of hits under uniform tie-breaking at both cutoffs. A tied group shares the weight of the slots left at that cutoff. The random reference selects the same number of variants uniformly without replacement within each fold. Its expected hits equal the budget times the fraction of bright variants in that fold.

## Results

The cells show total expected hits across all five folds. Fractions can result from tied scores.

| Selections per fold | Pair mean | Published ESM-1v | Random | Pair mean / random |
| ---: | ---: | ---: | ---: | ---: |
| 5 | 4.00 | 3.00 | 2.56 | 1.56× |
| 10 | 5.50 | 4.00 | 5.12 | 1.07× |
| 25 | 15.55 | 14.00 | 12.80 | 1.21× |

At a budget of 25 per fold, the pair mean averaged 3.11 bright hits versus 2.56 for random selection. The pair mean exceeded random in three of five folds at this budget. Its advantage varied with the budget. These are descriptive comparisons on the same previously measured assay used for the earlier rank benchmark.

ESM-1v scores reflect sequence-model likelihoods. Here we use their published ordering as a reference for fluorescence. The observed agreement applies to this assay and these test folds. The experiment leaves the cause of that agreement and the effect on real laboratory costs open. [ESM-1v paper](https://proceedings.neurips.cc/paper_files/paper/2021/hash/f51338d736f95dd42427296047067694-Abstract.html)

## Reproduce

Run from the repository root. The script checks the SHA-256 of the [avGFP input table](../../results/gfp_rank_plot_inputs.csv) and reports the per-fold and aggregate results offline.

```sh
python3 scripts/evaluate_avgfp_budget.py
```
