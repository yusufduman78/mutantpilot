# MutantPilot study workspace

From the repository root, run `python scripts/launch_workspace.py`. Open [the local workspace](http://127.0.0.1:8000/) and pick either prepared study. Use **Reference benchmark** to see average bright hits for a chosen avGFP selection budget across five folds. **History study** returns to the history comparison in the same tab.

## Dataset explorer

Before presenting results, open **Dataset explorer** from the workspace or open [demo/explorer.html](explorer.html) directly from disk. It works offline and shows 2,253 archived measurements across two assays. Multiple measurements can share a position.

- Filter the 1,084 avGFP records at 233 positions by variant ID and original test fold. The distribution and its accessible table cover all matching pages. [Source audit](../docs/research/2026-12-02-gfp-measured-baselines.md) and [measurement rows](../results/gfp_rank_plot_inputs.csv)
- Switch to cgreGFP for aggregate coverage of 1,169 measurements at 234 positions. The bundle contains fold counts only for this assay. [Source audit](../docs/research/2026-12-03-cgregfp-second-assay.md) and [fold totals for seed 42](../results/gfp_rank_vs_recovery.csv)

The explorer shows historical avGFP outcomes without changing a sealed study. Keep the measurements off screen until the reveal if the class should predict the results first.

## Model benchmarks

Open [Model benchmarks](benchmark.html) from **Review the results** or the workspace navigation. The page also runs directly from disk without a server or internet connection. Switch between weighted Spearman rank agreement and mean bright hits at 25 selections on the original five folds (seed 42).

Both assays include the pair mean, the ESM-1v adjustment and published ESM-1v scores. The avGFP chart also shows RidgeCV, gradient boosting and random forest. The archive reports hit counts for only the forest among those three, so the other two show **Not reported**. The random expectation appears only for hits. See the [course report](../docs/course-report.md#overall-ranking-and-fixed-budget-recovery) and [avGFP comparison](../docs/research/2026-12-06-gfp-sequence-feature-baseline.md).

## Model disagreements

Open [Model disagreements](disagreement.html) directly from disk or through **Review the results**. The five-fold avGFP view reproduces the [course report](../docs/course-report.md) rank comparison. Choose **Compare fold 2 shortlists** to see how Pair mean leads on Spearman while published ESM-1v recovers more bright records. Choose a bright record with credit on only one list to inspect the difference. Spotlights preserve the original within-fold ranks and cutoff credits.

This page calculates hits from the archived predictions, including RidgeCV and gradient boosting. Regenerate the offline bundle with `python scripts/build_disagreement_data.py` and run `node --test tests/test_disagreement.cjs` from the repository root.

## Study library

The active state is saved per browser tab. Keep the tab open during the walkthrough. Use **Save named study** for a durable record in the study library and **Save as copy** to create another record. To update a named study, reopen it from the library and save again. Revealing the current study does not update the recorded reveal state until you save it. Export a JSON backup before deleting browser site data or switching browsers or local server ports. The library stores data in browser local storage under the local workspace URL. Import existing v1 replay JSON or a library export from **Saved studies**. You can still open `demo/index.html` directly from disk, where browser storage behavior depends on the browser.

## Selection replay

The bundled archive contains 1,084 previously measured avGFP single substitutions. Choose a fold, method, and budget, then build the shortlist. For the pair mean, choose the fraction of training measurements available in that fold. The 10%, 25%, and 50% choices use the recorded seed-1000 trial from the learning curve. Published ESM-1v scores use the archived scores directly. [Learning-curve results](../docs/course-report.md#recovery-with-fewer-training-measurements)

Use **Save study** to download JSON with the dataset fingerprint, method version, test fold, budget, exact training variant IDs, and ordered shortlist. Save before **Reveal measurements** to preserve a sealed study. Save again after revealing to include the bright-hit count and the matched random expectation. **Open study** checks the saved values against the bundled archive and restores its original sealed or revealed state. The browser handles the file locally.

The shortlist breaks equal prediction scores in order of variant ID and uses fractional credit for ties at the measured brightness cutoff. The benchmark chart averages the five folds with uniform tie-breaking and includes the corresponding random-selection expectation. [Evaluation notes](../docs/research/avgfp-retrospective-selection-budgets.md)

Regenerate the fixed browser data from the checked-in avGFP table with `python3 scripts/export_avgfp_demo_data.py`.

Run `node --test tests/test_avgfp_study.cjs` from the repository root to check study round trips, training subset isolation, and rejection of inconsistent saved files.

## Compare histories

Choose **History study** to compare two CSV histories on the same held-out avGFP fold and budget. Use **Load scenario** to start with a prepared comparison. The [scenario folder](scenarios/README.md) contains upload-ready CSVs, settings and expected results. **Load both examples** uses the recorded 10% and 100% training subsets. Each panel can download its example CSV for the selected fold. Keep any subset of its archived records, upload the file, and inspect the preview. The importer checks each ID and measurement against eligible training records. Changing folds clears both histories.

Each list uses the mean fluorescence for the same amino acid change in its uploaded history, falling back to the original amino acid mean and then the whole history mean. Reveal shows outcomes for this fold and the expected number of bright hits under random selection. Equal model scores are ordered by variant ID. The historical CSVs can be reloaded with the same fold and budget to replay the comparison.

## Export an offline HTML report

Build a shortlist or load at least one training history, enter a **Study title**, and choose **Export HTML report**. To export a saved version, use the same button on its **Study library** card. A card uses the title and reveal state from the last save. Downloading a report leaves the saved record intact.

Before **Reveal measurements**, the sealed report includes the ranked shortlist, input counts, and a separate five-fold reference benchmark. It omits all held-out measurements and single-fold bright-hit outcomes from the file itself. To share outcomes, reveal the study in the workspace and export again. The revealed report adds measured fluorescence, bright credit, hit rate, and the random expectation for that fold and budget.

Send the HTML file by itself, open it offline in a browser, and use the browser’s **Print** command for paper or PDF. For an editable study, keep the JSON from **Save study** or the library’s **Export JSON**. Open or import that JSON in the workspace to resume the replay.
