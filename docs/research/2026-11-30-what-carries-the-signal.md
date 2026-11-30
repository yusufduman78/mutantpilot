# What carries the signal in supervised mutation-effect prediction

Date: 2026-11-30 · Related: [dataset and evaluation decision](../decisions/2026-11-30-dataset-features-and-evaluation.md)

<!-- Numbers in this note come from results/metrics; regenerate with scripts/run_all.sh. -->

## Question and sources

MutantPilot ranks candidate mutations from measured ones. Before trusting any
ranking, three questions need answers that are not just a single headline
correlation:

1. How much of a supervised model's accuracy comes from knowing *the site*
   rather than knowing *the substitution*?
2. Which feature groups carry that signal, and what is lost when a model may
   not look at the site at all?
3. Does anything learned on one protein transfer to another?

Measurements: 15 ProteinGym substitution assays (50,352 single substitutions),
with ProteinGym's published 5-fold assignments. Published baselines for the
same assays and folds come from the ProteinGym supervised benchmark tables.

## Method

Every model is cross-validated under three schemes: random folds (sites
usually seen in training), modulo folds (every fifth position held out), and
contiguous folds (five whole blocks of the sequence held out). Metrics are
Spearman, NDCG at the top 10%, top-10% recall, and enrichment of the top picks.
Fold scores are averaged within an assay first, then across assays.

The feature ablation re-fits one gradient-boosted model on subsets of the
feature groups. The transfer analysis trains on one assay and evaluates on
another, with positions mapped through a Needleman-Wunsch alignment of the two
targets.

## Findings

<!-- filled in from results/metrics after the full run -->

## Follow-up

- Protein language model embeddings are the obvious missing feature group; the
  ablation machinery would price them without further changes.
- The site-statistics result suggests a model selection rule rather than one
  best model: use the site-aware model when the target positions were measured,
  and the sequence-only model when they were not.
