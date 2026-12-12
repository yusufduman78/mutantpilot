# MutantPilot presentation outline

Slide copy, figures, and speaker notes for CENG461 Bioinformatics, Fall 2026, Group 16, synchronized with the editable deck [MutantPilot-CENG461-Presentation.pptx](MutantPilot-CENG461-Presentation.pptx) and generator [scripts/build_course_presentation.py](../scripts/build_course_presentation.py). Evidence links are frozen to verified `main` revision [`0f14a68`](https://github.com/yusufduman78/mutantpilot/tree/0f14a6825c4ceafdf7e1f55918c4611166369fc8). The [course report](course-report.md) supplies the full methods and measurements, and the [rehearsal guide](course-rehearsal.md) supplies the step-by-step live demo.

## 1. MutantPilot: Machine Learning-Based Protein Mutation Effect Prediction and Candidate Prioritization

**On slide.** CENG461 Bioinformatics · Fall 2026 · Group 16. Yusuf Duman, Ahmet Emir Coşkun, and İshak Bedir Yorgancı. Retrospective evaluation of whole-list ranking versus fixed-budget candidate recovery across 2,253 measured single substitutions in two GFP reporter assays (avGFP and cgreGFP), frozen to verified `main` revision `0f14a68`.

**Speaker notes.** Open with the central problem: when a team can only review a fixed shortlist of protein mutations, how should we evaluate prediction methods? State clearly that MutantPilot evaluates archived fluorescence measurements from two GFP assays (1,084 avGFP and 1,169 cgreGFP single substitutions) frozen to verified `main` revision `0f14a68`. Introduce all three Group 16 authors.

## 2. Motivation and Two Measured GFP Panels

**On slide.** Research question on held-out positions and fixed 25-variant budgets. Side-by-side panel cards: avGFP (*Aequorea victoria*, Sarkisyan et al., *Nature*, 2016) has 1,084 matched single substitutions at 233 positions (50,630 multi-substitutions excluded from 51,714 rows); cgreGFP (*Clytia gregaria*, Somermeyer et al., *eLife*, 2022) has 1,169 matched single substitutions at 234 positions on its own fluorescence scale. Every retained variant matches published `ESM1v_ensemble` scores by `mutant` ID. Open prototype PR #8 is kept separate from verified `main`-branch scope.

**Speaker notes.** Walk through both panels side by side. Emphasize exact denominators: 1,084 avGFP variants at 233 positions and 1,169 cgreGFP variants at 234 positions. Note that multiple substitutions can occur at the same position, and each panel keeps its own fluorescence scale.

[Sarkisyan et al., Nature, 2016](https://doi.org/10.1038/nature17995) · [Somermeyer et al., eLife, 2022](https://doi.org/10.7554/eLife.75842) · [Data provenance](decisions/gfp-reporter-assay.md)

## 3. Evaluation Protocol: Held-Out Positions and Fixed-Budget Metrics

**On slide.** Five-fold whole-position cross-validation diagram (avGFP folds: 47/47/47/46/46 positions; 244/204/216/205/215 variants) preventing position leakage. Two endpoints: (1) full-list weighted Spearman correlation (average ranks for ties, weighted by fold size) and (2) fixed-budget bright-hit recovery (top 10% rounded up, 25 selections per fold, equal fold weight, uniform tie-averaging at cutoffs, matched random expectation `25 × bright_slots / fold_size`: 2.560 avGFP, 2.566 cgreGFP).

**Speaker notes.** Point to the five fold boxes. Explain why holding out whole positions prevents leaking site-level effects across train and test. Contrast the two endpoints: weighted Spearman rewards ordering across the entire fold, whereas fixed-budget recovery only counts bright variants inside the top 25 selections.

[Methods and metric definitions](course-report.md#overall-ranking-and-fixed-budget-recovery)

## 4. Held-Out avGFP Baselines and Sequence-Feature Models

**On slide.** Comparison table on avGFP (`n = 1,084`, seed 42): MAE drops 7.9% from overall mean (`0.3757`) to amino-acid pair mean (`0.3462`); pair mean reaches `0.2228` Spearman and `3.110` bright hits at 25 versus `0.0512` and `2.800` for published ESM-1v and `2.560` random. Sequence-only 67-feature models reach `0.2888` (RidgeCV), `0.2829` (gradient boosting), and `0.3174` / `4.000` hits (random forest). Local-context ablation callout: `+0.40` hits on seed 42 (`4.00` vs `3.60`), but `−0.12` mean change across 5 extra splits on Windows (`0.00` on macOS rerun). Embedded figure: [avGFP rank comparison](../results/gfp_rank_comparison.png).

**Speaker notes.** Highlight both takeaways on avGFP (`n = 1,084`, seed 42): the simple training-only pair mean cuts MAE by 7.9% and recovers 3.110 bright hits per fold vs 2.800 for ESM-1v and 2.560 random; sequence-only models raise Spearman further (RF 0.3174, 4.000 hits). Note that the local-context ablation showed no consistent gain across five additional splits (`−0.12` Windows, `0.00` macOS). Qualify ESM-1v's low Spearman as specific to this bright-skewed single-substitution subset.

[avGFP baseline table (`0f14a68`)](https://github.com/yusufduman78/mutantpilot/blob/0f14a6825c4ceafdf7e1f55918c4611166369fc8/results/gfp_rank_plot_inputs.csv) · [Sequence-feature baseline](research/2026-12-06-gfp-sequence-feature-baseline.md) · [Ablation CSV (`0f14a68`)](https://github.com/yusufduman78/mutantpilot/blob/0f14a6825c4ceafdf7e1f55918c4611166369fc8/results/avgfp_context_ablation.csv)

## 5. Whole-List Ranking vs. Fixed-Budget Recovery Across Both Assays

**On slide.** KPI strip and seed-42 comparison table for avGFP and cgreGFP plus embedded paired-delta figure ([`gfp_rank_vs_recovery.png`](../results/gfp_rank_vs_recovery.png)). Across 30 repeated five-fold position splits (`seeds 100–129`), adding an ESM-1v adjustment to the pair mean improved weighted Spearman in `29/30` avGFP splits (mean `+0.0092`) but improved bright-hit recovery at 25 in only `11/30` (mean `−0.107`, opposite signs in `18/30`). In cgreGFP, both metrics improved in `22/30` splits (mean `+0.176` hits, opposite signs in `10/30`).

**Speaker notes.** Walk through the paired-delta scatter plot. Each point is one 5-fold position split comparing Pair mean + ESM-1v adjustment against the unadjusted Pair mean. Remind the audience that these 30 splits reuse the same 1,084 and 1,169 archived variants, measuring split sensitivity rather than independent assays.

[Two-assay results](course-report.md#overall-ranking-and-fixed-budget-recovery) · [Fold-level CSV (`0f14a68`)](https://github.com/yusufduman78/mutantpilot/blob/0f14a6825c4ceafdf7e1f55918c4611166369fc8/results/gfp_rank_vs_recovery.csv)

## 6. Sensitivity Across Repeated Splits and Fold 2 Disagreements

**On slide.** Embedded four-panel sensitivity figure ([`gfp_archived_sensitivity.png`](../results/gfp_archived_sensitivity.png)), quartile summary table (`avGFP Δρ` median `+0.0084`, IQR `+0.0049` to `+0.0121`; `avGFP ΔHits@25` median `−0.100`, IQR `−0.400` to `+0.188`; `cgreGFP Δρ` median `+0.0009`, IQR `−0.0003` to `+0.0021`; `cgreGFP ΔHits@25` median `+0.200`, IQR `−0.033` to `+0.342`), and concrete Fold 2 disagreement card (`demo/disagreement.html`): across all 5 avGFP folds, Pair mean is closer to measured rank on `589` variants vs `494` for ESM-1v and `1` tie (`N121S`), yet in Fold 2 (`n = 204`) Pair mean leads on Spearman (`0.2389` vs `0.0547`) while ESM-1v recovers `5.00` bright hits vs `3.00` for Pair mean.

**Speaker notes.** Pair the archived sensitivity quartiles (#33) with the Fold 2 disagreement showcase (#34). Highlight that even on cgreGFP where medians are positive, both central 50% intervals cross zero. Use Fold 2 to illustrate why whole-list correlation and top-25 recovery diverge.

[Archived sensitivity note](research/gfp-archived-sensitivity.md) · [Model disagreements](../demo/disagreement.html)

## 7. Training-History Sensitivity Differs Across the Two Assays

**On slide.** Embedded learning-curve figure ([`gfp_training_size_comparison.png`](../results/gfp_training_size_comparison.png)) and summary table across 10%, 25%, 50% (50 draws each, seeds 1000–1049) and 100% (1 run) at budget 25. At 25% training coverage, avGFP averages `2.568` bright hits (median `2.500`, `24/50` above `2.560` random), while cgreGFP averages `4.005` bright hits (median `3.835`, `50/50` above `2.566` random, `+1.439` over random).

**Speaker notes.** Explain that both assays keep their original five test folds fixed and vary only which training measurements are available. At 25% coverage, cgreGFP strongly beats random in every draw while avGFP sits near random—showing learning curves must be tested per assay.

[Training-history comparison](course-report.md#repeat-on-cgregfp) · [avGFP CSV (`0f14a68`)](https://github.com/yusufduman78/mutantpilot/blob/0f14a6825c4ceafdf7e1f55918c4611166369fc8/results/avgfp_training_size.csv) · [cgreGFP CSV (`0f14a68`)](https://github.com/yusufduman78/mutantpilot/blob/0f14a6825c4ceafdf7e1f55918c4611166369fc8/results/cgregfp_training_size.csv)

## 8. Offline Classroom Workspace and Live Demo Walkthrough

**On slide.** Four-step classroom route across the 7-page browser workspace (`scripts/launch_workspace.py` -> `http://127.0.0.1:8000/demo/workspace.html`): (1) Dataset explorer, (2) History study prepared scenarios (`Fold 1 · 10 selections`: 84 vs 840, `0 of 10` shared, `0` vs `1` bright hit, random `1.02`; `Fold 2 · 25 selections`: 88 vs 880, `3 of 25` shared, `2` vs `3` bright hits, random `2.57`), (3) Selection replay, Saved studies & portable offline HTML report export (#35), (4) Model benchmarks & Model disagreements. Explains why single-fold demo shortlists (ID tie-break) differ from 5-fold uniform tie-averaged benchmarks.

**Speaker notes.** Run the live walkthrough via `scripts/launch_workspace.py`. Check coverage in Dataset explorer off-screen before asking the class to predict. Compare overlap before clicking **Reveal measurements** in Fold 1 and Fold 2. Use pre-exported sealed/revealed HTML handouts (#35) as the zero-server fallback if needed.

[Rehearsal guide](course-rehearsal.md) · [Expected scenario outcomes](../demo/scenarios/README.md#expected-results) · [Local setup](local-setup.md)

## 9. Verification, Reproducibility, and Scope Boundary

**On slide.** Verified baseline at `0f14a68` plus #37 presentation checks: `29` Python unit tests (including 4 stdlib `.pptx`/link checks), `26` Node.js domain tests, `14` offline Chromium Playwright E2E tests across all 7 workspace pages with zero external requests (`69` automated checks total), `43` bundled workspace files checked via `scripts/launch_workspace.py --check`, and green GitHub Actions CI on Ubuntu and Windows. Clarifies standard-library workspace vs pinned optional `requirements-research.txt` and unmerged prototype PR #8.

**Speaker notes.** Emphasize that every number, CSV, figure, and browser workflow is backed by automated offline verification rather than manual spreadsheets. Point to the five reproducible verification commands and clean scope separation from PR #8.

[Reproduce the results](course-report.md#reproduce-the-results) · [Local setup and checks](local-setup.md#verify-the-checkout)

## 10. Conclusions, Practical Limitations, and Team Contributions

**On slide.** Three conclusions (match evaluation metric to shortlist budget; report split and training-history sensitivity; keep workflows auditable offline). Practical limits: retrospective single substitutions only (50,630 multi-mutants excluded); repeated splits reuse the same panels; unquantified ESM-1v pretraining overlap; prospective wet-lab hit rates, time saved, or cost reductions require separate experimental evidence. Team contributions for Yusuf Duman, Ahmet Emir Coşkun, and İshak Bedir Yorgancı based on merged PRs.

**Speaker notes.** Close with clear, defensible conclusions and explicit practical limits. Invite audience questions on position leakage, cutoff tie-breaking, random expectation, and repeated-split sensitivity.

[Interpretation and limitations](course-report.md#interpretation-and-limitations) · [Team contributions](course-report.md#team-contributions)
