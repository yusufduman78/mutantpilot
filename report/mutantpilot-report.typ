#set document(title: "MutantPilot: Machine Learning-Based Protein Mutation Effect Prediction and Candidate Prioritization",
  author: ("Yusuf Duman", "Ahmet Emir Coşkun", "İshak Bedir Yorgancı"))
#set page(paper: "a4", margin: 25mm, numbering: "1")
#set text(font: "New Computer Modern", size: 11.5pt, lang: "en", region: "gb")
#set par(justify: true, leading: 0.8em, spacing: 1.25em)
#set heading(numbering: "1.1")
#show heading: set block(above: 1.5em, below: 0.85em)
#show heading.where(level: 1): set text(size: 13pt)
#show heading.where(level: 2): set text(size: 11pt)
#set list(indent: 0.8em, body-indent: 0.6em, spacing: 0.75em)
#set enum(indent: 0.8em, body-indent: 0.6em, spacing: 0.75em)
#show link: set text(fill: rgb("#12427a"))
#show raw: set text(font: "DejaVu Sans Mono", size: 1.02em)
#show raw.where(block: true): it => block(width: 100%, inset: (left: 9pt, y: 3pt),
  stroke: (left: 0.6pt + luma(140)), { set par(justify: false); set text(size: 8pt); it })

#set table(stroke: none, inset: (x: 5pt, y: 3.6pt))
#show table: set text(size: 9.5pt)
#show table: set par(justify: false, leading: 0.45em)
#set figure(gap: 0.7em)
#show figure: set block(above: 1.3em, below: 1.3em)
#show figure.where(kind: table): set figure.caption(position: top)
#show figure.caption: it => block(width: 100%, {
  set text(size: 9pt)
  set par(justify: false)
  align(center)[*#it.supplement #context it.counter.display(it.numbering).* #it.body]
})

#let T = table.hline(stroke: 0.9pt)
#let M = table.hline(stroke: 0.45pt)
#let tbl(cols, al, head, ..rows, caption: none) = figure(caption: caption,
  table(columns: cols, align: al, T, table.header(..head.map(h => strong(h)), M), ..rows, T))

#let repo = "https://github.com/yusufduman78/mutantpilot/"
#let cur = "f36f28f8bf3e27c164e3936d370f25b50a9eb2bd/"
#let pin = "16c23996352ad5e2e25380f96d51c0c5e7b55750/"
#let doc(p, t) = link(repo + "blob/" + cur + p, t)
#let data(p, t) = link(repo + "blob/" + pin + p, t)
#let issue(n) = link(repo + "issues/" + str(n), "issue #" + str(n))
#let pr(n) = link(repo + "pull/" + str(n), "PR #" + str(n))

// ---------------------------------------------------------------- title
#align(center)[
  #set par(justify: false, leading: 0.5em)
  #block(width: 92%, text(size: 17pt, weight: "bold")[MutantPilot: Machine Learning-Based Protein Mutation Effect Prediction and Candidate Prioritization])
  #v(0.7em)
  #text(size: 11.5pt)[Yusuf Duman, Ahmet Emir Coşkun, and İshak Bedir Yorgancı]
  #v(0.2em)
  #text(size: 10pt)[CENG461 Bioinformatics, Fall 2026, Group 16]
]
#v(1.2em)

#block(inset: (x: 9mm))[
  #set text(size: 10.5pt)
  #align(center, text(weight: "bold", size: 10.5pt)[Abstract])
  We analysed 2,253 previously assayed single point mutations in two sets of green fluorescent proteins — 1,084 avGFPs (233 positions) and 1,169 cgreGFPs (234 positions) — to evaluate past prediction performance and mutation choice. We compared (i) global rankings (weighted Spearman’s correlation) and (ii) top 10% of test set variants recovered after 25 choices per test set fold. For the original avGFP data, the amino-acid pair mean computed from training data reduced mean absolute error by 7.9% relative to the training average and recognised 3.110 ‘bright’ mutations per test fold — both better than published ESM-1v (2.800) and random (2.560) choices. A sequence-based random forest recognised 4.000 ‘bright’ mutations per test fold and gave a weighted Spearman’s of 0.3174. Adding a linear ESM-1v component to the pair mean improved weighted Spearman’s for 29/30 re-sampled avGFP position test sets (median +0.0084) but improved recognition of ‘bright’ mutations for just 11/30 test sets (median −0.100). For 11/30 test sets both improved and for 1 test set both deteriorated. For 18/30 (60%) there were conflicting changes (none showed no change). On the original split (seed 42) we obtained +0.0164 and −0.110 for the two measures (also conflicting).

  For cgreGFP, weighted Spearman’s was marginally improved for 22/30 test sets and top 10% ‘bright’ mutations were similarly improved for 22/30 (mean +0.176). Both were improved for 17/30 (57%) and reduced for 3/30 (10%). Ten of 30 (33%) showed conflicting changes (again none showed no change). On the original split (seed 42), both were +0.0041 and 0.000 (tie). At 25% training data, avGFP recognised an average of 2.568 ‘bright’ mutations — near the expected 2.560 recognised by random choice — whereas cgreGFP recognised more (mean 4.005) and all 50 sub-samples recognised more than expected (2.566). Different approaches may work best for different applications — for avGFP, variation in three sequence-derived models provided a better means to assess how much a random forest deviated from experimental data than a single ‘expected’ measure. In a pre-registered nested position test analysis, the overall mean absolute deviation was reduced (from 0.279 to 0.246) and the variable measure was better than the fixed measure across all 5 outer test set cross-validations. However, no models were tested on alternative proteins. Published ProteinGym zero-shot ESM-1v Spearman’s correlations (avGFP = 0.103, cgreGFP = 0.064) are shown but not combined with our results. As stated, all results relate to these two stored single point mutagenesis data-sets and do not suggest any ability to inform new experiments without further experimentation.
]

= Research question

+ *Held-out baseline accuracy and ranking:* With whole sequence positions held out, can models which include both wild-type and mutated amino-acids (and sequence information) provide better predictions and rankings of single amino-acid GFP mutations than both the training set average and published zero-shot ESM-1v models?
+ *Whole-list ranking versus fixed-budget recovery:* Does using ESM-1v to modify the amino-acid pair mean help recognise more of the most ‘bright’ mutations from amongst 25 choices made for each test set fold? And how often do both the overall list Spearman’s correlations and top 25 mutations agree across different ways of dividing avGFP and cgreGFP data?
+ *Feature context and training-history sensitivity:* How do local sequence information and small amounts of training data affect recognition of ‘bright’ mutations where a specific number of variants are to be analysed?
+ *Model disagreement as an error signal:* For avGFP can we use differences between three sequence models to more effectively assess how much a random forest model differs from experimental data than using a single ‘expected’ measure of model error?

= Data and method

We analysed two published single point mutagenesis data-sets on their respective fluorescence measurement scales and related each data point to its corresponding published zero-shot `ESM1v_ensemble` value using the curated `mutant` identifier (@tab-data).

#tbl((auto, 1fr, 30mm, auto, auto), (left, left, right, right, right),
  ([Assay], [Source and readout], [Retained single substitutions], [Held-out positions], [ESM-1v match]),
  [avGFP \ (_Aequorea victoria_)], [Sarkisyan et al. (_Nature_, 2016); ProteinGym v0.1 (`4a4a77b`) `DMS_score` (range 1.299–4.114, median 3.649)], [1,084 (excluded 50,630 multi-substitutions from 51,714 rows)], [233], [1,084 / 1,084],
  [cgreGFP \ (_Clytia gregaria_)], [Somermeyer et al. (_eLife_, 2022); ProteinNPT single-substitution `DMS_score` + ProteinGym v1.1 ESM-1v], [1,169], [234], [1,169 / 1,169],
  caption: [Datasets used in this study.]) <tab-data>

We checked for any missing or duplicated identifiers and non-finite fluorescence values. Every retained record passed. All 1,084 avGFP data-points are listed on the off-line browser. For cgreGFP, 5-fold information is provided for 1,169 data-points.

Browser-verified information is shown separately from information that we have stored about the data archive. For avGFP, the browser confirms the number of data-points and positions retained, one fold per position, full ESM-1v information and the range of scores. Additional information stored includes numbers of source data-points, and exclusions for multi-point mutations; checks of both identifiers and scores; and a secured SHA-256 checksum. Neither ESM-1v pre-training overlap nor bar-code variability information is available. For cgreGFP, two verifications can be re-executed and three are based on the audit information — two are unavailable. If there are inconsistencies between archive and packaged information then a message is shown above the _Source evidence_ section.

Positions were sorted and then randomly permuted using `random.Random(42)`. All positions were divided into five sets. In each case one set was excluded and models were trained on the remaining four. There were 47, 47, 47, 46 and 46 positions (or 244, 204, 216, 205 and 215 variants) in the five sets for avGFP. Each variant was predicted in turn when its set was excluded. We compared the following methods.

- *Training-mean baselines:* Initially we made four predictions — the overall training mean, the original amino-acid mean, the replacement amino-acid mean and the amino-acid pair mean. Where a test variant pair was not present within training data we used original amino-acid and then global averages. This was necessary for 22 of 1,084 excluded avGFP variants.
- *ESM-1v adjustment of the pair mean:* For each amino-acid pair we subtracted the training average from both training fluorescence and ESM-1v values. A single linear slope was then fitted to the resulting two corrected variables. For excluded variants, the difference between their ESM-1v value and the training average for their amino-acid pair is multiplied by the slope and added to the fluorescence average for the pair. Again, where pairs are not present within training data we use the original amino-acid and then global averages.
- *Sequence-only supervised estimators (avGFP):* We selected 67 characteristics relating to both the original amino-acids (from UniProt P42212) and variant, including information on which amino-acid is substituted, BLOSUM62 and Grantham scores as well as eight physicochemical scale differences for the substitution, sequence position, and an 11-residue window. We analysed three different methods -- RidgeCV, gradient boosting and a random forest of 400 trees (`min_samples_leaf=2`, `random_state=42`) -- to compare their performance.

= Results

== Held-out avGFP baselines and sequence-feature models

On the original five-fold avGFP split (1,084 variants), grouping training examples by pairs of amino acids produced the lowest mean absolute errors of any of the four training-derived predictors — being 7.9% and 2.23% less than the overall training and best single amino acid means respectively (@tab-base).

#tbl((1fr, auto, auto, auto), (left, right, right, right),
  ([Predictor], [Mean absolute error], [Weighted Spearman], [Mean bright hits at 25]),
  [Overall training mean], [0.375738], [—], [—],
  [Mean for the original amino acid], [0.364138], [—], [—],
  [Mean for the replacement amino acid], [0.354076], [—], [—],
  [Mean for the amino acid pair], [*0.346192*], [0.2228], [3.110],
  [Published ESM-1v ensemble], [—], [0.0512], [2.800],
  [RidgeCV (67 sequence features)], [—], [0.2888], [— _(not in ablation table)_],
  [Gradient boosting (67 sequence features)], [—], [0.2829], [— _(not in ablation table)_],
  [Random forest (67 sequence features)], [—], [*0.3174*], [*4.000*],
  [Uniform random expectation], [—], [—], [2.560],
  caption: [Held-out positions, avGFP ($n$ = 1,084).]) <tab-base>

All saved models can be compared based on both weighted Spearman’s and restricted retrieval measures. As previously indicated the ablation table contains fixed-budget recovery counts for random forest. Fixed-budget recovery results for RidgeCV and gradient boosting are marked as ‘Not reported’, but can be investigated by examining the relevant model specific predictions (see Model disagreements).

== Per-variant rank errors and shortlist disagreements

Comparison of model and actual rankings (on a 0--100 scale with average ranks used to break ties) revealed that for 589 (54.3%) of 1,084 avGFP variants the pair mean was closer to actual rankings than published ESM-1v. Conversely, for 494 (45.6%) variants ESM-1v was closer and for 1 variant (N121S) they were equal. Differences were 28.48 and 32.25 rank-percentile points for pair mean and ESM-1v respectively. For cgreGFP ($n$ = 1,169) the pair mean was closer for 692 variants (59.2%) and ESM-1v for 473 — with 4 variants equal. Differences were 24.31 and 33.06 rank percentage points.

Analysis of individual test sets shows that models which perform well in terms of ranking can fail to perform as well for particular sets of test examples. For instance, for avGFP Fold 2 ($n$ = 204) the pair mean produced a higher rank correlation (0.2389) than published ESM-1v (0.0547) and was closer to actual rankings for 117 of 204 variants (compared to 87 for ESM-1v). However, published ESM-1v recognised more ‘bright’ hits (5.00) in the top 25 test examples than the pair mean (3.00) -- surpassing the expected 2.574 ‘bright’ hits for a randomly selected set of 25 test examples. Across all five avGFP model test sets, numbers of ‘bright’ hits in the top 25 test examples were [4.00, 3.00, 1.80, 4.50, 2.25] (sum 15.550, mean 3.110) for the pair mean and [2.00, 5.00, 2.00, 2.00, 3.00] (sum 14.000, mean 2.800) for ESM-1v.

== Overall ranking and fixed-budget recovery

We also compared the pair mean and ESM-1v modified pair mean for 1,169 cgreGFP single amino acid replacements at 234 sites and 1,084 avGFP variants. A ‘bright’ hit is in the top 10% (rounded up to the nearest integer, `ceil(n / 10)`) of a given test set. Averaging occurs across all tie-breaking approaches at both the measured brightness threshold and the prediction cutoff. As noted above, a randomly chosen set of 25 test examples is expected to include `25 × bright_slots / fold_size` ‘bright’ hits. As outlined, we compute weighted Spearman’s correlations (weighted by the number of test examples in each test set) and equally weight the five model test sets to determine an average number of ‘bright’ hits (@tab-seed42).

#tbl((auto, 1fr, auto, auto), (left, left, right, right),
  ([Assay], [Method], [Weighted Spearman], [Mean bright hits at 25]),
  [avGFP ($n$ = 1,084)], [Pair mean], [0.2228], [3.110],
  [], [Pair mean + ESM-1v], [0.2392], [3.000],
  [], [Published ESM-1v], [0.0512], [2.800],
  [], [Random expectation], [—], [2.560],
  M,
  [cgreGFP ($n$ = 1,169)], [Pair mean], [0.3969], [3.800],
  [], [Pair mean + ESM-1v], [0.4010], [3.800],
  [], [Published ESM-1v], [0.0012], [3.200],
  [], [Random expectation], [—], [2.566],
  caption: [Overall ranking and fixed-budget recovery on the original split (seed 42).]) <tab-seed42>

To investigate how model predictions vary with different test set partitions we additionally analysed the pair mean and ESM-1v modified pair mean for 30 further randomly created five-way partitions (seeds 100--129) to give a total of 310 test set rows (including seed 42). Again, both methods were fitted and tested using the same partitions for each analysis. A separately archived summary presents information for both the original (seed 42) and re-analysed partitions together with inter-quartile (central 50%, Q1--Q3) and full ranges (@tab-repeat).

#[
#show table: set text(size: 8pt)
#tbl((15mm, 27mm, 1fr, 1fr, 1fr, 1.45fr, 1.45fr, 18mm), (left, left, right, right, right, right, right, right),
  ([Assay], [Metric (adjusted minus pair mean)], [Original split (seed 42)], [Repeat mean ($n$ = 30)], [Repeat median], [Central 50% (Q1 to Q3)], [Observed range], [Improved / tied / declined]),
  [avGFP], [Weighted Spearman], [+0.0164], [+0.0092], [+0.0084], [+0.0049 to \ +0.0121], [−0.0022 to \ +0.0220], [29 / 0 / 1],
  [], [Mean bright hits at 25], [−0.110], [−0.107], [−0.100], [−0.400 to \ +0.188], [−0.800 to \ +0.800], [11 / 0 / 19],
  M,
  [cgreGFP], [Weighted Spearman], [+0.0041], [+0.0006], [+0.0009], [−0.0003 to \ +0.0021], [−0.0077 to \ +0.0046], [22 / 0 / 8],
  [], [Mean bright hits at 25], [0.000], [+0.176], [+0.200], [−0.033 to \ +0.342], [−0.480 to \ +0.633], [22 / 0 / 8],
  caption: [Change from the pair mean to the ESM-1v adjusted pair mean; repeats use $n$ = 30 splits.]) <tab-repeat>
]

As described above, each metric is analysed in turn. Combining the two sets of metrics across the 30 re-analyses (seeds 100--129) allows assessment of whether the metrics increased or decreased together, or in opposing ways (@tab-joint).

#tbl((1fr, auto, auto), (left, right, right),
  ([Joint direction outcome across 30 repeated splits (seeds 100--129)], [avGFP ($n$ = 1,084)], [cgreGFP ($n$ = 1,169)]),
  [Both metrics improve], [11 (37%)], [17 (57%)],
  [Both metrics decline], [1 (3%)], [3 (10%)],
  [Opposite directions], [*18 (60%)*], [*10 (33%)*],
  [At least one metric unchanged], [0], [0],
  caption: [Joint direction of the two metrics across 30 repeated splits (seeds 100--129).]) <tab-joint>

For cgreGFP, weighted Spearman’s was improved in 22/30 re-analyses and ‘bright’ hits also improved in 22/30. Both were improved in 17/30 re-analyses (57%) and both decreased in 3/30 (10%). For 10/30 re-analyses (33%) the metrics changed in opposing ways. Both re-analysed medians were positive but both inter-quartile ranges included zero. For avGFP, metrics changed in opposing ways in 18/30 re-analyses (60%) — with both improved in 11/30 and both decreased in 1/30. As mentioned above, for the original analysis (seed 42) avGFP showed opposing changes (+0.0164 Spearman and −0.110 hits) and for cgreGFP hits were unchanged (+0.0041 Spearman and 0.000 hits).

Each point in @fig-delta corresponds to one 5-way division. Positive values favour the ESM-1v adjusted pair mean. As stated, all 30 re-analyses utilise the same information and show how model outputs differ for different divisions — they are not further experimental results.

#figure(image("figures/fig1.png", width: 100%),
  caption: [Change in weighted Spearman correlation and in mean bright hits at 25 when the ESM-1v adjustment is added to the pair mean.]) <fig-delta>

#figure(image("figures/fig2.png", width: 100%),
  caption: [Sensitivity of the archived GFP results. Panels A--B compare the adjusted pair mean with the pair mean across 30 splits; panels C--D show training draws.]) <fig-sens>

== What local sequence context adds on avGFP

Both a 67-variable random forest and a corresponding forest with the five region-specific variables (average hydropathy, volume and flexibility plus fractions of glycine and charged amino acids in 5 residues around a mutational position) excluded were analysed. The resulting 62 variables describe both a mutation and where it occurs. Both forests were set to construct 400 trees and require at least two samples in each tree terminal node. Both models were re-fitted (without hyperparameter tuning) for the initial division (seed = 42) and five more divisions based on positions (seeds = 100--104). The random state was 42. As described and in a checked CSV file, analysis was conducted on Windows x64 employing Python 3.13.9 and supporting libraries: numpy 2.5.3, pandas 3.0.5, scipy 1.18.1 and scikit-learn 1.9.1 (@tab-ablation).

#tbl((52mm, 1fr, 1fr, 1fr), (left, right, right, right),
  ([Method], [Original split, mean hits at 25], [Original split, weighted Spearman], [Five additional splits, mean hits at 25]),
  [Pair mean], [3.11], [0.2228], [3.86],
  [Forest without local context], [3.60], [0.3351], [4.32],
  [Forest with local context], [4.00], [0.3174], [4.20],
  [Random expectation], [2.56], [—], [2.55],
  caption: [Local-context ablation of the avGFP random forest.]) <tab-ablation>

Including local information improved ‘bright’ hits by +0.40 per fold for the original analysis (from 3.60 to 4.00) but decreased weighted Spearman’s (from 0.3351 to 0.3174). For additional analyses, changes in hits per fold varied between −1.20 and +1.00 with an average of −0.12. Both forests performed better than the pair mean for weighted Spearman’s for all six analyses and better than the pair mean for ‘bright’ hits for four of six analyses.

A teammate independently reanalysed all 30 fold analyses using macOS (arm64) and Python 3.13.13 (with identical locked software packages). Again 3.60 and 4.00 hits were identified for the original analysis (without and with local information respectively). For further analyses, the mean change was zero (as opposed to −0.12 on Windows) and ranges remained unchanged (−1.20 to +1.00). Three of the forest hit-totals differed by one hit between the two systems. All else — groups, ‘bright’ thresholds, pair means and expected hits — were identical. On neither system was there a consistent benefit of incorporating the five local variables to improve hits.

== Recovery with fewer training measurements

Keeping the original five test-fold sets for avGFP, we modified the amount of training data employed to calculate the pair mean. For 50 seeds (1000--1049), appropriate training data was sorted by variant and then randomly shuffled for each analysis using `random.Random(5 * seed + fold)`. Initial sections (floored) of 10%, 25% and 50% of each shuffled training data set were then taken. As previously reported, analysing with all training data (100%) produced one analysis and exactly reproduced previously stored predictions (@tab-size).

#tbl((1fr, auto, auto, auto, auto, auto), (left, right, right, right, right, right),
  ([Training data used], [Trials], [Mean bright hits at 25], [Median (Q1 to Q3)], [Trial SD], [Observed range]),
  [10%], [50], [2.416], [2.216 (1.952 to 2.782)], [0.672], [0.994–3.985],
  [25%], [50], [2.568], [2.500 (2.140 to 2.975)], [0.640], [1.400–4.247],
  [50%], [50], [2.757], [2.767 (2.317 to 3.225)], [0.637], [1.517–4.000],
  [100%], [1], [3.110], [3.110 (single run)], [—], [—],
  caption: [avGFP bright-variant recovery by share of training data.]) <tab-size>

With 25% of training data, avGFP returned mean hits of 2.568 (median 2.500) — near to the expected value of 2.560 — and 24/50 exceeded random. With 100% training data 0.550 more ‘bright’ hits per fold were recognised than expected by random. For all three training data fractions, observed hit-ranges covered the random expected value and suggested that which training data was used to construct the pair mean for each of the five original partitions did indeed affect model learning.

#heading(level: 3, numbering: none)[Repeat on cgreGFP]

Again using the same four training data fractions and 50 seeds, we analysed cgreGFP (retaining its original five partitions and applying a top-10% ‘bright’ cut-off within each analysis fold) and identified alternative model learning behaviour (@tab-two, @fig-size). As for avGFP, both 100% analyses reproduced previously stored aggregate results.

#tbl((27mm, 1fr, 1fr, 1fr, 1fr), (left, right, right, right, right),
  ([Training data used], [avGFP mean hits (median)], [avGFP draws beating random (2.560)], [cgreGFP mean hits (median)], [cgreGFP draws beating random (2.566)]),
  [10%], [2.416 (2.216)], [19 / 50], [3.803 (3.779)], [46 / 50],
  [25%], [2.568 (2.500)], [24 / 50], [4.005 (3.835)], [50 / 50],
  [50%], [2.757 (2.767)], [28 / 50], [4.037 (4.000)], [50 / 50],
  [100%], [3.110 (3.110)], [1 / 1], [3.800 (3.800)], [1 / 1],
  caption: [Training-size comparison of the two assays.]) <tab-two>

#figure(image("figures/fig3.png", width: 94%),
  caption: [Bright-variant recovery by training size and GFP assay.]) <fig-size>

At 25% training data cgreGFP recognised 1.439 more ‘bright’ mutations per test set fold (mean 4.005, median 3.835, range 2.567--6.340; 50/50 >2.566) than random. By contrast, avGFP recognised just 0.008 more ‘bright’ mutations per test set fold (24/50 >2.560) than random. Moreover, mean cgreGFP ‘bright’ mutation recognition improved further at 50% training data (4.037) and fell back to 3.800 at 100%. As shown, different experiments exhibit differing learning behaviours and each should be analysed separately.

== Does model disagreement predict prediction error?

Where three sequence models differ for a particular mutation, does the random forest tend to generate a prediction that is further away from the data for that mutation? As mentioned earlier, for the archived avGFP data it did. Separately splitting data for each test set at the median of the spread (range) of predictions from three models (RidgeCV, gradient boosting and random forest) — with ties placed in the lower half — revealed that 543 data-points were in the lower half and had mean absolute forest predicted error of 0.206. Conversely, 541 data-points were in the upper half and had mean error of 0.482. Again, the same pattern was seen for all five test sets. Having recognised this pattern we pre-registered a further analysis.

*Pre-registered rule.* Before undertaking our analysis we stored (in commit #link(repo + "commit/34d3bf4", raw("34d3bf4"))) the analysis criteria, models and criteria for declaring success — and did not alter them. Two different estimates of each mutation’s absolute random forest error were then compared:

- *Constant:* the median absolute error from the calibration data.
- *Spread estimate:* A median (quantile 0.5) regression of absolute error on the prediction range, \ `QuantileRegressor(quantile=0.5, alpha=0, solver="highs")`.

For each outer test set position split, both error estimates were trained using only inner out-of-fold predictions from outer training data. Three models were re-fitted using three of four training set folds and scored on the fourth. None of the outer test set positions participated in model fitting or adjustment. Error estimates then used the archived outer test set predictions. The measure was the mean absolute difference between model-predicted and true absolute errors — one value per data-point. To declare success the overall mean difference was required to be reduced and at least 4 of 5 outer test set folds required to show improvement. No p-value was computed (@tab-error).

#tbl((1fr, auto, auto, auto, auto), (left, right, right, right, left),
  ([Outer fold], [Held-out records], [Constant], [Spread estimate], [Outcome]),
  [1], [244], [0.250], [0.207], [win],
  [2], [204], [0.387], [0.355], [win],
  [3], [216], [0.259], [0.230], [win],
  [4], [205], [0.265], [0.226], [win],
  [5], [215], [0.243], [0.224], [win],
  M,
  [*Pooled*], [*1,084*], [*0.279*], [*0.246*], [*5 wins, 0 ties, 0 losses*],
  caption: [Error of the two absolute-error estimators by outer fold.]) <tab-error>

As noted, the overall mean difference was reduced by 0.033 `DMS_score` units (\~12%). However, this does not guarantee that the spread was closer than the constant for all entries -- in fact, the spread was closer for 608 entries and further for 476. Replacing the range with the standard deviation of the three model predictions also produced identical overall results to three decimal places and successfully improved all five outer folds. However, this was an exploratory analysis and was not used to make decisions. For instance, the three model predictions for variant A226D (partition 1) differ by 0.303 units. This leads to an estimated absolute error of 0.281 (interpreted as a median -- around half of such entries are further away from data than this). The forest predicted 3.517 and the measured score was 3.263 -- an error of 0.254. The constant predicted 0.155 for all entries in this partition.

As mentioned, this analysis is confined to one set of archived data and the hypothesis was developed following examination of these data -- thus it does not constitute independent replication. Further, whilst three of the four partitions were used to re-train models, the archived external test models were trained on all four. For four of five outer folds, the mean data spread and mean forest error were greater for the calibration data than for external test data. Finally, the internal re-analyses rely on specific locked package versions associated with archived results.

== What generalizes and what was not tested

Every fitted comparison trains and tests on the same protein. The cgreGFP analysis repeats the avGFP protocol with separate model fits to cgreGFP data. The archive contains no cross-protein fit (@tab-scope).

#tbl((1fr, auto, auto), (left, left, left),
  ([Question], [Assays], [Repeats on the same records]),
  [Does the ESM-1v adjustment help the pair mean?], [avGFP; cgreGFP], [Seed 42 + 30 reshuffled splits each],
  [Do sequence-feature models rank avGFP better than the pair mean?], [avGFP], [Seed 42 only],
  [Does local sequence context help the random forest?], [avGFP], [Seed 42 + 5 reshuffled splits],
  [How much does a smaller training history cost?], [avGFP; cgreGFP], [50 draws at each of 10%, 25% and 50%],
  [Does a model fitted on one GFP rank the other?], [—], [*Not run*],
  caption: [What was tested and what was not.]) <tab-scope>

As noted above, sequence-based models were trained using only avGFP data and are thus not analysed for cgreGFP. Overall bright hit results for both RidgeCV and gradient boosting are labelled _Not reported_ since they were not tabulated.

ProteinGym provides zero-shot ESM-1v (ensemble) Spearman scores of 0.103 and 0.064 for avGFP and cgreGFP respectively (commit `144fe22`) — compare with our stored values of 0.0512 and 0.0012. Again we did not combine or subtract scores. ProteinGym provides two lists of ranked items (primarily sets of multiple mutations) — 51,714 and 24,515 for avGFP and cgreGFP respectively — whilst here only single mutations (weighted by fold size within out-of-sample folds) are ranked. Both agree that there are 1,084 and 1,169 single mutations and in both instances zero-shot ESM-1v Spearman scores are below 0.11.

= Interpretation and limitations

*Metric alignment matters for fixed shortlists.* With a cap of 25 variants selected, the ESM-1v adjusted pair mean enhanced the overall Spearman score for 29 of 30 avGFP divisions and enhanced average bright hits for 11 of 30 (median −0.100). When applying a cap to selected variants for further analysis, it is important to directly evaluate how effective a selection is — rather than infer selection efficacy from correlations of fully-rank ordered sets.

*Empirical sensitivity versus independent replication.* Both panels contain 1,084 avGFP and 1,169 cgreGFP single point mutations. Both 30 repeated site splits and 50 partial histories also use the same data (and the 50 partial histories also use the same test divisions). Consequently, statistics and ‘wins’ reflect responses to the two data-sets for both divisions and training data — and do not indicate any further protein-specific re-sampling.

*Within-assay training scope and single-substitution boundary.* All models (pair mean and ESM-1v modified pair mean, and sequence-based) use fluorescence data from the same experiment used to analyse them. 50,630 rows containing multiple mutations from Sarkisyan avGFP were not analysed and interactions between mutations were not analysed.

*Unquantified pretraining overlap and measurement noise.* We did not analyse potential intersections between ESM-1v pretraining data and GFP sequence information. Both the hand-checked ProteinGym and ProteinNPT tables provide one fluorescent measurement per genotype — and do not relay any specific variant experimental information (for example, using barcodes) regarding experimental variation.

*Error estimates are validated inside the panel only.* Whilst a ‘disagreement’ based measure achieved a pre-determined level of performance for avGFP, the hypothesis was based on the same data and was not tested against any other experiment or protein.

*No cross-protein test.* No models were trained using one green fluorescent protein type and analysed using another — therefore cross-protein generalisation has not been analysed.

*Practical limits on laboratory claims.* All analyses and re-analyses undertaken in MutantPilot use existing data. Any claims concerning predicted efficiencies, time and cost-savings associated with mutant analysis should be independently verified in the laboratory using a defined protocol.

= Interactive classroom workspace and software deliverables

All software is integrated on `main` at `16c2399` and operates without connecting to the internet, using the same confirmed avGFP and cgreGFP data described above.

The web interface has been re-designed to facilitate presentation on laptops and projectors. Each page displays key results or actions first and supplementary information is hidden in collapsible tabs. Seven pages are organised under five categories -- Home, Studies, Data, Results and Reference. The web pages are optimised for computer displays and are fully viewed (with all tabs expanded) at 1280px without horizontal overflow or console errors. The interface does not support smaller phones -- at 390px, four pages exceed the phone width.

*One-command local launcher.* `scripts/launch_workspace.py` launches the packaged working area on `127.0.0.1` using just the Python standard library. It maps both `/` and `/demo/` to `demo/workspace.html`, and checks all 56 working area files using `--check`.

*Seven-page presenter workspace:*

+ *Workspace home* --- Three parts provide a guided workflow (Dataset explorer, prepared studies with _Open fold 1 study_ and _Open fold 2 study_, and Review the results), together with a collapsible advanced part allowing users to open and check a generated Python study. `demo/report-preview.js` validates and displays the self-contained HTML in an isolated Shadow DOM.
+ *Dataset explorer* --- Filters 1,084 avGFP rows (233 sites) and summarises 1,169 cgreGFP records (234 sites). It also collapses (and prior to class use hides) the labelled _Source evidence_ details outlined above -- since this displays past avGFP experimental results.
+ *History study* --- Two previously saved training CSVs are shown for comparison using a common test set. Clicking on any of the named examples and then _Load scenario_ will show details — then click _Reveal measurements_ to see Fold 1 — 10 variants (84 vs 840 training rows) — 0 of 10 in common — 0 vs 1 ‘bright’ matches — random = 1.02; and Fold 2 — 25 variants (88 vs 880 training rows) — 3 of 25 in common — 2 vs 3 ‘bright’ matches — random = 2.57. Users can also load their own CSVs (see _Use your own CSV_).
+ *Selection replay* --- Both concealed and visible selections can be created and saved/restored using JSON. A 5-fold ‘Reference’ analysis is also provided.
+ *Saved studies* --- Custom examples can be saved in web-browsers and later reloaded. Comparisons can be made for identical test-folds and budgets. To prevent users from accidentally overwriting edits across browser tabs, ‘locks’ (`navigator.locks`) and an `updatedAt` variable are used to offer a ‘Save as copy’ facility (see `demo/study-library.js`).
+ *Model benchmarks* --- Switching between weighted Spearman and average ‘bright’ match metrics occurs for 25 selections for both studies. Following sections investigate whether the two metrics concur (comparing both common and distinct values across 30 re-sampled test-sets — with separate storage of `seed=42`) and whether findings can be extended (summarising the above ‘coverage’, ‘validation’ and ‘comparison’ tables).
+ *Model disagreements* --- Reproduces the 589/494/1 (N121S) error breakdown and initially displays ‘Try fold 2’. Clicking _Compare fold 2 shortlists_ then loads the reversed Fold 2 ranking.

@fig-screens shows four images captured from within the packaged application pages (using `scripts/record_demo_gifs.cjs`) on an off-line Chrome browser (screen 1280 × 720) and resized to 960px, cropped here. Each depicts a final state. The corresponding animations are linked in Appendix B.

#let shot(f, c) = [
  #box(stroke: 0.4pt + luma(170), image(f, width: 100%))
  #v(-0.5em)
  #set par(justify: false)
  #text(size: 8.5pt, c)
]
#figure(grid(columns: (92%,), row-gutter: 4mm, align: center,
  shot("figures/ss-a.png")[(a) History study: Fold 2, 25 selections revealed (3 of 25 shared; 2.00 vs 3.00 bright hits; random 2.57) #link(repo + "blob/" + cur + "docs/images/demo/history-reveal.gif", raw("history-reveal.gif"))],
  shot("figures/ss-b.png")[(b) Model disagreements: _Compare fold 2 shortlists_ (Spearman 0.2389 vs 0.0547; bright hits 3.000 vs 5.000) #link(repo + "blob/" + cur + "docs/images/demo/disagreement-fold2.gif", raw("disagreement-fold2.gif"))],
  shot("figures/ss-c.png")[(c) Model benchmarks: both metrics on both assays, then _Do the two metrics agree?_ #link(repo + "blob/" + cur + "docs/images/demo/benchmark-metrics.gif", raw("benchmark-metrics.gif"))],
  shot("figures/ss-d.png")[(d) Dataset explorer: _Source evidence_, fold and ID filters, and the assay switch #link(repo + "blob/" + cur + "docs/images/demo/explorer-sources.gif", raw("explorer-sources.gif"))],
), placement: auto, caption: [Final states of four workspace flows.]) <fig-screens>

*Portable offline HTML report export.* Both workspaces and study library cards allow users to export independent reports for printing. Sealed exports do not include test and per-fold ‘bright’ matches — but if information is uncovered and then re-exported, a teacher version including these results can be obtained.

*Standalone Python study runner and in-workspace preview.* `scripts/run_avgfp_study.py` verifies the static avGFP data-set and trains and tests (on a specified test set — 1 to 5) RidgeCV, gradient boosting and random forest models using specified numbers of selections (5, 10 or 25). A self-sufficient HTML page (generated from `scripts/templates/avgfp-study.html`) can then be opened and viewed (or tested) on `demo/workspace.html` (fully verified via continuous integration using `MUTANTPILOT_RESEARCH_PYTHON`).

== Why single-fold demo shortlists differ from the aggregate benchmark

For one excluded avGFP test-set at a time, a ranked list of variants is produced and ties in model predictions are broken by variant ID. However, the multi-test-set analysis combines information from all five excluded test-sets and takes an average across uniform methods of breaking ties for all variants which have identical model predictions at the prediction threshold (and divides credit for those variants which are tied at the observed top-10% ‘bright’ threshold). As such, single and multi-test-set analyses examine different information and should be analysed together — rather than expecting identical numerical outputs.

== Scope boundary relative to prototype PR \#8

Whilst an initial multi-model version was used to explore different aspects and approaches, it was not included in the code. All data, figures and tests described here come exclusively from the approved dual GFP analysis (`gfp-reporter-assay.md`) and combined code from the primary code-base up to `16c2399`.

= Team contributions

- *Yusuf Duman* conducted the research and analysed data. He also helped to develop and evaluate models.
- *Ahmet Emir Coşkun* explored how variants are represented and analysed. He developed and compared models.
- *İshak Bedir Yorgancı* developed methods for analysing and prioritising variants and generated associated figures.

All contributed to analysing data, executing model analyses and analysing results.

#heading(numbering: none)[References]
#set par(justify: false)
#set par(hanging-indent: 8mm)

Sarkisyan, K. S., et al. _Local fitness landscape of the green fluorescent protein_. Nature, 2016. #link("https://doi.org/10.1038/nature17995")[DOI] · #link("https://figshare.com/articles/dataset/Local_fitness_landscape_of_the_green_fluorescent_protein/3102154")[Figshare deposit]

Somermeyer, L. G., et al. _Heterogeneity of the GFP fitness landscape and data-driven protein design_. eLife, 2022. #link("https://doi.org/10.7554/eLife.75842")[DOI]

Notin, P., et al. _ProteinGym: Large-Scale Benchmarks for Protein Fitness Prediction and Design_. Advances in Neural Information Processing Systems 36 (NeurIPS 2023, Datasets and Benchmarks Track), pp. 64331–64379. #link("https://papers.nips.cc/paper_files/paper/2023/hash/cac723e5ff29f65e3fcbb0739ae91bee-Abstract-Datasets_and_Benchmarks.html")[Paper] · #link("https://github.com/OATML-Markslab/ProteinGym/tree/144fe22b07dfaeec2b366f2346203a9838a55b4c")[Repository at `144fe22`]

Meier, J., et al. _Language models enable zero-shot prediction of the effects of mutations on protein function_ (ESM-1v), NeurIPS 2021; distributed via ProteinGym and ProteinNPT benchmark archives. #link("https://github.com/OATML-Markslab/ProteinGym#releases")[ProteinGym releases] · #link("https://github.com/OATML-Markslab/ProteinNPT#step-1-download-the-proteinnpt-data-files")[ProteinNPT data release] · #doc("docs/decisions/gfp-reporter-assay.md")[Assay provenance and checksums]

#set par(hanging-indent: 0pt)
// ---------------------------------------------------------------- appendices
#set heading(numbering: (..n) => if n.pos().len() == 1 { "Appendix " + numbering("A", ..n) } else { numbering("A.1", ..n) })
#counter(heading).update(0)
#pagebreak(weak: true)

= Reproduce the results <app-repro>

== Offline verification suite (bundled checkout, no network required)

From the top-level directory (and using either `python3` or `py -3` as appropriate for your platform):

```sh
python scripts/launch_workspace.py --check
python scripts/evaluate_avgfp_budget.py
python -m unittest discover -s tests -v
node --test tests/test_avgfp_study.cjs tests/test_disagreement.cjs \
    tests/test_metric_conflict.cjs tests/test_generalization.cjs \
    tests/test_explorer_sources.cjs
MUTANTPILOT_RESEARCH_PYTHON=python npm --prefix tests/browser test
```

If `MUTANTPILOT_RESEARCH_PYTHON` is not defined (and additional research tools have not been installed) then `npm --prefix tests/browser test` executes 21 browser-based tests (excluding just one test to view a stand-alone Python study) using Chromium. Again, refer to both the example and validation information to establish what you would expect to see and for further information on verifying your setup. To re-generate your localised ‘sensitivity’, ‘model differences’, ‘metric conflict’ and ‘generalisation’ information (and associated information from version-controlled files) — note that Matplotlib 3.9.4 is also required to generate figures — see: #link(repo + "blob/" + cur + "docs/course-rehearsal.md#verify-a-headline-result")[rehearsal and verification guide].

```sh
python scripts/summarize_gfp_sensitivity.py --output-dir results
python scripts/build_disagreement_data.py
python scripts/build_metric_conflict_data.py
python scripts/build_generalization_data.py
python scripts/build_explorer_sources.py
```

== Full two-assay research reproduction

avGFP scripts verify specific file SHA-256 checksums. Where local files are absent, dual assay analysis scripts use an already-verified avGFP file and download relevant parts from a fixed cgreGFP archive. Graphs were generated using Matplotlib 3.9.4.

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

== Optional sequence-feature ablation and standalone study runner

Install the indicated research packages (numpy==2.5.3, pandas==3.0.5, scipy==1.18.1 and scikit-learn==1.9.1) into a Python 3.13 virtual environment and run: #doc("requirements-research.txt")[research dependencies]

```sh
python3 scripts/evaluate_gfp_sequence_features.py --check-predictions
python3 scripts/evaluate_avgfp_context.py --output /tmp/avgfp_context_ablation.csv
python3 scripts/run_avgfp_study.py --fold 1 --budget 25 --output avgfp-study.html
python3 scripts/evaluate_avgfp_error_estimate.py --check
```

This re-runs the nested disagreement-error study (taking around one minute) and then compares the two output files to within 1e-6.

To re-create the editable presentation deck from source (and needing both python-pptx and Pillow -- here using python-pptx 1.0.2 and Pillow 13.0.0) and to re-capture the associated animated .gif images (needing both `npm ci --prefix tests/browser` and ffmpeg):

```sh
python3 scripts/build_course_presentation.py
node scripts/record_demo_gifs.cjs
```

The A4 version of this report (`report/MutantPilot-Report.pdf`) is typeset from `report/mutantpilot-report.typ` using Typst 0.15.2.

```sh
typst compile report/mutantpilot-report.typ report/MutantPilot-Report.pdf
```

Details relating to each person’s re-creation and testing work can be found in these issues. #issue(7) · #issue(37)

= Source files and evidence

An editable powerpoint, summary and validation document plus local installation instructions are available alongside the confirmed version of this investigation.

Data files and scripts are linked at commit #link(repo + "tree/16c23996352ad5e2e25380f96d51c0c5e7b55750", raw("16c2399"))\; documents and pages at commit `f36f28f`.

#let csv(n) = data("results/" + n, raw(n))
#let res(n) = doc("docs/research/" + n, raw(n))
#let demo(n, t) = doc("demo/" + n, t)
#let gif(n) = doc("docs/images/demo/" + n + ".gif", raw(n + ".gif"))
#show table: set par(leading: 0.55em)
#table(columns: (38mm, 1fr), align: left, T, table.header([*Topic*], [*Sources*], M),
  [Deliverables], [#doc("docs/MutantPilot-CENG461-Presentation.pptx")[Presentation deck (.pptx)]\; #doc("docs/course-presentation-outline.md")[presentation outline]\; #doc("docs/course-rehearsal.md")[rehearsal and verification guide]\; #doc("docs/local-setup.md")[local workspace setup]],
  [Scope and protocols], [#doc("docs/decisions/gfp-reporter-assay.md")[Accepted assay scope, provenance and checksums]\; benchmark (#issue(13))\; ablation (#issue(11))\; learning curve (#issue(10))\; error study (#issue(58))\; training-size comparison (#issue(18))],
  [Datasets and audits], [#doc("docs/research/2026-12-02-gfp-measured-baselines.md#measurement-preparation")[avGFP audit]\; #doc("docs/research/2026-12-03-cgregfp-second-assay.md")[cgreGFP audit]\; #link("https://huggingface.co/datasets/OATML-Markslab/ProteinGym_v0.1/blob/4a4a77b/ProteinGym_substitutions/GFP_AEQVI_Sarkisyan_2016.csv")[pinned avGFP file]\; #data("scripts/build_explorer_sources.py")[source evidence builder]\; #demo("explorer.html")[Dataset explorer]\; #issue(53)],
  [Baselines and models], [#res("2026-12-02-gfp-measured-baselines.md")\; #res("avgfp-pair-mean-esm-adjustment.md")\; #res("2026-12-06-gfp-sequence-feature-baseline.md")\; #csv("gfp_rank_plot_inputs.csv")\; #csv("gfp_sequence_feature_predictions.csv")\; #demo("benchmark.html")[Model benchmarks]],
  [Rank errors and shortlists], [#doc("results/gfp_rank_comparison.png")[Rank comparison figure]\; #doc("results/gfp_assay_rank_gaps.png")[two-assay rank-gap figure]\; #data("scripts/build_disagreement_data.py")[disagreement data generator]\; #demo("disagreement.html")[Model disagreements]\; #issue(34)],
  [Repeated splits and sensitivity], [#csv("gfp_rank_vs_recovery.csv")\; #csv("gfp_archived_sensitivity.json")\; #res("gfp-archived-sensitivity.md")\; #res("2026-12-13-metric-direction-conflicts.md")\; #issue(33)\; #issue(55)\; #pr(59)],
  [Local-context ablation], [#csv("avgfp_context_ablation.csv")\; #link(repo + "pull/15#pullrequestreview-6210554282")[independent reproduction review]],
  [Training size], [#csv("avgfp_training_size.csv") (755 rows)\; #csv("cgregfp_training_size.csv") (755 rows)\; #doc("results/avgfp_training_size.png")[avGFP learning curve]],
  [Disagreement-error study], [#res("2026-12-13-avgfp-disagreement-error.md")\; #csv("avgfp_error_estimate.csv")\; #csv("avgfp_error_estimate_splits.json")],
  [Generalisation], [#res("2026-12-13-generalization-evidence.md")\; #csv("proteingym_gfp_published_scores.csv")\; #issue(54)],
  [Workspace], [#doc("docs/decisions/local-study-workspace.md")[Architecture decision]\; #doc("demo/README.md")[workspace guide]\; #demo("workspace.html")[home]\; #demo("history.html")[history study]\; #demo("scenarios/README.md")[prepared scenarios]\; #demo("index.html")[selection replay]\; #demo("library.html")[saved studies]],
  [Animations], [#gif("history-reveal")\; #gif("disagreement-fold2")\; #gif("benchmark-metrics")\; #gif("explorer-sources")],
  [Issues and pull requests], [#pr(64), #issue(36), #issue(29), #issue(30), #issue(31), #issue(32), #pr(51), #pr(52), #pr(26), #issue(35), #pr(28)\; early prototype #pr(8)],
  T)
