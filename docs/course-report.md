# MutantPilot: Machine Learning-Based Protein Mutation Effect Prediction and Candidate Prioritization

CENG461 Bioinformatics · Fall 2026 · Group 16

Yusuf Duman, Ahmet Emir Coşkun, and İshak Bedir Yorgancı

Working course report. [Presentation outline](course-presentation-outline.md) · [Rehearsal and verification guide](course-rehearsal.md)

## Abstract

We evaluated retrospective prioritization on 1,084 avGFP and 1,169 cgreGFP substitutions with published fluorescence measurements. We withheld whole positions and assessed agreement with the full measured ranking and recovery of bright records at 25 selections per test fold. The simple amino-acid pair mean recovered an average of 3.110 bright avGFP records per fold in the original split, compared with a random expectation of 2.560. Adding an ESM-1v adjustment improved full-ranking agreement in 29 of 30 avGFP re-splits and improved fixed-budget recovery in 11. The two measures answer different questions and can favor different methods. The comparison concerns these measured panels and the evaluation protocol described below. [Accepted assay scope](decisions/gfp-reporter-assay.md) · [Fold-level results](../results/gfp_rank_vs_recovery.csv)

## Research question

For previously measured GFP variants, can a simple method that uses the original and replacement amino acids predict fluorescence more accurately than an overall training mean? How well does its ranking agree with the experiment compared with published ESM-1v scores?

Does adjusting the pair mean with ESM-1v improve recovery of the brightest measured variants when the evaluation allows 25 selections per test fold? We compare this endpoint with agreement across the full ranking in avGFP and cgreGFP. [Benchmark protocol](https://github.com/yusufduman78/mutantpilot/issues/13)

## Data and method

We used 1,084 previously measured single substitutions at 233 positions in the green fluorescent protein (GFP) from *Aequorea victoria*. We took the fluorescence-derived `DMS_score` from a pinned copy of the Sarkisyan assay and matched the published ESM-1v scores to the measurements by variant ID. All 1,084 variants matched. [Original experiment](https://doi.org/10.1038/nature17995) · [Pinned measurements](https://huggingface.co/datasets/OATML-Markslab/ProteinGym_v0.1/blob/4a4a77b/ProteinGym_substitutions/GFP_AEQVI_Sarkisyan_2016.csv) · [Published score archive](https://github.com/OATML-Markslab/ProteinNPT#step-1-download-the-proteinnpt-data-files)

The source contains 51,714 records. We excluded 50,630 records with more than one substitution. Every record had a nonblank, unique ID and a finite score. [Measurement audit](research/2026-12-02-gfp-measured-baselines.md#measurement-preparation)

We split positions into five groups and tested each group using means calculated from the other four. This kept every measurement at a test position out of that round's training data. We compared four ways to calculate a mean. For the rank comparison, we used the same test variants for both methods, computed Spearman correlation in each round, and weighted the average by the number of test variants. [Full method and results](research/2026-12-02-gfp-measured-baselines.md)

## Results

| Predictor | Mean absolute error on held-out positions |
| --- | ---: |
| Overall training mean | 0.375738 |
| Mean for the original amino acid | 0.364138 |
| Mean for the replacement amino acid | 0.354076 |
| Mean for the amino acid pair | **0.346192** |

The pair method reduced mean absolute error by 7.9% relative to the overall training mean. Its weighted rank agreement was 0.223, compared with 0.051 for the published ESM-1v scores. It placed 589 variants closer to their measured rank. ESM-1v was closer for 494, and one tied. [Rank comparison figure](../results/gfp_rank_comparison.png)

## Overall ranking and fixed-budget recovery

We repeated the comparison on 1,169 published cgreGFP single substitutions at 234 positions. Every analyzed variant in both assays had a matched ESM-1v score. Within each training fold, we centered the measured fluorescence and ESM-1v scores on their respective amino acid pair means, then fit one slope between the centered scores. For a held-out variant, the adjusted prediction adds the slope times its ESM-1v deviation from its training pair mean. Unseen pairs use the original pair fallback. [cgreGFP study](https://doi.org/10.7554/eLife.75842) · [Data provenance](research/2026-12-03-cgregfp-second-assay.md) · [Original adjustment](research/avgfp-pair-mean-esm-adjustment.md)

A bright hit belongs to the brightest 10% of the test fold, with the group size rounded up. The evaluation averages over uniform tie-breaking at both the measured brightness and prediction cutoffs. A uniform random selection at budget 25 has expected hits equal to 25 times the number of bright slots divided by the fold size. We give folds equal weight for hit counts and weight Spearman correlations by the number of test variants.

| Assay | Method | Weighted Spearman | Mean bright hits at 25 |
| --- | --- | ---: | ---: |
| avGFP | Pair mean | 0.2228 | 3.110 |
| avGFP | Pair mean + ESM-1v | 0.2392 | 3.000 |
| avGFP | Published ESM-1v | 0.0512 | 2.800 |
| avGFP | Random expectation | — | 2.560 |
| cgreGFP | Pair mean | 0.3969 | 3.800 |
| cgreGFP | Pair mean + ESM-1v | 0.4010 | 3.800 |
| cgreGFP | Published ESM-1v | 0.0012 | 3.200 |
| cgreGFP | Random expectation | — | 2.566 |

The table shows the original split (seed 42). To measure sensitivity to the choice of test folds, we repeated the comparison with seeds 100–129. Each seed reshuffles the measured positions before dealing them into five folds. Both fitted methods train on the same four folds and test on the same fifth fold. Every variant is tested once per seed.

| Assay | Rank agreement improved | Bright hits improved | Changes with opposite signs | Mean change in hits (range) |
| --- | ---: | ---: | ---: | ---: |
| avGFP | 29/30 | 11/30 | 18/30 | −0.107 (−0.800 to +0.800) |
| cgreGFP | 22/30 | 22/30 | 10/30 | +0.176 (−0.480 to +0.633) |

![Changes in Spearman correlation and mean bright hits across position splits. Positive rank changes often accompany negative hit changes in avGFP.](../results/gfp_rank_vs_recovery.png)

Each point represents one five-fold split. Positive values favor the adjusted pair mean. The fold-level table contains 310 records, including the random expectation and fitted ESM-1v coefficient. The mean Spearman gain across repeats was 0.0092 for avGFP and 0.0006 for cgreGFP. [Fold-level results at the verified revision](https://github.com/yusufduman78/mutantpilot/blob/9f6f1a9290257c2c5f101ae8addc9c18ebc97383/results/gfp_rank_vs_recovery.csv)

## What local sequence context adds on avGFP

We compared the random forest from the sequence-feature baseline with the same forest after removing its five local features. These describe mean hydropathy, volume, and flexibility, plus the fractions of glycine and charged residues, within five residues of the substitution. The remaining features describe the substitution and its chain position. All features come from the reference sequence and the substitution ID and are available before the held-out fluorescence is revealed. [Sequence-feature baseline](research/2026-12-06-gfp-sequence-feature-baseline.md) · [Ablation protocol](https://github.com/yusufduman78/mutantpilot/issues/11)

Both forests use 400 trees, a minimum of two samples per leaf, and random state 42. They were refit on the same training positions in each fold, with no tuning. We compared mean bright hits at 25 selections per fold as the primary metric and weighted Spearman as the secondary metric. We used the original five folds and repeated the analysis with five additional seeds (100–104). [Fold-level ablation results](../results/avgfp_context_ablation.csv)

The table and the checked-in CSV use the Windows x64 run with Python 3.13.9.

| Method | Original split, mean hits | Original split, weighted Spearman | Five additional splits, mean hits |
| --- | ---: | ---: | ---: |
| Pair mean | 3.11 | 0.2228 | 3.86 |
| Forest without local context | 3.60 | 0.3351 | 4.32 |
| Forest with local context | 4.00 | 0.3174 | 4.20 |
| Random expectation | 2.56 | — | 2.55 |

Adding context recovered 0.40 more hits per fold on the original split. Across the five additional splits, the paired change ranged from −1.20 to +1.00 hits per fold and averaged −0.12. The forest with context ranked variants more accurately than the pair mean on all six splits. Its hit count exceeded the pair mean on four. This gives a concrete follow-up for a separately measured reporter assay with the two forest configurations and selection budget fixed in advance.

A teammate reran all 30 fold results on macOS arm64 with Python 3.13.13 and the same pinned packages. The original split again gave 3.60 hits without context and 4.00 with context. Across the five additional splits the mean paired change was 0.00 hits on macOS and −0.12 on Windows. Both ranges were −1.20 to +1.00. Three fold-level forest hit counts differed by one. The fixed cohorts, brightness cutoffs, pair mean, and random expectations matched. The rerun also found no consistent advantage from adding local context. [Independent reproduction](https://github.com/yusufduman78/mutantpilot/pull/15#pullrequestreview-6210554282)

## Recovery with fewer training measurements

We kept the original five test folds fixed and varied only the number of training measurements available to the pair mean. For each of 50 seeds (1000–1049), we sorted the training records by variant ID and shuffled them separately for each test fold with Python’s `random.Random(5 * seed + fold)`. We took nested prefixes of 10%, 25%, and 50%, rounding the number of records down. Each trial reports the mean over its five test folds. We evaluated full training once and verified its per-variant predictions against the original archive. [Learning-curve protocol](https://github.com/yusufduman78/mutantpilot/issues/10) · [755 fold results](../results/avgfp_training_size.csv)

| Training data used | Trials | Mean bright hits at 25 | Trial SD | Trial range |
| --- | ---: | ---: | ---: | ---: |
| 10% | 50 | 2.416 | 0.672 | 0.994–3.985 |
| 25% | 50 | 2.568 | 0.640 | 1.400–4.247 |
| 50% | 50 | 2.757 | 0.637 | 1.517–4.000 |
| 100% | 1 | 3.110 | — | — |

At 25% training coverage the mean was 2.568 hits, close to the matched random expectation of 2.560. Full training recovered 0.550 more hits per fold than random. At each partial training size, the observed range spanned the random expectation. The ranges quantify sensitivity to which measurements are available under these five fixed folds. [avGFP learning curve](../results/avgfp_training_size.png)

### Repeat on cgreGFP

We applied the same four training fractions and 50 seeds to cgreGFP, preserving that assay’s original five position-held-out folds. Both full-data results matched the previously archived fold scores. Each assay defines its bright group from its own fluorescence scores. [cgreGFP fold results](../results/cgregfp_training_size.csv) · [Comparison protocol](https://github.com/yusufduman78/mutantpilot/issues/18)

| Training data used | avGFP mean hits | avGFP draws beating random | cgreGFP mean hits | cgreGFP draws beating random |
| --- | ---: | ---: | ---: | ---: |
| 10% | 2.416 | 19/50 | 3.803 | 46/50 |
| 25% | 2.568 | 24/50 | 4.005 | 50/50 |
| 50% | 2.757 | 28/50 | 4.037 | 50/50 |
| 100% | 3.110 | 1/1 | 3.800 | 1/1 |

![At 25% training size, cgreGFP’s mean recovery is above its random expectation while avGFP’s is close to random. Vertical lines show the range across the recorded training draws.](../results/gfp_training_size_comparison.png)

At 25% training coverage, mean recovery exceeded random by 1.439 hits per fold in cgreGFP and 0.008 in avGFP. The cgreGFP trial range at that size was 2.567–6.340 hits, against a random expectation of 2.566. Its mean rose slightly at 50% and fell to 3.800 with full training. These two measured panels support testing learning curves separately by assay. The repeated draws share fixed test folds and describe training-subset sensitivity.

## Interpretation and limitations

With a fixed budget, the value of the ESM-1v adjustment depended on the assay and the test split. For avGFP it improved mean rank agreement across repeats and reduced mean recovery at budget 25. This motivates evaluating recovery directly when the research question concerns a fixed shortlist. A follow-up could test the same endpoint on another GFP assay with the protocol specified before evaluation.

The 30 repeats reuse the same measurements, so their ranges and counts describe split sensitivity. Independent replication would require measurements from another assay. The pair and adjusted methods each learn from measurements of the assay being evaluated. Results concern previously measured single substitutions in these two reporter assays. Possible overlap with ESM-1v pretraining and uncertainty in individual published measurements were unquantified.

## Classroom replay

The replay compares two training histories within one archived avGFP fold at a time. Each list uses an ID-based tie-break for equal predictions. The research tables average prediction ties at the cutoff and summarize multiple folds. The prepared scenario results and the research averages therefore describe different evaluation units. [Demo guide](../demo/README.md) · [Prepared scenarios](../demo/scenarios/README.md)

The broader prototype informed the project discussion. The results here come from the accepted avGFP and cgreGFP scope and the merged evaluation artifacts. Model benchmark browsing and standalone study generation have separate review records. [Prototype PR #8](https://github.com/yusufduman78/mutantpilot/pull/8) · [Benchmark PR #26](https://github.com/yusufduman78/mutantpilot/pull/26) · [Study runner PR #28](https://github.com/yusufduman78/mutantpilot/pull/28)

## Team contributions

Yusuf Duman worked on the initial benchmark comparisons, report and archived-study replay. Ahmet Emir Coşkun implemented the sequence-feature baseline and documented its environment. İshak Bedir Yorgancı submitted the two-assay ranking and fixed-budget evaluations and the training-size comparison. These entries describe the contributions visible in the linked pull requests and are ready for team confirmation. [Sequence-feature PR #14](https://github.com/yusufduman78/mutantpilot/pull/14) · [Two-assay evaluation PR #15](https://github.com/yusufduman78/mutantpilot/pull/15) · [Training-size PR #21](https://github.com/yusufduman78/mutantpilot/pull/21) · [Replay PR #24](https://github.com/yusufduman78/mutantpilot/pull/24)

## Reproduce the results

For an offline check of the main fixed-budget comparison and the two classroom scenarios, use the commands and expected results in the [rehearsal and verification guide](course-rehearsal.md#verify-a-headline-result).

Run these commands from the repository root. Use `python` in place of `python3` if that is how Python is installed on your system. The avGFP scripts verify the pinned data and score hashes. The two-assay script uses the checked-in, hash-verified avGFP table and retrieves the pinned cgreGFP archive members. Matplotlib 3.9.4 was used to render the figures.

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
python3 -m unittest discover -s tests -v
```

To rerun the sequence-context ablation, install the versions below in a Python environment. The checked-in result uses Windows x64 with Python 3.13.9. The macOS arm64 run used Python 3.13.13 with the same pins. Compare the paired summaries when rerunning the forests across platforms. To keep the checked-in CSV available for comparison, pass `--output` with a different file path.

```sh
python3 -m pip install numpy==2.5.3 pandas==3.0.5 scipy==1.18.1 scikit-learn==1.9.1
python3 scripts/evaluate_avgfp_context.py
```

Teammate reproduction and feedback are tracked in [issue #7](https://github.com/yusufduman78/mutantpilot/issues/7).


## References

- Sarkisyan et al. *Local fitness landscape of the green fluorescent protein*. Nature, 2016. [Experiment and publication](https://doi.org/10.1038/nature17995)
- Somermeyer et al. *Heterogeneity of the GFP fitness landscape and data-driven protein design*. eLife, 2022. [Experiment and publication](https://doi.org/10.7554/eLife.75842)
- ProteinGym and ProteinNPT archives. The data release, score archive, checksums and license references are recorded with the analysis. [Assay provenance and references](decisions/gfp-reporter-assay.md)
