# MutantPilot presentation outline

Draft slide copy and speaker notes for CENG461 Bioinformatics, Fall 2026, Group 16. The [course report](course-report.md) supplies the full methods and measurements. The [rehearsal guide](course-rehearsal.md) supplies the button-by-button demo.

## 1. MutantPilot: Machine Learning-Based Protein Mutation Effect Prediction and Candidate Prioritization

**On slide.** Yusuf Duman, Ahmet Emir Coşkun and İshak Bedir Yorgancı. CENG461 Bioinformatics, Fall 2026.

**Speaker notes.** Open with the question of how to compare ranking methods when only a short list can be reviewed. Say that the evaluation uses archived fluorescence measurements.

## 2. Two GFP measurement panels

**On slide.** avGFP has 1,084 measured single substitutions at 233 positions. cgreGFP has 1,169 at 234 positions. The panels have separate score scales.

**Speaker notes.** Explain that selection evaluation uses matched measured records, with one position allowed to contain multiple substitutions. Display the two panels side by side with the experiment names and units.

[Sarkisyan et al., Nature, 2016](https://doi.org/10.1038/nature17995) · [Somermeyer et al., eLife, 2022](https://doi.org/10.7554/eLife.75842) · [Data provenance](decisions/gfp-reporter-assay.md)

## 3. Evaluation with held-out positions

**On slide.** Split whole positions into five folds. Train or estimate on four folds, score the held-out fold and repeat. Assess full-order agreement and bright hits among 25 selections.

**Speaker notes.** Use a row of five labeled fold boxes and highlight one test fold. Explain that Spearman weights each fold by test size and recovery gives folds equal weight. Random choice has an expectation calculated within each test fold.

[Methods and metric definitions](course-report.md#overall-ranking-and-fixed-budget-recovery)

## 4. The pair mean recovers 3.110 bright avGFP records per fold

**On slide.** Original avGFP split at 25 selections. Pair mean 3.110, published ESM-1v 2.800 and random expectation 2.560. Unit is mean bright hits per fold.

**Speaker notes.** Describe the pair mean as a training-only average that uses the original and replacement amino acids. Any claim from these numbers should identify the assay, split and budget.

[Original-split evidence](https://github.com/yusufduman78/mutantpilot/blob/9f6f1a9290257c2c5f101ae8addc9c18ebc97383/results/gfp_rank_vs_recovery.csv)

## 5. Rank agreement and shortlist recovery answer different questions

**On slide.** For avGFP across 30 repeats, the ESM-1v adjustment improved rank agreement in 29 and bright-hit recovery in 11. For cgreGFP, both improved in 22 of 30 repeats.

**Speaker notes.** Use the [paired-delta figure](../results/gfp_rank_vs_recovery.png). The axes show changes from the pair mean. A point represents a five-fold split. Point out that these repeats reuse the same measurements.

[Results and denominators](course-report.md#overall-ranking-and-fixed-budget-recovery)

## 6. Training-history sensitivity differs across the two assays

**On slide.** At 25% training coverage, avGFP had 2.568 mean bright hits against a random expectation of 2.560. cgreGFP had 4.005 against 2.566. Each partial-coverage result summarizes 50 draws at a budget of 25.

**Speaker notes.** Use the [learning-curve figure](../results/gfp_training_size_comparison.png). The plotted ranges show sensitivity to which measurements were available. The full-history line uses one run, since there is only one full set.

[Training-history comparison](course-report.md#repeat-on-cgregfp)

## 7. Live replay of the two archived scenarios

**On slide.** Compare History A and B, predict what will change and reveal the recorded results.

**Speaker notes.** Run fold 1 with 10 selections, then fold 2 with 25. Ask the audience to identify what stays fixed. Show overlap first, then bright hits and the matched random expectation. Use the printed scenario outcomes if the browser fails.

[Scenario walkthrough](course-rehearsal.md#run-the-two-scenarios) · [Expected outputs](../demo/scenarios/README.md#expected-results)

## 8. Conclusions and practical scope

**On slide.** Report recovery at the intended shortlist size. Show split and training-history sensitivity. Scope claims to the two measured GFP panels.

**Speaker notes.** Explain that a head-to-head comparison under the same split and budget is the evidence here. Prospective performance, savings and broader generalization require separate evidence. Invite questions about leakage, cutoff ties and randomness.

[Interpretation and limitations](course-report.md#interpretation-and-limitations)
