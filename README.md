# MutantPilot

CENG461 Bioinformatics · Fall 2026 · Group 16

MutantPilot is a course project on predicting the effects of protein mutations. The team compares prediction methods against published experimental measurements.

## Research results

The [course report](docs/course-report.md) compares prediction methods on 2,253 published single-substitution measurements from two GFP assays. In avGFP, adding an ESM-1v adjustment improved overall ranking in 29 of 30 repeated position splits, while recovery at 25 selections per fold improved in 11. The report includes the two-assay figure, fold-level results, and reproduction commands.

## Classroom workspace

From the repository root, run `python3 -m http.server 8000 --bind 127.0.0.1` and open [the local workspace](http://127.0.0.1:8000/demo/workspace.html). Start either prepared comparison and use the reference benchmark to see its five-fold context. Keep the journey in the same browser tab to retain the active study.

Open [demo/index.html](demo/index.html) in a local browser to compare methods and training sizes on previously measured avGFP variants. Save a study as JSON and reopen it to recover its shortlist and, once revealed, its result. [Demo instructions](demo/README.md) · [Ready-to-use scenarios](demo/scenarios/README.md)

## Local launch

Run `python3 scripts/launch_workspace.py` on macOS or Linux, or `py -3 scripts/launch_workspace.py` on Windows. Open the localhost address it prints. [Setup, checks and research dependencies](docs/local-setup.md)

## Working on the project

Use an issue to agree on the outcome, make changes on a branch, and open a pull request for one teammate to review. See the [contribution guide](CONTRIBUTING.md) for the full workflow and [agent instructions](AGENTS.md) for AI-assisted work.

Use the [research note template](docs/research/TEMPLATE.md) to document findings and the [technical decision template](docs/decisions/TEMPLATE.md) to record decisions the team agrees on.

## Team

| Team member | Focus |
| --- | --- |
| Yusuf Duman | Data sources, data preparation, and model evaluation |
| Ahmet Emir Coşkun | Variant representations and comparison of prediction methods |
| İshak Bedir Yorgancı | Performance evaluation and result visualization |
