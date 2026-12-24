# GFP fluorescence as the course benchmark

6 December 2026 | Accepted

Related issue [#3](https://github.com/yusufduman78/mutantpilot/issues/3)

## Context and options

We need a measured endpoint, a versioned data source, and variant identifiers shared by the assay and published predictions. The Sarkisyan avGFP assay provides a continuous fluorescence-derived score and complete ESM-1v coverage for its measured single substitutions. The Somermeyer cgreGFP assay provides a separate reporter and a separate score scale. An avGFP-only analysis gives the team one primary benchmark. Adding a separate cgreGFP comparison checks how dependent the findings are on one reporter assay. [Assay discussion](https://github.com/yusufduman78/mutantpilot/issues/3#issuecomment-7378913771)

## Decision and rationale

Use Sarkisyan avGFP as the primary benchmark. On previously measured avGFP single substitutions, evaluate how well simple training means and published ESM-1v scores reproduce fluorescence rank and recover bright records at a fixed budget when whole positions are held out. Fit and evaluate cgreGFP independently as a secondary assay check. The baseline and two-assay comparison were reviewed and merged in [PR #9](https://github.com/yusufduman78/mutantpilot/pull/9) and [PR #15](https://github.com/yusufduman78/mutantpilot/pull/15).

| Assay | Measurement source and readout | Eligible matched records |
| --- | --- | ---: |
| avGFP | ProteinGym v0.1 at `4a4a77bf368cf1eb71e8d6d2c2c87bb466afa525`; curated `DMS_score` derived from the archived log-brightness measurements | 1,084 of 1,084 |
| cgreGFP | Pinned cgreGFP single-substitution member of the ProteinNPT release; curated `DMS_score` for the published fluorescence assay; ESM-1v from ProteinGym v1.1 | 1,169 of 1,169 |

The avGFP original data deposit lists CC BY 4.0, and the pinned public ProteinGym dataset metadata lists MIT. Both benchmark joins use the curated `mutant` identifier. [Original avGFP data](https://figshare.com/articles/dataset/Local_fitness_landscape_of_the_green_fluorescent_protein/3102154) [Pinned release metadata](https://huggingface.co/api/datasets/OATML-Markslab/ProteinGym_v0.1/revision/4a4a77b) [cgreGFP study](https://doi.org/10.7554/eLife.75842) [cgreGFP data provenance](../research/2026-12-03-cgregfp-second-assay.md)

## Consequences

The course report and browser replay use previously measured single substitutions. Each assay keeps its own measurement scale, and models that use fluorescence observations fit only on the training positions of that assay. The findings describe held-out positions and retrospective selection within the measured panels. Revisit the scope if the team changes assays, evaluates multi-substitution measurements, or needs to establish performance on an independent reporter. [Course report](../../report/mutantpilot-report.md)
