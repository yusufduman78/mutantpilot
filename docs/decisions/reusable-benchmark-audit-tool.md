# Keep published summaries separate from record-level evidence

14 December 2026 · Proposed for team review · [Issue #67](https://github.com/yusufduman78/mutantpilot/issues/67)

## Context and options

The [research note](../research/2026-12-14-benchmark-audit-landscape.md) illustrates metric disagreements outside the reporter studies. The [reporter evaluator](bounded-reporter-evaluation.md) has a narrower contract. Its fixed budgets and single-substitution cohorts cannot be inferred from published study-level metrics.

1. Extend the evaluator in place. This shares navigation but risks implying a common cohort and identical thresholds.
2. Add a separate read-only catalog of published summaries. This preserves the evaluator and makes the evidence boundary explicit at the cost of a second view.
3. Keep static tables in a note. This is easy to maintain but makes missing cells, provenance and individual comparisons harder to check during a presentation.

## Recommendation

Use option 2 for the summary layer. Keep the record-level part of #67 open. No change to the evaluator input contract, models, generated files or scope is required. The team can accept or revise this boundary during PR review.

### Version 1 manifest

- Root fields include schema version, scope, pinned Git revision, SHA-256 of the extract, source URLs with SHA-256 digests, recall percentile and an ordered study list.
- Each study has an immutable archive ID, short ID, citation anchor, paper, readout, record and single counts, a fixed model panel and its own audit. Reserve T1–T4 for the four listed studies.
- A model has a name, dimensionless Spearman coefficient in [−1, 1] and fractional recall in [0, 1]. A blank cell becomes null. Both groups use the inclusive study-specific 90th percentile. No raw readout scales are combined.
- Each audit contains the count of models with both cells, number of unordered model pairs, three mutually exclusive outcome counts and named exceptions. There is no global metric, combined cohort or cross-study comparison in the schema or UI.

### Scope and reproducibility

The builder accepts only the pinned extract of two reporter and two yeast housekeeping study summaries. Exact IDs, model columns, row counts, schema, ranges and hashes are checked before writing. All other entries, including pathogens, toxins, virulence and resistance studies, are out of scope. No arbitrary inputs, sequences, variant-level scores, inferred missing values or new candidate generation are supported.

Use deterministic local outputs by default. Online verification is explicit and checks two pinned summary files. The UI never requests external data automatically. The offline evidence guide reads only verified summary fields. It cites the selected study, supports four fixed questions, and has no free-text input, persistence, code execution interface or external model. Unknown question links and study IDs show an error. The guide cannot supply missing measurements.

A fixed set of questions keeps answers reproducible and reviewable. A hosted generative assistant would require a separate decision about grounding, external access and privacy. The trade-off is that users cannot ask arbitrary follow-up questions.

The guide checks a SHA-256 pin on the parsed catalog serialized with JavaScript JSON.stringify before rendering the report. This guards against accidentally combining assets from different revisions. It cannot authenticate the scripts themselves. The browser needs Web Crypto, available in current Chromium on local files and loopback. Changes to the reviewed catalog require a corresponding pin review.

## Consequences

A published metric may be based on an unknown subset. The intersection in this view concerns model columns only. The study-level source cannot establish record-level coverage, fixed-budget outcomes, or generalization. Treat any such claims as outside this decision. The candidate source versions mentioned in #67 are separate from the specific upstream Git snapshot used here.
