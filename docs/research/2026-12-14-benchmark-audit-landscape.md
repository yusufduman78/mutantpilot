# Does changing the metric change the comparison?

14 December 2026 · [Issue #67](https://github.com/yusufduman78/mutantpilot/issues/67) · [Offline audit](../../demo/audit.html)

## Question and sources

When two published model columns differ on overall rank correlation, does the same column also have higher top-decile recall? We examine four archive rows separately.

- [ProteinGym](https://github.com/OATML-Markslab/ProteinGym/tree/144fe22b07dfaeec2b366f2346203a9838a55b4c/benchmarks/DMS_zero_shot/substitutions) publishes separate tables per metric. We use two study-level tables from one immutable Git revision. Its [study reference](https://github.com/OATML-Markslab/ProteinGym/blob/144fe22b07dfaeec2b366f2346203a9838a55b4c/reference_files/DMS_substitutions.csv) supplies the study identities, counts, readout descriptions and paper references.
- [MaveDB](https://www.mavedb.org/docs/mavedb/getting-started/key-concepts.html) organizes experimental scores in score sets. A paper may describe several measurements. Preserve the exact assay identifier when citing results.
- [FLIP](https://github.com/J-SNACKKB/FLIP) defines benchmark splits for fitness prediction. A score tied to a split answers a different question from a whole-study summary. We keep these contexts separate.

Only ProteinGym supplies numbers here. The offline page makes two checks visible that otherwise require comparing separate tables or sharing notebook state. It shows exactly which columns have both values, then lists every reversal and tie beside the source cells. A study link reopens that comparison.

## Method and findings

The [extract](../../results/benchmark_extract.csv) preserves five named columns in fixed display order. This small illustrative panel includes missing cells. Its composition limits all counts below. It is neither a representative sample nor a test of statistical significance.

Spearman measures whole-study rank association. [ProteinGym's recall calculation](https://github.com/OATML-Markslab/ProteinGym/blob/144fe22b07dfaeec2b366f2346203a9838a55b4c/proteingym/performance_DMS_benchmarks.py#L70-L76) uses the 90th percentile of each score distribution and includes equality. The denominator is the measured top group. The table reports fractions, so 0.192 means 19.2%. Neither group is constrained to a fixed size.

Count a model only when both cells are present. For m complete models, inspect m × (m − 1) / 2 unordered pairs. Equality on either measure counts once as a tie. Otherwise the pair agrees if the same model has the larger value on both measures. Count the remaining pairs as reversals. Work at published precision.

| Evidence | Study | Archive records | Single substitutions | Complete models | Pairs | Agree | Reverse | Tied |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| [T1](../../demo/audit.html#T1) | [avGFP](https://doi.org/10.1038/nature17995) | 51,714 | 1,084 | 4/5 | 6 | 6 | 0 | 0 |
| [T2](../../demo/audit.html#T2) | [cgreGFP](https://doi.org/10.7554/eLife.75842) | 24,515 | 1,169 | 5/5 | 10 | 10 | 0 | 0 |
| [T3](../../demo/audit.html#T3) | [Yeast Hsp82](https://doi.org/10.1016/j.celrep.2016.03.046) | 4,323 | 4,323 | 4/5 | 6 | 4 | 2 | 0 |
| [T4](../../demo/audit.html#T4) | [Yeast ubiquitin](https://doi.org/10.1016/j.jmb.2013.01.032) | 1,195 | 1,195 | 5/5 | 10 | 6 | 3 | 1 |

At [T3], the first and third displayed rows have Spearman values 0.556 and 0.490, while recall changes direction at 0.192 and 0.199. Protriever is unreported for [T1] and [T3]. At [T4], the first two rows both report 0.192 recall, so their distinct correlations do not yield a reversal. Small differences may be sensitive to rounding.

## Classroom walkthrough

1. Open [T3](../../demo/audit.html#T3) from a local checkout. Read the highlighted rows in the order shown. The two inequalities point in opposite directions.
2. Choose [What is missing?](../../demo/audit.html#T3/coverage). Four models have both cells. Each can be paired with three others. Counting each pair only once leaves six comparisons.
3. Open [Why count ties?](../../demo/audit.html#T4/ties) for the next study. Read the two equal recall cells and check that the pair contributes to the tie count only once.
4. Open [What can’t we tell?](../../demo/audit.html#T1/limits). Ask whether a study-wide percentage gives the result for a fixed number of records. The archive size and the model coverage answer different questions.

The guide uses fixed templates. It reads the current study only, preserves the selected question in the URL and resets to the main finding when a different study is selected. A missing or unknown citation in a supplied question link cannot silently display another study. Opening the page without a fragment starts at [T1].

## Reproduction and limits

Run from the checkout with Python 3.13. The first two commands use only local files. The third downloads only the two public summary tables, verifies both SHA-256 digests and compares the selected cells byte for byte.

```sh
python scripts/build_benchmark_catalog.py --check
python -m unittest discover -s tests -p 'test_benchmark_catalog.py'
python scripts/build_benchmark_catalog.py --verify-source --check
```

Running the builder without flags regenerates the [JSON](../../results/benchmark_catalog.json) and browser bundle from the pinned extract. Source URLs, revision and SHA-256 hashes travel in both outputs. Study labels, single counts and DOIs were transcribed from the reference separately. The remote check covers the metric tables only.

Archive size does not establish how many records any model covered. The summaries cannot verify per-record overlap, fixed-budget recovery, or which individual records changed places. Both GFP summaries include multiple substitutions. Do not use them to validate the single-substitution results from the [reporter evaluator](../../demo/evaluate.html). These are public summaries, independent of any unpublished team runs. See the [proposed decision](../decisions/reusable-benchmark-audit-tool.md) for scope.

### Reviewing citation and provenance changes

For a documentation citation, record the existing study ID and what it supports: published metric values, study metadata, or the primary paper. A paper or metadata reference is not proof of a metric-table value. A documentation-only change leaves all frozen artifacts and pins intact. A changed citation inside the catalog is a frozen-artifact correction even if no value changes.

If a frozen file disagrees with its pin, stop and restore the reviewed revision, or document the mismatch for independent review. Never refresh a pin from failing local bytes just to make a check pass. Review each study separately; do not pool results or infer record-level outcomes from these summaries.

The browser and Python validate the same reviewed compact catalog object. The Python check also compares existing JSON and browser data byte for byte. The audit ZIP check verifies its exact bytes against this checkout; a documentation-only edit can change the ZIP digest without changing the frozen evidence. Record the checkout revision and distinguish offline checks from the online check of the published metric tables. These digests do not sign executable code.
