# MutantPilot presentation outline

Slide copy, figures, and speaker notes for CENG461 Bioinformatics, Fall 2026, Group 16, synchronized with the editable deck [MutantPilot-CENG461-Presentation.pptx](MutantPilot-CENG461-Presentation.pptx) and generator [scripts/build_course_presentation.py](../scripts/build_course_presentation.py). Evidence links are frozen to verified `main` revision [`16c2399`](https://github.com/yusufduman78/mutantpilot/tree/16c23996352ad5e2e25380f96d51c0c5e7b55750). The [course report](course-report.md) supplies the full methods and measurements, and the [rehearsal guide](course-rehearsal.md) supplies the step-by-step live demo.

## 1. MutantPilot: Machine Learning-Based Protein Mutation Effect Prediction and Candidate Prioritization

**On slide.** CENG461 Bioinformatics · Fall 2026 · Group 16. Yusuf Duman, Ahmet Emir Coşkun, and İshak Bedir Yorgancı. Retrospective evaluation of whole-list ranking versus fixed-budget candidate recovery across 2,253 measured single substitutions in two GFP reporter assays (avGFP and cgreGFP), frozen to verified `main` revision `16c2399` (`162` automated verification checks).

**Speaker notes.** Open with the central problem: when a team can only review a fixed shortlist of protein mutations, how should we evaluate prediction methods? State clearly that MutantPilot evaluates archived fluorescence measurements from two GFP assays (1,084 avGFP and 1,169 cgreGFP single substitutions) frozen to verified `main` revision `16c2399`. Introduce all three Group 16 authors.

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

[avGFP baseline table (`16c2399`)](https://github.com/yusufduman78/mutantpilot/blob/16c23996352ad5e2e25380f96d51c0c5e7b55750/results/gfp_rank_plot_inputs.csv) · [Sequence-feature baseline](research/2026-12-06-gfp-sequence-feature-baseline.md) · [Ablation CSV (`16c2399`)](https://github.com/yusufduman78/mutantpilot/blob/16c23996352ad5e2e25380f96d51c0c5e7b55750/results/avgfp_context_ablation.csv)

## 5. Whole-List Ranking vs. Fixed-Budget Recovery Across Both Assays

**On slide.** KPI strip and seed-42 comparison table for avGFP and cgreGFP plus embedded paired-delta figure ([`gfp_rank_vs_recovery.png`](../results/gfp_rank_vs_recovery.png)). Across 30 repeated five-fold position splits (`seeds 100–129`), adding an ESM-1v adjustment to the pair mean improved weighted Spearman in `29/30` avGFP splits and bright-hit recovery in `11/30` (jointly: `11/30` both improve, `1/30` both decline, `18/30` [60%] opposite directions, `0` unchanged; seed 42 separate: `+0.0164` Spearman, `−0.110` hits, opposite). In cgreGFP, each metric improved marginally in `22/30` splits (mean `+0.176` hits), while jointly `17/30` (57%) improved on both, `3/30` (10%) declined on both, and `10/30` (33%) moved in opposite directions (`0` unchanged; seed 42 separate: `+0.0041` Spearman, `0.000` hits tie). The **Do the two metrics agree?** panels in `demo/benchmark.html` (#55 / PR #59) display these joint counts offline. Embedded recording: [`benchmark-metrics.gif`](images/demo/benchmark-metrics.gif) switches the metric and assay, then opens the conflict panel (static fallback: [`benchmark-metrics.png`](images/demo/benchmark-metrics.png)).

**Speaker notes.** Walk through the paired-delta scatter plot. Each point is one 5-fold position split comparing Pair mean + ESM-1v adjustment against the unadjusted Pair mean. Distinguish marginal vs. joint counts carefully on cgreGFP: each metric improved on its own in 22 of 30 splits, yet both improved together in 17 of 30 (57%), with 10 of 30 (33%) opposite and 3 of 30 (10%) both declining (seed 42 kept separate as a `0.000` hits tie). On avGFP, 18 of 30 (60%) moved in opposite directions (11/30 both improve, 1/30 both decline). Remind the audience that these 30 splits reuse the same 1,084 and 1,169 archived variants, measuring split sensitivity rather than independent assays.

[Two-assay results](course-report.md#overall-ranking-and-fixed-budget-recovery) · [Metric direction conflicts](research/2026-12-13-metric-direction-conflicts.md) · [Fold-level CSV (`16c2399`)](https://github.com/yusufduman78/mutantpilot/blob/16c23996352ad5e2e25380f96d51c0c5e7b55750/results/gfp_rank_vs_recovery.csv)

## 6. Sensitivity Across Repeated Splits and Fold 2 Disagreements

**On slide.** Embedded four-panel sensitivity figure ([`gfp_archived_sensitivity.png`](../results/gfp_archived_sensitivity.png)), quartile summary table (`avGFP Δρ` median `+0.0084`, IQR `+0.0049` to `+0.0121`; `avGFP ΔHits@25` median `−0.100`, IQR `−0.400` to `+0.188`; `cgreGFP Δρ` median `+0.0009`, IQR `−0.0003` to `+0.0021`; `cgreGFP ΔHits@25` median `+0.200`, IQR `−0.033` to `+0.342`), and an embedded recording of `demo/disagreement.html` ([`disagreement-fold2.gif`](images/demo/disagreement-fold2.gif); static fallback [`disagreement-fold2.png`](images/demo/disagreement-fold2.png)) with the caption: in Fold 2 (`n = 204`) Pair mean leads on Spearman (`0.2389` vs `0.0547`) and is closer on `117` vs `87` records, yet ESM-1v recovers `5` bright hits vs `3`. The speaker notes carry the wider context: across all 5 avGFP folds, Pair mean is closer to measured rank on `589` variants vs `494` for ESM-1v and `1` tie (`N121S`), yet in Fold 2 (`n = 204`) Pair mean leads on Spearman (`0.2389` vs `0.0547`) while ESM-1v recovers `5.00` bright hits vs `3.00` for Pair mean.

**Speaker notes.** Pair the archived sensitivity quartiles (#33) with the Fold 2 disagreement showcase (#34). Highlight that even on cgreGFP where medians are positive, both central 50% intervals cross zero. Use Fold 2 to illustrate why whole-list correlation and top-25 recovery diverge.

[Archived sensitivity note](research/gfp-archived-sensitivity.md) · [Model disagreements](../demo/disagreement.html)

## 7. Training-History Sensitivity Differs Across the Two Assays

**On slide.** Embedded learning-curve figure ([`gfp_training_size_comparison.png`](../results/gfp_training_size_comparison.png)) and summary table across 10%, 25%, 50% (50 draws each, seeds 1000–1049) and 100% (1 run) at budget 25. At 25% training coverage, avGFP averages `2.568` bright hits (median `2.500`, `24/50` above `2.560` random), while cgreGFP averages `4.005` bright hits (median `3.835`, `50/50` above `2.566` random, `+1.439` over random).

**Speaker notes.** Explain that both assays keep their original five test folds fixed and vary only which training measurements are available. At 25% coverage, cgreGFP strongly beats random in every draw while avGFP sits near random—showing learning curves must be tested per assay.

[Training-history comparison](course-report.md#repeat-on-cgregfp) · [avGFP CSV (`16c2399`)](https://github.com/yusufduman78/mutantpilot/blob/16c23996352ad5e2e25380f96d51c0c5e7b55750/results/avgfp_training_size.csv) · [cgreGFP CSV (`16c2399`)](https://github.com/yusufduman78/mutantpilot/blob/16c23996352ad5e2e25380f96d51c0c5e7b55750/results/cgregfp_training_size.csv)

## 8. Does Model Disagreement Predict Prediction Error?

**On slide.** Question banner: when RidgeCV, gradient boosting, and the random forest disagree about a variant (range of the three predictions), is the forest likely to be further from the measurement, and does that beat one constant expected error? Fold table of mean absolute deviation from the observed error (lower is better): fold 1 (244 records) `0.250` → `0.207`, fold 2 (204) `0.387` → `0.355`, fold 3 (216) `0.259` → `0.230`, fold 4 (205) `0.265` → `0.226`, fold 5 (215) `0.243` → `0.224`; pooled (1,084) `0.279` → `0.246`, 5 wins, 0 ties, 0 losses. The rule was met, about 12% lower; the spread estimate was closer for 608 records and further for 476. Cards: rule written before the run (commit `34d3bf4`; at least 4 of 5 folds plus a lower pooled value; median regression on the range; no p-value) and nested position holdout. Amber limits: hypothesis chosen after viewing these records; inner models train on 3 folds, outer on 4.

**Speaker notes.** The constant is the median inner error; the spread estimate is a median regression on the range of the three predictions, fitted only on inner out-of-fold predictions for outer-training positions. Example: A226D has a range of `0.303` and a spread estimate of `0.281`; measured `3.517`, forest `3.263`, so the observed error is `0.254`, against a constant of `0.155`. This is one archival panel, not independent replication.

[Error study in the report](course-report.md#does-model-disagreement-predict-prediction-error) · [Research note](research/2026-12-13-avgfp-disagreement-error.md) · [Split results (`16c2399`)](https://github.com/yusufduman78/mutantpilot/blob/16c23996352ad5e2e25380f96d51c0c5e7b55750/results/avgfp_error_estimate_splits.json)

## 9. What Generalizes and What Was Not Tested

**On slide.** Validation table: ESM-1v adjustment of the pair mean (avGFP and cgreGFP; seed 42 + 30 splits), sequence-feature models vs. pair mean (avGFP; seed 42 only), local sequence context (avGFP; seed 42 + 5 splits), smaller training history (avGFP and cgreGFP; 50 draws × 3 fractions), fit on one GFP and rank the other (**Not run**). Side-by-side published zero-shot ESM-1v Spearman: ProteinGym `0.103` (avGFP) and `0.064` (cgreGFP) against this archive's `0.0512` and `0.0012`, not pooled because ProteinGym ranks all 51,714 / 24,515 records in one list, mostly multiple substitutions. Amber card: transfer of a fitted model to another protein is not shown.

**Speaker notes.** Every fitted comparison trains and tests on the same protein; cgreGFP repeats the protocol with separate fits. Sequence-feature models are not evaluated on cgreGFP, and RidgeCV / gradient boosting hit counts are not reported. Both sources agree only that zero-shot ESM-1v ranks these two assays weakly (Spearman below 0.11).

[Generalization section](course-report.md#what-generalizes-and-what-was-not-tested) · [Generalization evidence note](research/2026-12-13-generalization-evidence.md)

## 10. Offline Classroom Workspace and Live Demo Walkthrough

**On slide.** Four-step classroom route across the 7-page browser workspace (`scripts/launch_workspace.py` -> `http://127.0.0.1:8000/demo/workspace.html`, 56 bundled files verified via `--check`): (1) Dataset explorer with **Source evidence** (kept off-screen before predictions), (2) History study: open the fold 1 or fold 2 study, **Load scenario**, predict overlap, then **Reveal measurements** (`Fold 1 · 10 selections`: 84 vs 840, `0 of 10` shared, `0` vs `1` bright hit, random `1.02`; `Fold 2 · 25 selections`: 88 vs 880, `3 of 25` shared, `2` vs `3` bright hits, random `2.57`), (3) replay and Saved studies (stale-tab guard and **Save as copy**, PR #52), offline HTML export (#35), and Python study preview (PR #51), (4) Model benchmarks (**Do the two metrics agree?** and **Does this result generalize?**) and Model disagreements. Embedded recording: [`history-reveal.gif`](images/demo/history-reveal.gif) of the Fold 2 · 25 selections scenario (static fallback [`history-reveal.png`](images/demo/history-reveal.png)).

**Speaker notes.** Run the live walkthrough via `scripts/launch_workspace.py`; the layout is tested at 1280 px wide, so present from a laptop or projector at that width or wider. Check coverage in Dataset explorer off-screen before asking the class to predict. Compare overlap before clicking **Reveal measurements**. If the browser cannot be used, play the GIF or use the pre-exported sealed/revealed HTML handouts (#35).

[Rehearsal guide](course-rehearsal.md) · [Expected scenario outcomes](../demo/scenarios/README.md#expected-results) · [Local setup](local-setup.md)

## 11. Verification, Reproducibility, and Scope Boundary

**On slide.** Verified baseline at `16c2399`: `90` Python unit tests (data bundles, splits, error study, generalization, launcher and `.pptx` checks), `50` Node.js domain tests (`test_avgfp_study.cjs` 20, `test_disagreement.cjs` 6, `test_metric_conflict.cjs` 8, `test_generalization.cjs` 8, `test_explorer_sources.cjs` 8), `22` offline Chromium tests across all 7 pages at 1280 px with zero network calls (one runs only with `MUTANTPILOT_RESEARCH_PYTHON`), `162` automated checks in total, `56` bundled files checked via `scripts/launch_workspace.py --check`, and GitHub Actions CI on Ubuntu, Windows, and Chromium. Six verification commands, including `python scripts/evaluate_avgfp_error_estimate.py --check` (refits the nested study in about a minute and matches both result files within 1e-6). Clarifies the standard-library workspace vs. pinned optional `requirements-research.txt` and unmerged prototype PR #8.

**Speaker notes.** Emphasize that every number, CSV, figure, and browser workflow is backed by 162 automated offline checks rather than manual spreadsheets.

[Reproduce the results](course-report.md#reproduce-the-results) · [Local setup and checks](local-setup.md#verify-the-checkout)

## 12. Conclusions, Practical Limitations, and Team Contributions

**On slide.** Four conclusions: match the evaluation metric to the shortlist budget (metrics diverged in 18/30 avGFP and 10/30 cgreGFP splits, with 17/30 joint cgreGFP improvements); report split and training-history sensitivity; disagreement flags likely errors inside this panel (5/5 pre-registered avGFP folds, `0.279` → `0.246`; not tested on another protein); keep workflows auditable offline. Practical limits: retrospective single substitutions only (50,630 multi-mutants excluded); repeated splits reuse the same panels and no model was tested across proteins; unquantified ESM-1v pretraining overlap; prospective wet-lab hit rates, time saved, or cost reductions require separate experimental evidence. Team contributions by role: Yusuf Duman researched and prepared the experimental data, examined sequence features, and took part in model development and evaluation; Ahmet Emir Coşkun researched variant representation and prediction methods, and developed and compared models; İshak Bedir Yorgancı developed the ranking and evaluation methods and visualized the results. All three members took part in data selection, model experiments, and interpreting the results.

**Speaker notes.** Close with clear, defensible conclusions and explicit practical limits. Invite audience questions on position leakage, cutoff tie-breaking, random expectation, repeated-split sensitivity, and why the error study does not show transfer to another protein.

[Interpretation and limitations](course-report.md#interpretation-and-limitations) · [Team contributions](course-report.md#team-contributions)
