# Run MutantPilot locally

Get a complete checkout and keep the bundled `demo/` directory intact. The browser workspace uses local HTML and JavaScript. It works without a package installation. The launcher uses the Python standard library.

## Launch the workspace

Use Python 3.13 for the repository's supported environment. The launcher also accepts Python 3.9 locally. Use a recent Chrome, Firefox, Edge or Safari browser. Node.js 24 is used in CI for JavaScript tests and is optional for the demonstration.

From the checkout root, use the command for your platform.

| Platform | Launch |
| --- | --- |
| macOS or Linux | `python3 scripts/launch_workspace.py` |
| Windows | `py -3 scripts/launch_workspace.py` |

Open the address printed in the terminal. The default [loopback address](http://127.0.0.1:8000/) redirects to [Workspace](../demo/workspace.html). You can also open `demo/workspace.html` directly from disk. Use the launcher for consistent browser storage across pages.

Press Ctrl+C to stop the server. If the default port is already in use, add `--port 0` to select a free port or `--port 8001` to select a particular one. If the command is unavailable, install Python 3.13 and confirm `python3 --version` or `py -3 --version` before retrying. From outside the checkout, pass the full path to the script in quotes if it contains spaces.

Add `--check` to see the launcher version, checkout revision, Python version, entry page and bundled-file status. If it reports missing assets, restore the files from the same revision and run the check again.

Use the same browser profile and local address when working with browser-stored state. Browsers associate local storage with the origin, including the port. The launcher serves the bundled assets read-only and can be restarted without deleting saved study JSON downloads or browser storage. Export studies before moving to another browser profile.

## Present the seven workspace views

1. Start at **Workspace** and open [Dataset explorer](../demo/explorer.html) to check coverage. It displays historical outcomes, so do this before projecting if the class will predict the results.
2. Return to **Workspace** and choose **Fold 1 · 10 selections**. [History study](../demo/history.html) loads both histories. Compare the lists, choose **Reveal measurements**, then repeat with **Fold 2 · 25 selections**. [Scenario files and expected values](../demo/scenarios/README.md)
3. Build a shortlist in [Selection replay](../demo/index.html) and choose **Save named study**. Open [Saved studies](../demo/library.html) to reopen, copy or compare records. **Reference benchmark** links to the five-fold chart in Selection replay.
4. Use [Model benchmarks](../demo/benchmark.html) to compare the two assays. In [Model disagreements](../demo/disagreement.html), choose **Compare fold 2 shortlists** to inspect individual records.

Use **Save study** in Selection replay or **Export JSON** in the library to keep an editable backup. Restore it with **Import study JSON** in Saved studies. **Export HTML report** produces a read-only file that opens offline on its own. A sealed report omits held-out measurements and single-fold outcomes. Reveal and export again to include them. Library exports use the last saved state. [Detailed walkthrough](../demo/README.md)

## Verify the checkout

Run these commands from the repository root with Python 3.13 and Node.js 24 available. For the first browser run, follow the [Chromium installation steps](../tests/browser/README.md). The workspace and the verification commands use bundled data.

```sh
python -m unittest discover -s tests -v
node --test tests/test_avgfp_study.cjs tests/test_disagreement.cjs tests/test_metric_conflict.cjs
npm --prefix tests/browser test
python scripts/launch_workspace.py --check
```

If your Python command is `python3` or `py -3`, substitute it for `python`. The launcher check validates the workspace pages, scripts, styles, scenario files, linked sources and standalone report template.

## Optional research and standalone runner

For the sequence-feature experiments, use Python 3.13 and install the pinned research dependencies in a virtual environment. Installation requires access to the packages or a local wheel cache.

```sh
python3 -m venv .venv
```

On Windows, create the environment with `py -3.13 -m venv .venv`. On macOS and Linux, install the dependencies with `.venv/bin/python -m pip install -r requirements-research.txt`. On Windows use `.venv\Scripts\python.exe -m pip install -r requirements-research.txt`.

The [standalone runner](../scripts/run_avgfp_study.py) uses the [bundled template](../scripts/templates/avgfp-study.html) to write a separate HTML study from the checked-in archive. With the virtual environment active, run `python scripts/run_avgfp_study.py`. Use **Open a generated Python study** on the workspace home page, or open `avgfp-study.html` directly in a browser. Choose a new filename with `--output` for subsequent runs. The browser workspace exports its own reports without these dependencies.

The archive also supports `python scripts/evaluate_avgfp_budget.py` without the research packages. Some full experiment reproduction commands require prior downloads for offline use. See [research reproduction](../report/mutantpilot-report.md#reproduce-the-results) for the commands and plotting dependencies.
