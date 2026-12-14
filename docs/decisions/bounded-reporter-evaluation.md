# Bounded fluorescent-reporter evaluation architecture

Date: 2026-12-14  
Status: Accepted

Related issue: #68 (Refs #67)

## Context and options

MutantPilot's prior course package compared one published zero-shot model (`ESM-1v`) against local amino-acid baselines on `avGFP` and `cgreGFP`. Turning MutantPilot into a practical, reusable evaluation tool requires deciding: (1) which datasets and inputs to allow, (2) how many published models to ship in the offline browser workspace, (3) how to prevent cross-assay pooling and data leakage, and (4) how to judge whether combining published scores actually helps.

### Options considered

1. **Open sequence-upload / novel variant scorer**
   - *Trade-offs:* Would accept arbitrary user sequences and rank unmeasured mutations. Violates MutantPilot's strict safety boundary (no pathogens/toxins, no novel variant design/ranking) and would require a live GPU inference backend.
2. **Full 95-model raw ProteinGym dump pooled across GFP assays**
   - *Trade-offs:* Shipping all 95 ProteinGym v1.3 columns bloats the browser bundle (>4 MB), buries cross-paradigm signal under dozens of near-duplicate model sizes (e.g., 10 ProtSSN variants, 6 ProSST variants, 6 ProGen3 variants), and pooling `avGFP` (log-fluorescence, 1.30–4.11) with `cgreGFP` (linear intensity, 590–37,083) produces scientifically invalid aggregates.
3. **Curated, bounded cross-paradigm panel on separate approved archived fluorescent reporters (chosen)**
   - *Trade-offs:* Limits the workspace to verified, already-characterized, non-pathogenic single-substitution fluorescent reporter benchmarks (`avGFP` and `cgreGFP`), curates 12 representative published zero-shot models from ProteinGym v1.3 plus the leakage-checked `Pair mean` local baseline, enforces strict per-assay separation, and runs a predeclared 30-split position-grouped combiner gate.

## Decision and rationale

We adopt **Option 3** with four hard architectural contracts enforced in code (`scripts/build_evaluator_data.py`) and offline unit tests (`tests/test_evaluator_data.py`):

1. **Safety and scope guardrail:** Only approved, already-characterized, non-pathogenic fluorescent reporter single-substitution assays (`GFP_AEQVI_Sarkisyan_2016` / `avGFP`, 1,084 singles; `D7PM05_CLYGR_Somermeyer_2022` / `cgreGFP`, 1,169 singles) are loaded. Arbitrary sequence uploads, pathogen/toxin benchmarks, and unmeasured variant ranking/design are explicitly out of scope. Additional verified ProteinGym v1.3 fluorescent reporters (`amacGFP`, `ppluGFP2`, `CreiLOV`) are documented for future expansion under Issue #67.
2. **Strict non-pooling contract:** `avGFP` and `cgreGFP` remain completely separate in `results/gfp_published_panel_summary.csv`, `results/gfp_combiner_audit.json`, `demo/evaluate-data.js`, and the UI. Neither script nor UI computes a pooled cross-assay Spearman, hit total, or merged variant table because the assays have different organisms, backbones, fluorescence scales, and top-decile cutoffs.
3. **Curated 12+1 cross-paradigm panel with SHA-256 provenance:** Every published prediction is extracted directly from pinned HTTP Range intervals of `ProteinGym_v1.3/zero_shot_substitutions_scores.zip` verified by SHA-256 (`112f862d...` for `avGFP`, `ea5747bb...` for `cgreGFP`). The 12 published models (`PoET`, `S3F_MSA`, `RSALOR`, `MSA_Transformer_ensemble`, `TranceptEVE_L`, `EVmutation`, `ESM-IF1`, `ESM3`, `SaProt_650M_AF2`, `ProSST-4096`, `ESM1v_ensemble`, `ESMC-600M`) span all 7 major modeling paradigms and surface real failure modes (sequence-only collapse, cross-assay reversal, metric conflict, and 22–96% flat-score tie collapse), alongside the 5-fold position-grouped `Pair mean` local baseline. Two leaderboard-only models absent from the v1.3 ZIP (`AIDO Protein-RAG (16B)` and `Protriever`) are explicitly logged as unavailable rather than silently omitted.
4. **Predeclared leak-free held-out combiner gate:** Combining scores is tested on 30 position-grouped held-out splits (`6 seeds x 5 folds`, zero shared residue positions between train and test), with all model selection, rank/z-score scaling, grid weights, and inner `Pair mean` CV fit strictly inside each training fold. A combiner passes (`Keep`) only if it gains `> +0.01` Spearman (or `> +0.5` bright hits), wins on `>= 70%` of the 30 splits, **and** beats the best oracle single model on that metric; otherwise it fails (`Do not combine — use strongest single model`). Evidence in [2026-12-14-gfp-published-landscape.md](../research/2026-12-14-gfp-published-landscape.md) shows this gate cleanly separates genuine gains (equal-weight rank/z-score blends on whole-list Spearman) from regressions (0/10 passes on Top-20 bright hit recovery across both assays).

## Consequences

- **Offline reproducibility and fast CI:** `python scripts/build_evaluator_data.py --check` verifies all provenance metadata, non-pooling invariants, `avGFP` alignment with `results/gfp_rank_plot_inputs.csv`, summary metrics, and all 30 combiner splits completely offline with zero network calls; `--refresh` re-verifies pinned ProteinGym v1.3 archives via HTTP Range requests.
- **No breakage to existing course deliverables:** All existing course reports, presentation artifacts, `results/*.csv` files, and existing 91 Python tests remain untouched and green.
- **Bundle size and precision:** Keeping full-precision floats for 13 methods across 2,253 total variants produces a ~626 KB `demo/evaluate-data.js` bundle that avoids artificial rounding ties (notably in `TranceptEVE_L` and `ESM-IF1`) and guarantees bit-exact consistency between Python verification and client-side browser math.
- **Revisit triggers:** Revisit this ADR when adding additional approved non-pathogenic fluorescent reporters (`amacGFP`, `ppluGFP2`, `CreiLOV`) under Issue #67 or when ProteinGym releases a newer consolidated score archive (e.g., v1.4) that includes currently absent leaderboard models.
