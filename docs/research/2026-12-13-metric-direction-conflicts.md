# How often the two headline metrics disagree across repeated avGFP and cgreGFP splits

13 December 2026 · [#55](https://github.com/yusufduman78/mutantpilot/issues/55) · builds on
[#33](https://github.com/yusufduman78/mutantpilot/issues/33) and
[#34](https://github.com/yusufduman78/mutantpilot/issues/34)

## Question and sources

The course report presents two headline metrics for the same comparison: weighted Spearman rank
agreement over the whole held-out list, and the mean number of bright hits recovered in a 25-record
shortlist. [#34](https://github.com/yusufduman78/mutantpilot/issues/34) explains one fold and
[#33](https://github.com/yusufduman78/mutantpilot/issues/33) archives the repeat summaries. Neither
answers the question a reader asks next: across the same repeated splits, how often do the two
metrics point in different directions?

- Per-fold comparison rows: [`results/gfp_rank_vs_recovery.csv`](../../results/gfp_rank_vs_recovery.csv)
- Archived repeat summaries: [`results/gfp_archived_sensitivity.json`](../../results/gfp_archived_sensitivity.json)
- Offline bundle for the demo: `demo/metric-conflict-data.js`, written by
  [`scripts/build_metric_conflict_data.py`](../../scripts/build_metric_conflict_data.py)

No model was refitted for this note. Everything below is derived from the recorded per-fold rows.

## Method

The two methods compared are the **amino-acid pair mean** (baseline) and the **pair mean with the
ESM-1v adjustment**. For each split, both metrics are summarised the way
`evaluate_gfp_rank_vs_recovery.py` already does: Spearman is weighted by the number of test records
in each fold, and bright hits are averaged over the five folds at 25 selections. The change is
**adjusted minus baseline**, so a positive change means the ESM-1v adjustment scored higher. Changes
within 1e-12 are recorded as exactly zero and counted as unchanged.

The original split (seed 42) is reported on its own. The 30 repeated splits (seeds 100 to 129) are
then cross-tabulated by the sign of both changes at once.

## Findings

| Outcome across a split | avGFP | cgreGFP |
| --- | --- | --- |
| Both metrics improve | 11 | 17 |
| Both metrics decline | 1 | 3 |
| Opposite directions | 18 | 10 |
| At least one metric unchanged | 0 | 0 |
| **All repeated splits** | **30** | **30** |

The two counts named in [#55](https://github.com/yusufduman78/mutantpilot/issues/55) are confirmed:
**18 of 30** avGFP splits and **10 of 30** cgreGFP splits move the two metrics in opposite
directions.

The marginal counts in `gfp_archived_sensitivity.json` also match exactly: Spearman improved in 29 of
30 avGFP splits and bright hits in 11 of 30; for cgreGFP each metric improved in 22 of 30. The
reconciliation check in `build_metric_conflict_data.py` fails the build if either source drifts.

Those marginal counts cannot be combined into the joint counts above. cgreGFP is the clearest
example: each metric improved in 22 of 30 splits, but both improved together in only 17. For avGFP
the single split where Spearman declined is also the only split where both metrics declined.

### Correction needed in the published text

> **cgreGFP, 22 of 30.** The course report, the README, the presentation outline and the slide 5
> speaker notes each state, in slightly different words, that both cgreGFP metrics improved in 22 of
> 30 splits. That reads as a joint count, and the joint
> count is **17 of 30**. Each metric improved **on its own** in 22 of 30 splits: weighted Spearman in
> 22 of 30 and bright hits in 22 of 30. Both improved **together** in only **17 of 30**, with 10 of
> 30 opposite and 3 of 30 declining together.

The two marginal counts are correct as recorded; the word "both" is what misreads them, because two
marginals of 22 do not make a joint count of 22. The delivery copy is frozen, so the wording fix is
tracked under [#37](https://github.com/yusufduman78/mutantpilot/issues/37) rather than made here.

The original split (seed 42) is kept out of every count above:

- **avGFP**, seed 42: Spearman +0.0164, bright hits −0.110. Opposite directions, matching the
  majority outcome for this assay at 18 of 30 (60%).
- **cgreGFP**, seed 42: Spearman +0.0041, bright hits exactly 0.000. One metric is unchanged, so this
  split is a tie rather than a direction, and none of the 30 repeats ties.

### What this does and does not establish

The repeats resample held-out positions from the same measured records, so the 30 splits are not
independent samples. The counts describe how stable the comparison is within this archive. They are
not a significance test, and they say nothing about a different protein or a prospective experiment.

A reader should take one practical point from this: on this archive, an improvement in whole-list
rank agreement is a poor guide to whether a fixed-budget shortlist recovers more bright records. For
avGFP the two metrics disagreed more often than they agreed.

## Where it is shown

[`demo/benchmark.html`](../../demo/benchmark.html) gained a read-only section, **Do the two metrics
agree?**, with one panel per assay: a decorative bar chart and a keyboard-accessible table carrying
the same counts, plus the original split and the marginal caveat. The page still runs offline from
disk. If the bundle is malformed the section reports the problem and the existing chart keeps
working.

## Reproduce

```
python3 scripts/build_metric_conflict_data.py
python3 -m unittest tests.test_metric_conflict_data
node --test tests/test_metric_conflict.cjs
```

From `tests/browser`, `npm install && npx playwright install chromium && npx playwright test` covers
the offline rendering of both panels.

## Follow-up

- [#58](https://github.com/yusufduman78/mutantpilot/issues/58) extends this to whether model
  disagreement predicts prediction error, using the same archive.
- [#54](https://github.com/yusufduman78/mutantpilot/issues/54) is where a broader generalization
  claim belongs. This note deliberately stops at the two methods already compared in the report.
