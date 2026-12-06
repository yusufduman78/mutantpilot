# MutantPilot selection replay

Open `demo/index.html` in a browser. The demo runs locally with the included data, JavaScript, and styles.

The bundled archive contains 1,084 previously measured avGFP single substitutions. Choose a fold, method, and budget, then build the shortlist. For the pair mean, choose the fraction of training measurements available in that fold. The 10%, 25%, and 50% choices use the recorded seed-1000 trial from the learning curve. Published ESM-1v scores use the archived scores directly. [Learning-curve results](../docs/course-report.md#recovery-with-fewer-training-measurements)

Use **Save study** to download JSON with the dataset fingerprint, method version, test fold, budget, exact training variant IDs, and ordered shortlist. Save before **Reveal measurements** to preserve a sealed study. Save again after revealing to include the bright-hit count and the matched random expectation. **Open study** checks the saved values against the bundled archive and restores its original sealed or revealed state. The browser handles the file locally.

The shortlist breaks equal prediction scores in order of variant ID and uses fractional credit for ties at the measured brightness cutoff. The benchmark chart averages the five folds with uniform tie-breaking and includes the corresponding random-selection expectation. [Evaluation notes](../docs/research/avgfp-retrospective-selection-budgets.md)

Regenerate the fixed browser data from the checked-in avGFP table with `python3 scripts/export_avgfp_demo_data.py`.

Run `node --test tests/test_avgfp_study.cjs` from the repository root to check study round trips, training subset isolation, and rejection of inconsistent saved files.
