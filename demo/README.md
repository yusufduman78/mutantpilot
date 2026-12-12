# MutantPilot selection replay

From the repository root, run `python3 -m http.server 8000 --bind 127.0.0.1`. Open [the local workspace](http://127.0.0.1:8000/demo/workspace.html) and pick either prepared study. Use **Reference benchmark** to look at results averaged across five folds, then **History study** to return to the same study in that tab.

The active state is saved per browser tab. Keep the tab open during the walkthrough. Use **Save named study** for a durable record in the study library and **Save as copy** to create another record. To update a named study, reopen it from the library and save again. Revealing the current study does not update the recorded reveal state until you save it. Export a JSON backup before deleting browser site data or switching browsers or local server ports. The library stores data in browser local storage under the local workspace URL. Import existing v1 replay JSON or a library export from **Study library**. You can still open `demo/index.html` directly from disk, where browser storage behavior depends on the browser.

The bundled archive contains 1,084 previously measured avGFP single substitutions. Choose a fold, method, and budget, then build the shortlist. For the pair mean, choose the fraction of training measurements available in that fold. The 10%, 25%, and 50% choices use the recorded seed-1000 trial from the learning curve. Published ESM-1v scores use the archived scores directly. [Learning-curve results](../docs/course-report.md#recovery-with-fewer-training-measurements)

Use **Save study** to download JSON with the dataset fingerprint, method version, test fold, budget, exact training variant IDs, and ordered shortlist. Save before **Reveal measurements** to preserve a sealed study. Save again after revealing to include the bright-hit count and the matched random expectation. **Open study** checks the saved values against the bundled archive and restores its original sealed or revealed state. The browser handles the file locally.

The shortlist breaks equal prediction scores in order of variant ID and uses fractional credit for ties at the measured brightness cutoff. The benchmark chart averages the five folds with uniform tie-breaking and includes the corresponding random-selection expectation. [Evaluation notes](../docs/research/avgfp-retrospective-selection-budgets.md)

Regenerate the fixed browser data from the checked-in avGFP table with `python3 scripts/export_avgfp_demo_data.py`.

Run `node --test tests/test_avgfp_study.cjs` from the repository root to check study round trips, training subset isolation, and rejection of inconsistent saved files.

Choose **New study** to compare two CSV histories on the same held-out avGFP fold and budget. Use **Load scenario** to start with a prepared comparison. The [scenario folder](scenarios/README.md) contains upload-ready CSVs, settings and expected results. **Load both examples** uses the recorded 10% and 100% training subsets. Each panel can download its example CSV for the selected fold. Keep any subset of its archived records, upload the file, and inspect the preview. The importer checks each ID and measurement against eligible training records. Changing folds clears both histories.

Each list uses the mean fluorescence for the same amino acid change in its uploaded history, falling back to the original amino acid mean and then the whole history mean. Reveal shows outcomes for this fold and the expected number of bright hits under random selection. Equal model scores are ordered by variant ID. The historical CSVs can be reloaded with the same fold and budget to replay the comparison.
