# MutantPilot

Predicting the effect of amino-acid substitutions, and ranking the ones worth
testing next.

A deep mutational scan measures thousands of variants of one protein. Most of
them are useless, and measuring them costs the same as measuring the useful
ones. MutantPilot learns from the variants that have been measured, scores
every substitution the protein could carry, and returns a ranked shortlist - so
a team with capacity for fifty constructs can spend it on the fifty most likely
to matter.

The project also asks the harder question behind that ranking: **how much of a
supervised model's accuracy is real knowledge about substitutions, and how much
is just knowing which positions are fragile?** Every result below is reported
under three ways of holding data out, because the answer changes completely
between them.

```bash
pip install -e .
mutantpilot download                                   # 15 assays, ~54k variants
mutantpilot rank BLAT_ECOLX_Stiffler_2015 --unmeasured --top 20
```

---

## What it does

- **Learns** from ProteinGym deep mutational scanning data: 15 assays,
  54,148 single substitutions, 14 proteins from bacteria, a virus, and
  human genes measured in yeast (two of the assays scan the same
  beta-lactamase in different laboratories).
- **Represents** a substitution with 161 features computed from sequence alone -
  one-hot identity, substitution matrices (BLOSUM, PAM, Grantham),
  physico-chemical scales, position, and local composition - plus 8 site
  statistics learned from the training fold and tracked separately, because
  they are the ones that stop working at a position nobody measured.
- **Compares** 13 models, from zero-shot BLOSUM62 scoring to gradient boosting
  and a small neural network, under the three published ProteinGym fold
  schemes, with Spearman, NDCG, top-k recall and enrichment.
- **Ranks** every possible mutation of a protein, including the ones nobody
  measured, and can rank a protein with no measurements at all by pooling the
  whole panel.
- **Aligns** sequences with its own Needleman-Wunsch and Smith-Waterman
  implementations, which is how effects are transferred between orthologues.

## Headline results

Spearman correlation on held-out variants, averaged over folds and then over
the 15 assays. Published numbers are ProteinGym's own supervised benchmark on
the same assays, the same folds, and the same metric.

| Model | Random folds | Held-out sites | Held-out regions |
| --- | --- | --- | --- |
| **MutantPilot** random forest, sequence features only | **0.732** | **0.426** | **0.314** |
| **MutantPilot** gradient boosting + site statistics | 0.726 | 0.375 | 0.307 |
| **MutantPilot** gradient boosting, sequence features only | 0.721 | 0.402 | 0.293 |
| **MutantPilot** ridge, sequence features only | 0.537 | 0.382 | 0.240 |
| **MutantPilot** BLOSUM62 only (no training) | 0.232 | 0.231 | 0.238 |
| *published:* One-Hot Encodings | 0.613 | 0.036 | 0.100 |
| *published:* ESM-1v Embeddings | 0.643 | 0.560 | 0.539 |
| *published:* Tranception Embeddings | 0.682 | 0.532 | 0.473 |
| *published:* ProteinNPT | 0.749 | 0.608 | 0.604 |
| *published:* Kermut | 0.739 | 0.637 | 0.619 |

Three ways of holding data out, because they answer different questions:

- **Random folds** - the held-out variant usually has siblings at the same
  position in training. This is the realistic case when part of a library has
  been measured and the rest needs ranking.
- **Held-out sites** (every fifth position) - the model has never seen the
  position it is asked about.
- **Held-out regions** (five contiguous blocks) - whole stretches of the
  protein are unseen.

## What the results say

**1. On random folds, plain sequence features are enough to reach the top of the
published benchmark.** MutantPilot's best model scores 0.732 against 0.749 for
ProteinNPT and 0.739 for Kermut, and clearly ahead of the published one-hot
baseline at 0.613 - without a protein language model, an alignment, or a GPU.

**2. Most of that is knowing the site, not the substitution.** A baseline that
predicts nothing but the average measured effect of the mutated position scores
0.635 on random folds - above every published model that does not use
pretraining. When whole positions are held out, that baseline stops working
entirely, and the model that leans on the same information drops from 0.726 to
0.375 while the sequence-only models stay near 0.40-0.43.

**3. The fair comparison on unseen sites is with one-hot encodings, and there
the handcrafted features win by a wide margin**: 0.426 against 0.036. One-hot
encodings have nothing to say about a residue they never saw mutated;
substitution matrices and physico-chemical changes do. The models that use
evolutionary information (0.53 to 0.64) stay well ahead, and that gap is a
direct measure of what alignments and pretraining are worth.

**4. So there is no single best model - there is a rule.** Use the site-aware
model when the positions of interest have been measured, and the sequence-only
model when they have not. MutantPilot reports both, and the figures show the
crossover. Site statistics are also the one feature group that can leak: they
are built from measured effects, so the training rows are encoded out of fold
(see `FeatureBuilder.fit_transform`), otherwise a variant's own measurement
reaches its own features and every number above moves in the wrong direction.

**5. For a protein with no measurements at all, expect modest help, not magic.**
Removing a protein entirely from the training pool - every assay of it - and
then ranking it from its sequence gives a mean Spearman of 0.29, against 0.23
for BLOSUM62 alone and 0.72 for a model trained on that protein. The top 5% of
picks still average half a standard deviation better than the library. The
practical recipe is to measure a few hundred variants first: that is enough to
pass the zero-shot baselines and reach about 0.4.

## Figures

| | |
| --- | --- |
| ![Benchmark by scheme](results/figures/benchmark_spearman_by_scheme.png) | ![Comparison with published](results/figures/comparison_with_published.png) |
| Every model under the three split schemes. | The same numbers beside ProteinGym's published baselines. |
| ![Feature ablation](results/figures/feature_ablation.png) | ![Training curve](results/figures/training_curve.png) |
| What each feature group is worth. | How many measurements a useful ranking needs. |
| ![Mutational landscape](results/figures/mutational_landscape_BLAT_ECOLX_Stiffler_2015.png) | ![Recall curves](results/figures/recall_curves_BLAT_ECOLX_Stiffler_2015.png) |
| Measured and predicted landscape of beta-lactamase. | What a limited experimental budget recovers. |
| ![Transfer matrix](results/figures/transfer_matrix.png) | ![Dot plot](results/figures/dot_plot_orthologues.png) |
| Train on one protein, rank another. | Two TrpC orthologues, with the alignment path. |

## Using it

```bash
pip install -e .            # Python 3.10+
mutantpilot download        # fetch and verify the 15-assay panel (~16 MB)

# rank the mutations nobody has measured yet
mutantpilot rank BLAT_ECOLX_Stiffler_2015 --unmeasured --top 20

# rank a protein the project has never seen
mutantpilot rank-sequence --fasta my_protein.fasta --top 20

# compare two targets
mutantpilot align TRPC_SACS2_Chan_2017 TRPC_THEMA_Chan_2017 --assays-as-input

# reproduce every table and figure (about an hour on four cores)
bash scripts/run_all.sh
```

From Python:

```python
from mutantpilot.data import load_assay
from mutantpilot.models import build
from mutantpilot.ranking import rank_assay_mutations

measured = load_assay("BLAT_ECOLX_Stiffler_2015")
model = build("gbm_sequence").fit(measured)
shortlist = rank_assay_mutations("BLAT_ECOLX_Stiffler_2015", only_unmeasured=True, top_n=20)
```

## How it works

**Data.** ProteinGym substitution assays, downloaded per assay and kept only
when the row count, every wild-type residue, and every stored mutant sequence
agree with ProteinGym's reference metadata. The URL and SHA-256 of each file
that passes are recorded in `data/reference/download_provenance.json`.

**Features** (`src/mutantpilot/features`). Six groups: `identity`,
`substitution`, `physchem`, `position`, `window`, and `site_statistics`. Only
the last needs fitting, and it is fitted on the training fold alone; an unseen
site falls back to the training average and is flagged, which is what makes the
held-out-site numbers above honest.

**Models** (`src/mutantpilot/models`). Zero-shot baselines are single-feature
estimators, so a BLOSUM62 score and a gradient-boosted model run through
exactly the same evaluation code. Supervised models are ridge regression, a
random forest, LightGBM, and a two-layer neural network.

**Evaluation** (`src/mutantpilot/evaluation`). The three published fold
schemes, plus grouped-by-position folds and training-curve splits; Spearman,
NDCG, top-k recall, precision, enrichment, AUC and RMSE; fold scores averaged
within an assay before averaging across assays.

**Alignment** (`src/mutantpilot/alignment`). Needleman-Wunsch and
Smith-Waterman with affine gap penalties, checked against Biopython, plus dot
plots. Used to map positions between related targets in the transfer analysis.

## Repository layout

```
src/mutantpilot/        data, features, alignment, models, evaluation, viz, ranking, cli
tests/                  64 tests covering parsing, features, alignment, metrics, splits, CLI
data/reference/         assay metadata and the published ProteinGym baselines
results/metrics/        every table produced by the pipeline
results/figures/        every figure in this README
docs/                   research notes and technical decisions
scripts/run_all.sh      reproduce everything from a clean checkout
```

## Limitations

- No evolutionary information: no multiple sequence alignments, no protein
  language model embeddings. That is the main gap against the top published
  models on unseen sites, and it is deliberate - everything here runs on a
  laptop CPU in minutes.
- The panel is 15 of ProteinGym's 217 substitution assays. The numbers describe
  that panel, not the whole benchmark.
- Single substitutions only; epistasis between several mutations is out of
  scope.
- Predictions are rankings. The regression values are not calibrated to any
  assay's units, and an assay's measured property - growth, binding, abundance,
  stability - is not the same thing as usefulness in an application.

## References

- Notin, P. et al. (2023). ProteinGym: Large-Scale Benchmarks for Protein
  Fitness Prediction and Design. *NeurIPS* 36, 64331-64379.
  [paper](https://papers.neurips.cc/paper_files/paper/2023/hash/cac723e5ff29f65e3fcbb0739ae91bee-Abstract-Datasets_and_Benchmarks.html) ·
  [repository](https://github.com/OATML-Markslab/ProteinGym)
- Fowler, D. M. & Fields, S. (2014). Deep mutational scanning: a new style of
  protein science. *Nature Methods* 11, 801-807.
- Henikoff, S. & Henikoff, J. G. (1992). Amino acid substitution matrices from
  protein blocks. *PNAS* 89, 10915-10919.
- Grantham, R. (1974). Amino acid difference formula to help explain protein
  evolution. *Science* 185, 862-864.
- Kyte, J. & Doolittle, R. F. (1982). A simple method for displaying the
  hydropathic character of a protein. *J. Mol. Biol.* 157, 105-132.

Per-assay references for the 15 measurement sets are in
`data/reference/assays.csv`.

## About

MutantPilot was built for the CENG461 Bioinformatics course (Fall 2026) by
Yusuf Duman, Ahmet Emir Coşkun, and İshak Bedir Yorgancı.

Contribution workflow: [CONTRIBUTING.md](CONTRIBUTING.md) ·
Agent instructions: [AGENTS.md](AGENTS.md)
