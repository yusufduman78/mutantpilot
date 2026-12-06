# What carries the signal in supervised mutation-effect prediction

Date: 2026-11-30 · Related: [dataset and evaluation decision](../decisions/2026-11-30-dataset-features-and-evaluation.md)

Every number in this note comes from `results/metrics`; regenerate them with
`bash scripts/run_all.sh`.

## Question and sources

MutantPilot ranks candidate mutations from measured ones. Before trusting a
ranking, three questions need answers:

1. How much of a supervised model's accuracy comes from knowing *the site*
   rather than knowing *the substitution*?
2. Which feature groups carry that signal, and how much data does it take?
3. Does anything learned about one protein carry to another?

Measurements: 15 ProteinGym substitution assays of 14 proteins, 54,148 single
substitutions (49,366 distinct protein-substitution pairs, since
beta-lactamase is scanned twice),
with ProteinGym's published 5-fold assignments
(`data/reference/assays.csv`, `data/reference/download_provenance.json`).
Published baselines for the same assays, folds and metric come from the
ProteinGym supervised benchmark
(`data/reference/proteingym_supervised_spearman.csv`).

## Method

Thirteen models are cross-validated under three schemes: random folds (sites
usually seen in training), modulo folds (every fifth position held out) and
contiguous folds (five whole blocks held out). Metrics are Spearman, NDCG at
the top 10%, top-10% recall and enrichment. Fold scores are averaged within an
assay first and across assays second, which is how ProteinGym reports.

Site statistics are fitted on the training fold and encoded out of fold within
it, so no variant sees its own measurement; a fifth of the training positions
is encoded as if it had never been measured. The ablation re-fits one
gradient-boosted model on subsets of the feature groups. The training curve trains on a growing random sample. The transfer
analysis trains on one assay and evaluates another, mapping positions through a
Needleman-Wunsch alignment of the two targets.

Total cost of the full run: 2,925 model fits for the benchmark, 1,350 for the
ablation and 1,260 for the training curve, about 1.4 model-hours of CPU in all.

## Findings

### 1. Random folds flatter everyone

| Model | Random | Held-out sites | Held-out regions |
| --- | --- | --- | --- |
| random forest, sequence only | 0.732 | 0.426 | 0.314 |
| gradient boosting + site statistics | 0.726 | 0.375 | 0.307 |
| gradient boosting, sequence only | 0.721 | 0.402 | 0.293 |
| ridge, sequence only | 0.537 | 0.382 | 0.240 |
| site-mean baseline | 0.635 | not applicable | not applicable |
| BLOSUM62 only | 0.232 | 0.231 | 0.238 |

A baseline that knows nothing except the average measured effect of the
mutated position reaches **0.635** on random folds. That is above the published
ESM-1v embedding model (0.643 is its score; the site baseline is within noise of
it) and far above the published one-hot baseline (0.613). It is not a model of
mutation effects at all - it is a model of which positions are fragile.

When whole positions are held out, that baseline produces a constant and its
Spearman is undefined, and the site-aware model falls from 0.726 to 0.375. The
sequence-only models lose less (0.721 to 0.402, and 0.732 to 0.426 for the
random forest, which is the best model under every scheme once the site
features are encoded honestly), because their features still mean something at
a position they have never seen.

**Consequence for the tool**: there is no single best model. Use the site-aware
model when the positions of interest have measurements, and the sequence-only
model when they do not. MutantPilot reports both.

### 2. The published one-hot comparison needs a caveat

On held-out sites the published One-Hot Encodings baseline scores 0.036 while
MutantPilot's identity-only features score 0.305 with the same estimator. These
are not the same representation: ProteinGym one-hot encodes the whole mutated
sequence, so a position never seen in training has untrained weights, whereas
the identity features here encode only *which residue replaced which*, which
transfers across positions. The comparison is still informative - it shows that
how a substitution is encoded matters more than the model on top of it - but it
is not evidence that our model is better at the same task.

Against the models that use evolutionary information (ESM-1v 0.560, MSA
Transformer 0.606, ProteinNPT 0.608, Kermut 0.637 on held-out sites),
MutantPilot's 0.426 is clearly behind. That gap is the measurable value of
alignments and pretraining.

### 3. Feature groups: position beats chemistry, until positions are unseen

Gradient boosting, Spearman, mean over the panel:

| Feature set | Random | Held-out sites |
| --- | --- | --- |
| all groups | 0.726 | 0.375 |
| sequence only (no site statistics) | 0.721 | 0.402 |
| site statistics only | 0.651 | 0.149 |
| position + window | 0.632 | 0.225 |
| identity only | 0.358 | 0.305 |
| substitution matrices only | 0.309 | 0.308 |
| physico-chemical only | 0.303 | 0.303 |
| identity + substitution | 0.308 | 0.307 |

Two things stand out. First, anything that locates the mutation along the chain
(`position`, `window`, site statistics) dominates on random folds - the model is
mostly learning a per-position tolerance profile. Second, those same groups are
the ones that collapse on unseen sites, where the substitution-level groups hold
their value almost exactly (0.309 to 0.308, 0.303 to 0.303). Chemistry is the
part that generalises.

Adding site statistics to the full set still *hurts* on held-out sites (0.402
to 0.375): the model leans on features that carry no information at an unseen
position. That is an argument for the model-selection rule above, not for
dropping the group.

How the group is encoded during training decides how large that penalty is.
Fitting the statistics on the training rows and then transforming those same
rows puts a variant's own measurement into its own features - at a position
measured once, `site_min_effect` *is* the label - and the estimator learns a
relationship that no held-out variant can satisfy. Encoded that way the full
set scored 0.262 on held-out sites and 0.733 on random folds; encoded out of
fold, with a fifth of the training positions deliberately made to look
unmeasured, it scores 0.375 and 0.726. The honest version is both lower where
the leak flattered it and much higher where it hurt, which is the signature of
a train/test mismatch rather than of a useful feature.

### 4. A few hundred measurements are enough to beat a substitution matrix

Spearman against the share of the assay used for training (mean over the panel,
three repeats):

| Training share | 1% | 2% | 5% | 10% | 20% | 40% | 80% |
| --- | --- | --- | --- | --- | --- | --- | --- |
| gradient boosting, sequence only | 0.273 | 0.312 | 0.426 | 0.519 | 0.612 | 0.682 | 0.722 |
| gradient boosting + site statistics | 0.252 | 0.298 | 0.418 | 0.530 | 0.626 | 0.692 | 0.729 |
| ridge, sequence only | 0.276 | 0.324 | 0.406 | 0.448 | 0.483 | 0.515 | 0.531 |
| BLOSUM62 (no training) | 0.232 | 0.232 | 0.232 | 0.230 | 0.232 | 0.232 | 0.232 |

A supervised model passes the zero-shot BLOSUM62 baseline at roughly 2% of a
library - about 100 variants for a typical assay here - and doubles it by 20%.
For an experimental team the practical reading is that a pilot screen of a few
hundred variants is enough to start ranking the rest.

### 5. Transfer works between relatives and fails between strangers

| Pair | Identity | Same substitution measured in the relative | Aligned-site tolerance | Model trained on the relative |
| --- | --- | --- | --- | --- |
| beta-lactamase, two assays | 100% | 0.937 | 0.78 | 0.93 |
| TrpC orthologues | 33% | 0.410 | 0.30 | 0.41 |
| SUMO1 vs UBC9 (same pathway) | 16% | 0.010 | -0.11 | 0.17 |
| CcdB vs PTEN (control) | 6% | 0.148 | 0.08 | 0.19-0.32 |

Reading across: for the same protein measured in two different laboratories and
assays, transferring the measurement directly is near-perfect (0.937) and a
model trained on the other assay is just as good (0.93) - against 0.885 for a
model cross-validated within the assay itself. Between 33%-identity orthologues
everything drops to about 0.41, still useful for shortlisting. Below that, the
alignment-based routes break down (SUMO1 and UBC9 share a pathway but not a
sequence, and the aligned-site route goes slightly negative), while the model
keeps a weak but non-zero signal (0.17-0.32) that comes from chemistry alone,
not from any correspondence between the two proteins.

The all-pairs transfer matrix (`results/metrics/transfer_matrix.csv`, 210
ordered pairs) shows the same pattern across the panel. Mean Spearman over all
pairs is 0.192, and over the pairs below 30% identity it is 0.183 - about what
the zero-shot BLOSUM62 baseline manages (0.232) and nowhere near a model trained
on the target itself. The four related pairs are the only ones that stand out:
0.93 for the two beta-lactamase assays and 0.40-0.41 for the TrpC orthologues.
A handful of unrelated pairs reach 0.37-0.38, which is a reminder that these are
single numbers over one assay each and not a ranking to read too closely.

### 6. A protein with no measurements at all: modest, but above chance

The pooled model is the route for a target nobody has scanned. To price it
honestly, each panel protein in turn is removed from the training set - every
assay of it, not just the one being scored - and then ranked from its sequence
alone (`results/metrics/holdout_novel_protein.csv`).

Mean Spearman is 0.292 and the median 0.326, against 0.232 for the zero-shot
BLOSUM62 baseline and 0.72 for a model trained on the protein itself. The top
5% of picks average 0.48 standard deviations better than the library mean. The
closest protein left in training is between 16% and 33% identical, so these are
genuinely unseen folds.

Two readings. The pooled model is clearly worth more than a substitution matrix
for a cold start, and it is nowhere near a model trained on the target, so the
sensible use is to pick a first few hundred variants to measure and then switch
to a model trained on them - which is exactly what finding 4 says costs about
2% of a library.

## Limitations

- 15 of 217 ProteinGym substitution assays; the averages describe this panel.
- Single substitutions only, so nothing here speaks to epistasis.
- Each assay measures one property (growth, binding, abundance, stability) and
  those are not interchangeable; transfer between two assays of the same protein
  is also a comparison between two experimental protocols.
- Rank correlations hide ties: assays with coarse, heavily tied scores (CcdB)
  make top-k recall look better than the ranking really is, which is why
  enrichment is reported alongside it.

## Follow-up

- Protein language model embeddings are the obvious missing feature group; the
  ablation machinery would price them without further changes.
- A per-assay model choice (site-aware against sequence-only) could be made
  automatically from how many of the target positions have measurements.
- The transfer results suggest a practical recipe for a new protein: align it
  against the panel, and if anything above ~30% identity has been scanned, use
  that assay's model rather than the pooled one.
