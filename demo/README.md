# MutantPilot selection replay

Open `demo/index.html` in a browser. The demo runs locally with the included data, JavaScript, and styles.

Choose a fold, method, and budget, then build the shortlist. Reveal the published fluorescence measurements to see how many selected variants belong to the brightest tenth of that fold. The demonstration uses the 1,084 already-measured single substitutions in the pinned avGFP benchmark.

The shortlist replays one fold. It breaks equal predicted scores in order of variant ID and uses fractional credit for ties at the measured brightness cutoff. The benchmark chart averages the five folds with uniform tie-breaking and includes the corresponding random-selection expectation. [Evaluation notes](../docs/research/avgfp-retrospective-selection-budgets.md)

Regenerate the fixed browser data from the checked-in avGFP table with `python3 scripts/export_avgfp_demo_data.py`.
