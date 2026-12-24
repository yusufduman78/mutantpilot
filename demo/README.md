# MutantPilot study workspace

From the repository root, run `python scripts/launch_workspace.py` and open [the local workspace](http://127.0.0.1:8000/) or [the bounded model evaluator](http://127.0.0.1:8000/demo/evaluate.html). Keep the terminal open during the demo. Press Ctrl+C to stop the server. All eight pages and their data are bundled with the checkout. See [local setup](../docs/local-setup.md) for platform commands, port options and verification.

## Bounded reporter evaluator

Open [Evaluate](evaluate.html) from any header or from the hero card on [Workspace](workspace.html) (it also opens directly from disk with zero network access).

- **Approved scope (never pooled):** Switch between `avGFP` (Sarkisyan 2016, 1,084 single substitutions) and `cgreGFP` (Somermeyer 2022, 1,169 single substitutions), choose Top 10 / 20 / 50 / 100 screening budgets, inspect the full single-substitution panel or individual held-out position folds (`Fold 1`–`Fold 5`), and filter by modeling paradigm.
- **Dual-metric comparison & disagreements:** Compares 12 published ProteinGym v1.3 models plus the 5-fold position-grouped `Pair mean` local baseline side by side on whole-list Spearman vs. Top-K bright hits, and inspects variant-level disagreements and Top-K overlap between any Model A and Model B.
- **Held-out combiner gate & tie audit:** Displays the predeclared 30-split leak-free combiner gate (highlighting where combining FAILS on Top-20 bright hits and PASSES on whole-list Spearman), logs the 2 ProteinGym leaderboard models missing from the v1.3 score archive, and surfaces flat-score tie collapse at shortlist cutoffs.
- **Offline export:** Click **Preview report** to inspect, **Export offline report (.html)** for a standalone print-ready file, or **Export JSON audit** for structured audit data.

Verify the offline evaluator bundle with `python scripts/build_evaluator_data.py --check` and run `node --test tests/test_evaluate.cjs` from the repository root. [Research note](../docs/research/2026-12-14-gfp-published-landscape.md) · [Architecture decision](../docs/decisions/bounded-reporter-evaluation.md)

## Classroom walkthrough (preserved CENG461 worked example)

Start at [Workspace](workspace.html). Use the **Workspace** link in any header to return to the prepared studies.

1. Check both assays in [Dataset explorer](explorer.html) before projecting. It shows archived measurements, even when a study is sealed.
2. Open **Fold 1 · 10 selections** in [History study](history.html). Ask the class which choices overlap, then reveal the results. Return home and repeat with **Fold 2 · 25 selections**. Each home link loads both histories automatically. [Check the expected results](scenarios/README.md#expected-results).
3. Build a shortlist in [Selection replay](index.html). Choose **Save named study**, then go to [Saved studies](library.html). Export JSON to reopen and edit the study later. Choose **Export HTML report** for a self-contained, read-only file you can present offline. Save again after revealing to update the library copy.
4. Compare ranking and bright hits in [Model benchmarks](benchmark.html). Scroll to **Do the two metrics agree?** to show how often the two metrics disagree across repeated splits, then to **Does this result generalize?** when the class asks how far the results reach. Open [Model disagreements](disagreement.html) and choose **Compare fold 2 shortlists** to see where the rankings diverge.

**Reference benchmark** jumps to the [five-fold budget chart](index.html#benchmark-title) inside Selection replay.

## Dataset explorer

Before presenting results, open **Dataset explorer** from the workspace or open [demo/explorer.html](explorer.html) directly from disk. It works offline and shows 2,253 archived measurements across two assays. Multiple measurements can share a position.

- Filter the 1,084 avGFP records at 233 positions by variant ID and original test fold. The distribution and its accessible table cover all matching pages. [Source audit](../docs/research/2026-12-02-gfp-measured-baselines.md) and [measurement rows](../results/gfp_rank_plot_inputs.csv)
- Switch to cgreGFP for aggregate coverage of 1,169 measurements at 234 positions. The bundle contains fold counts only for this assay. [Source audit](../docs/research/2026-12-03-cgregfp-second-assay.md) and [fold totals for seed 42](../results/gfp_rank_vs_recovery.csv)

**Source and coverage** lists the citation, pinned release, measured property, retained count, source rows and exclusions for the selected assay. Each check is labelled **Locally verified** when the explorer or the build recounts it from files in this checkout, **Documented upstream** when a source audit checked it against the pinned download, or **Unavailable** when neither applies. avGFP checks recount the bundled variant rows. cgreGFP checks can only sum the fold summaries. The cgreGFP audit records no source row total or exclusions, so the explorer shows **Not documented** rather than zero. If the bundled counts disagree with the documented totals, a warning names both numbers and the rest of the explorer keeps working.

Every documented value is quoted from the [assay decision](../docs/decisions/gfp-reporter-assay.md), the [avGFP audit](../docs/research/2026-12-02-gfp-measured-baselines.md#measurement-preparation), the [cgreGFP audit](../docs/research/2026-12-03-cgregfp-second-assay.md) or the [course report references](../report/mutantpilot-report.md#references). Regenerate the evidence with `python3 scripts/build_explorer_sources.py`. The build fails if a quoted sentence changes or if a documented total stops matching [the measurement rows](../results/gfp_rank_plot_inputs.csv), [the seed 42 fold results](../results/gfp_rank_vs_recovery.csv) or [the matched variant counts](../results/gfp_assay_rank_gaps.csv). Run `python3 -m unittest tests.test_explorer_sources` and `node --test tests/test_explorer_sources.cjs` from the repository root.

The explorer shows historical avGFP outcomes without changing a sealed study. Keep the measurements off screen until the reveal if the class should predict the results first.

## Model benchmarks

Open [Model benchmarks](benchmark.html) from **Review the results** or the workspace navigation. The page also runs directly from disk without a server or internet connection. Switch between weighted Spearman rank agreement and mean bright hits at 25 selections on the original five folds (seed 42).

Both assays include the pair mean, the ESM-1v adjustment and published ESM-1v scores. The avGFP chart also shows RidgeCV, gradient boosting and random forest. The archive reports hit counts for only the forest among those three, so the other two show **Not reported**. The random expectation appears only for hits. See the [course report](../report/mutantpilot-report.md#overall-ranking-and-fixed-budget-recovery) and [avGFP comparison](../docs/research/2026-12-06-gfp-sequence-feature-baseline.md).

### Do the two metrics agree?

The same page ends with a read-only comparison of the two headline metrics across the repeated position splits. One panel per assay shows how often weighted Spearman and bright-hit recovery moved in the same direction, as the ESM-1v adjustment minus the amino-acid pair mean. A decorative bar chart sits beside a keyboard-accessible table with the same counts.

Opposite directions appear in 18 of 30 avGFP splits and 10 of 30 cgreGFP splits. The original split (seed 42) is listed separately, because its cgreGFP hit count is unchanged and ties rather than pointing either way. The repeats reuse the same measured records, so read the counts as a description of this archive and not as a significance test. Counting one metric at a time cannot produce the joint counts: cgreGFP improved on each metric in 22 of 30 splits but on both together in only 17. [Research note](../docs/research/2026-12-13-metric-direction-conflicts.md)

Regenerate the bundle with `python3 scripts/build_metric_conflict_data.py`, which fails if the per-split changes stop matching [the archived sensitivity summary](../results/gfp_archived_sensitivity.json). Run `python3 -m unittest tests.test_metric_conflict_data` and `node --test tests/test_metric_conflict.cjs` from the repository root.

### Does this result generalize?

The last section of the page answers what the archive can and cannot support. A coverage table lists every method on both assays and labels each as a team-fitted estimate, a published score or a random expectation. Missing values are labelled **Not reported**, **Not evaluated** or **Not applicable**, never shown as zero. A second table gives each comparison's validation unit, metric, source and repeat count. It separates held-out positions within one panel from testing on a different protein, which the archive has not done. The last table shows the published ProteinGym zero-shot ESM-1v Spearman beside this archive's value. The two protocols score different records, so the values are not pooled. [Research note](../docs/research/2026-12-13-generalization-evidence.md)

Regenerate the bundle with `python3 scripts/build_generalization_data.py`, which fails if the archive tables, [the archived sensitivity summary](../results/gfp_archived_sensitivity.json) or the values in the benchmark chart disagree. Run `python3 -m unittest tests.test_generalization_data` and `node --test tests/test_generalization.cjs` from the repository root.

## Model disagreements

Open [Model disagreements](disagreement.html) directly from disk or through **Review the results**. The five-fold avGFP view reproduces the [course report](../report/mutantpilot-report.md) rank comparison. Choose **Compare fold 2 shortlists** to see how Pair mean leads on Spearman while published ESM-1v recovers more bright records. Choose a bright record with credit on only one list to inspect the difference. Spotlights preserve the original within-fold ranks and cutoff credits.

This page calculates hits from the archived predictions, including RidgeCV and gradient boosting. Regenerate the offline bundle with `python scripts/build_disagreement_data.py` and run `node --test tests/test_disagreement.cjs` from the repository root.

## Study library

The current draft belongs to one browser tab. **Save named study** keeps a record across restarts in the same browser profile at the same address and port. Use **Save as copy** to try a change alongside the original. To update a record, reopen it from the library and save again. For **Compare two studies**, pick two replays or two history comparisons from the same archive, fold and budget. Both must be saved after reveal to show outcomes.

Choose **Export JSON** before clearing site data or changing browsers or ports. **Import study JSON** in Saved studies accepts a library export or a v1 replay from **Save study**. You can also open `demo/workspace.html` directly from disk, but browser storage behavior for local files varies.

## Selection replay

The bundled archive contains 1,084 previously measured avGFP single substitutions. Choose a fold, method, and budget, then build the shortlist. For the pair mean, choose the fraction of training measurements available in that fold. The 10%, 25%, and 50% choices use the recorded seed-1000 trial from the learning curve. Published ESM-1v scores use the archived scores directly. [Learning-curve results](../report/mutantpilot-report.md#recovery-with-fewer-training-measurements)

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

### Verify a workspace report offline

1. In **Selection replay**, **History study** or **Saved studies**, choose **Export HTML report**. Then choose **Download verification manifest** in the download message before leaving the page or starting another export. Keep the HTML and the matching `.manifest.json` together.
2. Open [Workspace](workspace.html#check-report) and expand **Verify a workspace report**. Select the original HTML and its manifest. The browser checks both locally without displaying file contents. This works from disk in current Chromium or through the [local launcher](../docs/local-setup.md). SHA-256 requires Web Crypto.
3. **Match** means the HTML bytes match this copy of the manifest. **Mismatch** means the HTML changed or this pair belongs to different exports. Check that both came from the same download message. Renaming files is fine. Editing or re-saving the HTML, exporting again with a different UTC timestamp or printing to PDF changes the bytes.

The **Evidence summary** labels a saved library revision with its UTC save time. A working copy can include unsaved changes, so its timestamp identifies only the saved revision it started from. The export time appears separately. Missing metadata is marked **Unavailable**. Older reports without a companion remain unverified. Keep the original files if you need to verify that exact revision. The summary describes one archived fold, the separate five-fold benchmark and the meaning of the random expectation. A sealed report and its manifest contain no held-out measurements or individual outcomes.

The version 1 manifest contains only the format identifier, version, byte length and SHA-256 digest of the exact HTML. The dataset hash in **Sources** identifies the underlying archive. The report digest covers the whole downloaded file, including the title and export time. Use a trusted copy of the manifest. Someone who can replace both files can produce another matching pair. A match proves neither authorship nor scientific correctness.

For an independent check, compare the hexadecimal digest below with the `sha256` field of the manifest. Replace `report.html` with the downloaded file name.

```sh
python -c "import hashlib, pathlib, sys; print(hashlib.sha256(pathlib.Path(sys.argv[1]).read_bytes()).hexdigest())" report.html
```

The saved study JSON still reopens an editable study. The verification manifest contains no study data and cannot be imported into the library. The **Advanced** preview continues to accept only standalone Python study reports. The separate evaluator has its own export format.

[Verification example](../docs/images/report-verification.png)
