# Run MutantPilot locally

Get a complete checkout and keep the bundled `demo/` directory intact. The browser workspace uses local HTML and JavaScript. It works without a package installation. The launcher uses the Python standard library.

## Launch the workspace

Use Python 3.13 for the repository's supported environment. The launcher also accepts Python 3.9 locally. Use a recent Chrome, Firefox, Edge or Safari browser. Node.js 24 is used in CI for JavaScript tests and is optional for the demonstration.

From the checkout root, use the command for your platform.

| Platform | Launch |
| --- | --- |
| macOS or Linux | `python3 scripts/launch_workspace.py` |
| Windows | `py -3 scripts/launch_workspace.py` |

Open the address printed in the terminal. The default address is `http://127.0.0.1:8000/`. When the workspace home is in the checkout, the launcher opens it. Earlier checkouts open the selection replay. For direct browser use, open `demo/index.html`.

Press Ctrl+C to stop the server. If the default port is already in use, add `--port 0` to select a free port or `--port 8001` to select a particular one. If the command is unavailable, install Python 3.13 and confirm `python3 --version` or `py -3 --version` before retrying. From outside the checkout, pass the full path to the script in quotes if it contains spaces.

Add `--check` to see the launcher version, checkout revision, Python version, entry page and bundled-file status. If it reports missing assets, restore the files from the same revision and run the check again.

Use the same browser profile and local address when working with browser-stored state. Browsers associate local storage with the origin, including the port. The launcher serves the bundled assets read-only and can be restarted without deleting saved study JSON downloads or browser storage. Export studies before moving to another browser profile.

## Replay the prepared studies

From the selection replay, choose **New study**. Load **Fold 1 · 10 selections**, reveal the measurements and compare the two histories. Repeat with **Fold 2 · 25 selections**. Both scenarios, including their CSVs, are bundled and run without internet access. [Scenario files and expected values](../demo/scenarios/README.md)

## Optional research and tests

For the sequence-feature experiments, use Python 3.13 and install the pinned research dependencies in a virtual environment. Installation requires access to the packages or a local wheel cache.

```sh
python3 -m venv .venv
```

On Windows, create the environment with `py -3.13 -m venv .venv`. On macOS and Linux, install the dependencies with `.venv/bin/python -m pip install -r requirements-research.txt`. On Windows use `.venv\Scripts\python.exe -m pip install -r requirements-research.txt`. Use that environment's interpreter when running the research command. The standalone study runner in [PR #28](https://github.com/yusufduman78/mutantpilot/pull/28) has its own command and template and is available in checkouts that include that change.

The checked-in archive supports `python3 scripts/evaluate_avgfp_budget.py` and `python3 -m unittest discover -s tests -v` without research package installation. Run `node --test tests/test_avgfp_study.cjs` with Node.js 24 for the browser study logic. Some full experiment reproduction commands retrieve archived inputs and require prior downloads for offline use. The report lists those commands and the plotting dependencies. [Research reproduction](course-report.md#reproduce-the-results)
