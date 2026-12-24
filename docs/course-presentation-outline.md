# MutantPilot presentation outline

Slide copy, visuals, and speaker notes for CENG461 Bioinformatics, Fall 2026, Group 16, synchronized with the editable deck [MutantPilot-CENG461-Presentation.pptx](MutantPilot-CENG461-Presentation.pptx), the exported [MutantPilot-CENG461-Presentation.pdf](MutantPilot-CENG461-Presentation.pdf), and the generator [scripts/build_course_presentation.py](../scripts/build_course_presentation.py). Every content slide (Slides 2–12) displays a consistent top-right progress trail (`Problem · Related work · Approach · Product · Results`) and slide number. Evidence links are frozen to verified `main` revision [`16c2399`](https://github.com/yusufduman78/mutantpilot/tree/16c23996352ad5e2e25380f96d51c0c5e7b55750). The [course report](../report/mutantpilot-report.md) supplies full methods and measurements, and the [rehearsal guide](course-rehearsal.md) supplies the live demo script.

## 1. MutantPilot: Protein Mutation Prioritization Under Fixed Budgets

**On slide.** CENG461 Bioinformatics · Fall 2026 · Group 16. Core question: when a lab can only test 25 protein mutations, does a better full-list ranking actually recover more bright variants? Authors: Yusuf Duman, Ahmet Emir Coşkun, and İshak Bedir Yorgancı. Scope anchors: `2,253` single substitutions, `2` GFP assays (Sarkisyan et al., *Nature*, 2016; Somermeyer et al., *eLife*, 2022), `25` fixed shortlist budget.

**Speaker notes.** Open with the central question and state clearly that MutantPilot is a retrospective evaluation of 2,253 measured single substitutions across two GFP fluorescence panels (1,084 avGFP and 1,169 cgreGFP). Introduce all three Group 16 authors. Off-slide provenance: verified `main` revision `16c2399`.

## 2. The Core Problem: Ranking Whole Lists vs. Picking 25

**Section:** `Problem`

**On slide.** One-sentence core problem: scoring models by whole-list rank correlation can hide poor top-25 shortlist recovery under fixed budgets. Three-stage first-principles pipeline: (1) **What goes in** — `1,084` avGFP single substitutions across `233` positions (`50,630` multi-mutants excluded), `1,169` cgreGFP across `234` positions, `2,253 / 2,253` matched to published ESM-1v; (2) **What needs resolving** — predict unseen positions without site leakage, cut to top 25, test whether higher Spearman yields more bright hits; (3) **What a useful output looks like** — shortlists beating random expectation (`2.560` avGFP; `2.566` cgreGFP), split/history sensitivity, and uncertainty signals. Each assay keeps its own fluorescence scale and trains only on its own held-in positions.

**Speaker notes.** Walk left to right through Input, Resolution, and Useful Output. Emphasize exact denominators (`1,084` avGFP at `233` positions after removing `50,630` multi-mutants from `51,714` rows; `1,169` cgreGFP at `234` positions; `2,253` total) and matched random expectations (`2.560` avGFP, `2.566` cgreGFP).

[Sarkisyan et al., Nature, 2016](https://doi.org/10.1038/nature17995) · [Somermeyer et al., eLife, 2022](https://doi.org/10.7554/eLife.75842) · [Data provenance](decisions/gfp-reporter-assay.md)

## 3. Related Work and Exact Project Scope

**Section:** `Related work`

**On slide.** Five verified foundational references: **Sarkisyan et al. (*Nature*, 2016)** (avGFP DMS fluorescence landscape), **Somermeyer et al. (*eLife*, 2022)** (cgreGFP landscape), **Meier et al. (NeurIPS, 2021)** (ESM-1v zero-shot protein language model), **Hsu et al. (*Nat. Biotechnol.*, 2022)** (combining evolutionary density with assay-labeled data), and **Notin et al. (NeurIPS, 2023)** (ProteinGym benchmark). Explicit project boundary cards contrasting **What MutantPilot Evaluates** (retrospective single-substitution ranking & top-25 bright-hit recovery across two GFP panels, sensitivity, and error spread) against **What MutantPilot Does NOT Claim** (cross-protein transfer: **Not run**; no wet-lab hit, time, or cost claims; `50,630` multi-mutants excluded).

**Speaker notes.** Full verified citations:
- Sarkisyan, K. S. et al. Local fitness landscape of the green fluorescent protein. *Nature* 533, 397–401 (2016). DOI: `10.1038/nature17995`.
- Somermeyer, L. G. et al. Heterogeneity of the GFP fitness landscape and data-driven protein design. *eLife* 11, e75842 (2022). DOI: `10.7554/eLife.75842`.
- Meier, J., Rao, R., Verkuil, R., Liu, J., Sercu, T. & Rives, A. Language models enable zero-shot prediction of the effects of mutations on protein function. *NeurIPS* (2021).
- Hsu, C., Nisonoff, H., Fannjiang, C. & Listgarten, J. Learning protein fitness models from evolutionary and assay-labeled data. *Nature Biotechnology* 40, 1114–1122 (2022). DOI: `10.1038/s41587-021-01146-5`.
- Notin, P. et al. ProteinGym: Large-Scale Benchmarks for Protein Fitness Prediction and Design. *NeurIPS* Datasets & Benchmarks (2023).

Highlight Hsu et al. (2022) as direct motivation for pairing simple assay-labeled baselines with evolutionary signals, and state the project's scope boundary clearly.

## 4. Evaluation Design: Held-Out Positions and Two Metrics

**Section:** `Approach`

**On slide.** Whole-position 5-fold cross-validation schematic (avGFP folds: 47/47/47/46/46 positions; 244/204/216/205/215 variants) preventing site leakage. Two side-by-side metric cards: **Weighted Spearman (ρ)** (full-fold ordering, average ranks for ties, weighted by fold size) vs. **Bright Hits @ 25** (top 10% brightest rounded up, 25 picks per fold, uniform tie-averaging, equal fold weight; random baseline `2.560` avGFP and `2.566` cgreGFP). Four-model comparison ladder: Training Means, Pair Mean + ESM-1v, Zero-Shot ESM-1v, and 67-Feature Sequence Models (RidgeCV, Gradient Boosting, Random Forest on avGFP).

**Speaker notes.** Explain why holding out whole protein positions prevents site-level leakage, contrast what each metric rewards, and introduce the four model families compared on identical splits.

[Methods and metric definitions](../report/mutantpilot-report.md#overall-ranking-and-fixed-budget-recovery)

## 5. Finished Product: Offline Classroom Workspace

**Section:** `Product`

**On slide.** Real screenshot of the redesigned workspace home ([`workspace.png`](images/ui-after/workspace.png)) paired with three workflow pillars: (1) **Inspect Data & Provenance** (`1,084` avGFP rows, `1,169` cgreGFP fold summaries, source checks), (2) **Run Sealed History Studies** (small vs. full training pools with hidden test measurements until reveal), and (3) **Explore Benchmarks & Disagreements** (Spearman vs. top-25 hits, split conflicts, standalone HTML handouts). Runs completely offline in a desktop browser via standard Python.

**Speaker notes.** Walk through the live product screenshot and guided 3-step presenter flow. Off-slide launch pointer: run `python3 scripts/launch_workspace.py` (Windows: `py -3 scripts/launch_workspace.py`) at 1280 px or wider, and validate bundled files with `--check`.

[Rehearsal guide](course-rehearsal.md) · [Local setup](local-setup.md)

## 6. Interactive Demo: Sealed History Studies and Live Benchmarks

**Section:** `Product`

**On slide.** Two side-by-side live offline workspace recordings: [`history-reveal.gif`](images/demo/history-reveal.gif) (static fallback [`history-reveal.png`](images/demo/history-reveal.png)) and [`benchmark-metrics.gif`](images/demo/benchmark-metrics.gif) (static fallback [`benchmark-metrics.png`](images/demo/benchmark-metrics.png)). Summary strips: prepared scenarios (`Fold 1 · 10 picks`: 84 vs. 840 train → `0 of 10` shared, `0` vs. `1` hit, random `1.02`; `Fold 2 · 25 picks`: 88 vs. 880 train → `3 of 25` shared, `2` vs. `3` hits, random `2.57`), sealed reveal before showing outcomes, and why single-fold ID tie-breaking differs from 5-fold uniform tie-averaging.

**Speaker notes.** Walk through both embedded recordings and note that standalone sealed or revealed HTML handouts serve as zero-server classroom backups.

[Expected scenario outcomes](../demo/scenarios/README.md#expected-results)

## 7. Held-Out Baselines: Assay Signals Beat Zero-Shot ESM-1v

**Section:** `Results`

**On slide.** Compact seed-42 avGFP comparison table (`n = 1,084`): Overall training mean (MAE `0.3757`), Amino-acid pair mean (MAE `0.3462`, **7.9% lower**, ρ `0.2228`, `3.110` hits), Published ESM-1v (ρ `0.0512`, `2.800` hits), RidgeCV (`0.2888` ρ), Gradient boosting (`0.2829` ρ), Random forest (`0.3174` ρ, `4.000` hits), Random (`2.560` hits). Callout noting local sequence-window ablation showed no consistent hit gain across 5 extra splits (mean `−0.12`; `0.00` on independent rerun). Embedded figure: [`gfp_rank_comparison.png`](../results/gfp_rank_comparison.png) (`589` vs. `494` closer to measured rank, `1` tie `N121S`).

**Speaker notes.** Emphasize both takeaways: the simple training-only pair mean beats overall mean and zero-shot ESM-1v, and 67-feature sequence models raise Spearman and bright hits further (RF `0.3174` / `4.000`). Note that the seed-42 local-context bump (`4.00` vs. `3.60`) did not hold across 5 additional splits (`−0.12` Windows, `0.00` macOS). Qualify ESM-1v's `0.0512` Spearman as specific to this single-substitution subset.

[avGFP baseline table (`16c2399`)](https://github.com/yusufduman78/mutantpilot/blob/16c23996352ad5e2e25380f96d51c0c5e7b55750/results/gfp_rank_plot_inputs.csv) · [Sequence-feature baseline](research/2026-12-06-gfp-sequence-feature-baseline.md) · [Ablation CSV (`16c2399`)](https://github.com/yusufduman78/mutantpilot/blob/16c23996352ad5e2e25380f96d51c0c5e7b55750/results/avgfp_context_ablation.csv)

## 8. Core Finding: Better Full-List Ranking Often Loses Bright Hits

**Section:** `Results`

**On slide.** Two KPI summary cards across 30 repeated 5-fold position splits (`Pair mean + ESM-1v` minus `Pair mean`, seed 42 kept separate): **avGFP (`n = 1,084`)** — Spearman up in `29/30` (median `+0.0084`), Hits @ 25 up in only `11/30` (median `−0.100`), **opposite directions in `18/30` (60%)** (`11/30` both up, `1/30` both down); **cgreGFP (`n = 1,169`)** — each metric up marginally in `22/30` (mean `+0.176` hits), **jointly `17/30` (57%) both up**, `10/30` (33%) opposite, `3/30` (10%) both down. Embedded figure: [`gfp_rank_vs_recovery.png`](../results/gfp_rank_vs_recovery.png), paired with key takeaways (marginal ≠ joint; why mid-list reordering diverges from top-25 picks; seed 42 separate; split-sensitivity scope).

**Speaker notes.** Walk through the paired-delta scatter plot and distinguish marginal (`22/30`) from joint (`17/30`) counts on cgreGFP carefully. Remind listeners that all 30 repeats reuse the same archived variants, measuring split sensitivity rather than independent assays.

[Two-assay results](../report/mutantpilot-report.md#overall-ranking-and-fixed-budget-recovery) · [Metric direction conflicts](research/2026-12-13-metric-direction-conflicts.md) · [Fold-level CSV (`16c2399`)](https://github.com/yusufduman78/mutantpilot/blob/16c23996352ad5e2e25380f96d51c0c5e7b55750/results/gfp_rank_vs_recovery.csv)

## 9. Inside the Tradeoff: Split Sensitivity and Fold 2 Inversion

**Section:** `Results`

**On slide.** Embedded four-panel sensitivity figure ([`gfp_archived_sensitivity.png`](../results/gfp_archived_sensitivity.png)) showing 30-split and 50-draw spreads (even in cgreGFP, central 50% intervals for split deltas cross zero), paired with the live **Model disagreements** recording ([`disagreement-fold2.gif`](images/demo/disagreement-fold2.gif); static fallback [`disagreement-fold2.png`](images/demo/disagreement-fold2.png)) and the Fold 2 (`n = 204`) case: Pair mean leads Spearman (`0.2389` vs. `0.0547`) and is closer on `117` vs. `87` variants, yet published ESM-1v recovers `5` bright hits vs. `3` (random `2.574`). Across all 5 folds: Pair mean closer on `589` vs. `494` variants (`1` tie: `N121S`).

**Speaker notes.** Connect the aggregate sensitivity quartiles to the concrete Fold 2 inversion so the audience sees exactly how higher full-fold Spearman can still yield fewer top-25 bright hits.

[Archived sensitivity note](research/gfp-archived-sensitivity.md) · [Model disagreements](../demo/disagreement.html)

## 10. Training-History Sensitivity Depends Strongly on the Assay

**Section:** `Results`

**On slide.** Embedded learning-curve comparison ([`gfp_training_size_comparison.png`](../results/gfp_training_size_comparison.png)) and compact table across 10%, 25%, 50% (50 draws each) and 100% (1 deterministic run) at budget 25. Highlight card for 25% coverage: avGFP averages `2.568` bright hits (virtually tied with `2.560` random; `24/50` draws above random), whereas cgreGFP averages `4.005` bright hits (`50/50` draws above `2.566` random, `+1.439` gain).

**Speaker notes.** Explain that both assays hold their original five test folds fixed and vary only which training measurements are available. Conclude that data-efficiency behavior is assay-dependent and must be evaluated per panel.

[Training-history comparison](../report/mutantpilot-report.md#repeat-on-cgregfp) · [avGFP CSV (`16c2399`)](https://github.com/yusufduman78/mutantpilot/blob/16c23996352ad5e2e25380f96d51c0c5e7b55750/results/avgfp_training_size.csv) · [cgreGFP CSV (`16c2399`)](https://github.com/yusufduman78/mutantpilot/blob/16c23996352ad5e2e25380f96d51c0c5e7b55750/results/cgregfp_training_size.csv)

## 11. Model Disagreement Flags Error — Within One Panel Only

**Section:** `Results`

**On slide.** Left: Pre-registered nested position holdout on avGFP (`n = 1,084`) comparing a constant median error against median regression on the spread of RidgeCV, Gradient Boosting, and Random Forest predictions — fold MAD drops across all 5 outer folds (`0.250 → 0.207`, `0.387 → 0.355`, `0.259 → 0.230`, `0.265 → 0.226`, `0.243 → 0.224`), pooled `0.279 → 0.246` (~12% lower, `5 / 5 wins`, closer for `608` records and further for `476`). Right: Side-by-side ProteinGym zero-shot ESM-1v Spearman (`0.103` avGFP, `0.064` cgreGFP across all `51,714` / `24,515` variants) vs. our single-substitution archive (`0.0512`, `0.0012`; not pooled), plus explicit boundary card: validated inside avGFP only; cross-protein transfer **Not run**; sequence models not evaluated on cgreGFP.

**Speaker notes.** Note the pre-registered rule (off-slide commit `34d3bf4`: lower pooled MAD and ≥ 4 of 5 folds), illustrate with variant A226D (fold 1: range `0.303`, spread estimate `0.281`, observed error `0.254`, constant `0.155`), and emphasize why ProteinGym all-variant Spearman and our single-substitution fold Spearman are shown side by side without pooling.

[Error study in the report](../report/mutantpilot-report.md#does-model-disagreement-predict-prediction-error) · [Generalization section](../report/mutantpilot-report.md#what-generalizes-and-what-was-not-tested)

## 12. Conclusions, Limitations, and Team Contributions

**Section:** `Results`

**On slide.** Three takeaways: match the evaluation metric to the screening budget (`18/30` avGFP and `10/30` cgreGFP split conflicts; `17/30` joint cgreGFP wins); report assay sensitivity across splits and training sizes (`50/50` vs. `24/50` at 25% history); use model disagreement to flag prediction risk inside avGFP (`0.279 → 0.246`, `5/5` folds). Three explicit limitations: single substitutions only (`50,630` multi-mutants excluded); no cross-protein transfer tested; no prospective wet-lab hit, time, or cost claims. Team contributions (Group 16): Yusuf Duman researched and prepared the experimental data, examined sequence features, and took part in model development and evaluation; Ahmet Emir Coşkun researched variant representation and prediction methods, and developed and compared models; İshak Bedir Yorgancı developed the ranking and evaluation methods and visualized the results; all three members took part in data selection, model experiments, and interpreting the results.

**Speaker notes.** Close with defensible takeaways, explicit practical limits, off-slide reproducibility summary (automated Python, Node.js, and Chromium checks at verified `main` revision `16c2399`), and Group 16 role attribution. Invite audience Q&A.

[Interpretation and limitations](../report/mutantpilot-report.md#interpretation-and-limitations) · [Team contributions](../report/mutantpilot-report.md#team-contributions)
