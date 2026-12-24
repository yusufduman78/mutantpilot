# What the archived GFP studies can say about generalization

13 December 2026 · [#54](https://github.com/yusufduman78/mutantpilot/issues/54) · builds on
[#25](https://github.com/yusufduman78/mutantpilot/issues/25) and
[#33](https://github.com/yusufduman78/mutantpilot/issues/33)

## Question and sources

A presenter showing [Model benchmarks](../../demo/benchmark.html) is likely to be asked: "Does this
result generalize?" This note records which method was scored on which assay, how each comparison
was validated, and what a published benchmark can and cannot add. No model was refitted and no raw
dataset was imported. Every team value comes from a tracked table:

- Original-split and repeated-split rows: [`results/gfp_rank_vs_recovery.csv`](../../results/gfp_rank_vs_recovery.csv)
- Repeat summaries: [`results/gfp_archived_sensitivity.json`](../../results/gfp_archived_sensitivity.json)
- avGFP sequence-feature predictions: [`results/gfp_sequence_feature_predictions.csv`](../../results/gfp_sequence_feature_predictions.csv)
- Random forest local-context ablation: [`results/avgfp_context_ablation.csv`](../../results/avgfp_context_ablation.csv)
- Training-size draws: [`results/avgfp_training_size.csv`](../../results/avgfp_training_size.csv),
  [`results/cgregfp_training_size.csv`](../../results/cgregfp_training_size.csv)
- Published comparison, transcribed: [`results/proteingym_gfp_published_scores.csv`](../../results/proteingym_gfp_published_scores.csv)

[`scripts/build_generalization_data.py`](../../scripts/build_generalization_data.py) writes the
offline bundle `demo/generalization-data.js`. The build fails if any of these checks fails:

- The tracked sensitivity summary is not exactly what `summarize_gfp_sensitivity.py` derives from the fold rows.
- The sequence-feature table does not hold the same variant IDs in the same folds as
  [`results/gfp_rank_plot_inputs.csv`](../../results/gfp_rank_plot_inputs.csv). This check
  establishes the same records and the same folds by ID only. It does not check the measured scores.
- The `pair_mean` and `esm1v_score` columns of the sequence-feature table no longer reproduce the
  archived seed 42 Spearman values. This shows that the archived aggregate values agree.
- The two archived random forest runs disagree at four decimals. This covers the per-variant
  predictions and the context ablation.
- The values in the existing benchmark chart (`demo/benchmark.js`) differ from the archive, or the
  chart shows a value the archive does not report.
- The published ProteinGym row is not the pinned zero-shot ESM-1v (ensemble) Spearman for the
  expected assay: its DMS ID, model, setting, metric or source file differs.
- The ProteinGym single-substitution counts differ from the records the archive retains.

## Method and findings

### Coverage by assay and method

Values are for the original split (seed 42), five folds of held-out positions. Weighted Spearman is
weighted by fold size. Bright hits are averaged over the five folds at 25 selections.

| Method | Kind | avGFP Spearman | avGFP hits | cgreGFP Spearman | cgreGFP hits |
| --- | --- | ---: | ---: | ---: | ---: |
| Amino-acid pair mean | Team-fitted | 0.2228 | 3.110 | 0.3969 | 3.800 |
| Pair mean + ESM-1v | Team-fitted | 0.2392 | 3.000 | 0.4010 | 3.800 |
| Published ESM-1v | Published score | 0.0512 | 2.800 | 0.0012 | 3.200 |
| RidgeCV | Team-fitted | 0.2888 | Not reported | Not evaluated | Not evaluated |
| Gradient boosting | Team-fitted | 0.2829 | Not reported | Not evaluated | Not evaluated |
| Random forest | Team-fitted | 0.3174 | 4.000 | Not evaluated | Not evaluated |
| Random choice (expected) | Random expectation | Not applicable | 2.560 | Not applicable | 2.566 |

- **Not reported:** the method was fitted on this assay, but the archive records no value for the
  metric. Among the sequence-feature models, only the random forest ablation records bright-hit
  counts in an aggregate table. The [Model disagreements](../../demo/disagreement.html) view
  calculates RidgeCV and gradient boosting hits from the archived per-variant predictions, but no
  aggregate table records them, so this audit leaves them as not reported.
- **Not evaluated:** the sequence-feature models were fitted on avGFP only.
- **Not applicable:** a random shortlist has no fixed order, so it has no Spearman value.

All published values match the [course report](../../report/mutantpilot-report.md) tables, and the tests check them.

### Validation units

| Question | Assay | Validation unit | Metric | Repeats |
| --- | --- | --- | --- | --- |
| Does adjusting the pair mean with ESM-1v help? | avGFP | Held-out positions, same assay | Spearman; hits | Seed 42 + 30 reshuffled splits (100–129) |
| Same question | cgreGFP | Held-out positions, same assay | Spearman; hits | Seed 42 + 30 reshuffled splits (100–129) |
| Do sequence-feature models rank avGFP better than the pair mean? | avGFP | Held-out positions, same assay | Spearman; hits for the forest only | Seed 42 only |
| Does local sequence context help the random forest? | avGFP | Held-out positions, same assay | Spearman; hits | Seed 42 + 5 reshuffled splits (100–104) |
| How much does a smaller training history cost? | avGFP, cgreGFP | Original folds fixed, random training subsets, each assay fitted separately | Hits | 50 draws at each of 10%, 25% and 50% |
| Does a model fitted on one GFP rank the other? | — | **Not run** | — | None |

Every fitted comparison trains and tests on the same protein. The cgreGFP study repeats the
avGFP protocol with separate fits. It is a second within-panel study, not a transfer test, so the
archive cannot support a claim that a fitted model transfers to another protein. The reshuffled
splits and training draws all reuse the same measured records. Their spread shows sensitivity to
the split, not independent replication.

### A published aggregate comparison

ProteinGym ([Notin et al., NeurIPS 2023](https://papers.nips.cc/paper_files/paper/2023/hash/cac723e5ff29f65e3fcbb0739ae91bee-Abstract-Datasets_and_Benchmarks.html))
publishes a zero-shot Spearman for both assays. The values below were read from the repository at
commit [`144fe22`](https://github.com/OATML-Markslab/ProteinGym/tree/144fe22b07dfaeec2b366f2346203a9838a55b4c)
(24 March 2026).

| Assay | ProteinGym ESM-1v (ensemble) | Records ProteinGym scores | This archive's ESM-1v | Records this archive scores |
| --- | ---: | --- | ---: | --- |
| avGFP (`GFP_AEQVI_Sarkisyan_2016`) | 0.103 | 51,714 (1,084 single, 50,630 multiple substitutions) | 0.0512 | 1,084 single substitutions |
| cgreGFP (`D7PM05_CLYGR_Somermeyer_2022`) | 0.064 | 24,515 (1,169 single, 23,346 multiple substitutions) | 0.0012 | 1,169 single substitutions |

The two protocols are incompatible, so the scores are shown side by side and are not pooled or
subtracted:

- **Records:** ProteinGym ranks every record in the assay, and multiple substitutions are most of
  them. Single substitutions are 2.1% of the avGFP records and 4.8% of the cgreGFP records. This
  archive ranks single substitutions only.
- **Averaging:** ProteinGym computes one Spearman over the whole assay. This archive computes it
  within each held-out fold and weights the folds by size.

The ProteinGym reference file agrees with the archive on the record counts. It lists 1,084 avGFP
and 1,169 cgreGFP single substitutions, matching the records kept here. The avGFP total matches
the 50,630 multiple substitutions the course report excludes from 51,714 rows.

**What a broader comparison could establish.** In both sources, the zero-shot ESM-1v Spearman on
these two assays is below 0.11. A matching comparison would show whether that weak ranking is
specific to the single-substitution subset. That needs ProteinGym scores restricted to the same
records, folds and weighting, which the published table does not provide. ProteinGym's supervised
tables use their own cross-validation schemes (`fold_random_5`, `fold_modulo_5`,
`fold_contiguous_5`). Their fold assignment differs from this archive's seeded position shuffle,
and the tables do not state which records they score. They are therefore not shown. No published
table can test whether our own fitted models transfer to another protein. That would need a new
cross-protein fit, which is out of scope here.

Upstream files at the pinned commit, with SHA-256 checksums of the full files:

- `benchmarks/DMS_zero_shot/substitutions/Spearman/DMS_substitutions_Spearman_DMS_level.csv`:
  `f432423b87f79ac9778dfac86e3d95be041d246bc618dc0a406b35b0b7466437`. Read columns: `ESM-1v (ensemble)`, `Number of Mutants`.
- `reference_files/DMS_substitutions.csv`:
  `a8f498011532a74aa9fe556a50555a75e928c5837d19c06a87592ae04049b308`. Read columns: `DMS_number_single_mutants`, `DMS_number_multiple_mutants`.

### Limitations

- The ProteinGym values are transcribed and rounded to three decimals, as published. The offline
  build cannot re-download them. It checks that each row names the pinned assay, model, setting, metric and source file, that its counts add up, and that its single-substitution counts match the archive. It cannot check the values themselves.
- ProteinGym states that its summary scripts correct for biases across assays. The per-assay values
  used here come from the per-assay table, not from those summaries.

## Follow-up

- If the team wants RidgeCV and gradient boosting hit counts in the aggregate tables, archive the
  values that Model disagreements already calculates and review them as a new result.
- A cross-protein test, fitted on avGFP and scored on cgreGFP or the reverse, would be new research.
  It needs a protocol that aligns positions across the two sequences.
- The frozen course report is unchanged.
