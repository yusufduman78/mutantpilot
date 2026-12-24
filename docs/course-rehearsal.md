# MutantPilot rehearsal and verification guide

CENG461 Bioinformatics · Fall 2026 · Group 16

Use this guide with the [course report](../report/mutantpilot-report.md), the [editable presentation deck (.pptx)](MutantPilot-CENG461-Presentation.pptx), the [exported presentation PDF](MutantPilot-CENG461-Presentation.pdf), and the [presentation outline](course-presentation-outline.md). The original slides and core evidence refer to [`16c2399`](https://github.com/yusufduman78/mutantpilot/tree/16c23996352ad5e2e25380f96d51c0c5e7b55750). The browser workspace replays historical GFP measurements offline; each single-fold scenario evaluates one held-out avGFP fold at a time.

## A 90-second explanation for three speakers

Use this optional segment with the [one-page result](metric-brief.pdf) on screen. The timing is a rehearsal target. The instructor's time limit remains unconfirmed. Each speaker can point to the same two tables without navigating the application.

**Speaker 1 · 0–25 seconds · What did we contribute?**

> The measurements and ESM-1v scores were already public. We asked whether better agreement over the whole list also means more bright records among the first 25. We fitted a simple baseline with and without the published score adjustment. For a fair comparison we held out the same positions from both fits.

**Speaker 2 · 25–55 seconds · Read the top row of avGFP.**

> Each count represents a full five-fold split. On the left, the 11 and 18 add up to 29 splits where overall ranking improved. In those 18 orange cases we recovered fewer bright records. Across all 30 splits the median change was minus one tenth of a hit per fold. Fractional counts arise from averaging over folds and ties.

**Speaker 3 · 55–90 seconds · Read the right table and close.**

> On the right, adding across the top gives 22 improvements in ranking. Adding down the first column gives 22 improvements in recovery. Only 17 belong to both groups. The remaining conflicts divide five each way. Our conclusion is that the two metrics can disagree. We reused the same measurements, so these counts describe sensitivity to the split. We have no evidence of cost savings or transfer to a new protein.

**If asked to demonstrate the evidence**, open [Model benchmarks](../demo/benchmark.html) and expand **Do the two metrics agree?** The interface groups the two orange cells together. Their sums are 18 for avGFP and 10 for cgreGFP. Seed 42 is separate. If the screen is unavailable, use the PDF. The [paired table in the report](../report/mutantpilot-report.md#overall-ranking-and-fixed-budget-recovery) has the same counts.

**If challenged on originality**, distinguish model authorship from evaluation design. Our contribution is the matched comparison, its sensitivity checks and the reproducible audit. We did not train ESM-1v. The spread study estimates prediction error on one panel. The 0.279 to 0.246 change concerns that error estimate. The random forest’s fluorescence predictions stayed fixed.

**If asked about four datasets**, the two yeast entries are published summaries. Only the two GFP panels enter the primary study. The separate evaluator records six partitions with five test folds apiece. Its 30 folds use a different unit from the 30 complete partitions on this page.

To rebuild the handout, install ReportLab 5.1.3 in a separate environment and run `python scripts/build_metric_brief.py` from the repository root. The script reads only the archived changes and summary totals.

## Set up the workspace

From a clean checkout root, validate the bundled workspace files first, then start the standard-library localhost server (no third-party packages or network access required):

| Platform | Verify bundled assets | Launch local workspace |
| --- | --- | --- |
| macOS or Linux | `python3 scripts/launch_workspace.py --check` | `python3 scripts/launch_workspace.py` |
| Windows | `py -3 scripts/launch_workspace.py --check` | `py -3 scripts/launch_workspace.py` |

Open `http://127.0.0.1:8000/` in Chrome, Firefox, Edge, or Safari; the launcher redirects to `http://127.0.0.1:8000/demo/workspace.html`. Keep the terminal open during the presentation and press `Ctrl+C` when finished. If port `8000` is busy, add `--port 0` (automatic free port) or `--port 8001`. Keep the entire `demo/` directory intact and stay in the same browser tab/origin so session drafts and saved studies persist consistently. You can also open `demo/workspace.html` directly from disk if needed, though local-file browser storage varies by browser. [Full setup and troubleshooting](local-setup.md)

The workspace layout is tested at 1280 px wide; narrow phone widths (390 px) are not supported, so present from a laptop or projector window at least 1280 px wide.

Before stepping in front of the class, run through the four-step presenter route once and pre-export both offline HTML fallback reports (sealed and revealed) so you have zero-server handouts ready.

## Four-step, seven-page presenter route

Start at **Workspace** (`demo/workspace.html`). The original seven-page route uses five navigation groups, **Home**, **Studies**, **Data**, **Results**, and **Reference**:

1. **Check coverage off-screen in [Dataset explorer](../demo/explorer.html):** Verify the 1,084 avGFP rows (233 positions) and five cgreGFP fold summaries covering 1,169 measurements (234 positions). Open **Source evidence** to show which sources were verified locally, which are documented upstream, and which are unavailable. Because the explorer shows archived avGFP outcomes, check it before projecting—or only project it after the class predicts the scenario outcomes.
2. **Run the two prepared scenarios in [History study](../demo/history.html):** Follow the button-by-button steps below for **Fold 1 · 10 selections** and **Fold 2 · 25 selections**.
3. **Demonstrate [Selection replay](../demo/index.html), [Saved studies](../demo/library.html), and offline HTML export:** Build a single-fold shortlist, click **Save named study**, open **Saved studies** to show durable reopening, stale-tab overwrite protection (`updatedAt` revision check + **Save as copy**, [PR #52](https://github.com/yusufduman78/mutantpilot/pull/52)), comparison, and JSON backup, and click **Export HTML report** for the standalone offline handout. Use **Reference benchmark** to jump to the five-fold budget chart inside Selection replay, or open **Advanced** → **Open a generated Python study** on Workspace home to preview a standalone Python report inside an isolated Shadow DOM container ([PR #51](https://github.com/yusufduman78/mutantpilot/pull/51)).
4. **Connect single-fold demos to the two-assay research in [Model benchmarks](../demo/benchmark.html) and [Model disagreements](../demo/disagreement.html):** Toggle weighted Spearman versus mean bright hits at 25 across avGFP and cgreGFP in Model benchmarks and scroll to **Do the two metrics agree?** ([PR #59](https://github.com/yusufduman78/mutantpilot/pull/59)) to show how often the two metrics conflict across 30 repeated splits (`18/30` opposite in avGFP; `17/30` both improve and `10/30` opposite in cgreGFP, with seed 42 separate). Open **Does this result generalize?** to show what was validated on which assay and that fitting on one GFP and ranking the other was not run. Then open Model disagreements and click **Compare fold 2 shortlists** to show how Pair mean leads on rank correlation (`0.2389` vs `0.0547`) while published ESM-1v recovers more bright hits in Fold 2 (`5.00` vs `3.00`, `n = 204`).

## Run the two scenarios

1. From **Workspace**, click **Open fold 1 study** (or open **History study**, choose **Fold 1 · 10 selections**, and click **Load scenario**). Confirm **Test measurements are hidden**. Both histories evaluate the same held-out positions; History A uses 84 past measurements (10% training pool) and History B uses 840 (100% training pool). Ask the audience how many of the 10 selections overlap.
2. Click **Reveal measurements**. With **0 of 10** selections shared, History A recovers **0** bright records and History B recovers **1**. A uniform random shortlist averages **1.02** bright hits in this fold at budget 10.
3. Return to **Workspace** and click **Open fold 2 study** (or choose **Fold 2 · 25 selections** and click **Load scenario**). History A uses 88 measurements and History B uses 880. **3 of 25** selections appear in both shortlists.
4. Click **Reveal measurements**. History A recovers **2** bright records and History B recovers **3**, compared with a matched random expectation of **2.57**. Note that this illustrates one held-out fold with ID-based tie-breaking rather than the five-fold tie-averaged benchmark average.
5. If time allows, demonstrate CSV upload: set the fold and budget first, upload the matching `history-a-10-percent.csv` and `history-b-100-percent.csv` files from `demo/scenarios/`, and confirm the shortlist overlap and revealed outcomes match the preset exactly.

Check both runs against [demo/scenarios/README.md](../demo/scenarios/README.md#expected-results).

### Offline fallback handouts

- **Workspace portable HTML report (Issue [#35](https://github.com/yusufduman78/mutantpilot/issues/35)):** Click **Export HTML report** *before* revealing each scenario to save a sealed class handout (held-out measurements and single-fold outcomes are excluded from the HTML file itself). Reveal the study and export again for the instructor copy with outcomes. Either standalone `.html` file opens directly in any browser without Python or network access and prints cleanly to PDF or paper. [Export instructions](../demo/README.md#export-an-offline-html-report)
- **Standalone Python study runner & in-workspace preview (PR [#28](https://github.com/yusufduman78/mutantpilot/pull/28), [PR #51](https://github.com/yusufduman78/mutantpilot/pull/51)):** With the optional pinned environment (`requirements-research.txt`), `python scripts/run_avgfp_study.py --fold 1 --budget 25 --output avgfp-study.html` generates a standalone multi-model HTML study (RidgeCV, gradient boosting, random forest) directly from the checked-in avGFP archive. Use **Open a generated Python study** on `demo/workspace.html` (`demo/report-preview.js`) to preview the validated report safely inside an isolated Shadow DOM container.

## Verify a headline result

Run these commands from the repository root (substitute `python3` or `py -3` as needed). Prepare the Chromium suite using the [browser test setup](../tests/browser/README.md). The verification commands then use checked-in data and run offline.

```sh
git rev-parse HEAD
python scripts/launch_workspace.py --check
python scripts/evaluate_avgfp_budget.py
python -m unittest discover -s tests -v
node --test tests/test_avgfp_study.cjs tests/test_disagreement.cjs tests/test_metric_conflict.cjs tests/test_generalization.cjs tests/test_explorer_sources.cjs tests/test_evaluate.cjs
MUTANTPILOT_RESEARCH_PYTHON=python npm --prefix tests/browser test
python scripts/evaluate_avgfp_error_estimate.py --check
```

The last command needs the pinned `requirements-research.txt` environment and takes about a minute.

Expected headline checks:

- `launch_workspace.py --check` verifies the bundled files for the current revision and entry page `demo/workspace.html`.
- `evaluate_avgfp_budget.py` reports **15.550** bright hits across the five folds for the pair mean (**3.110** per fold), **14.000** for published ESM-1v (**2.800** per fold), and **12.800** for uniform random expectation (**2.560** per fold) at budget 25.
- `tests/test_avgfp_study.cjs` (20 tests) verifies exact expected values for both prepared classroom scenarios, CSV upload parity, portable HTML exports, and stale-tab library protection.
- `tests/test_disagreement.cjs` (6 tests) verifies the five-fold closer counts (**589** pair mean, **494** ESM-1v, **1** tie `N121S`) and Fold 2 shortlist inversion (`3.00` vs `5.00` bright hits).
- `tests/test_metric_conflict.cjs` (8 tests) and `tests/test_metric_conflict_data.py` (12 tests) verify the repeated-split direction conflicts (**18/30** opposite in avGFP; **17/30** both improve, **3/30** both decline, and **10/30** opposite in cgreGFP; seed 42 kept separate) and offline bundle reproducibility.
- `tests/test_generalization.cjs` (8 tests) and `tests/test_explorer_sources.cjs` (8 tests) verify the generalization panel and the dataset explorer's source-evidence labels.
- `evaluate_avgfp_error_estimate.py --check` checks the error study against the recorded protocol and matches both result files within 1e-6 (pooled deviation **0.279** for the constant and **0.246** for the spread estimate, wins in **5 of 5** folds).
- `tests/test_course_presentation.py` validates the editable `.pptx` structure, slide/note completeness, embedded figures and demo GIFs, sync with the presentation outline, and that the error-study and ProteinGym numbers in the report and deck match the results files, using only the Python standard library.
- The Chromium suite checks the classroom route and newer evaluator and audit pages. Set `MUTANTPILOT_RESEARCH_PYTHON` to include the standalone Python preview. See the counts by revision below.

| Verification record | Details |
| --- | --- |
| Workspace evidence snapshot | [`d135f97`](https://github.com/yusufduman78/mutantpilot/tree/d135f97c5ca8085ac0a9d20d80cdc8681f5c6c3d) · 73 assets, 128 Python tests, 57 Node tests and 27 Chromium tests with the research environment. [Post-merge CI](https://github.com/yusufduman78/mutantpilot/actions/runs/49290702814). Automated checks only. |
| Earlier course baseline | [`16c2399`](https://github.com/yusufduman78/mutantpilot/commit/16c23996352ad5e2e25380f96d51c0c5e7b55750) — Linux x64, Python 3.13 with the pinned research environment, Node 22, Chromium (Playwright 1.66). Reproduced `3.110` vs `2.560` headline, verified **56** bundled assets via `launch_workspace.py --check`, and passed **162** automated checks (**90** Python unit tests, **50** Node tests [`20 + 6 + 8 + 8 + 8`], and **22** offline Chromium Playwright tests with `MUTANTPILOT_RESEARCH_PYTHON`); `evaluate_avgfp_error_estimate.py --check` matched both result files. |
| Earlier Windows baseline | [`15c53a2`](https://github.com/yusufduman78/mutantpilot/commit/15c53a23d86ad66db6c7862d7428b214db934642) — Windows x64, Python 3.13.9, Node 24.13.0. Reproduced `3.110` vs `2.560` headline, verified **48** bundled assets via `launch_workspace.py --check`, and passed **92** automated checks (**41** Python unit tests, **34** Node tests [`20 + 6 + 8`], and **17** offline Chromium Playwright tests with `MUTANTPILOT_RESEARCH_PYTHON`). GitHub Actions CI green on Ubuntu and Windows. |
| Earlier macOS manual walkthrough | [`9f6f1a9`](https://github.com/yusufduman78/mutantpilot/commit/9f6f1a9290257c2c5f101ae8addc9c18ebc97383) — macOS 27.2.1, Apple silicon, Python 3.9.6, Node 26.8.1. Headline reproduced; both scenarios matched the guide in Chrome via localhost. |
| Live teammate dry run (presentation laptop) | **Pending** — not yet completed on the presentation laptop. Record the teammate reviewer, tested commit, platform, timing, and observed scenario outcomes in [Issue #37](https://github.com/yusufduman78/mutantpilot/issues/37) before final submission. |

## Questions to rehearse

| Question | Answer |
| --- | --- |
| How did you keep related substitutions out of training? | All substitutions at a protein position stay in the same fold. Each fold trains only on the other four folds (zero position leakage). Possible overlap with published ESM-1v pretraining corpora is explicitly noted as unquantified. |
| What is a bright hit? | A selected variant in the top 10% of that test fold's measured fluorescence, with the bright-group size rounded up (`ceil(n / 10)`). Records tied at the measured brightness cutoff share the remaining bright credit fractionally. |
| Why can a single-fold demo shortlist differ from the five-fold benchmark? | The single-fold replay resolves equal prediction scores deterministically by variant ID on one fold. The multi-fold benchmark averages across all five folds with uniform tie-averaging at the prediction cutoff. |
| What does the random figure mean? | For a fixed fold, expected random bright hits equal `budget × bright_slots / fold_size`. It is the exact expectation of choosing a shortlist uniformly at random without replacement. |
| Why does a better Spearman result sometimes recover fewer bright records? | Spearman reflects ordering across the entire held-out fold, whereas fixed-budget recovery sees only the top 25 selections. Across 30 avGFP repeats, the ESM-1v adjustment improved Spearman 29 times (`median +0.0084`) and bright-hit recovery 11 times (`median −0.100`), with opposite directions in 18 of 30 splits (60%). On cgreGFP, each metric improved marginally in 22 of 30 splits, while jointly 17 of 30 (57%) improved on both, 3 of 30 (10%) declined on both, and 10 of 30 (33%) moved in opposite directions. In avGFP Fold 2 (`n = 204`), Pair mean beats ESM-1v on Spearman (`0.2389` vs `0.0547`) while ESM-1v recovers `5` bright hits vs `3`. |
| What counts as an independent observation? | The established panels contain 1,084 avGFP and 1,169 cgreGFP single substitutions. Both the 30 repeated position splits and the 50 partial-history draws reuse these same archival measurements and therefore quantify empirical split and training-subset sensitivity, not independent proteins. |
| Does model disagreement tell you when a prediction is wrong? | On avGFP, within this one panel, partly. Before the run we wrote down a rule (commit `34d3bf4`): the spread of three model predictions must beat one constant expected error in at least 4 of 5 outer folds and overall. It won in all 5; pooled deviation fell from `0.279` to `0.246` (about 12%). It is an average gain: closer for 608 records, further for 476. The idea was chosen after seeing these records, so it is not independent replication. |
| Would these models work on another protein? | Not shown. Every fitted comparison trains and tests on the same protein; fitting on one GFP and ranking the other was not run. ProteinGym reports zero-shot ESM-1v Spearman `0.103` (avGFP) and `0.064` (cgreGFP) on all records, mostly multiple substitutions; on our single substitutions within held-out folds we get `0.0512` and `0.0012`. These are different record sets and are not pooled; both agree only that ESM-1v ranks these assays weakly. |
| What practical conclusion is supported? | We can compare retrospective prioritization at a fixed shortlist budget on these two measured GFP panels. Prospective wet-lab hit rates, screening time saved, or cost reductions require separate prospective laboratory evidence. |

Sources for these answers are the [accepted scope](decisions/gfp-reporter-assay.md), [evaluation protocol](../report/mutantpilot-report.md#overall-ranking-and-fixed-budget-recovery), [archived sensitivity note](research/gfp-archived-sensitivity.md), [metric direction-conflicts note](research/2026-12-13-metric-direction-conflicts.md), and [training-history comparison](../report/mutantpilot-report.md#recovery-with-fewer-training-measurements), [error study](../report/mutantpilot-report.md#does-model-disagreement-predict-prediction-error), and [generalization section](../report/mutantpilot-report.md#what-generalizes-and-what-was-not-tested).

## Before submission

- [x] Merge and verify classroom software deliverables on `main`: [PR #26](https://github.com/yusufduman78/mutantpilot/pull/26) (Model benchmarks), [PR #28](https://github.com/yusufduman78/mutantpilot/pull/28) (Standalone study runner), [#32](https://github.com/yusufduman78/mutantpilot/issues/32) (Dataset explorer), [#33](https://github.com/yusufduman78/mutantpilot/issues/33) (Archived sensitivity), [#34](https://github.com/yusufduman78/mutantpilot/issues/34) (Model disagreements), [#35](https://github.com/yusufduman78/mutantpilot/issues/35) (Portable HTML export), [#36](https://github.com/yusufduman78/mutantpilot/issues/36) (Localhost launcher), [PR #51](https://github.com/yusufduman78/mutantpilot/pull/51) (Shadow DOM standalone report preview & CI E2E), [PR #52](https://github.com/yusufduman78/mutantpilot/pull/52) (Stale browser tab overwrite protection), [PR #59](https://github.com/yusufduman78/mutantpilot/pull/59) (Metric direction-conflict panels), [PR #60](https://github.com/yusufduman78/mutantpilot/pull/60) (Explorer source evidence), [PR #61](https://github.com/yusufduman78/mutantpilot/pull/61) (Generalization evidence), [PR #63](https://github.com/yusufduman78/mutantpilot/pull/63) (Disagreement-error study), and [PR #64](https://github.com/yusufduman78/mutantpilot/pull/64) (Workspace interface redesign) on `16c2399`.
- [ ] Confirm the [report PDF](../report/MutantPilot-Report.pdf) and [one-page result](metric-brief.pdf) with the team. Check the deck against the core study at `16c2399` and the additional evidence boundaries at `d135f97` before freezing the final submission.
- [ ] Confirm course presentation time limit, required file formats, and grading rubric against official CENG461 instructor materials.
- [ ] Run a live teammate rehearsal (clean checkout, `launch_workspace.py`, both scenarios, and `.pptx` slide check) on the actual presentation laptop and record the reviewer, commit, platform, and outcomes in [Issue #37](https://github.com/yusufduman78/mutantpilot/issues/37).
- [ ] Confirm the [team contributions](../report/mutantpilot-report.md#team-contributions) wording with all three authors and submit through the course portal.
