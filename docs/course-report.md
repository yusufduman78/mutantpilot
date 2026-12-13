# MutantPilot: Machine Learning-Based Protein Mutation Effect Prediction and Candidate Prioritization

CENG461 Bioinformatics · Fall 2026 · Group 16

Yusuf Duman, Ahmet Emir Coşkun, and İshak Bedir Yorgancı

Final English course report frozen against verified `main` revision [`16c2399`](https://github.com/yusufduman78/mutantpilot/tree/16c23996352ad5e2e25380f96d51c0c5e7b55750). [Editable presentation deck (.pptx)](MutantPilot-CENG461-Presentation.pptx) · [Presentation outline](course-presentation-outline.md) · [Rehearsal and verification guide](course-rehearsal.md) · [Local workspace setup](local-setup.md)

## Abstract

We evaluated retrospective mutation-effect prediction and fixed-budget candidate prioritization on 2,253 previously measured single substitutions across two green fluorescent protein (GFP) panels: 1,084 avGFP variants at 233 positions and 1,169 cgreGFP variants at 234 positions. Holding out whole sequence positions in five-fold cross-validation, we compared full-ranking agreement (weighted Spearman correlation) against fixed-budget recovery of the brightest 10% of held-out records at 25 selections per fold. On the original avGFP split, a training-only amino-acid pair mean reduced mean absolute error by 7.9% relative to the overall training mean and recovered 3.110 bright hits per fold versus 2.800 for published ESM-1v scores and 2.560 for uniform random selection; a sequence-feature random forest reached 0.3174 weighted Spearman and 4.000 bright hits per fold. Adding a linear ESM-1v adjustment to the pair mean improved weighted Spearman in 29 of 30 repeated avGFP position splits (median `+0.0084`) and fixed-budget recovery in only 11 of 30 (median `−0.100`; jointly 11/30 both improve, 1/30 both decline, 18/30 [60%] opposite directions, 0 unchanged; seed 42 separate: `+0.0164` Spearman, `−0.110` hits, opposite). In cgreGFP, weighted Spearman improved marginally in 22 of 30 splits and bright hits improved marginally in 22 of 30 (mean bright-hit gain `+0.176`), while jointly both metrics improved in 17 of 30 (57%), both declined in 3 of 30 (10%), and 10 of 30 (33%) moved in opposite directions (0 unchanged; seed 42 separate: `+0.0041` Spearman, `0.000` hits tie). Training-size sensitivity also diverged by assay: at 25% training coverage across 50 subset draws, avGFP averaged 2.568 bright hits (near its 2.560 random expectation) whereas cgreGFP averaged 4.005 (all 50 draws above its 2.566 expectation). Whole-list ranking and fixed-budget recovery answer different questions and can favor different methods. Within the avGFP panel, the spread of three sequence-feature model predictions estimated the random forest's absolute error better than a constant: in a pre-registered nested position holdout, the pooled mean absolute deviation fell from 0.279 to 0.246 and the spread estimate won in all five outer folds. This is validation inside one archival panel, not independent replication. No fitted model was tested on a second protein; published ProteinGym zero-shot ESM-1v Spearman values (0.103 avGFP, 0.064 cgreGFP) are reported beside this archive's values, not pooled with them. All findings are scoped to these two archived single-substitution panels and do not establish prospective laboratory gains without separate experimental evidence. [Accepted assay scope](decisions/gfp-reporter-assay.md) · [Fold-level results (`16c2399`)](https://github.com/yusufduman78/mutantpilot/blob/16c23996352ad5e2e25380f96d51c0c5e7b55750/results/gfp_rank_vs_recovery.csv) · [Archived sensitivity summary (`16c2399`)](https://github.com/yusufduman78/mutantpilot/blob/16c23996352ad5e2e25380f96d51c0c5e7b55750/results/gfp_archived_sensitivity.json) · [Metric direction conflicts](research/2026-12-13-metric-direction-conflicts.md) · [Disagreement-error study](research/2026-12-13-avgfp-disagreement-error.md) · [Generalization evidence](research/2026-12-13-generalization-evidence.md)

## Research question

1. **Held-out baseline accuracy and ranking:** On previously measured GFP single substitutions with whole positions held out, can simple training means based on the wild-type and replacement amino acids—or lightweight sequence-only models—predict fluorescence and order variants more accurately than an overall training mean and published zero-shot ESM-1v scores?
2. **Whole-list ranking versus fixed-budget recovery:** Does adjusting the amino-acid pair mean with ESM-1v improve recovery of the brightest measured variants when selection is limited to 25 candidates per test fold, and how consistently do full-list Spearman correlation and fixed-budget recovery agree across repeated splits in both avGFP and cgreGFP? [Benchmark protocol](https://github.com/yusufduman78/mutantpilot/issues/13)
3. **Feature context and training-history sensitivity:** How much do local sequence-window features and smaller historical training pools change fixed-budget bright-hit recovery? [Ablation protocol](https://github.com/yusufduman78/mutantpilot/issues/11) · [Learning-curve protocol](https://github.com/yusufduman78/mutantpilot/issues/10)
4. **Model disagreement as an error signal:** On avGFP, can the spread of three sequence-feature model predictions estimate how far a random forest prediction is from the measurement, better than one constant expected error? [Study protocol](https://github.com/yusufduman78/mutantpilot/issues/58)

## Data and method

We analyzed two published single-substitution fluorescence datasets, each evaluated on its own experimental score scale and joined one-to-one by curated `mutant` identifier to published `ESM1v_ensemble` zero-shot scores:

| Assay | Source and readout | Retained single substitutions | Held-out positions | ESM-1v match | Provenance |
| --- | --- | ---: | ---: | ---: | --- |
| avGFP (*Aequorea victoria*) | Sarkisyan et al. (*Nature*, 2016); ProteinGym v0.1 (`4a4a77b`) `DMS_score` (range 1.299–4.114, median 3.649) | 1,084 (excluded 50,630 multi-substitutions from 51,714 rows) | 233 | 1,084 / 1,084 | [Audit](research/2026-12-02-gfp-measured-baselines.md#measurement-preparation) · [Table (`16c2399`)](https://github.com/yusufduman78/mutantpilot/blob/16c23996352ad5e2e25380f96d51c0c5e7b55750/results/gfp_rank_plot_inputs.csv) |
| cgreGFP (*Clytia gregaria*) | Somermeyer et al. (*eLife*, 2022); ProteinNPT single-substitution `DMS_score` + ProteinGym v1.1 ESM-1v | 1,169 | 234 | 1,169 / 1,169 | [Audit](research/2026-12-03-cgregfp-second-assay.md) · [Folds (`16c2399`)](https://github.com/yusufduman78/mutantpilot/blob/16c23996352ad5e2e25380f96d51c0c5e7b55750/results/gfp_rank_vs_recovery.csv) |

Every retained record had a nonblank, unique `mutant` ID and a finite measured fluorescence score. The bundled offline [Dataset explorer](../demo/explorer.html) exposes all 1,084 avGFP rows and the five-fold coverage summaries for all 1,169 cgreGFP records. [Original avGFP experiment](https://doi.org/10.1038/nature17995) · [Pinned avGFP file](https://huggingface.co/datasets/OATML-Markslab/ProteinGym_v0.1/blob/4a4a77b/ProteinGym_substitutions/GFP_AEQVI_Sarkisyan_2016.csv) · [Original cgreGFP experiment](https://doi.org/10.7554/eLife.75842) · [Published score archive](https://github.com/OATML-Markslab/ProteinNPT#step-1-download-the-proteinnpt-data-files)

The explorer's **Source evidence** panel ([#53](https://github.com/yusufduman78/mutantpilot/issues/53)) labels each coverage check by how it is known. For avGFP, five checks are recomputed from the bundled rows (retained records, measured positions, one fold per position, an ESM-1v score for every record, and the documented score range), three are documented by the upstream source audit (source rows and multi-substitution exclusions, blank or duplicate IDs and missing scores, and the pinned SHA-256), and two are marked unavailable (barcode-level dispersion and ESM-1v pretraining overlap). For cgreGFP, which is bundled as fold summaries only, two checks are recomputed, three are documented upstream and two are unavailable. If a bundled value disagrees with its documentation, the page shows a warning above the folded panel. [Source evidence builder (`16c2399`)](https://github.com/yusufduman78/mutantpilot/blob/16c23996352ad5e2e25380f96d51c0c5e7b55750/scripts/build_explorer_sources.py)

To prevent position leakage, we sorted all measured positions, shuffled them with a fixed seed (`random.Random(42)` for the original split), and dealt whole positions into five folds. Every substitution at a held-out position remained out of that fold's training set. In avGFP, the five folds held out 47, 47, 47, 46, and 46 positions (244, 204, 216, 205, and 215 variants). Every variant received exactly one held-out prediction per split. We evaluated:

- **Training-mean baselines:** overall training mean, wild-type amino-acid mean, replacement amino-acid mean, and amino-acid pair mean (falling back to the wild-type mean, then overall training mean, when a pair is absent from training; 22 of 1,084 held-out avGFP variants used fallback). [Full baseline method](research/2026-12-02-gfp-measured-baselines.md)
- **ESM-1v adjustment of the pair mean:** within each training fold, measured fluorescence and ESM-1v scores were centered on their training amino-acid pair means and a single linear slope was fit between the centered values. Held-out predictions added the slope times the variant's ESM-1v deviation from its training pair mean, using the standard pair fallback for unseen pairs. [Adjustment note](research/avgfp-pair-mean-esm-adjustment.md)
- **Sequence-only supervised estimators (avGFP):** 67 features derived solely from the UniProt P42212 reference sequence and variant ID (substitution identity, BLOSUM62, Grantham distance, eight residue physicochemical scale deltas, sequence position, and an 11-residue local window) fit with RidgeCV, gradient boosting, and a 400-tree random forest (`min_samples_leaf=2`, `random_state=42`). [Sequence-feature baseline](research/2026-12-06-gfp-sequence-feature-baseline.md)

## Results

### Held-out avGFP baselines and sequence-feature models

On the original five-fold held-out-position split of avGFP (`n = 1,084`), grouping training observations by the amino-acid pair achieved the lowest mean absolute error among the four training-mean predictors—7.9% lower than the overall training mean and 2.23% lower than the best single-amino-acid mean:

| Predictor (held-out positions, avGFP `n = 1,084`) | Mean absolute error | Weighted Spearman | Mean bright hits at 25 | Evidence (`16c2399`) |
| --- | ---: | ---: | ---: | --- |
| Overall training mean | 0.375738 | — | — | [Baseline note](research/2026-12-02-gfp-measured-baselines.md) |
| Mean for the original amino acid | 0.364138 | — | — | [Baseline note](research/2026-12-02-gfp-measured-baselines.md) |
| Mean for the replacement amino acid | 0.354076 | — | — | [Baseline note](research/2026-12-02-gfp-measured-baselines.md) |
| Mean for the amino acid pair | **0.346192** | 0.2228 | 3.110 | [`gfp_rank_plot_inputs.csv`](https://github.com/yusufduman78/mutantpilot/blob/16c23996352ad5e2e25380f96d51c0c5e7b55750/results/gfp_rank_plot_inputs.csv) |
| Published ESM-1v ensemble | — | 0.0512 | 2.800 | [`gfp_rank_plot_inputs.csv`](https://github.com/yusufduman78/mutantpilot/blob/16c23996352ad5e2e25380f96d51c0c5e7b55750/results/gfp_rank_plot_inputs.csv) |
| RidgeCV (67 sequence features) | — | 0.2888 | — *(not in ablation table)* | [`gfp_sequence_feature_predictions.csv`](https://github.com/yusufduman78/mutantpilot/blob/16c23996352ad5e2e25380f96d51c0c5e7b55750/results/gfp_sequence_feature_predictions.csv) |
| Gradient boosting (67 sequence features) | — | 0.2829 | — *(not in ablation table)* | [`gfp_sequence_feature_predictions.csv`](https://github.com/yusufduman78/mutantpilot/blob/16c23996352ad5e2e25380f96d51c0c5e7b55750/results/gfp_sequence_feature_predictions.csv) |
| Random forest (67 sequence features) | — | **0.3174** | **4.000** | [`avgfp_context_ablation.csv`](https://github.com/yusufduman78/mutantpilot/blob/16c23996352ad5e2e25380f96d51c0c5e7b55750/results/avgfp_context_ablation.csv) |
| Uniform random expectation | — | — | 2.560 | [`gfp_rank_vs_recovery.csv`](https://github.com/yusufduman78/mutantpilot/blob/16c23996352ad5e2e25380f96d51c0c5e7b55750/results/gfp_rank_vs_recovery.csv) |

The interactive [Model benchmarks](../demo/benchmark.html) view compares these archived models across weighted Spearman and bright-hit recovery. Because the sequence-feature baseline note recorded fixed-budget hit counts only for the random forest ablation, RidgeCV and gradient boosting appear as **Not reported** in the benchmark hit view while remaining inspectable from their archived per-variant predictions in [Model disagreements](../demo/disagreement.html).

### Per-variant rank errors and shortlist disagreements

Measuring the absolute gap between predicted and experimental within-fold rank percentiles (0–100 scale, average ranks for ties), the pair mean placed **589 of 1,084** avGFP variants (54.3%) closer to their measured rank than published ESM-1v, ESM-1v was closer for **494** (45.6%), and **1** variant (`N121S`) tied. Average rank-percentile gaps were 28.48 for the pair mean and 32.25 for ESM-1v. In cgreGFP (`n = 1,169`), the pair mean was closer on **692** variants (59.2%), ESM-1v on **473**, and **4** tied, with mean gaps of 24.31 versus 33.06 percentile points. [Rank comparison figure](../results/gfp_rank_comparison.png) · [Two-assay rank-gap figure](../results/gfp_assay_rank_gaps.png)

Examining individual folds in the [Model disagreements](../demo/disagreement.html) explainer (Issue [#34](https://github.com/yusufduman78/mutantpilot/issues/34)) shows concretely how stronger overall ranking can still lose on a fixed shortlist: in **avGFP Fold 2 (`n = 204`)**, the pair mean achieved higher within-fold rank correlation (`0.2389` vs `0.0547` for published ESM-1v) and was closer to measured rank on 117 of 204 variants (versus 87 for ESM-1v), yet published ESM-1v recovered **5.00 bright hits** in the top 25 selections compared with **3.00** for the pair mean (random expectation `2.574`). Across all five avGFP folds, per-fold bright hits at budget 25 were `[4.00, 3.00, 1.80, 4.50, 2.25]` (total `15.550`, mean `3.110`) for the pair mean and `[2.00, 5.00, 2.00, 2.00, 3.00]` (total `14.000`, mean `2.800`) for ESM-1v. [Disagreement data generator (`16c2399`)](https://github.com/yusufduman78/mutantpilot/blob/16c23996352ad5e2e25380f96d51c0c5e7b55750/scripts/build_disagreement_data.py)

## Overall ranking and fixed-budget recovery

We repeated the pair-mean versus ESM-1v-adjusted comparison on 1,169 cgreGFP single substitutions at 234 positions alongside the 1,084 avGFP variants. A bright hit belongs to the brightest 10% of the held-out test fold, with the bright-group size rounded up (`ceil(n / 10)`). The benchmark averages over uniform tie-breaking at both the measured brightness cutoff and the prediction cutoff. A uniform random shortlist at budget 25 has expected hits equal to `25 × bright_slots / fold_size`. We weight Spearman correlations by the number of test variants per fold and give all five folds equal weight for mean bright-hit counts. [cgreGFP provenance](research/2026-12-03-cgregfp-second-assay.md) · [Original adjustment](research/avgfp-pair-mean-esm-adjustment.md)

| Assay | Method | Weighted Spearman (seed 42) | Mean bright hits at 25 (seed 42) |
| --- | --- | ---: | ---: |
| avGFP (`n = 1,084`) | Pair mean | 0.2228 | 3.110 |
| avGFP (`n = 1,084`) | Pair mean + ESM-1v | 0.2392 | 3.000 |
| avGFP (`n = 1,084`) | Published ESM-1v | 0.0512 | 2.800 |
| avGFP (`n = 1,084`) | Random expectation | — | 2.560 |
| cgreGFP (`n = 1,169`) | Pair mean | 0.3969 | 3.800 |
| cgreGFP (`n = 1,169`) | Pair mean + ESM-1v | 0.4010 | 3.800 |
| cgreGFP (`n = 1,169`) | Published ESM-1v | 0.0012 | 3.200 |
| cgreGFP (`n = 1,169`) | Random expectation | — | 2.566 |

To quantify sensitivity to how positions are partitioned into folds, we repeated the paired comparison across 30 additional reshuffled five-fold position splits (`seeds 100–129`; 310 total fold-level rows including `seed 42`). Both fitted methods trained and tested on identical folds in every seed. The archived sensitivity summary (Issue [#33](https://github.com/yusufduman78/mutantpilot/issues/33)) reports original split 42 separately from the 30 repeat medians, interquartile ranges (central 50%, Q1–Q3), and full observed ranges:

| Assay | Metric (adjusted minus pair mean) | Original split (seed 42) | Repeat mean (`n = 30`) | Repeat median | Central 50% (Q1 to Q3) | Observed range | Improved / tied / declined |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| avGFP | Weighted Spearman | +0.0164 | +0.0092 | +0.0084 | +0.0049 to +0.0121 | −0.0022 to +0.0220 | 29 / 0 / 1 |
| avGFP | Mean bright hits at 25 | −0.110 | −0.107 | −0.100 | −0.400 to +0.188 | −0.800 to +0.800 | 11 / 0 / 19 |
| cgreGFP | Weighted Spearman | +0.0041 | +0.0006 | +0.0009 | −0.0003 to +0.0021 | −0.0077 to +0.0046 | 22 / 0 / 8 |
| cgreGFP | Mean bright hits at 25 | 0.000 | +0.176 | +0.200 | −0.033 to +0.342 | −0.480 to +0.633 | 22 / 0 / 8 |

Those per-row counts are **marginal** (each metric counted on its own) and cannot be read as joint counts. Cross-tabulating both metric signs simultaneously across the 30 repeated splits (`seeds 100–129`; Issue [#55](https://github.com/yusufduman78/mutantpilot/issues/55), [PR #59](https://github.com/yusufduman78/mutantpilot/pull/59)) shows how often the two metrics agree or conflict:

| Joint direction outcome across 30 repeated splits (`seeds 100–129`) | avGFP (`n = 1,084`) | cgreGFP (`n = 1,169`) |
| --- | ---: | ---: |
| Both metrics improve | 11 (37%) | 17 (57%) |
| Both metrics decline | 1 (3%) | 3 (10%) |
| Opposite directions | **18 (60%)** | **10 (33%)** |
| At least one metric unchanged | 0 | 0 |

On cgreGFP, weighted Spearman improved marginally in 22 of 30 splits and bright hits improved marginally in 22 of 30, while **both improved together in 17 of 30 (57%)**, both declined in 3 of 30 (10%), and 10 of 30 (33%) moved in opposite directions; both repeat medians were positive, yet both central 50% intervals crossed zero. On avGFP, the two metrics moved in **opposite directions in 18 of 30 repeats (60%)** (11/30 both improve, 1/30 both decline). The original split (`seed 42`) is reported separately from the 30 repeats: avGFP showed opposite directions (`+0.0164` Spearman, `−0.110` hits), while cgreGFP had a tie on hits (`+0.0041` Spearman, `0.000` hits). [Metric direction-conflicts note](research/2026-12-13-metric-direction-conflicts.md)

![Changes in Spearman correlation and mean bright hits across position splits. Positive rank changes often accompany negative hit changes in avGFP.](../results/gfp_rank_vs_recovery.png)

![Four-panel sensitivity summary across 30 repeated position splits and 50 training-subset draws for avGFP and cgreGFP.](../results/gfp_archived_sensitivity.png)

Each point in the paired-delta plot represents one five-fold split, with positive values favoring the ESM-1v-adjusted pair mean. All 30 repeats reuse the same archival panels, so these counts and intervals describe empirical split sensitivity rather than independent experimental replicates. [Fold-level results (`16c2399`)](https://github.com/yusufduman78/mutantpilot/blob/16c23996352ad5e2e25380f96d51c0c5e7b55750/results/gfp_rank_vs_recovery.csv) · [Sensitivity note](research/gfp-archived-sensitivity.md) · [Metric direction-conflicts note](research/2026-12-13-metric-direction-conflicts.md) · [Sensitivity JSON (`16c2399`)](https://github.com/yusufduman78/mutantpilot/blob/16c23996352ad5e2e25380f96d51c0c5e7b55750/results/gfp_archived_sensitivity.json)

## What local sequence context adds on avGFP

We compared the 67-feature random forest against the same forest after removing its five local-context features (mean hydropathy, volume, and flexibility, plus glycine and charged-residue fractions within five residues of the mutation). The remaining 62 features describe the substitution and its sequence position. Both forests used 400 trees, a minimum of two samples per leaf, and `random_state=42`, refit with no hyperparameter tuning on the original split (`seed 42`) and five additional position splits (`seeds 100–104`). [Sequence-feature baseline](research/2026-12-06-gfp-sequence-feature-baseline.md) · [Ablation protocol](https://github.com/yusufduman78/mutantpilot/issues/11) · [Fold-level ablation CSV (`16c2399`)](https://github.com/yusufduman78/mutantpilot/blob/16c23996352ad5e2e25380f96d51c0c5e7b55750/results/avgfp_context_ablation.csv)

The table and checked-in CSV record the Windows x64 run (`Python 3.13.9`, `numpy 2.5.3`, `pandas 3.0.5`, `scipy 1.18.1`, `scikit-learn 1.9.1`):

| Method | Original split, mean hits at 25 | Original split, weighted Spearman | Five additional splits, mean hits at 25 |
| --- | ---: | ---: | ---: |
| Pair mean | 3.11 | 0.2228 | 3.86 |
| Forest without local context | 3.60 | 0.3351 | 4.32 |
| Forest with local context | 4.00 | 0.3174 | 4.20 |
| Random expectation | 2.56 | — | 2.55 |

Adding local sequence context recovered `+0.40` more bright hits per fold on the original split (`4.00` vs `3.60`), while lowering weighted Spearman slightly (`0.3174` vs `0.3351`). Across the five additional splits, the paired change ranged from `−1.20` to `+1.00` hits per fold and averaged `−0.12`. Both forests exceeded the pair mean on weighted Spearman across all six splits and exceeded the pair mean on bright hits in four of six splits.

A teammate independently reran all 30 fold evaluations on macOS arm64 (`Python 3.13.13`, same pinned packages). The original split again produced `3.60` hits without context and `4.00` with context. Across the five additional splits, the mean paired change was `0.00` hits on macOS (`−0.12` on Windows), with identical ranges (`−1.20` to `+1.00`); three individual fold-level forest counts differed by one hit while all cohorts, brightness cutoffs, pair-mean scores, and random expectations matched exactly. Neither platform showed a consistent recovery gain from adding the five local-window features. [Independent reproduction review](https://github.com/yusufduman78/mutantpilot/pull/15#pullrequestreview-6210554282)

## Recovery with fewer training measurements

Keeping the original five avGFP held-out test folds fixed, we varied only the fraction of training measurements available to the pair mean. For 50 seeds (`1000–1049`), we sorted eligible training records by variant ID, shuffled each fold's training pool with `random.Random(5 * seed + fold)`, and took nested prefixes of 10%, 25%, and 50% (rounded down). Full training (100%) has one deterministic evaluation and reproduced the archived fold predictions exactly. [Learning-curve protocol](https://github.com/yusufduman78/mutantpilot/issues/10) · [755 avGFP fold rows (`16c2399`)](https://github.com/yusufduman78/mutantpilot/blob/16c23996352ad5e2e25380f96d51c0c5e7b55750/results/avgfp_training_size.csv)

| Training data used | Trials | Mean bright hits at 25 | Median (Q1 to Q3) | Trial SD | Observed range |
| --- | ---: | ---: | ---: | ---: | ---: |
| 10% | 50 | 2.416 | 2.216 (1.952 to 2.782) | 0.672 | 0.994–3.985 |
| 25% | 50 | 2.568 | 2.500 (2.140 to 2.975) | 0.640 | 1.400–4.247 |
| 50% | 50 | 2.757 | 2.767 (2.317 to 3.225) | 0.637 | 1.517–4.000 |
| 100% | 1 | 3.110 | 3.110 (single run) | — | — |

At 25% training coverage, avGFP mean recovery (`2.568`, median `2.500`) sat close to the matched random expectation (`2.560`), with 24 of 50 draws above random. Full training recovered `0.550` more bright hits per fold than random. At every partial training fraction, observed ranges spanned the random expectation, showing strong sensitivity to which measurements were observed under these five fixed folds. [avGFP learning curve](../results/avgfp_training_size.png)

### Repeat on cgreGFP

Applying the identical four training fractions and 50 seeds to cgreGFP (preserving its original five held-out-position folds, each assay defining its own top-10% brightness cutoff) produced a markedly different learning curve. Both 100% runs matched the previously archived full-data scores. [755 cgreGFP fold rows (`16c2399`)](https://github.com/yusufduman78/mutantpilot/blob/16c23996352ad5e2e25380f96d51c0c5e7b55750/results/cgregfp_training_size.csv) · [Comparison protocol](https://github.com/yusufduman78/mutantpilot/issues/18)

| Training data used | avGFP mean hits (median) | avGFP draws beating random (`2.560`) | cgreGFP mean hits (median) | cgreGFP draws beating random (`2.566`) |
| --- | ---: | ---: | ---: | ---: |
| 10% | 2.416 (2.216) | 19 / 50 | 3.803 (3.779) | 46 / 50 |
| 25% | 2.568 (2.500) | 24 / 50 | 4.005 (3.835) | 50 / 50 |
| 50% | 2.757 (2.767) | 28 / 50 | 4.037 (4.000) | 50 / 50 |
| 100% | 3.110 (3.110) | 1 / 1 | 3.800 (3.800) | 1 / 1 |

![At 25% training size, cgreGFP’s mean recovery is above its random expectation while avGFP’s is close to random. Vertical lines show the range across the recorded training draws.](../results/gfp_training_size_comparison.png)

At 25% training coverage, cgreGFP exceeded its random expectation by `1.439` bright hits per fold (mean `4.005`, median `3.835`, range `2.567–6.340`, 50/50 draws above `2.566`), whereas avGFP exceeded random by only `0.008` hits per fold (`24/50` draws above `2.560`). In cgreGFP, mean recovery edged up at 50% (`4.037`) and settled to `3.800` at 100%. These two panels demonstrate that learning-curve behavior is assay-dependent and must be tested separately per panel.

## Does model disagreement predict prediction error?

When the three sequence-feature models disagree about a variant, is the random forest's prediction for that variant likely to be further from the measurement? In the archived avGFP predictions, the answer looked like yes: splitting each fold at its median spread (the range of the RidgeCV, gradient boosting and random forest predictions, ties in the lower group), the 543 lower-spread records had a mean absolute forest error of 0.206 and the 541 higher-spread records 0.482, with the same direction in all five folds. Because that pattern was found by inspecting these records, we tested it as a new, pre-registered question ([#58](https://github.com/yusufduman78/mutantpilot/issues/58)).

**Pre-registered rule.** Before the evaluation was run, the metric, estimators and success rule were committed as commit [`34d3bf4`](https://github.com/yusufduman78/mutantpilot/commit/34d3bf4) and were not changed afterwards. Two estimators of each record's absolute random forest error were compared:

- **Constant:** the median absolute error of the calibration records.
- **Spread estimate:** a median (quantile 0.5) regression of absolute error on the prediction range, `QuantileRegressor(quantile=0.5, alpha=0, solver="highs")`.

For each outer position holdout, both estimators were fitted only on inner out-of-fold predictions for the outer-training positions: the three models were refitted on three of the four training folds and scored on the fourth, so no outer-test position entered any fit or calibration step. The estimators were then applied to the archived outer-test predictions. The metric was the mean absolute deviation between estimated and observed absolute error, one score per record. Success required a lower pooled deviation **and** wins in at least 4 of 5 outer folds; no p-value was computed.

| Outer fold | Held-out records | Constant | Spread estimate | Outcome |
| --- | ---: | ---: | ---: | --- |
| 1 | 244 | 0.250 | 0.207 | win |
| 2 | 204 | 0.387 | 0.355 | win |
| 3 | 216 | 0.259 | 0.230 | win |
| 4 | 205 | 0.265 | 0.226 | win |
| 5 | 215 | 0.243 | 0.224 | win |
| **Pooled** | **1,084** | **0.279** | **0.246** | **5 wins, 0 ties, 0 losses** |

The rule was met: the pooled deviation fell by 0.033 `DMS_score` units (about 12%). The gain is an average, not a per-record guarantee: the spread estimate was closer than the constant for 608 records and further for 476. Using the standard deviation of the three predictions instead of the range gave the same pooled values to three decimals and also won in all five folds; it was a supplementary analysis, not part of the decision. For example, the three models' predictions for A226D (fold 1) span 0.303 units; the fold 1 line turns this into an estimated absolute error of 0.281, read as a median: about half of records with this much disagreement miss by more. The forest predicted 3.517, the measurement was 3.263, an error of 0.254, while the constant estimated 0.155 for every record in the fold.

Three limits apply. This is validation within one archival panel, and the hypothesis was chosen after looking at these same records, so it is not independent replication. Inner models train on three folds while the archived outer-test models trained on four; in four of five outer folds the calibration records had a larger mean range and a larger mean forest error than the outer-test records. The inner refits depend on the pinned package versions recorded with the results. [Research note](research/2026-12-13-avgfp-disagreement-error.md) · [Per-record results (`16c2399`)](https://github.com/yusufduman78/mutantpilot/blob/16c23996352ad5e2e25380f96d51c0c5e7b55750/results/avgfp_error_estimate.csv) · [Splits and fitted values (`16c2399`)](https://github.com/yusufduman78/mutantpilot/blob/16c23996352ad5e2e25380f96d51c0c5e7b55750/results/avgfp_error_estimate_splits.json)

## What generalizes and what was not tested

Every fitted comparison in this report trains and tests on the same protein ([#54](https://github.com/yusufduman78/mutantpilot/issues/54)). The cgreGFP study repeats the avGFP protocol with separate fits, so it is a second within-panel study, not a transfer test. The archive contains no cross-protein fit, and no claim that a fitted model transfers to another GFP is made.

| Question | Assays | Repeats on the same records |
| --- | --- | --- |
| Does the ESM-1v adjustment help the pair mean? | avGFP; cgreGFP | Seed 42 + 30 reshuffled splits each |
| Do sequence-feature models rank avGFP better than the pair mean? | avGFP | Seed 42 only |
| Does local sequence context help the random forest? | avGFP | Seed 42 + 5 reshuffled splits |
| How much does a smaller training history cost? | avGFP; cgreGFP | 50 draws at each of 10%, 25% and 50% |
| Does a model fitted on one GFP rank the other? | — | **Not run** |

The sequence-feature models were fitted on avGFP only, so they are **not evaluated** on cgreGFP. RidgeCV and gradient boosting bright-hit counts are **not reported**, because no aggregate table records them.

For an outside reference, ProteinGym ([Notin et al., 2023](https://papers.nips.cc/paper_files/paper/2023/hash/cac723e5ff29f65e3fcbb0739ae91bee-Abstract-Datasets_and_Benchmarks.html)) publishes a zero-shot ESM-1v (ensemble) Spearman of **0.103** for avGFP and **0.064** for cgreGFP (repository commit `144fe22`), beside this archive's **0.0512** and **0.0012**. The values are not pooled or subtracted. ProteinGym ranks every record in one list (51,714 avGFP and 24,515 cgreGFP records, mostly multiple substitutions), whereas this archive ranks single substitutions only, within held-out folds weighted by size. Both sources agree on the single-substitution counts (1,084 and 1,169), and in both the zero-shot ESM-1v Spearman on these two assays is below 0.11. [Generalization note](research/2026-12-13-generalization-evidence.md) · [Published values (`16c2399`)](https://github.com/yusufduman78/mutantpilot/blob/16c23996352ad5e2e25380f96d51c0c5e7b55750/results/proteingym_gfp_published_scores.csv) · [Coverage tables in Model benchmarks](../demo/benchmark.html)

## Interpretation and limitations

- **Metric alignment matters for fixed shortlists:** Under a 25-variant selection budget, the ESM-1v adjustment helped overall Spearman correlation almost everywhere in avGFP (`29/30` splits) while reducing mean bright-hit recovery (`11/30` improved, median `−0.100`). Evaluating fixed-budget recovery directly—rather than inferring shortlist quality from whole-list rank correlation—is essential when downstream screening is capped.
- **Empirical sensitivity versus independent replication:** The two established panels comprise 1,084 avGFP and 1,169 cgreGFP single substitutions. Both the 30 repeated position splits and the 50 partial-history draws reuse these same archival observations (and the 50 partial-history draws share fixed test folds). Reported spreads, quartiles, and win counts therefore measure empirical split and training-subset sensitivity within these two datasets rather than independent statistical replication across new proteins.
- **Within-assay training scope and single-substitution boundary:** All fitted models (pair mean, ESM-1v adjustment, and sequence-feature estimators) learn from fluorescence measurements of the same assay on which they are evaluated. The 50,630 multi-substitution records in Sarkisyan avGFP are out of scope; combinatorial epistasis is not evaluated.
- **Unquantified pretraining overlap and measurement noise:** Potential overlap between published ESM-1v pretraining corpora and GFP family sequences was not quantified. Both curated ProteinGym/ProteinNPT tables provide one aggregate fluorescence point estimate per genotype without propagating barcode-level experimental variance.
- **Error estimates are validated inside the panel only:** The disagreement-based error estimate passed its pre-registered rule on avGFP, but the hypothesis came from the same records, and the estimate was not tested on another assay or protein.
- **No cross-protein test:** No fitted model was trained on one GFP and evaluated on the other, so transfer between proteins is untested.
- **Practical limits on laboratory claims:** Every benchmark and interactive replay in MutantPilot is retrospective on archived measurements. Any claim regarding prospective experimental hit rates, wet-lab screening time saved, or reduced reagent cost requires separate prospective laboratory validation under a pre-specified assay protocol.

## Interactive classroom workspace and software deliverables

All classroom software deliverables are merged on `main` (`16c2399`), run completely offline with zero external network calls, and use the same verified avGFP and cgreGFP artifacts documented above. [Architecture decision](decisions/local-study-workspace.md) · [Local setup and checks](local-setup.md) · [Workspace guide](../demo/README.md)

The interface was redesigned for presenting on a laptop or projector ([PR #64](https://github.com/yusufduman78/mutantpilot/pull/64)). Each page opens with its main finding or action, secondary material is folded into expandable sections, and the navigation groups the seven pages under five headings: Home, Studies, Data, Results and Reference. The layout targets desktop screens: the Chromium suite checks every page at 1280 px with all folded sections opened, without horizontal overflow or console errors. Phone widths are not supported; at 390 px, four pages are wider than the screen.

- **One-command local launcher ([#36](https://github.com/yusufduman78/mutantpilot/issues/36)):** `scripts/launch_workspace.py` serves the bundled workspace on `127.0.0.1` using only the Python standard library, redirects `/` and `/demo/` to `demo/workspace.html`, and validates all 56 bundled workspace files via `--check`.
- **Seven-page presenter workspace ([#29](https://github.com/yusufduman78/mutantpilot/issues/29), [#30](https://github.com/yusufduman78/mutantpilot/issues/30), [#31](https://github.com/yusufduman78/mutantpilot/issues/31)):**
  1. [Workspace home](../demo/workspace.html) — a three-step classroom route (Dataset explorer, Prepared studies with **Open fold 1 study** and **Open fold 2 study**, and Review the results), plus a folded **Advanced** section with **Open a generated Python study** ([PR #51](https://github.com/yusufduman78/mutantpilot/pull/51), `demo/report-preview.js`), which validates and renders standalone HTML studies inside an isolated Shadow DOM preview.
  2. [Dataset explorer](../demo/explorer.html) ([#32](https://github.com/yusufduman78/mutantpilot/issues/32), [#53](https://github.com/yusufduman78/mutantpilot/issues/53)) — filters 1,084 avGFP rows across 233 positions, summarizes 1,169 cgreGFP records across 234 positions, and folds the labelled **Source evidence** checks described above (kept off-screen before class predictions because it shows archived avGFP outcomes).
  3. [History study](../demo/history.html) — compares two historical CSV training pools side by side on the same held-out fold. Choose a prepared scenario, click **Load scenario**, then **Reveal measurements** (`Fold 1 · 10 selections`: 84 vs 840 training rows, 0/10 shared, 0 vs 1 bright hit, random `1.02`; `Fold 2 · 25 selections`: 88 vs 880 training rows, 3/25 shared, 2 vs 3 bright hits, random `2.57`). Own CSV uploads sit in the folded **Use your own CSV** section. [Prepared scenarios](../demo/scenarios/README.md)
  4. [Selection replay](../demo/index.html) — builds single-fold shortlists with sealed/revealed states, JSON save/open round trips, and the embedded five-fold **Reference benchmark** chart.
  5. [Saved studies](../demo/library.html) — persists named browser studies across restarts, supports JSON import/export and same-fold/budget revealed comparison, and guards against stale browser tab overwrites via `navigator.locks` plus an `updatedAt` revision check with **Save as copy** ([PR #52](https://github.com/yusufduman78/mutantpilot/pull/52), `demo/study-library.js`).
  6. [Model benchmarks](../demo/benchmark.html) ([#26](https://github.com/yusufduman78/mutantpilot/pull/26), [#55](https://github.com/yusufduman78/mutantpilot/issues/55) / [PR #59](https://github.com/yusufduman78/mutantpilot/pull/59), [#54](https://github.com/yusufduman78/mutantpilot/issues/54)) — switches between weighted Spearman and mean bright hits at 25 selections across both assays, then offers two folded sections: **Do the two metrics agree?** (joint vs. marginal counts across 30 repeated splits, seed 42 kept separate) and **Does this result generalize?** (the coverage, validation-unit and published-comparison tables summarized above).
  7. [Model disagreements](../demo/disagreement.html) ([#34](https://github.com/yusufduman78/mutantpilot/issues/34)) — reproduces the 589 / 494 / 1 (`N121S`) rank-error breakdown and opens with **Try fold 2**, whose **Compare fold 2 shortlists** button loads the Fold 2 inversion.

The four recordings below were captured from the bundled pages with `scripts/record_demo_gifs.cjs` (offline Chromium, 1280 × 720 viewport, scaled to 960 px). Each image shows the final state of its recording; the link opens the animation.

| Flow | Final state | Animation |
| --- | --- | --- |
| History study: load **Fold 2 · 25 selections** and reveal (3 of 25 shared; 2.00 vs 3.00 bright hits; random 2.57) | ![History study after revealing the Fold 2 scenario](images/demo/history-reveal.png) | [history-reveal.gif](images/demo/history-reveal.gif) |
| Model disagreements: **Compare fold 2 shortlists** (Spearman 0.2389 vs 0.0547; bright hits 3.000 vs 5.000) | ![Fold 2 comparison of Pair mean and published ESM-1v](images/demo/disagreement-fold2.png) | [disagreement-fold2.gif](images/demo/disagreement-fold2.gif) |
| Model benchmarks: both metrics on both assays, then **Do the two metrics agree?** | ![Model benchmarks on cgreGFP with the metric conflict section open](images/demo/benchmark-metrics.png) | [benchmark-metrics.gif](images/demo/benchmark-metrics.gif) |
| Dataset explorer: **Source evidence**, fold and ID filters, and the assay switch | ![cgreGFP source evidence and coverage checks in the dataset explorer](images/demo/explorer-sources.png) | [explorer-sources.gif](images/demo/explorer-sources.gif) |

- **Portable offline HTML report export ([#35](https://github.com/yusufduman78/mutantpilot/issues/35)):** Both workspace pages and study-library cards export standalone, print-ready HTML handouts. Sealed exports intentionally omit held-out measurements and single-fold bright-hit outcomes; revealing and exporting again produces the instructor copy with outcomes.
- **Standalone Python study runner & in-workspace preview ([#28](https://github.com/yusufduman78/mutantpilot/pull/28), [PR #51](https://github.com/yusufduman78/mutantpilot/pull/51)):** `scripts/run_avgfp_study.py` verifies the pinned avGFP archive, fits RidgeCV, gradient boosting, and random forest on the training folds, evaluates the held-out test fold (`1–5`) at the selected budget (`5`, `10`, or `25`), and writes a self-contained HTML study using `scripts/templates/avgfp-study.html` that can be opened directly or previewed on `demo/workspace.html` (verified end to end in CI with `MUTANTPILOT_RESEARCH_PYTHON`).

### Why single-fold demo shortlists differ from the aggregate benchmark

In the classroom replay and history comparison, a shortlist selects candidates within **one held-out avGFP fold** at a time and resolves tied prediction scores deterministically by **variant ID**. In contrast, the multi-fold research benchmark averages across **all five held-out folds** and applies **uniform tie-averaging** across all variants tied at the prediction cutoff (as well as fractional credit for ties at the measured top-10% brightness cutoff). Single-fold classroom outcomes and five-fold benchmark averages therefore measure different evaluation units and should be interpreted side by side rather than expected to match numerically.

### Scope boundary relative to prototype PR #8

The earlier multi-model prototype in open [PR #8](https://github.com/yusufduman78/mutantpilot/pull/8) informed initial team exploration of broader features and architecture options, but it was not merged into `main`. Every number, figure, browser view, and verification check in this report comes exclusively from the accepted two-assay GFP scope ([`gfp-reporter-assay.md`](decisions/gfp-reporter-assay.md)) and merged `main`-branch artifacts up to [`16c2399`](https://github.com/yusufduman78/mutantpilot/tree/16c23996352ad5e2e25380f96d51c0c5e7b55750).

## Team contributions

Roles follow the assignment on the course topic sheet. Under each role are the contributions that the repository's pull requests, reviews, and issues show. The topic sheet assigns data selection, model experiments, and interpreting results to all three authors.

- **Yusuf Duman (`@yusufduman78`).** *Assigned role:* researches and prepares the experimental data, examines sequence features, and takes part in model development and evaluation.
  - Data preparation and checks: the pinned avGFP data audit and measured baseline comparison ([PR #9](https://github.com/yusufduman78/mutantpilot/pull/9)), and source coverage and data-quality evidence for the dataset explorer ([PR #60](https://github.com/yusufduman78/mutantpilot/pull/60)).
  - Model evaluation: the archived sensitivity summary ([PR #40](https://github.com/yusufduman78/mutantpilot/pull/40)), the repeated-split metric direction-conflict analysis ([PR #59](https://github.com/yusufduman78/mutantpilot/pull/59)), the generalization evidence audit ([PR #61](https://github.com/yusufduman78/mutantpilot/pull/61)), and the pre-registered model-disagreement error study ([PR #63](https://github.com/yusufduman78/mutantpilot/pull/63), [issue #58](https://github.com/yusufduman78/mutantpilot/issues/58)).
  - Classroom software: historical CSV studies and prepared scenarios ([PR #24](https://github.com/yusufduman78/mutantpilot/pull/24)), the model benchmarks view ([PR #26](https://github.com/yusufduman78/mutantpilot/pull/26)), the standalone avGFP study runner ([PR #28](https://github.com/yusufduman78/mutantpilot/pull/28)), the local workspace, saved studies, Chromium tests, and localhost launcher ([PR #38](https://github.com/yusufduman78/mutantpilot/pull/38), [PR #39](https://github.com/yusufduman78/mutantpilot/pull/39), [PR #42](https://github.com/yusufduman78/mutantpilot/pull/42), [PR #43](https://github.com/yusufduman78/mutantpilot/pull/43)), the standalone report preview ([PR #51](https://github.com/yusufduman78/mutantpilot/pull/51)), stale-tab protection for saved studies ([PR #52](https://github.com/yusufduman78/mutantpilot/pull/52)), and the workspace interface redesign ([PR #64](https://github.com/yusufduman78/mutantpilot/pull/64)).
  - Project documents: merge workflow and study validation ([PR #19](https://github.com/yusufduman78/mutantpilot/pull/19), [PR #20](https://github.com/yusufduman78/mutantpilot/pull/20)) and the first report and rehearsal draft ([PR #41](https://github.com/yusufduman78/mutantpilot/pull/41)).
- **Ahmet Emir Coşkun (`@ahmetemircoskun`).** *Assigned role:* researches variant representation and prediction methods, and develops and compares models.
  - The sequence-only 67-feature models on avGFP (RidgeCV, gradient boosting, random forest), with UniProt sequence verification, a per-variant prediction archive, and a recorded research environment ([PR #14](https://github.com/yusufduman78/mutantpilot/pull/14)).
  - The open prototype [PR #8](https://github.com/yusufduman78/mutantpilot/pull/8): a mutation-effect prediction and ranking pipeline over a 15-assay ProteinGym subset. It is not merged, and its results are not used in this report.
- **İshak Bedir Yorgancı (`@isobed18`).** *Assigned role:* develops ranking and evaluation methods and visualizes the results.
  - Ranking and evaluation: whole-list ranking versus fixed-budget recovery in both assays with the local-context ablation ([PR #15](https://github.com/yusufduman78/mutantpilot/pull/15), from [issue #13](https://github.com/yusufduman78/mutantpilot/issues/13)), the avGFP training-size learning curve ([PR #16](https://github.com/yusufduman78/mutantpilot/pull/16)), the cross-assay learning-curve comparison ([PR #21](https://github.com/yusufduman78/mutantpilot/pull/21), from [issue #18](https://github.com/yusufduman78/mutantpilot/issues/18)), and the assay decision record ([PR #17](https://github.com/yusufduman78/mutantpilot/pull/17)).

  - Visualization and classroom software: offline HTML study reports ([PR #45](https://github.com/yusufduman78/mutantpilot/pull/45)), the dataset explorer ([PR #47](https://github.com/yusufduman78/mutantpilot/pull/47)), the prediction-error and model-disagreement explainer ([PR #48](https://github.com/yusufduman78/mutantpilot/pull/48)), and workspace verification and browser-test fixes ([PR #44](https://github.com/yusufduman78/mutantpilot/pull/44), [PR #46](https://github.com/yusufduman78/mutantpilot/pull/46), [PR #49](https://github.com/yusufduman78/mutantpilot/pull/49)).
  - Course deliverables: the first course report, deck, README, and rehearsal guide ([PR #50](https://github.com/yusufduman78/mutantpilot/pull/50)) and their sync to `15c53a2` with Windows line-ending fixes ([PR #62](https://github.com/yusufduman78/mutantpilot/pull/62)).
  - Reviews: approved [PR #9](https://github.com/yusufduman78/mutantpilot/pull/9), [PR #14](https://github.com/yusufduman78/mutantpilot/pull/14), [PR #20](https://github.com/yusufduman78/mutantpilot/pull/20), [PR #26](https://github.com/yusufduman78/mutantpilot/pull/26), [PR #28](https://github.com/yusufduman78/mutantpilot/pull/28), [PR #38](https://github.com/yusufduman78/mutantpilot/pull/38), [PR #39](https://github.com/yusufduman78/mutantpilot/pull/39), [PR #40](https://github.com/yusufduman78/mutantpilot/pull/40), [PR #41](https://github.com/yusufduman78/mutantpilot/pull/41), [PR #42](https://github.com/yusufduman78/mutantpilot/pull/42), [PR #43](https://github.com/yusufduman78/mutantpilot/pull/43) (after requesting changes on [PR #14](https://github.com/yusufduman78/mutantpilot/pull/14)) and commented on [PR #8](https://github.com/yusufduman78/mutantpilot/pull/8).

Contributions are to be confirmed by all three authors before submission.

## Reproduce the results

### Offline verification suite (bundled checkout, no network required)

From the repository root (substitute `python3` or `py -3` as needed for your platform):

```sh
python scripts/launch_workspace.py --check
python scripts/evaluate_avgfp_budget.py
python -m unittest discover -s tests -v
node --test tests/test_avgfp_study.cjs tests/test_disagreement.cjs tests/test_metric_conflict.cjs tests/test_generalization.cjs tests/test_explorer_sources.cjs
MUTANTPILOT_RESEARCH_PYTHON=python npm --prefix tests/browser test
```

Without `MUTANTPILOT_RESEARCH_PYTHON` set (when optional research packages are not installed), `npm --prefix tests/browser test` runs 21 offline Chromium tests and skips one (the standalone Python study preview check). See the [rehearsal and verification guide](course-rehearsal.md#verify-a-headline-result) for expected outputs and platform verification records. To regenerate the archived sensitivity summary and the disagreement, metric-conflict, generalization and source-evidence bundles offline from checked-in files (Matplotlib 3.9.4 required for plotting):

```sh
python scripts/summarize_gfp_sensitivity.py --output-dir results
python scripts/build_disagreement_data.py
python scripts/build_metric_conflict_data.py
python scripts/build_generalization_data.py
python scripts/build_explorer_sources.py
```

### Full two-assay research reproduction

The avGFP scripts verify SHA-256 hashes of pinned inputs. The two-assay comparison scripts reuse the hash-verified avGFP table and retrieve the pinned cgreGFP archive members when not cached locally. Figures were rendered with Matplotlib 3.9.4.

```sh
python3 scripts/reproduce_gfp_baselines.py
python3 scripts/reproduce_gfp_rank_comparison.py --export-plot-inputs
python3 -m pip install matplotlib==3.9.4
python3 scripts/plot_gfp_rank_comparison.py
python3 scripts/reproduce_cgregfp_comparison.py --export-rank-gaps
python3 scripts/plot_gfp_assay_rank_gaps.py
python3 scripts/evaluate_gfp_rank_vs_recovery.py
python3 scripts/plot_gfp_rank_vs_recovery.py
python3 scripts/evaluate_avgfp_training_size.py
python3 scripts/plot_avgfp_training_size.py
python3 scripts/compare_gfp_training_size.py
python3 scripts/plot_gfp_training_size_comparison.py
```

### Optional sequence-feature ablation and standalone study runner

Install the pinned [research dependencies](../requirements-research.txt) (`numpy==2.5.3`, `pandas==3.0.5`, `scipy==1.18.1`, `scikit-learn==1.9.1`) in a Python 3.13 virtual environment, then run:

```sh
python3 scripts/evaluate_gfp_sequence_features.py --check-predictions
python3 scripts/evaluate_avgfp_context.py --output /tmp/avgfp_context_ablation.csv
python3 scripts/run_avgfp_study.py --fold 1 --budget 25 --output avgfp-study.html
python3 scripts/evaluate_avgfp_error_estimate.py --check
```

The last command reruns the nested disagreement-error study (about a minute) and compares both results files within `1e-6`.

To rebuild the editable presentation deck from source (`python-pptx` and Pillow required; built with python-pptx 1.0.2 and Pillow 13.0.0), and to re-record its demo GIFs (`npm ci --prefix tests/browser` and ffmpeg required):

```sh
python3 scripts/build_course_presentation.py
node scripts/record_demo_gifs.cjs
```

The A4 PDF of this report (`docs/course-report.pdf`) is rebuilt with pandoc 3.1.3 and the same Playwright Chromium:

```sh
node scripts/build_course_report_pdf.cjs
```

Teammate reproduction and rehearsal records are tracked in [Issue #7](https://github.com/yusufduman78/mutantpilot/issues/7) and [Issue #37](https://github.com/yusufduman78/mutantpilot/issues/37).

## References

- Sarkisyan, K. S., et al. *Local fitness landscape of the green fluorescent protein*. Nature, 2016. [DOI](https://doi.org/10.1038/nature17995) · [Figshare deposit](https://figshare.com/articles/dataset/Local_fitness_landscape_of_the_green_fluorescent_protein/3102154)
- Somermeyer, L. G., et al. *Heterogeneity of the GFP fitness landscape and data-driven protein design*. eLife, 2022. [DOI](https://doi.org/10.7554/eLife.75842)
- Notin, P., et al. *ProteinGym: Large-Scale Benchmarks for Protein Fitness Prediction and Design*. Advances in Neural Information Processing Systems 36 (NeurIPS 2023, Datasets and Benchmarks Track), pp. 64331–64379. [Paper](https://papers.nips.cc/paper_files/paper/2023/hash/cac723e5ff29f65e3fcbb0739ae91bee-Abstract-Datasets_and_Benchmarks.html) · [Repository at `144fe22`](https://github.com/OATML-Markslab/ProteinGym/tree/144fe22b07dfaeec2b366f2346203a9838a55b4c)
- Meier, J., et al. *Language models enable zero-shot prediction of the effects of mutations on protein function* (ESM-1v), NeurIPS 2021; distributed via ProteinGym and ProteinNPT benchmark archives. [ProteinGym releases](https://github.com/OATML-Markslab/ProteinGym#releases) · [ProteinNPT data release](https://github.com/OATML-Markslab/ProteinNPT#step-1-download-the-proteinnpt-data-files) · [Assay provenance and checksums](decisions/gfp-reporter-assay.md)
