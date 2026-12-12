# MutantPilot rehearsal and verification guide

CENG461 Bioinformatics · Fall 2026 · Group 16

Use this guide with the [course report](course-report.md) and the [presentation outline](course-presentation-outline.md). The demo replays historical avGFP measurements. Its scope is a single held-out fold per scenario.

## Set up the demo

From a clean checkout, open `demo/index.html` directly in a modern browser. Keep the whole `demo/` directory together. The replay and bundled CSVs work offline. Before presenting, open **New study** and load both scenarios once.

To serve the pages locally if the browser blocks local files, run this command from the repository root and open `http://127.0.0.1:8000/demo/`.

```sh
python3 -m http.server --bind 127.0.0.1 8000
```

Use the **Benchmark** link on the selection-replay page to reach the **Budget benchmark** and its five-fold avGFP summary. Open the [two-assay report table](course-report.md#overall-ranking-and-fixed-budget-recovery) beforehand for the cross-assay comparison.

## Run the two scenarios

1. Open **New study**. Select **Fold 1 · 10 selections** and click **Load scenario**. Ask the audience to compare the overlap while **Test measurements are hidden**. Both histories use the same held-out positions. History A uses 84 measurements and History B uses 840.
2. Click **Reveal measurements**. With zero selections shared, A recovers zero bright records and B recovers one. A random list would average 1.02 in this fold at budget 10.
3. Select **Fold 2 · 25 selections** and click **Load scenario**. History A uses 88 measurements and History B uses 880. Three selections appear in both lists.
4. Reveal the results again. A recovers two bright records and B recovers three. The matched random expectation is 2.57. This scenario illustrates a difference between the two histories under these specific settings.
5. If time allows, repeat one scenario with its two CSVs. Set its fold and budget first, then upload the matching files to History A and History B. The overlap and reveal results should match the preset.

Use the [scenario file list and expected results](../demo/scenarios/README.md) to check both runs.

For a fallback, keep the local scenario notes and course report open or print their relevant pages before the presentation. The scenario outcomes and benchmark figures are sufficient to walk through the comparison without live controls. Refresh the guide once the standalone runner and workspace report export are available. The current generated study from PR #28 and the planned workspace export in #35 have distinct inputs and output contracts. [Study runner PR #28](https://github.com/yusufduman78/mutantpilot/pull/28) · [Workspace export #35](https://github.com/yusufduman78/mutantpilot/issues/35)

## Verify a headline result

Run these commands at the repository root. The commands use checked-in data.

```sh
git rev-parse HEAD
python3 scripts/evaluate_avgfp_budget.py
python3 -m unittest discover -s tests -v
node --test tests/test_avgfp_study.cjs
```

At budget 25, the Python script reports 15.550 hits for the pair mean and a random expectation of 12.800 across five folds. Dividing by five gives the report's 3.110 and 2.560 mean hits per fold. The Node test named **prepared scenario files match their in-app examples and documented results** checks the exact values for both classroom scenarios. [Course report](course-report.md#overall-ranking-and-fixed-budget-recovery) · [Pinned input](https://github.com/yusufduman78/mutantpilot/blob/9f6f1a9290257c2c5f101ae8addc9c18ebc97383/results/gfp_rank_plot_inputs.csv)

| Verification item | Record |
| --- | --- |
| Source revision | [`9f6f1a9`](https://github.com/yusufduman78/mutantpilot/commit/9f6f1a9290257c2c5f101ae8addc9c18ebc97383) |
| Platform | macOS 27.2.1, Apple silicon, Python 3.9.6, Node 26.8.1 |
| Result | Headline reproduced, five Python tests and eight Node tests passed. Both scenarios matched the guide in Chrome via localhost. |
| Teammate rehearsal | Record the reviewer, tested commit, platform and observed outcomes in [#37](https://github.com/yusufduman78/mutantpilot/issues/37) |

## Questions to rehearse

| Question | Answer |
| --- | --- |
| How did you keep related substitutions out of training? | All substitutions at a position stay in the same fold. During each test, model fitting uses only the other four folds. The accepted scope records possible overlap with published ESM-1v pretraining as unquantified. |
| What is a bright hit? | A selected record in the top 10% of that fold's measured fluorescence. The number of bright slots rounds up. Where several records tie at the measured cutoff, they share the remaining bright credit. |
| How do you break a tie in prediction? | The replay sorts equal prediction scores by ID. The benchmark gives tied predictions uniform weight at the cutoff. A displayed shortlist may therefore differ from the tie-averaged benchmark. |
| What does the random figure mean? | For a fixed fold, the expectation is budget × bright slots ÷ test records. It is an expected value for uniform selection. |
| Why does a better Spearman result sometimes recover fewer bright records? | Spearman reflects the full ranking. The fixed-budget metric only sees the selected part. Across 30 avGFP repeats, the adjustment improved rank agreement 29 times and improved recovery 11 times. |
| What counts as an independent observation? | The established panels have 1,084 and 1,169 measured substitutions. Thirty repeated splits reuse those same measurements. Fifty training-history draws per partial coverage level also reuse the test folds. |
| What practical conclusion is supported? | We can compare retrospective recovery at a fixed budget on these measured GFP panels. Prospective laboratory performance and time or cost savings would require separate evidence. |

Sources for the answers are the [accepted scope](decisions/gfp-reporter-assay.md), [evaluation protocol](course-report.md#overall-ranking-and-fixed-budget-recovery) and [training-history comparison](course-report.md#recovery-with-fewer-training-measurements).

## Before submission

- Confirm presentation length, file format and any rubric with the course materials.
- Freeze the report and demo against a tested commit after the relevant changes merge. Check the live states of [PR #26](https://github.com/yusufduman78/mutantpilot/pull/26), [PR #28](https://github.com/yusufduman78/mutantpilot/pull/28), [#33](https://github.com/yusufduman78/mutantpilot/issues/33), [#34](https://github.com/yusufduman78/mutantpilot/issues/34), [#35](https://github.com/yusufduman78/mutantpilot/issues/35) and [#36](https://github.com/yusufduman78/mutantpilot/issues/36). PRs #26 and #28 were open at the time of this rehearsal draft.
- Ask a teammate to verify both scenarios on the presentation computer and record the outcome in #37.
