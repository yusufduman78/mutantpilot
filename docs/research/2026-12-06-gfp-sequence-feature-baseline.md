# Sequence-feature baseline on the measured GFP variants

6 December 2026 · [Issue #5](https://github.com/yusufduman78/mutantpilot/issues/5)

## Question and sources

On the same measured GFP variants the team already assembled, does a model that
sees only properties of the substitution order variants better than the
amino-acid-pair training mean, and better than the published ESM-1v score?

Everything below comes from
[`results/gfp_rank_plot_inputs.csv`](../../results/gfp_rank_plot_inputs.csv),
the analysis table recorded in
[the earlier baseline note](2026-12-02-gfp-measured-baselines.md): 1,084
single-substitution records of the Sarkisyan 2016 avGFP assay across 233
positions, with the measured score, the pair-mean prediction, the matched
`ESM1v_ensemble` score, and the five held-out-position folds. Variants are
matched one to one by variant ID, so all three methods are scored on exactly the
same records.

The only input added here is the avGFP target sequence (UniProt P42212, 238
residues) as distributed in the ProteinGym reference metadata for
`GFP_AEQVI_Sarkisyan_2016`. It is embedded in the script, and the script refuses
to run unless the wild-type residue of every one of the 1,084 variant IDs matches
that sequence. Nothing is fetched from the network.

## Method and findings

Each variant is described by 67 numbers taken from the sequence alone: which
residue was replaced and which replaced it, the BLOSUM62 score for the pair and
its distance from keeping the original residue, Grantham's chemical distance,
the change in eight published residue scales (hydropathy, volume, charge,
flexibility, helix and sheet propensity, maximum solvent accessibility, weight),
where the position sits in the chain, and the composition of the eleven-residue
window around it. No measurement is used as a feature, so a variant at a
position the model has never seen is still described.

Three estimators are fitted on those features: RidgeCV, gradient boosting, and a
random forest. Each of the five folds holds out whole positions, the model
trains on the other four folds, and every variant therefore gets exactly one
prediction from a model that never saw its position. The pair-mean and ESM-1v
columns are read from the table unchanged. Spearman correlation is computed
within each fold, weighted by fold size, and also over all 1,084 held-out
predictions pooled.

| Method | Fold 1 | Fold 2 | Fold 3 | Fold 4 | Fold 5 | Weighted | Pooled |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Random forest, sequence features | 0.4084 | 0.3238 | 0.1940 | 0.4201 | 0.2341 | **0.3174** | 0.3079 |
| RidgeCV, sequence features | 0.3833 | 0.2380 | 0.2210 | 0.3348 | 0.2542 | 0.2888 | 0.2803 |
| Gradient boosting, sequence features | 0.4593 | 0.2857 | 0.1551 | 0.3379 | 0.1560 | 0.2829 | 0.2883 |
| Amino-acid pair training mean | 0.2807 | 0.2389 | 0.0492 | 0.3491 | 0.1956 | 0.2228 | 0.2191 |
| Published ESM-1v ensemble | 0.1015 | 0.0547 | 0.1563 | -0.0164 | -0.0501 | 0.0512 | 0.0466 |

The pair-mean and ESM-1v rows reproduce the weighted values recorded in the
earlier note (0.222751 and 0.051248) to the digits shown, which is the check
that this harness scores the same records the same way.

Three readings:

- Describing the substitution chemically is worth about 0.09 Spearman over
  grouping training observations by amino-acid pair (0.317 against 0.223). The
  gain is largest in fold 3, where the pair mean nearly fails (0.049 against
  0.194); that fold holds the positions where the pair statistics in training
  carry least information.
- All three estimators land within 0.04 weighted Spearman of each other on
  these folds. This note does not establish which feature groups produce the
  gain over the pair mean: that needs a controlled ablation, one feature group
  at a time, which is left as follow-up.
- The published ESM-1v score orders these records poorly (0.047 pooled, negative
  in two folds). That is a statement about this subset, these folds and this
  metric, not about ESM-1v in general, and this note does not establish why.
  One fact worth recording beside it: measured fluorescence among these 1,084
  records is tightly packed near the bright end (91% score above 3.0, median
  3.649, standard deviation 0.622 on a 1.30 to 4.11 range). Whether that
  explains the weak ordering is an open question. Any comparison that quotes
  this number should carry the caveat.

Limitations: 1,084 records is a small training set, and fold-to-fold spread
(0.19 to 0.42 for the best model) is wider than the gap between estimators, so
the per-fold numbers should not be read as a ranking of estimators. The result
applies to single substitutions in this assay; the 50,630 multi-substitution
records are out of scope. Fluorescence here is an aggregate per genotype, so
measurement noise is not modelled.

### Environment and reproduction

The committed numbers and the committed per-variant table were produced with:

| Component | Version |
| --- | --- |
| Python | 3.13.18 (Linux, x86_64) |
| numpy | 2.5.3 |
| pandas | 3.0.5 |
| scipy | 1.18.1 |
| scikit-learn | 1.9.1 |

Both estimators that draw randomness are seeded (`random_state=42`) and the
random forest runs single-threaded, so repeating the run inside one environment
reproduces the committed table exactly: the largest per-variant difference on a
repeat here is 2.2e-15. Across library versions the values move slightly. A
review run on Windows with Python 3.13.9, numpy 2.3.5, pandas 2.3.3, scipy
1.16.3 and scikit-learn 1.7.2 reported 0.3182 for the random forest and 0.2813
for gradient boosting, against 0.3174 and 0.2829 here; the ridge, pair-mean and
ESM-1v values matched. Differences of that size (below 0.002) do not change the
ordering of the five methods, but a number quoted to four digits belongs with
the versions that produced it.

Reproduce from the repository root:

```sh
python3 scripts/evaluate_gfp_sequence_features.py
python3 scripts/evaluate_gfp_sequence_features.py --check-predictions
```

The second command compares the run with the committed table and prints the
largest per-variant difference instead of overwriting anything. Add
`--write-predictions` to regenerate the per-variant table
[`results/gfp_sequence_feature_predictions.csv`](../../results/gfp_sequence_feature_predictions.csv),
which holds all 1,084 held-out predictions beside the measured score, the pair
mean, and the ESM-1v score.

## Follow-up

- The assay decision is still open in [#3](https://github.com/yusufduman78/mutantpilot/issues/3).
  These numbers describe the GFP assay the team has already pinned.
- A controlled ablation over the feature groups would say which of them carries
  the gain over the pair mean. Nothing in this note attributes it.
- A figure for these orderings belongs with the paired rank plot in
  [#6](https://github.com/yusufduman78/mutantpilot/issues/6) rather than in this
  note, and a selection-oriented metric belongs with
  [#11](https://github.com/yusufduman78/mutantpilot/issues/11).
- The feature groups used here are a subset of the ones in
  [PR #8](https://github.com/yusufduman78/mutantpilot/pull/8). Whether that
  branch's wider panel joins the course benchmark is the scope question in
  [#3](https://github.com/yusufduman78/mutantpilot/issues/3); this script
  deliberately stands alone and needs nothing from that branch.
