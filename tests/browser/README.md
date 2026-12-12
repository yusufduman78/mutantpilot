# Classroom browser smoke tests

From the repository root, use Node.js 24 and run the following commands.

```sh
npm ci --prefix tests/browser
npm --prefix tests/browser exec -- playwright install chromium
npm --prefix tests/browser test
```

On Linux, add `--with-deps` after `install` if Chromium's system dependencies are missing. The first two commands need a network connection. The browser tests open the checked-in demo from disk and run with network access disabled. Downloads and failure artifacts go under the ignored `tests/browser/test-results/` directory.

The suite opens both classroom presets and repeats them using their shipped CSV files. It checks revealed and hidden outcomes, wrong-fold and malformed inputs, fold changes, saved v1 studies across a browser restart, and keyboard navigation at 390 px. The dataset explorer checks cover keyboard navigation, offline filtering and reset, the distribution table, assay changes and the return to a sealed study. The expected results are documented in [the prepared scenarios](../../demo/scenarios/README.md). GitHub Actions runs this suite on Ubuntu alongside the existing Ubuntu and Windows checks.

The suite also checks the shared workspace navigation and uses the keyboard to compare both assays and both metrics in **Model benchmarks**. It checks the displayed results and fails on any attempted HTTP or HTTPS request during that walkthrough. See [issue #31](https://github.com/yusufduman78/mutantpilot/issues/31) for further coverage.
