# Published benchmark audit: acceptance checklist

Scope: review the existing, frozen summary catalog for [issue #67](https://github.com/yusufduman78/mutantpilot/issues/67). This signs off the summary view only, not the issue’s still-open record-level requirements.

## Offline inspection

- [ ] Open [the audit](../demo/audit.html) from the full checkout in current Chromium. If Web Crypto is unavailable from disk, use the [local launcher](local-setup.md) and open `/demo/audit.html` on its printed loopback address. The audit and its guide work without internet, credentials or model inference. The upstream paper and metric-table links are references, not offline dependencies.
- [ ] Open [T3 / coverage](../demo/audit.html#T3/coverage). The heading and guide cite **Yeast Hsp82 [T3]**; 4 of 5 displayed model columns have both values, and 2 of the 6 comparable pairs reverse. Missing cells read **Unreported**, never zero.
- [ ] Open [T4 / ties](../demo/audit.html#T4/ties) and reload. The study and question persist and the tie count is 1. Switch to another study: the default question and that study’s citation replace the prior selection. Try `#T99/coverage`: the UI should show an error, not silently substitute another study.
- [ ] Check that each of the four studies has its own ID, readout, source link and counts; no combined cohort, score or cross-study comparison appears. [T1 / limits](../demo/audit.html#T1/limits) should distinguish mixed-substitution GFP summaries from the separate single-substitution reporter evaluator.

## Frozen evidence and sign-off

- [ ] Open the local [source extract](../results/benchmark_extract.csv) and [audit JSON](../results/benchmark_catalog.json). Check the pinned upstream revision and source URLs/digests against the [research note](research/2026-12-14-benchmark-audit-landscape.md). From the repository root, run `python3 -B scripts/build_benchmark_catalog.py --check`; it should verify the existing outputs without downloading or overwriting files. If verification fails, stop and restore matching reviewed files; do not update the digest just to make the check pass.
- [ ] Record the checkout revision, browser, whether disk or loopback was used, and any failing link or check. Report only what the published cells show within one study: counts of complete model columns, reversals and ties at published precision. Archive size does not establish per-record coverage or overlap. Top-decile recall is not fixed-budget recovery. Do not infer per-record outcomes, significance or generalization from these summaries.
