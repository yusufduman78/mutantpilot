# MutantPilot: Machine Learning-Based Protein Mutation Effect Prediction and Candidate Prioritization

CENG461 Bioinformatics · Fall 2026 · Group 16

Yusuf Duman, Ahmet Emir Coşkun, and İshak Bedir Yorgancı

Course report · December 2026 · Core data and slides [`16c2399`](https://github.com/yusufduman78/mutantpilot/tree/16c23996352ad5e2e25380f96d51c0c5e7b55750) · Workspace and audit [`d135f97`](https://github.com/yusufduman78/mutantpilot/tree/d135f97c5ca8085ac0a9d20d80cdc8681f5c6c3d)

[One-page result](../docs/metric-brief.pdf) · [Editable presentation deck (.pptx)](../docs/MutantPilot-CENG461-Presentation.pptx) · [Presentation outline](../docs/course-presentation-outline.md) · [Rehearsal guide](../docs/course-rehearsal.md)

## Abstract

We analysed 2,253 previously measured single-point mutations in two green fluorescent proteins (GFPs), comprising 1,084 avGFP variants at 233 positions and 1,169 cgreGFP variants at 234 positions, to evaluate retrospective mutation-effect prediction and candidate prioritisation. Five-fold position-held-out cross-validation examined overall rankings (weighted Spearman correlation) and recovery of the brightest 10% of variants in 25 selections per fold. For the original avGFP split, the training amino-acid pair mean reduced mean absolute error by 7.9% relative to the overall training mean and identified 3.110 bright hits per fold, exceeding published ESM-1v (2.800) and random selection (2.560). A sequence-based random forest achieved a weighted Spearman correlation of 0.3174 and 4.000 hits per fold. Adding a linear ESM-1v component to the pair mean improved weighted Spearman in 29/30 repeated avGFP position splits (median +0.0084) and bright-hit recovery in 11/30 (median −0.100). Both metrics improved in 11 splits, both declined in one, and they changed in opposite directions in 18 (60%). The original seed 42 yielded +0.0164 and −0.110, respectively. For cgreGFP, each metric improved in 22/30 repeated splits (mean bright-hit change +0.176). Both improved in 17 splits (57%), both declined in three (10%), and the directions differed in ten (33%). Seed 42 yielded +0.0041 and 0.000. With 25% training coverage, avGFP recovered 2.568 bright hits on average, close to its random expectation of 2.560, whereas cgreGFP recovered 4.005, with all 50 subsamples exceeding its random expectation of 2.566. For avGFP, the spread of three sequence-model predictions also estimated the random forest's absolute error more accurately than a constant. In a nested position-held-out analysis with a predefined success rule, pooled mean absolute deviation fell from 0.279 to 0.246, improving all five outer folds. Published ProteinGym zero-shot ESM-1v correlations (0.103 for avGFP and 0.064 for cgreGFP) are included as external reference values. All results refer to the two archived single-substitution datasets. Cross-protein generalisation and prospective laboratory performance require further validation.

**Keywords** — green fluorescent protein, mutation-effect prediction, fixed-budget recovery, cross-validation, ESM-1v, random forest.

## Özet

Bu çalışmada, iki yeşil floresan proteine (GFP) ait daha önce ölçülmüş 2.253 tek amino asit değişimi (avGFP için 233 konumda 1.084, cgreGFP için 234 konumda 1.169 varyant) üzerinden geriye dönük mutasyon etkisi tahmini ve aday önceliklendirmesi değerlendirildi. Konumların bütünüyle test dışında tutulduğu beş katlı çapraz doğrulamada ağırlıklı Spearman korelasyonu ve her katta seçilen 25 varyant içindeki en parlak %10'luk grubun yakalanması incelendi. avGFP'nin özgün bölmesinde amino asit çifti ortalaması, genel eğitim ortalamasına göre ortalama mutlak hatayı %7,9 azalttı ve kat başına 3,110 parlak varyant yakaladı. Yayımlanmış ESM-1v ve rastgele seçim için bu değerler sırasıyla 2,800 ve 2,560 oldu. Dizi tabanlı rastgele orman modeli 0,3174 ağırlıklı Spearman korelasyonu ve 4,000 parlak varyant yakalama başarısı elde etti. Çift ortalamasına ESM-1v düzeltmesi eklenmesi, avGFP'nin 30 tekrarlı bölmesinin 29'unda korelasyonu, 11'inde parlak varyant yakalamayı artırdı. İki ölçüt 18 bölmede (%60) zıt yönde değişti. cgreGFP'de her ölçüt 22 bölmede arttı, 17 bölmede birlikte iyileşti ve 10 bölmede (%33) zıt yönde değişti. Eğitim verisinin %25'i kullanıldığında avGFP'de ortalama 2,568, cgreGFP'de 4,005 parlak varyant yakalandı. avGFP için üç dizi modelinin tahminleri arasındaki yayılım, rastgele orman modelinin mutlak hatasını sabit bir değerden daha iyi tahmin etti. Önceden belirlenen başarı ölçütüyle yapılan iç içe konum bazlı doğrulamada birleştirilmiş ortalama mutlak sapma 0,279'dan 0,246'ya indi ve beş dış katın tamamında iyileşme görüldü. Yayımlanmış ProteinGym ESM-1v korelasyonları da (avGFP için 0,103, cgreGFP için 0,064) dış referans olarak verildi. Bulgular arşivlenmiş iki veri kümesiyle sınırlıdır. Proteinler arası genelleme ve ileriye dönük laboratuvar performansı için ek doğrulama gereklidir.

**Anahtar Kelimeler** — yeşil floresan protein, mutasyon etkisi tahmini, sabit seçim bütçesi, çapraz doğrulama, ESM-1v, rastgele orman.

## Introduction

### What the team contributed

We used historical measurements as the answer key and published ESM-1v scores as a reference. We fitted the baselines on the training portion of each fold and evaluated both metrics on matched held-out positions. We counted how often the two metrics changed in opposite directions on the same partition. This pairing distinguishes a better overall ranking from a gain among the first 25 records. The offline workspace lets a reader trace an example back to the recorded results.

[Assay scope](../docs/decisions/gfp-reporter-assay.md) · [Paired counts](../docs/research/2026-12-13-metric-direction-conflicts.md) · [Sensitivity summary](../results/gfp_archived_sensitivity.json)

### Research question

1. **Held-out accuracy and ordering:** Can simple models using the wild-type and replacement amino acids, together with sequence features, predict fluorescence and rank single-amino-acid GFP variants better than the overall training mean and published zero-shot ESM-1v scores when whole positions are held out?
2. **Whole-list ranking versus fixed-budget recovery:** Does using ESM-1v to adjust the amino-acid pair mean help recover more of the brightest variants among 25 selections per held-out fold? How frequently do overall Spearman correlation and top-25 recovery agree across different avGFP and cgreGFP partitions? [Benchmark protocol](https://github.com/yusufduman78/mutantpilot/issues/13)
3. **Features and training data:** How do local sequence features and limited historical training data affect bright-hit recovery under a fixed selection budget? [Ablation protocol](https://github.com/yusufduman78/mutantpilot/issues/11) · [Learning-curve protocol](https://github.com/yusufduman78/mutantpilot/issues/10)
4. **Model disagreement:** For avGFP, can discrepancies between three sequence models estimate the absolute random forest prediction error more effectively than a single constant expected error? [Study protocol](https://github.com/yusufduman78/mutantpilot/issues/58)

## Data and method

We analysed two published single-substitution fluorescence datasets on their respective experimental score scales and matched each variant to its published zero-shot `ESM1v_ensemble` score using the curated mutant identifier.

Table: Datasets analysed

| Assay | Source and readout | Retained single substitutions | Held-out positions | ESM-1v match | Provenance |
| ------------ | ---------------------------- | --------------------: | -----------: | --------------: | --------------- |
| avGFP (*Aequorea victoria*) | Sarkisyan et al. (*Nature*, 2016); ProteinGym v0.1 (`4a4a77b`) `DMS_score` (range 1.299–4.114, median 3.649) | 1,084 (excluded 50,630 multi-substitutions from 51,714 rows) | 233 | 1,084 / 1,084 | [Audit](../docs/research/2026-12-02-gfp-measured-baselines.md#measurement-preparation) · [Table (`16c2399`)](https://github.com/yusufduman78/mutantpilot/blob/16c23996352ad5e2e25380f96d51c0c5e7b55750/results/gfp_rank_plot_inputs.csv) |
| cgreGFP (*Clytia gregaria*) | Somermeyer et al. (*eLife*, 2022); ProteinNPT single-substitution `DMS_score` + ProteinGym v1.1 ESM-1v | 1,169 | 234 | 1,169 / 1,169 | [Audit](../docs/research/2026-12-03-cgregfp-second-assay.md) · [Folds (`16c2399`)](https://github.com/yusufduman78/mutantpilot/blob/16c23996352ad5e2e25380f96d51c0c5e7b55750/results/gfp_rank_vs_recovery.csv) |

Every retained record had a nonblank, unique mutant identifier and a finite measured fluorescence score. All retained data passed these checks. The offline [Dataset explorer](../demo/explorer.html) lists all 1,084 avGFP records and provides five-fold summaries for the 1,169 cgreGFP records. [Original avGFP experiment](https://doi.org/10.1038/nature17995) · [Pinned avGFP file](https://huggingface.co/datasets/OATML-Markslab/ProteinGym_v0.1/blob/4a4a77b/ProteinGym_substitutions/GFP_AEQVI_Sarkisyan_2016.csv) · [Original cgreGFP experiment](https://doi.org/10.7554/eLife.75842) · [Published score archive](https://github.com/OATML-Markslab/ProteinNPT#step-1-download-the-proteinnpt-data-files)

The explorer's **Source evidence** panel ([#53](https://github.com/yusufduman78/mutantpilot/issues/53)) labels each coverage check by how it is known. For avGFP, five checks are recomputed from the bundled rows (retained records, measured positions, one fold per position, an ESM-1v score for every record, and the documented score range), three are documented by the upstream source audit (source rows and multi-substitution exclusions, blank or duplicate IDs and missing scores, and the pinned SHA-256), and two are marked unavailable (barcode-level dispersion and ESM-1v pretraining overlap). For cgreGFP, which this explorer represents with fold summaries, two checks are recomputed, three are documented upstream and two are unavailable. If a bundled value disagrees with its documentation, the page shows a warning above the folded panel. [Source evidence builder (`16c2399`)](https://github.com/yusufduman78/mutantpilot/blob/16c23996352ad5e2e25380f96d51c0c5e7b55750/scripts/build_explorer_sources.py)

To prevent position leakage, positions were sorted and shuffled using `random.Random(42)`. They were then assigned to five folds. For each fold, all variants at its positions were excluded from training. For avGFP, the five folds contained 47, 47, 47, 46 and 46 positions (244, 204, 216, 205 and 215 variants). Each variant received one prediction while its corresponding fold was excluded. We compared the following methods.

- **Training-mean baselines:** overall training mean, wild-type amino-acid mean, replacement amino-acid mean, and amino-acid pair mean (falling back to the wild-type mean, then overall training mean, when a pair is absent from training; 22 of 1,084 held-out avGFP variants used fallback). [Full baseline method](../docs/research/2026-12-02-gfp-measured-baselines.md)
- **ESM-1v adjustment of the pair mean:** within each training fold, measured fluorescence and ESM-1v scores were centered on their training amino-acid pair means and a single linear slope was fit between the centered values. Held-out predictions added the slope times the variant's ESM-1v deviation from its training pair mean, using the standard pair fallback for unseen pairs. [Adjustment note](../docs/research/avgfp-pair-mean-esm-adjustment.md)
- **Sequence-only supervised estimators (avGFP):** 67 features derived solely from the UniProt P42212 reference sequence and variant ID (substitution identity, BLOSUM62, Grantham distance, eight residue physicochemical scale deltas, sequence position, and an 11-residue local window) fit with RidgeCV, gradient boosting, and a 400-tree random forest (`min_samples_leaf=2`, `random_state=42`). [Sequence-feature baseline](../docs/research/2026-12-06-gfp-sequence-feature-baseline.md)

## Results

### Held-out avGFP baselines and sequence-feature models

For the original five-fold avGFP split (1,084 variants), grouping training observations by amino-acid pair gave the lowest mean absolute error of the four training-mean predictors, 7.9% lower than the overall training mean and 2.23% lower than the best single-amino-acid mean.

Table: Held-out avGFP positions (n = 1,084)

| Predictor (held-out positions, avGFP `n = 1,084`) | Mean absolute error | Weighted Spearman | Mean bright hits at 25 | Evidence (`16c2399`) |
| -------------------------------- | ----------------: | ----------------: | ------------------: | ------------------ |
| Overall training mean | 0.375738 | — | — | [Baseline note](../docs/research/2026-12-02-gfp-measured-baselines.md) |
| Mean for the original amino acid | 0.364138 | — | — | [Baseline note](../docs/research/2026-12-02-gfp-measured-baselines.md) |
| Mean for the replacement amino acid | 0.354076 | — | — | [Baseline note](../docs/research/2026-12-02-gfp-measured-baselines.md) |
| Mean for the amino acid pair | **0.346192** | 0.2228 | 3.110 | [Rank inputs](https://github.com/yusufduman78/mutantpilot/blob/16c23996352ad5e2e25380f96d51c0c5e7b55750/results/gfp_rank_plot_inputs.csv) |
| Published ESM-1v ensemble | — | 0.0512 | 2.800 | [Rank inputs](https://github.com/yusufduman78/mutantpilot/blob/16c23996352ad5e2e25380f96d51c0c5e7b55750/results/gfp_rank_plot_inputs.csv) |
| RidgeCV (67 sequence features) | — | 0.2888 | — *(not in ablation table)* | [Sequence predictions](https://github.com/yusufduman78/mutantpilot/blob/16c23996352ad5e2e25380f96d51c0c5e7b55750/results/gfp_sequence_feature_predictions.csv) |
| Gradient boosting (67 sequence features) | — | 0.2829 | — *(not in ablation table)* | [Sequence predictions](https://github.com/yusufduman78/mutantpilot/blob/16c23996352ad5e2e25380f96d51c0c5e7b55750/results/gfp_sequence_feature_predictions.csv) |
| Random forest (67 sequence features) | — | **0.3174** | **4.000** | [Ablation results](https://github.com/yusufduman78/mutantpilot/blob/16c23996352ad5e2e25380f96d51c0c5e7b55750/results/avgfp_context_ablation.csv) |
| Uniform random expectation | — | — | 2.560 | [Recovery results](https://github.com/yusufduman78/mutantpilot/blob/16c23996352ad5e2e25380f96d51c0c5e7b55750/results/gfp_rank_vs_recovery.csv) |

The interactive [Model benchmarks](../demo/benchmark.html) view compares these archived models across weighted Spearman and bright-hit recovery. Because the sequence-feature baseline note recorded fixed-budget hit counts only for the random forest ablation, RidgeCV and gradient boosting appear as **Not reported** in the benchmark hit view while remaining inspectable from their archived per-variant predictions in [Model disagreements](../demo/disagreement.html).

### Per-variant rank errors and shortlist disagreements

Measuring the absolute gap between predicted and experimental within-fold rank percentiles (0–100 scale, average ranks for ties), the pair mean placed **589 of 1,084** avGFP variants (54.3%) closer to their measured rank than published ESM-1v, ESM-1v was closer for **494** (45.6%), and **1** variant (`N121S`) tied. Average rank-percentile gaps were 28.48 for the pair mean and 32.25 for ESM-1v. In cgreGFP (`n = 1,169`), the pair mean was closer on **692** variants (59.2%), ESM-1v on **473**, and **4** tied, with mean gaps of 24.31 versus 33.06 percentile points. [Rank comparison figure](../results/gfp_rank_comparison.png) · [Two-assay rank-gap figure](../results/gfp_assay_rank_gaps.png)

Examining individual folds in the [Model disagreements](../demo/disagreement.html) explainer (Issue [#34](https://github.com/yusufduman78/mutantpilot/issues/34)) shows concretely how stronger overall ranking can still lose on a fixed shortlist: in **avGFP Fold 2 (`n = 204`)**, the pair mean achieved higher within-fold rank correlation (`0.2389` vs `0.0547` for published ESM-1v) and was closer to measured rank on 117 of 204 variants (versus 87 for ESM-1v), yet published ESM-1v recovered **5.00 bright hits** in the top 25 selections compared with **3.00** for the pair mean (random expectation `2.574`). Across all five avGFP folds, per-fold bright hits at budget 25 were `[4.00, 3.00, 1.80, 4.50, 2.25]` (total `15.550`, mean `3.110`) for the pair mean and `[2.00, 5.00, 2.00, 2.00, 3.00]` (total `14.000`, mean `2.800`) for ESM-1v. [Disagreement data generator (`16c2399`)](https://github.com/yusufduman78/mutantpilot/blob/16c23996352ad5e2e25380f96d51c0c5e7b55750/scripts/build_disagreement_data.py)

### Overall ranking and fixed-budget recovery

We repeated the pair-mean versus ESM-1v-adjusted comparison on 1,169 cgreGFP single substitutions at 234 positions alongside the 1,084 avGFP variants. A bright hit belongs to the brightest 10% of the held-out test fold, with the bright-group size rounded up (`ceil(n / 10)`). The benchmark averages over uniform tie-breaking at both the measured brightness cutoff and the prediction cutoff. A uniform random shortlist at budget 25 has expected hits equal to `25 × bright_slots / fold_size`. We weight Spearman correlations by the number of test variants per fold and give all five folds equal weight for mean bright-hit counts. [cgreGFP provenance](../docs/research/2026-12-03-cgregfp-second-assay.md) · [Original adjustment](../docs/research/avgfp-pair-mean-esm-adjustment.md)

Table: Overall rankings and fixed-budget recovery for seed 42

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

Table: Changes after ESM-1v adjustment across repeated splits

| Assay | Metric (adjusted minus pair mean) | Original split (seed 42) | Repeat mean (`n = 30`) | Repeat median | Central 50% (Q1 to Q3) | Observed range | Improved / tied / declined |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| avGFP | Weighted Spearman | +0.0164 | +0.0092 | +0.0084 | +0.0049 to +0.0121 | −0.0022 to +0.0220 | 29 / 0 / 1 |
| avGFP | Mean bright hits at 25 | −0.110 | −0.107 | −0.100 | −0.400 to +0.188 | −0.800 to +0.800 | 11 / 0 / 19 |
| cgreGFP | Weighted Spearman | +0.0041 | +0.0006 | +0.0009 | −0.0003 to +0.0021 | −0.0077 to +0.0046 | 22 / 0 / 8 |
| cgreGFP | Mean bright hits at 25 | 0.000 | +0.176 | +0.200 | −0.033 to +0.342 | −0.480 to +0.633 | 22 / 0 / 8 |

The table above counts each metric separately. To check whether the improvements occur together, we matched both changes by assay and repeat ID. A positive change means the adjusted method scored higher. Each entry below counts complete five-fold partitions. The changes are measured against the same unadjusted pair mean. [Paired changes](../demo/metric-conflict-data.js) · [Counting rule](../docs/research/2026-12-13-metric-direction-conflicts.md) · [Projection copy](../docs/metric-brief.pdf)

Table: Joint direction of the two metrics across 30 repeated splits

| Change after adjustment | avGFP (30 partitions) | cgreGFP (30 partitions) |
| --- | ---: | ---: |
| Higher Spearman, more hits | 11 | 17 |
| Higher Spearman, fewer hits | 18 | 5 |
| Lower Spearman, more hits | 0 | 5 |
| Lower Spearman, fewer hits | 1 | 3 |
| At least one metric unchanged | 0 | 0 |

For avGFP, all 18 conflicts point the same way. The correlation rose while recovery fell. For cgreGFP, five conflicts went each way. Counting the first two rows gives 22 increases in correlation. Counting the first and third rows gives 22 increases in recovery. Only the first row counts joint gains (17). We excluded the original split (seed 42) from these counts. It shows opposite changes on avGFP and unchanged recovery on cgreGFP.

**Frequency and size answer different questions.** A difference of one hundredth of a hit and a difference of half a hit have the same sign. The avGFP median change of −0.100 refers to the average per fold after averaging over ties. On both panels, the interval from the first to the third quartile includes zero. The 18 conflicts support evaluating the metrics separately. They do not establish a large or universal loss.

![Change in weighted Spearman correlation and mean bright hits at 25 after ESM-1v adjustment](../results/gfp_rank_vs_recovery.png)

![Sensitivity of archived GFP results across 30 position splits (A–B) and 50 training-subset draws (C–D)](../results/gfp_archived_sensitivity.png)

Each point in the paired-delta plot represents one five-fold split, with positive values favoring the ESM-1v-adjusted pair mean. All 30 repeats reuse the same archival panels, so these counts and intervals describe empirical split sensitivity rather than independent experimental replicates. [Fold-level results (`16c2399`)](https://github.com/yusufduman78/mutantpilot/blob/16c23996352ad5e2e25380f96d51c0c5e7b55750/results/gfp_rank_vs_recovery.csv) · [Sensitivity note](../docs/research/gfp-archived-sensitivity.md) · [Metric direction-conflicts note](../docs/research/2026-12-13-metric-direction-conflicts.md) · [Sensitivity JSON (`16c2399`)](https://github.com/yusufduman78/mutantpilot/blob/16c23996352ad5e2e25380f96d51c0c5e7b55750/results/gfp_archived_sensitivity.json)

### What local sequence context adds on avGFP

We analysed a random forest without local context by removing the five local features (mean hydropathy, volume and flexibility, and the fractions of glycine and charged residues within five residues of the mutation) and compared it with the full 67-feature random forest. Both forests used 400 trees, a minimum of two samples per terminal node and `random_state=42`. They were refitted without hyperparameter optimisation on the initial position split (seed 42) and five further splits (seeds 100–104). [Sequence-feature baseline](../docs/research/2026-12-06-gfp-sequence-feature-baseline.md) · [Ablation protocol](https://github.com/yusufduman78/mutantpilot/issues/11) · [Fold-level ablation CSV (`16c2399`)](https://github.com/yusufduman78/mutantpilot/blob/16c23996352ad5e2e25380f96d51c0c5e7b55750/results/avgfp_context_ablation.csv)

The table and checked-in CSV record the Windows x64 run (`Python 3.13.9`, `numpy 2.5.3`, `pandas 3.0.5`, `scipy 1.18.1`, `scikit-learn 1.9.1`):

Table: Local sequence context ablation for avGFP

| Method | Original split, mean hits at 25 | Original split, weighted Spearman | Five additional splits, mean hits at 25 |
| --- | ---: | ---: | ---: |
| Pair mean | 3.11 | 0.2228 | 3.86 |
| Forest without local context | 3.60 | 0.3351 | 4.32 |
| Forest with local context | 4.00 | 0.3174 | 4.20 |
| Random expectation | 2.56 | — | 2.55 |

Adding local sequence context recovered `+0.40` more bright hits per fold on the original split (`4.00` vs `3.60`), while lowering weighted Spearman slightly (`0.3174` vs `0.3351`). Across the five additional splits, the paired change ranged from `−1.20` to `+1.00` hits per fold and averaged `−0.12`. Both forests exceeded the pair mean on weighted Spearman across all six splits and exceeded the pair mean on bright hits in four of six splits.

A teammate independently reran all 30 fold evaluations on macOS arm64 (`Python 3.13.13`, same pinned packages). The original split again produced `3.60` hits without context and `4.00` with context. Across the five additional splits, the mean paired change was `0.00` hits on macOS (`−0.12` on Windows), with identical ranges (`−1.20` to `+1.00`); three individual fold-level forest counts differed by one hit while all cohorts, brightness cutoffs, pair-mean scores, and random expectations matched exactly. Neither platform showed a consistent recovery gain from adding the five local-window features. [Independent reproduction review](https://github.com/yusufduman78/mutantpilot/pull/15#pullrequestreview-6210554282)

### Recovery with fewer training measurements

With the original avGFP test folds unchanged, we varied the amount of training data used to calculate the pair mean. For 50 seeds (1000–1049), the eligible training records for each fold were sorted by variant identifier and then shuffled using `random.Random(5 * seed + fold)`. The first 10%, 25% and 50% (rounded down) of each shuffled training pool were used as nested subsets. Full training (100%) required one evaluation and reproduced the archived predictions. [Learning-curve protocol](https://github.com/yusufduman78/mutantpilot/issues/10) · [755 avGFP fold rows (`16c2399`)](https://github.com/yusufduman78/mutantpilot/blob/16c23996352ad5e2e25380f96d51c0c5e7b55750/results/avgfp_training_size.csv)

Table: avGFP bright-hit recovery at different training fractions

| Training data used | Trials | Mean bright hits at 25 | Median (Q1 to Q3) | Trial SD | Observed range |
| --- | ---: | ---: | ---: | ---: | ---: |
| 10% | 50 | 2.416 | 2.216 (1.952 to 2.782) | 0.672 | 0.994–3.985 |
| 25% | 50 | 2.568 | 2.500 (2.140 to 2.975) | 0.640 | 1.400–4.247 |
| 50% | 50 | 2.757 | 2.767 (2.317 to 3.225) | 0.637 | 1.517–4.000 |
| 100% | 1 | 3.110 | 3.110 (single run) | — | — |

At 25% training coverage, avGFP mean recovery (`2.568`, median `2.500`) sat close to the matched random expectation (`2.560`), with 24 of 50 draws above random. Full training recovered `0.550` more bright hits per fold than random. At every partial training fraction, observed ranges spanned the random expectation, showing strong sensitivity to which measurements were observed under these five fixed folds. [avGFP learning curve](../results/avgfp_training_size.png)

#### Repeat on cgreGFP

Using the same four training proportions and 50 seeds, we analysed cgreGFP while maintaining its original five position splits and its own top-10% brightness cutoff in each fold. Both full-training evaluations reproduced the previously archived results. [755 cgreGFP fold rows (`16c2399`)](https://github.com/yusufduman78/mutantpilot/blob/16c23996352ad5e2e25380f96d51c0c5e7b55750/results/cgregfp_training_size.csv) · [Comparison protocol](https://github.com/yusufduman78/mutantpilot/issues/18)

Table: Training-size comparison of the two assays

| Training data used | avGFP mean hits (median) | avGFP draws beating random (`2.560`) | cgreGFP mean hits (median) | cgreGFP draws beating random (`2.566`) |
| --- | ---: | ---: | ---: | ---: |
| 10% | 2.416 (2.216) | 19 / 50 | 3.803 (3.779) | 46 / 50 |
| 25% | 2.568 (2.500) | 24 / 50 | 4.005 (3.835) | 50 / 50 |
| 50% | 2.757 (2.767) | 28 / 50 | 4.037 (4.000) | 50 / 50 |
| 100% | 3.110 (3.110) | 1 / 1 | 3.800 (3.800) | 1 / 1 |

![Mean bright-hit recovery across training fractions for avGFP and cgreGFP. Vertical lines show the observed ranges](../results/gfp_training_size_comparison.png)

At 25% training coverage, cgreGFP exceeded its random expectation by `1.439` bright hits per fold (mean `4.005`, median `3.835`, range `2.567–6.340`, 50/50 draws above `2.566`), whereas avGFP exceeded random by only `0.008` hits per fold (`24/50` draws above `2.560`). In cgreGFP, mean recovery edged up at 50% (`4.037`) and settled to `3.800` at 100%. These two panels demonstrate that learning-curve behavior is assay-dependent and must be tested separately per panel.

### Does model disagreement predict prediction error?

When the three sequence models disagree about a variant, does the random forest tend to predict a score further from the measurement? In the archived avGFP data, splitting each fold at its median prediction spread (the range of RidgeCV, gradient boosting and random forest predictions, with ties assigned to the lower group) gave 543 lower-spread variants with mean absolute forest error of 0.206 and 541 higher-spread variants with mean error of 0.482. The same pattern appeared in all five folds. After observing it, we predefined a follow-up test ([#58](https://github.com/yusufduman78/mutantpilot/issues/58)).

**Timing of the decision rule.** We committed the metric, estimators and success rule in [34d3bf4](https://github.com/yusufduman78/mutantpilot/commit/34d3bf4) before recording the nested evaluation in [8479a56](https://github.com/yusufduman78/mutantpilot/commit/8479a56). The earlier exploratory comparison had already used these records. We compared two estimates of each record's absolute random forest error.

- **Constant:** the median absolute error of the calibration records.
- **Spread estimate:** a median (quantile 0.5) regression of absolute error on the prediction range, `QuantileRegressor(quantile=0.5, alpha=0, solver="highs")`.

For each outer position holdout, both estimators were fitted only on inner out-of-fold predictions for the outer-training positions: the three models were refitted on three of the four training folds and scored on the fourth, so no outer-test position entered any fit or calibration step. The estimators were then applied to the archived outer-test predictions. The metric was the mean absolute deviation between estimated and observed absolute error, one score per record. Success required a lower pooled deviation **and** wins in at least 4 of 5 outer folds; no p-value was computed.

Table: Absolute error-estimate deviation in outer folds

| Outer fold | Held-out records | Constant | Spread estimate | Outcome |
| --- | ---: | ---: | ---: | --- |
| 1 | 244 | 0.250 | 0.207 | win |
| 2 | 204 | 0.387 | 0.355 | win |
| 3 | 216 | 0.259 | 0.230 | win |
| 4 | 205 | 0.265 | 0.226 | win |
| 5 | 215 | 0.243 | 0.224 | win |
| **Pooled** | **1,084** | **0.279** | **0.246** | **5 wins, 0 ties, 0 losses** |

The spread estimate met the rule. Pooled mean absolute deviation fell from 0.279 to 0.246, a difference of 0.033 in the archived score units. This is an improvement in estimating the size of an existing prediction error. The underlying forest predictions stayed fixed. The spread estimate was closer than the constant for 608 records and further for 476. An exploratory check using standard deviation in place of range gave the same pooled values to three decimals and also won in all five folds.

For example, for variant A226D (fold 1), the three predictions spanned 0.303 score units. The spread-based estimate of absolute error was 0.281, interpreted as a conditional median estimate. The random forest predicted 3.517 and the measured score was 3.263, giving an absolute error of 0.254. The constant estimate for this fold was 0.155.

Three limits apply. This is validation within one archival panel, and the hypothesis was chosen after looking at these same records, so it is not independent replication. Inner models train on three folds while the archived outer-test models trained on four; in four of five outer folds the calibration records had a larger mean range and a larger mean forest error than the outer-test records. The inner refits depend on the pinned package versions recorded with the results. [Research note](../docs/research/2026-12-13-avgfp-disagreement-error.md) · [Per-record results (`16c2399`)](https://github.com/yusufduman78/mutantpilot/blob/16c23996352ad5e2e25380f96d51c0c5e7b55750/results/avgfp_error_estimate.csv) · [Splits and fitted values (`16c2399`)](https://github.com/yusufduman78/mutantpilot/blob/16c23996352ad5e2e25380f96d51c0c5e7b55750/results/avgfp_error_estimate_splits.json)

### What generalizes and what was not tested

Each fitted analysis trains and tests within the same protein ([#54](https://github.com/yusufduman78/mutantpilot/issues/54)). The cgreGFP study follows the avGFP protocol with separate models fitted to its own data. The archive contains no cross-protein fit.

Table: Evaluation scope and repeated analyses

| Question | Assays | Repeats on the same records |
| --- | --- | --- |
| Does the ESM-1v adjustment help the pair mean? | avGFP; cgreGFP | Seed 42 + 30 reshuffled splits each |
| Do sequence-feature models rank avGFP better than the pair mean? | avGFP | Seed 42 only |
| Does local sequence context help the random forest? | avGFP | Seed 42 + 5 reshuffled splits |
| How much does a smaller training history cost? | avGFP; cgreGFP | 50 draws at each of 10%, 25% and 50% |
| Does a model fitted on one GFP rank the other? | — | **Not run** |

The sequence-feature models were fitted on avGFP only, so they are **not evaluated** on cgreGFP. RidgeCV and gradient boosting bright-hit counts are **not reported**, because no aggregate table records them.

For an outside reference, ProteinGym ([Notin et al., 2023](https://papers.nips.cc/paper_files/paper/2023/hash/cac723e5ff29f65e3fcbb0739ae91bee-Abstract-Datasets_and_Benchmarks.html)) publishes a zero-shot ESM-1v (ensemble) Spearman of **0.103** for avGFP and **0.064** for cgreGFP (repository commit `144fe22`), beside this archive's **0.0512** and **0.0012**. The values are not pooled or subtracted. ProteinGym ranks every record in one list (51,714 avGFP and 24,515 cgreGFP records, mostly multiple substitutions), whereas this archive ranks single substitutions only, within held-out folds weighted by size. Both sources agree on the single-substitution counts (1,084 and 1,169), and in both the zero-shot ESM-1v Spearman on these two assays is below 0.11. [Generalization note](../docs/research/2026-12-13-generalization-evidence.md) · [Published values (`16c2399`)](https://github.com/yusufduman78/mutantpilot/blob/16c23996352ad5e2e25380f96d51c0c5e7b55750/results/proteingym_gfp_published_scores.csv) · [Coverage tables in Model benchmarks](../demo/benchmark.html)

### Which comparisons belong together?

The repository contains three comparisons with different units of evidence. Only the first supports our main paired result. The [workspace revision](https://github.com/yusufduman78/mutantpilot/tree/d135f97c5ca8085ac0a9d20d80cdc8681f5c6c3d) preserves the original course data and adds the other two views.

Table: Units of evidence in the course comparison, reporter evaluator and published catalog

| Evidence | What one observation means | What can be concluded |
| --- | --- | --- |
| [Course comparison](../demo/benchmark.html) | One complete five-fold partition, with 30 repeats per GFP panel. Seed 42 is separate. | How often two metrics change together at a fixed budget of 25. |
| [Reporter evaluator](../results/gfp_combiner_audit.json) | One held-out fold. Six partitions × five folds give 30 fold results per GFP panel. | A separate comparison of published score combinations under its own recorded criteria. Its 30 folds cannot be added to the 30 course repeats. |
| [Published catalog](../docs/research/2026-12-14-benchmark-audit-landscape.md) | One pair of models with both published metrics in the same study. | A descriptive comparison of study summaries. Percentile recall includes ties at a threshold and does not impose a fixed count of 25. |

The catalog's two yeast studies illustrate the reporting method. They supply no independent test of a fitted GFP model. Even the GFP catalog entries include multiple substitutions. A blank model cell indicates missing reporting. Two nonblank cells alone cannot establish which individual records the models share.

## Discussion

### Interpretation and limitations

- **Metric alignment matters for fixed shortlists:** Under a 25-variant selection budget, the ESM-1v adjustment helped overall Spearman correlation in most avGFP repeats (`29/30` splits) while reducing mean bright-hit recovery (`11/30` improved, median `−0.100`). Evaluating fixed-budget recovery directly—rather than inferring shortlist quality from whole-list rank correlation—is essential when downstream screening is capped.
- **Empirical sensitivity versus independent replication:** The two established panels comprise 1,084 avGFP and 1,169 cgreGFP single substitutions. Both the 30 repeated position splits and the 50 partial-history draws reuse these same archival observations (and the 50 partial-history draws share fixed test folds). Reported spreads, quartiles, and win counts therefore measure empirical split and training-subset sensitivity within these two datasets rather than independent statistical replication across new proteins.
- **Within-assay training scope and single-substitution boundary:** All fitted models (pair mean, ESM-1v adjustment, and sequence-feature estimators) learn from fluorescence measurements of the same assay on which they are evaluated. The 50,630 multi-substitution records in Sarkisyan avGFP are out of scope; combinatorial epistasis is not evaluated.
- **Unquantified pretraining overlap and measurement noise:** Potential overlap between published ESM-1v pretraining corpora and GFP family sequences was not quantified. Both curated ProteinGym/ProteinNPT tables provide one aggregate fluorescence point estimate per genotype without propagating barcode-level experimental variance.
- **Error estimates are validated inside the panel only:** The disagreement-based error estimate met its documented rule on avGFP, but the hypothesis came from the same records, and the estimate was not tested on another assay or protein.
- **No cross-protein test:** No fitted model was trained on one GFP and evaluated on the other, so transfer between proteins is untested.
- **Practical limits on laboratory claims:** Every benchmark and interactive replay in MutantPilot is retrospective on archived measurements. Any claim regarding prospective experimental hit rates, wet-lab screening time saved, or reduced reagent cost requires separate prospective laboratory validation under a pre-specified assay protocol.

## Interactive teaching resource and software

The original course demonstration and slides use the [`16c2399`](https://github.com/yusufduman78/mutantpilot/tree/16c23996352ad5e2e25380f96d51c0c5e7b55750) snapshot. The current workspace at [`d135f97`](https://github.com/yusufduman78/mutantpilot/tree/d135f97c5ca8085ac0a9d20d80cdc8681f5c6c3d) also contains a [reporter evaluator](../demo/evaluate.html) and a [published summary catalog](../demo/audit.html). We use the original course comparison for the headline result. [Local setup](../docs/local-setup.md) · [Workspace guide](../demo/README.md)

For the live presentation we use a laptop or projector. The following seven views form the original classroom route. The browser tests exercise that route at 1280 px. Some pages overflow narrow phone screens. [Interface review](https://github.com/yusufduman78/mutantpilot/pull/64)

- **One-command local launcher ([#36](https://github.com/yusufduman78/mutantpilot/issues/36)):** `scripts/launch_workspace.py` serves the bundled workspace on `127.0.0.1` using only the Python standard library, redirects `/` and `/demo/` to `demo/workspace.html`, and checks the required files for the installed revision via `--check`.
- **Seven-page presenter workspace ([#29](https://github.com/yusufduman78/mutantpilot/issues/29), [#30](https://github.com/yusufduman78/mutantpilot/issues/30), [#31](https://github.com/yusufduman78/mutantpilot/issues/31)):**
  1. [Workspace home](../demo/workspace.html) — a three-step classroom route (Dataset explorer, Prepared studies with **Open fold 1 study** and **Open fold 2 study**, and Review the results), plus a folded **Advanced** section with **Open a generated Python study** ([PR #51](https://github.com/yusufduman78/mutantpilot/pull/51), `demo/report-preview.js`), which validates and renders standalone HTML studies inside an isolated Shadow DOM preview.
  2. [Dataset explorer](../demo/explorer.html) ([#32](https://github.com/yusufduman78/mutantpilot/issues/32), [#53](https://github.com/yusufduman78/mutantpilot/issues/53)) — filters 1,084 avGFP rows across 233 positions, summarizes 1,169 cgreGFP records across 234 positions, and folds the labelled **Source evidence** checks described above (kept off-screen before class predictions because it shows archived avGFP outcomes).
  3. [History study](../demo/history.html) — compares two historical CSV training pools side by side on the same held-out fold. Choose a prepared scenario, click **Load scenario**, then **Reveal measurements** (`Fold 1 · 10 selections`: 84 vs 840 training rows, 0/10 shared, 0 vs 1 bright hit, random `1.02`; `Fold 2 · 25 selections`: 88 vs 880 training rows, 3/25 shared, 2 vs 3 bright hits, random `2.57`). Own CSV uploads sit in the folded **Use your own CSV** section. [Prepared scenarios](../demo/scenarios/README.md)
  4. [Selection replay](../demo/index.html) — builds single-fold shortlists with sealed/revealed states, JSON save/open round trips, and the embedded five-fold **Reference benchmark** chart.
  5. [Saved studies](../demo/library.html) — persists named browser studies across restarts, supports JSON import/export and same-fold/budget revealed comparison, and guards against stale browser tab overwrites via `navigator.locks` plus an `updatedAt` revision check with **Save as copy** ([PR #52](https://github.com/yusufduman78/mutantpilot/pull/52), `demo/study-library.js`).
  6. [Model benchmarks](../demo/benchmark.html) ([#26](https://github.com/yusufduman78/mutantpilot/pull/26), [#55](https://github.com/yusufduman78/mutantpilot/issues/55) / [PR #59](https://github.com/yusufduman78/mutantpilot/pull/59), [#54](https://github.com/yusufduman78/mutantpilot/issues/54)) — switches between weighted Spearman and mean bright hits at 25 selections across both assays, then offers two folded sections: **Do the two metrics agree?** (joint vs. marginal counts across 30 repeated splits, seed 42 kept separate) and **Does this result generalize?** (the coverage, validation-unit and published-comparison tables summarized above).
  7. [Model disagreements](../demo/disagreement.html) ([#34](https://github.com/yusufduman78/mutantpilot/issues/34)) — reproduces the 589 / 494 / 1 (`N121S`) rank-error breakdown and opens with **Try fold 2**, whose **Compare fold 2 shortlists** button loads the Fold 2 inversion.

The four recordings below were captured from the bundled pages with `scripts/record_demo_gifs.cjs` (offline Chromium, 1280 × 720 viewport, scaled to 960 px). Each image shows the final state of its recording; the link opens the animation.

![History study after revealing the Fold 2 scenario. The selected lists share 3 of 25 variants and recover 2.00 versus 3.00 bright hits](../docs/images/demo/history-reveal.png)

[History study animation](../docs/images/demo/history-reveal.gif)

![Model disagreements comparing the Fold 2 pair mean and published ESM-1v shortlists](../docs/images/demo/disagreement-fold2.png)

[Shortlist comparison animation](../docs/images/demo/disagreement-fold2.gif)

![Model benchmarks for cgreGFP with the metric conflict section open](../docs/images/demo/benchmark-metrics.png)

[Model benchmark animation](../docs/images/demo/benchmark-metrics.gif)

![Dataset explorer showing cgreGFP source evidence and coverage checks](../docs/images/demo/explorer-sources.png)

[Dataset explorer animation](../docs/images/demo/explorer-sources.gif)

- **Portable offline HTML report export ([#35](https://github.com/yusufduman78/mutantpilot/issues/35)):** Both workspace pages and study-library cards export standalone, print-ready HTML handouts. Sealed exports intentionally omit held-out measurements and single-fold bright-hit outcomes; revealing and exporting again produces the instructor copy with outcomes.
- **Standalone Python study runner & in-workspace preview ([#28](https://github.com/yusufduman78/mutantpilot/pull/28), [PR #51](https://github.com/yusufduman78/mutantpilot/pull/51)):** `scripts/run_avgfp_study.py` verifies the pinned avGFP archive, fits RidgeCV, gradient boosting, and random forest on the training folds, evaluates the held-out test fold (`1–5`) at the selected budget (`5`, `10`, or `25`), and writes a self-contained HTML study using `scripts/templates/avgfp-study.html` that can be opened directly or previewed on `demo/workspace.html` (verified end to end in CI with `MUTANTPILOT_RESEARCH_PYTHON`).

### Why single-fold demo shortlists differ from the aggregate benchmark

In the classroom replay and history comparison, a shortlist selects candidates within **one held-out avGFP fold** at a time and resolves tied prediction scores deterministically by **variant ID**. In contrast, the multi-fold research benchmark averages across **all five held-out folds** and applies **uniform tie-averaging** across all variants tied at the prediction cutoff (as well as fractional credit for ties at the measured top-10% brightness cutoff). Single-fold classroom outcomes and five-fold benchmark averages therefore measure different evaluation units and should be interpreted side by side rather than expected to match numerically.

### Scope boundary relative to prototype PR #8

[Prototype PR #8](https://github.com/yusufduman78/mutantpilot/pull/8) informed early design discussions. We exclude results unique to that unmerged branch. The headline evidence comes from the [two-assay course study](../docs/decisions/gfp-reporter-assay.md).

## Conclusion and recommendations

The retrospective analyses show that improvements in overall rank correlation and recovery under a fixed selection budget can diverge, even on the same held-out positions. The unadjusted pair mean and the sequence-based models offer useful within-assay baselines. The added ESM-1v component, local sequence context and availability of historical training data had assay- and metric-dependent effects. Disagreement among avGFP sequence models also provided an empirical signal of existing prediction error.

Future studies should evaluate fixed-budget recovery alongside overall ranking, establish transfer performance with a held-out protein, and test candidate selection prospectively under a predefined laboratory protocol.

### Team contributions

- **Yusuf Duman** analysed and prepared the experimental data and explored sequence information to help develop and assess models.
- **Ahmet Emir Coşkun** analysed variant information and prediction approaches, and developed and compared models.
- **İshak Bedir Yorgancı** developed and applied methods to evaluate and rank variants and created visualisations.

All three members took part in data selection, model experiments, and interpreting the results.

## References

- Sarkisyan, K. S., et al. *Local fitness landscape of the green fluorescent protein*. Nature, 2016. [DOI](https://doi.org/10.1038/nature17995) · [Figshare deposit](https://figshare.com/articles/dataset/Local_fitness_landscape_of_the_green_fluorescent_protein/3102154)
- Somermeyer, L. G., et al. *Heterogeneity of the GFP fitness landscape and data-driven protein design*. eLife, 2022. [DOI](https://doi.org/10.7554/eLife.75842)
- Notin, P., et al. *ProteinGym: Large-Scale Benchmarks for Protein Fitness Prediction and Design*. Advances in Neural Information Processing Systems 36 (NeurIPS 2023, Datasets and Benchmarks Track), pp. 64331–64379. [Paper](https://papers.nips.cc/paper_files/paper/2023/hash/cac723e5ff29f65e3fcbb0739ae91bee-Abstract-Datasets_and_Benchmarks.html) · [Repository at `144fe22`](https://github.com/OATML-Markslab/ProteinGym/tree/144fe22b07dfaeec2b366f2346203a9838a55b4c)
- Meier, J., et al. *Language models enable zero-shot prediction of the effects of mutations on protein function* (ESM-1v), NeurIPS 2021; distributed via ProteinGym and ProteinNPT benchmark archives. [ProteinGym releases](https://github.com/OATML-Markslab/ProteinGym#releases) · [ProteinNPT data release](https://github.com/OATML-Markslab/ProteinNPT#step-1-download-the-proteinnpt-data-files) · [Assay provenance and checksums](../docs/decisions/gfp-reporter-assay.md)

## Appendix A — Reproduce the results

### Offline verification suite (bundled checkout, no network required)

From the repository root (substitute `python3` or `py -3` as needed for your platform):

```sh
python scripts/launch_workspace.py --check
python scripts/evaluate_avgfp_budget.py
python -m unittest discover -s tests -v
node --test tests/test_avgfp_study.cjs tests/test_disagreement.cjs \
  tests/test_metric_conflict.cjs tests/test_generalization.cjs \
  tests/test_explorer_sources.cjs tests/test_evaluate.cjs
MUTANTPILOT_RESEARCH_PYTHON=python npm --prefix tests/browser test
```

Without the optional research environment, the standalone Python preview test is skipped. The [rehearsal guide](../docs/course-rehearsal.md#verify-a-headline-result) records expected results by revision. The following commands regenerate the sensitivity summary and browser bundles from checked-in files. Plotting uses Matplotlib 3.9.4.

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
python3 scripts/evaluate_avgfp_context.py \
  --output /tmp/avgfp_context_ablation.csv
python3 scripts/run_avgfp_study.py --fold 1 --budget 25 --output avgfp-study.html
python3 scripts/evaluate_avgfp_error_estimate.py --check
```

The last command reruns the nested disagreement-error study (about a minute) and compares both results files within `1e-6`.

To rebuild the editable presentation deck from source (`python-pptx` and Pillow required; built with python-pptx 1.0.2 and Pillow 13.0.0), and to re-record its demo GIFs (`npm ci --prefix tests/browser` and ffmpeg required):

```sh
python3 scripts/build_course_presentation.py
node scripts/record_demo_gifs.cjs
```

The A4 PDF of this report is tracked at `report/MutantPilot-Report.pdf` and is typeset from `report/mutantpilot-report.typ` with Typst 0.15.2. Install Typst, then run the following command.

```sh
typst compile report/mutantpilot-report.typ report/MutantPilot-Report.pdf
```

Teammate reproduction and rehearsal records are tracked in [Issue #7](https://github.com/yusufduman78/mutantpilot/issues/7) and [Issue #37](https://github.com/yusufduman78/mutantpilot/issues/37).

## Appendix B — Data and supporting information

The core data and scripts are pinned at [16c2399](https://github.com/yusufduman78/mutantpilot/tree/16c23996352ad5e2e25380f96d51c0c5e7b55750). The [presentation deck](../docs/MutantPilot-CENG461-Presentation.pptx), [presentation outline](../docs/course-presentation-outline.md), [rehearsal and verification guide](../docs/course-rehearsal.md), [local setup](../docs/local-setup.md), and [one-page result](../docs/metric-brief.pdf) accompany the report. The accepted [assay scope and checksums](../docs/decisions/gfp-reporter-assay.md) document the pinned source data. The additional workspace and published evidence audit are recorded at [d135f97](https://github.com/yusufduman78/mutantpilot/tree/d135f97c5ca8085ac0a9d20d80cdc8681f5c6c3d).

The report layout follows the [Gazi University Graduate School of Natural and Applied Sciences English thesis writing template](https://fbe.gazi.edu.tr/view/page/157656), adapted for a CENG461 group course report.
