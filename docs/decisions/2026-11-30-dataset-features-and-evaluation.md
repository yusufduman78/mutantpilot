# Dataset, features, and evaluation for MutantPilot

Date: 2026-11-30 · Status: accepted

## Context and options

MutantPilot predicts the effect of amino-acid substitutions and ranks the
candidates worth testing. Three choices shaped everything that followed.

**Which measurements to learn from.** The options were MaveDB (broad, but every
assay needs its own cleaning), a handful of classic deep mutational scans, or
the ProteinGym substitution benchmark. ProteinGym is already curated into one
format, ships the wild-type sequence of every target, and publishes both fold
assignments and baseline results, which makes external comparison possible
rather than aspirational.

Using all 217 ProteinGym substitution assays was considered and rejected: the
full set is roughly 2.5 million variants, and the interesting comparisons here
are between methods, not between hundreds of assays. A fixed 15-assay panel
(~50,000 variants) keeps every experiment reproducible on a laptop while still
varying organism, measured property, protein length, and assay size.

**How to represent a mutation.** The strongest published models use protein
language models or alignment-derived profiles (ESM, MSA Transformer,
Tranception, ProteinNPT). Those need either large pretrained weights or a
multiple sequence alignment per target. The alternative is features anyone can
compute from the sequence alone: substitution matrices, physico-chemical
scales, position, and local composition.

**How to hold data out.** Random folds are the easy case: a held-out variant
usually has siblings at the same position in training. Holding out whole
positions is the honest test of whether a model has learned anything about
substitutions rather than about sites.

## Decision and rationale

1. **Data**: a fixed 15-assay subset of ProteinGym substitutions, checked on
   download against ProteinGym's own metadata (row counts, wild-type residues,
   and stored mutant sequences). Mirrors are used for the per-assay files and
   are only trusted after those checks pass.
2. **Features**: sequence-derived groups only - one-hot identity, substitution
   matrices (BLOSUM45/62/80, PAM30/250, Grantham), physico-chemical scales,
   position, and local window composition - plus one explicitly separated group
   of training-fold site statistics. No protein language model and no MSA.
   This keeps the project runnable anywhere, and it makes the comparison with
   the published "One-Hot Encodings" baseline a fair one.
3. **Evaluation**: all three published ProteinGym fold schemes (random, modulo,
   contiguous) on every assay, reported with Spearman, NDCG, top-k recall, and
   enrichment; results averaged over folds first and assays second.
4. **Site statistics are a separate feature group**, not mixed into the others,
   because they are the part that stops working when whole positions are held
   out. Keeping them separate turns a possible source of silent leakage into a
   measurable result. Within a training fold they are also encoded out of fold,
   so that a variant's own measurement never reaches its own features; a
   fraction of the training positions is encoded as if unmeasured, so the
   training table resembles the table the model will be scored on.

## Consequences

- MutantPilot can be compared directly against published numbers on the same
  assays and folds, which is the main reason to prefer ProteinGym.
- The ceiling is lower than the best published models: nothing here knows about
  evolutionary conservation. Where it loses, the gap is the value of that
  information.
- A protein with no measurements can still be ranked, but only through the
  pooled model, and that route must always be reported with the target assay
  removed from training.
- If protein language model embeddings become available to the team later, they
  can be added as one more feature group without touching the rest of the
  pipeline; the ablation machinery would then price them the same way.
