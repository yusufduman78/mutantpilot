# Sensitivity across recorded GFP splits and training subsets

12 December 2026 · [Issue #33](https://github.com/yusufduman78/mutantpilot/issues/33)

## Question and sources

How much do the conclusions about ranking and fixed-budget recovery change across the test splits and training subsets already evaluated in the two measured GFP assays? The analysis reads the archived [paired fold comparison](../../results/gfp_rank_vs_recovery.csv) and the [avGFP](../../results/avgfp_training_size.csv) and [cgreGFP](../../results/cgregfp_training_size.csv) training-size evaluations. See the [course report](../../report/mutantpilot-report.md) for the fluorescence, brightness cutoff, and selection rules.

## Method

For the adjustment comparison, one observation is the adjusted-minus-pair difference from the same five-fold split of a single assay. The two methods share test records in each fold. Weight fold Spearman values by test-variant count, and give each fold equal weight for mean bright hits at 25 selections. Report original split 42 separately from the 30 splits seeded 100–129. Treat a difference within 10⁻¹² of zero as a tie.

For training-size sensitivity, one observation is one training subset seed summarized across the five fixed test folds. Keep the 50 draws at each partial fraction and report the full-history result as one observation. Give folds equal weight and compare the resulting bright-hit count with the corresponding mean random expectation. Measure spread with the observed range and the 25th and 75th percentiles, using linear interpolation between adjacent observations. The quartiles are omitted for the full-history result.

All repetitions reuse the same archival measurements. The partial-history trials also share test folds. The spread describes empirical sensitivity within these evaluations. Inference about another assay would require independent experimental data and a separate statistical design.

## Findings

The 30 repeats recover the improvement counts reported for both assays. Positive changes favor the adjusted pair mean. The original split is included as a separate reference.

| Assay | Metric | Original change | Repeat mean | Repeat median | Central 50% | Observed range | Improved / tied / declined |
| --- | --- | ---: | ---: | ---: | --- | --- | --- |
| avGFP | Weighted Spearman | +0.0164 | +0.0092 | +0.0084 | +0.0049 to +0.0121 | −0.0022 to +0.0220 | 29 / 0 / 1 |
| avGFP | Mean bright hits at 25 | −0.110 | −0.107 | −0.100 | −0.400 to +0.188 | −0.800 to +0.800 | 11 / 0 / 19 |
| cgreGFP | Weighted Spearman | +0.0041 | +0.0006 | +0.0009 | −0.0003 to +0.0021 | −0.0077 to +0.0046 | 22 / 0 / 8 |
| cgreGFP | Mean bright hits at 25 | 0.000 | +0.176 | +0.200 | −0.033 to +0.342 | −0.480 to +0.633 | 22 / 0 / 8 |

![Four panels showing changes in ranking and bright hits for the adjustment, and training-size sensitivity for avGFP and cgreGFP.](../../results/gfp_archived_sensitivity.png)

On avGFP, the median rank change was positive and the median change in bright hits was negative. On cgreGFP the two medians were positive, and both central ranges crossed zero. For the partial-history runs at 25% coverage, the avGFP median was 2.500 bright hits with 24 of 50 trial means above the random expectation of 2.560. The cgreGFP median was 3.835 with 50 of 50 above its expectation of 2.566. The full-history values, 3.110 and 3.800 respectively, each come from one evaluation. No spread is estimated for that condition.

## Reproduce and cite

From the repository root, use Python 3 with Matplotlib 3.9.4 already installed. The command uses the three committed CSVs and can run offline. To write both outputs outside the repository, provide a different output directory.

```sh
python3 scripts/summarize_gfp_sensitivity.py --output-dir results
```

The [machine-readable summary](../../results/gfp_archived_sensitivity.json) records the seeds, units, comparison reference, and denominators. It rounds numeric summaries to 12 decimal places for stable output across Python versions. In the final report, cite this note when describing the 29/30 versus 11/30 avGFP result and the 22/30 cgreGFP results. Qualify the counts and the displayed spread as sensitivity across recorded repeats. Cite the original evaluation separately when giving the single-split result.
