# MutantPilot

**Compare published model predictions against measured fluorescence on approved archived reporter benchmarks, see where models disagree or lose coverage, test whether combining scores helps on held-out splits, and export a clear offline report.**

### Why MutantPilot instead of a notebook or static leaderboard?

Public leaderboards like [ProteinGym](https://proteingym.org/) aggregate metrics across all variants (on GFP assays, 95–98% are multi-mutants), hide flat-score tie collapse at Top-K cutoffs, and omit variant-level disagreements; reproducing a clean single-substitution audit in an ad-hoc notebook means pulling 1.91 GB archives, writing tie-exact Top-K evaluators, and guarding against position leakage by hand. MutantPilot puts the verified audit into one **offline, deterministic, safety-bounded browser workspace** restricted to approved non-pathogenic fluorescent reporters (`avGFP` and `cgreGFP`, never pooled across assays) with zero sequence uploads and zero novel variant design.

## Published benchmark audit

Open the [offline catalog](demo/audit.html) and select [Yeast Hsp82](demo/audit.html#T3) to see two of six model pairs switch order between Spearman correlation and top-decile recall. Four study summaries are available, each with its own evidence link, missing cells and model comparisons. The two GFP summaries include multiple substitutions. This page cannot establish record-level coverage or fixed-budget recovery.

Use **What changed?** to follow a worked comparison, **What is missing?** to check coverage, **Why count ties?** to inspect equal values, or **What can’t we tell?** to see the evidence limits. Each answer names the study. Copy the page address to reopen the same question in the same checkout. No API key, network request or model inference is needed.

[Evidence and reproduction](docs/research/2026-12-14-benchmark-audit-landscape.md) · [Screenshot](docs/images/benchmark-audit.png) · [Downloadable audit](results/benchmark_catalog.json)

## Bounded reporter evaluation workspace (primary evaluator)

Open [Bounded reporter evaluator](demo/evaluate.html) directly from disk or through the local server (`http://127.0.0.1:8000/demo/evaluate.html`):

- **12 published ProteinGym v1.3 models + 1 leakage-checked local baseline** (`PoET`, `S3F-MSA`, `RSALOR`, `MSA Transformer`, `TranceptEVE L`, `EVmutation`, `ESM-IF1`, `ESM3`, `SaProt (650M)`, `ProSST (K=4096)`, `ESM-1v`, `ESM-C (600M)`, and 5-fold position-grouped `Pair mean`) evaluated side by side on separate approved single-substitution archives (`avGFP`, `n = 1,084`; `cgreGFP`, `n = 1,169`).
- **Dual-metric regime & shortlist audit:** Exposes both the 0.14–0.21 Spearman drop from all-variant leaderboards to single substitutions and sharp rank-vs.-shortlist conflicts (e.g., on `avGFP`, `PoET` leads Spearman at `0.5692` while `ESM3` leads Top-20 bright hits at `10/20`, and `ProSST (K=4096)` hits only `2/20` despite `0.4963` Spearman).
- **Coverage, missing models & flat-score tie collapse:** Logs exact SHA-256 provenance, documents the 2 leaderboard models absent from the ProteinGym v1.3 score ZIP (`AIDO Protein-RAG (16B)` and `Protriever`), and flags flat-score ties straddling Top-K cutoffs (including `ESM-C (600M)` 96.2% tied and `EVmutation`'s 93-way tie at `879.97158` on `cgreGFP`).
- **Held-out comparison of combined scores.** The [audit](results/gfp_combiner_audit.json) records six position partitions with five test folds each. None of the ten method-by-assay comparisons met its Top-20 rule. The course study below counts 30 complete partitions and uses a budget of 25.
- **Offline report export:** Preview and download a self-contained print-ready `.html` evaluation report or structured `.json` audit bundle with zero external dependencies.

See the [published landscape research note](docs/research/2026-12-14-gfp-published-landscape.md) and [bounded evaluation architecture decision](docs/decisions/bounded-reporter-evaluation.md). Verify the offline evaluator data bundle with `python scripts/build_evaluator_data.py --check`.

## Preserved CENG461 course package (first worked example)

CENG461 Bioinformatics · Fall 2026 · Group 16

The course study compares two metrics on the same held-out GFP positions. The core data and deck use [`16c2399`](https://github.com/yusufduman78/mutantpilot/tree/16c23996352ad5e2e25380f96d51c0c5e7b55750). The [report PDF](docs/course-report.pdf) and [presenter brief](docs/metric-brief.pdf) distinguish this study from the evaluator and catalog in [`d135f97`](https://github.com/yusufduman78/mutantpilot/tree/d135f97c5ca8085ac0a9d20d80cdc8681f5c6c3d).

- [Course report](docs/course-report.md) — full methods, two-assay comparison, archived sensitivity summary, limitations, team contributions, and reproduction commands.
- [Editable PowerPoint deck (.pptx)](docs/MutantPilot-CENG461-Presentation.pptx) · [Exported slides (.pdf)](docs/MutantPilot-CENG461-Presentation.pdf) — 12-slide presentation with native tables, embedded figures, live UI recordings, and speaker notes ([slide outline](docs/course-presentation-outline.md) · [deck generator](scripts/build_course_presentation.py)).
- [Rehearsal and verification guide](docs/course-rehearsal.md) — one-command demo launch, four-step presenter route, expected scenario outputs, offline fallback handouts, and Q&A bank.
- [Archived sensitivity note](docs/research/gfp-archived-sensitivity.md) — repeat medians, interquartile ranges, and ranges across 30 splits and 50 training-subset draws.
- [Metric direction-conflicts note](docs/research/2026-12-13-metric-direction-conflicts.md) — joint vs. marginal direction counts across 30 repeated position splits ([#55](https://github.com/yusufduman78/mutantpilot/issues/55) · [PR #59](https://github.com/yusufduman78/mutantpilot/pull/59)).
- [Accepted GFP assay scope](docs/decisions/gfp-reporter-assay.md) — data provenance, checksums, and scope boundary relative to unmerged prototype [PR #8](https://github.com/yusufduman78/mutantpilot/pull/8).

## Key research results

On avGFP, adding an adjustment based on published ESM-1v scores raised rank correlation in 29 of 30 repeat partitions. In 18 of those 29, recovery among the first 25 fell. On cgreGFP, each measure rose in 22 of 30 partitions, with 17 gains in common. Each repeat reuses the same records within its assay. [Read the paired counts and effect sizes](docs/course-report.md#overall-ranking-and-fixed-budget-recovery).

## Workspace & classroom walkthrough

From the repository root, launch the offline workspace using only the Python standard library:

- **macOS or Linux:** `python3 scripts/launch_workspace.py`
- **Windows:** `py -3 scripts/launch_workspace.py`

Open [the local workspace](http://127.0.0.1:8000/demo/workspace.html) or go straight to [the bounded model evaluator](http://127.0.0.1:8000/demo/evaluate.html) (add `--check` to verify all bundled files before presenting). Keep the classroom walkthrough in the same browser tab to retain active session state; saved studies also guard against stale-tab overwrites via revision checks and **Save as copy** ([PR #52](https://github.com/yusufduman78/mutantpilot/pull/52)). New readers can start with the optional six-step [guided introduction](demo/tour.html) ([usability checklist](docs/guided-introduction-checklist.md)). [Local setup, checks, and troubleshooting](docs/local-setup.md) · [Workspace guide](demo/README.md) · [Prepared scenarios](demo/scenarios/README.md)

All bundled offline pages also open directly in a local browser: [Bounded evaluator](demo/evaluate.html) · [Workspace](demo/workspace.html) · [Guided introduction](demo/tour.html) · [Dataset explorer](demo/explorer.html) · [History study](demo/history.html) · [Selection replay](demo/index.html) · [Saved studies](demo/library.html) · [Model benchmarks](demo/benchmark.html) (with the **Do the two metrics agree?** conflict panels, [PR #59](https://github.com/yusufduman78/mutantpilot/pull/59)) · [Model disagreements](demo/disagreement.html). Save studies as JSON to resume later or click **Export offline report** / **Export HTML report** for a standalone offline handout.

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
