# MutantPilot

CENG461 Bioinformatics · Fall 2026 · Group 16

MutantPilot is a course project on retrospective protein mutation-effect prediction and fixed-budget candidate prioritization. The team compares prediction methods against 2,253 published single-substitution fluorescence measurements across two GFP assays (1,084 avGFP and 1,169 cgreGFP).

## Course deliverables

All course deliverables are frozen against verified `main` software and data artifacts ([`16c2399`](https://github.com/yusufduman78/mutantpilot/tree/16c23996352ad5e2e25380f96d51c0c5e7b55750)):

- [Course report](docs/course-report.md) — full methods, two-assay comparison, archived sensitivity summary, limitations, team contributions, and reproduction commands.
- [Editable PowerPoint deck (.pptx)](docs/MutantPilot-CENG461-Presentation.pptx) · [Exported slides (.pdf)](docs/MutantPilot-CENG461-Presentation.pdf) — 12-slide presentation with native tables, embedded figures, live UI recordings, and speaker notes ([slide outline](docs/course-presentation-outline.md) · [deck generator](scripts/build_course_presentation.py)).
- [Rehearsal and verification guide](docs/course-rehearsal.md) — one-command demo launch, four-step presenter route, expected scenario outputs, offline fallback handouts, and Q&A bank.
- [Archived sensitivity note](docs/research/gfp-archived-sensitivity.md) — repeat medians, interquartile ranges, and ranges across 30 splits and 50 training-subset draws.
- [Metric direction-conflicts note](docs/research/2026-12-13-metric-direction-conflicts.md) — joint vs. marginal direction counts across 30 repeated position splits ([#55](https://github.com/yusufduman78/mutantpilot/issues/55) · [PR #59](https://github.com/yusufduman78/mutantpilot/pull/59)).
- [Accepted GFP assay scope](docs/decisions/gfp-reporter-assay.md) — data provenance, checksums, and scope boundary relative to unmerged prototype [PR #8](https://github.com/yusufduman78/mutantpilot/pull/8).

## Key research results

On held-out positions in avGFP (`n = 1,084`), a simple training-only amino-acid pair mean reduced MAE by 7.9% relative to the overall training mean and recovered `3.110` bright hits per fold at 25 selections versus `2.800` for published ESM-1v and `2.560` for uniform random selection (a 67-feature sequence random forest reached `0.3174` weighted Spearman and `4.000` bright hits). Adding an ESM-1v adjustment improved weighted Spearman in **29 of 30** repeated avGFP splits and fixed-budget recovery in **11 of 30** (jointly across seeds 100–129: **11/30** both improve, **1/30** both decline, **18/30** [60%] opposite directions, 0 unchanged; seed 42 separate: `+0.0164` Spearman, `−0.110` hits, opposite). In cgreGFP (`n = 1,169`), each metric improved marginally in **22 of 30** splits, while jointly **17 of 30** (57%) improved on both, **3 of 30** (10%) declined on both, and **10 of 30** (33%) moved in opposite directions (0 unchanged; seed 42 separate: `+0.0041` Spearman, `0.000` hits tie; [metric direction-conflicts note](docs/research/2026-12-13-metric-direction-conflicts.md)). At 25% training coverage across 50 draws, cgreGFP averaged `4.005` bright hits (50/50 above random `2.566`) while avGFP averaged `2.568` (24/50 above random `2.560`).

## Classroom workspace

From the repository root, launch the offline seven-page workspace using only the Python standard library:

- **macOS or Linux:** `python3 scripts/launch_workspace.py`
- **Windows:** `py -3 scripts/launch_workspace.py`

Open [the local workspace](http://127.0.0.1:8000/demo/workspace.html) (add `--check` to verify all 48 bundled files before presenting). Keep the walkthrough in the same browser tab to retain active session state; saved studies also guard against stale-tab overwrites via revision checks and **Save as copy** ([PR #52](https://github.com/yusufduman78/mutantpilot/pull/52)). [Local setup, checks, and troubleshooting](docs/local-setup.md) · [Workspace guide](demo/README.md) · [Prepared scenarios](demo/scenarios/README.md)

The seven bundled offline pages also open directly in a local browser: [Workspace](demo/workspace.html) · [Dataset explorer](demo/explorer.html) · [History study](demo/history.html) · [Selection replay](demo/index.html) · [Saved studies](demo/library.html) · [Model benchmarks](demo/benchmark.html) (with the **Do the two metrics agree?** conflict panels, [PR #59](https://github.com/yusufduman78/mutantpilot/pull/59)) · [Model disagreements](demo/disagreement.html). Save studies as JSON to resume later or click **Export HTML report** for a standalone offline handout.

## Run a standalone avGFP study

Install the [pinned research dependencies](requirements-research.txt) in a Python 3.13 virtual environment, then run:

```sh
python scripts/run_avgfp_study.py --fold 1 --budget 25 --output avgfp-study.html
```

The script verifies the measured avGFP archive, fits RidgeCV, gradient boosting, and random forest on the other positions, evaluates the held-out test fold (`1–5`) at budget `5`, `10`, or `25`, and writes a standalone HTML report. Choose a new output filename for each run. Use **Open a generated Python study** on the workspace home page to preview the validated report safely inside an isolated Shadow DOM container ([PR #51](https://github.com/yusufduman78/mutantpilot/pull/51)).

## Working on the project

Use an issue to agree on the outcome, make changes on a branch, and open a pull request for one teammate to review. See the [contribution guide](CONTRIBUTING.md) for the workflow and [agent instructions](AGENTS.md) for AI-assisted work.

Use the [research note template](docs/research/TEMPLATE.md) for findings and the [technical decision template](docs/decisions/TEMPLATE.md) for agreed scope or architecture choices.

## Team

| Team member | Focus |
| --- | --- |
| Yusuf Duman | Data sources, baseline evaluation, classroom workspace, and launcher |
| Ahmet Emir Coşkun | Sequence-feature representations, model harness, and cross-platform reproduction |
| İshak Bedir Yorgancı | Two-assay evaluation, learning curves, interactive analysis views, and verification |
