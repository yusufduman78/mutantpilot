# Offline classroom tests in Chromium

Use Node.js 24 and Python 3.13. The launcher tests use `python` on Windows and `python3` elsewhere. Set `PYTHON` to an interpreter path to override this. From the repository root, run the following commands.

```sh
npm ci --prefix tests/browser
npm --prefix tests/browser exec -- playwright install chromium
npm --prefix tests/browser test
```

On Linux, add `--with-deps` after `install` if Chromium's system dependencies are missing. The first two commands need network access for installation. Subsequent runs need only the last command. Downloads, temporary browser profiles and failure artifacts go under the ignored `tests/browser/test-results/` directory.

## What the suite checks

The file-based tests run with Chromium offline. The two launcher tests start `scripts/launch_workspace.py --port 0` and allow browser requests only to the assigned loopback origin.

- **Navigation** checks the header and current page on all seven views. The launcher walkthrough follows the root redirect, visits each header destination and checks the reference chart link. External requests, HTTP errors, console errors and uncaught page errors fail the walkthrough.
- **History study and Selection replay** cover [both presets](../../demo/scenarios/README.md), their CSV equivalents, malformed and wrong-fold uploads, fold changes, sealed and revealed outcomes, and v1 JSON across a browser restart.
- **Saved studies** reopens a named history after restarting Chromium with the same profile. It checks literal title rendering, ordered lists, copy, rename, removal and comparison. One sealed record keeps outcomes hidden until both records are saved after reveal.
- **HTML reports** check both presets. The tests inspect sealed downloads for escaped titles and absent held-out scores, then open revealed downloads directly from disk in fresh offline Chromium. They verify hits, hit rates, overlap, random expectations and zero HTTP or HTTPS requests.
- **Guided introduction** walks all six steps from the workspace, exits early, goes Back, restarts and reloads. It checks keyboard use, a 390 px viewport with reduced motion and the loopback launcher, and confirms that saved studies and session drafts are unchanged afterwards.
- **Explorer and model views** cover filters, distribution tables, both assays, both benchmark metrics and disagreement details. The explorer's source evidence is checked for both assays, including its labels, keyboard access and a copied bundle with mismatched, missing and absent metadata. The suite also checks keyboard use, returning to a sealed study after viewing the archive, and that every view renders at 1280 px with folded sections opened, without horizontal overflow or console errors.

The standalone training and report-preview check also runs in CI. To include it locally, install the pinned packages in `requirements-research.txt` into a Python 3.13 environment and set `MUTANTPILOT_RESEARCH_PYTHON` to that interpreter's path before invoking the suite. The test trains against the checked-in archive, writes to a temporary directory and previews the result offline. It verifies the split, provenance, reveal and overwrite behavior.
