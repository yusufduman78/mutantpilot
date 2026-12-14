# Published zero-shot landscape on archived fluorescent reporters

Date: 2026-12-14  
Related issues: #68 (Refs #67)

## Product claim and practical utility

**Product claim:** Compare published model predictions against measured fluorescence on approved archived reporter benchmarks, see where models disagree or lose coverage, test whether combining scores helps on held-out splits, and export a clear offline report.

### What a user can do better with MutantPilot than with a notebook or existing benchmark UI

Existing public resources each solve one slice of the workflow, leaving a practical gap when someone needs to inspect and compare published models on a concrete reporter dataset before deciding what to trust:

| Existing resource | Primary source | What it already does well | What remains hard without MutantPilot |
| --- | --- | --- | --- |
| **ProteinGym web UI & GitHub benchmark** | Notin et al., *NeurIPS* 2023 ([ProteinGym](https://proteingym.org/), [GitHub](https://github.com/OATML-Markslab/ProteinGym)) | Aggregates leaderboard Spearman, Top-10% Recall, NDCG, AUC, and MCC across 217 DMS substitution assays and 97 models. | Reports summary metrics over **all variants combined** (on GFP assays, 95–98% are multi-mutants), hides flat-score tie collapse at Top-K cutoffs, does not let a user inspect variant-level model disagreements or shortlist overlaps on single substitutions, and does not run held-out combiner checks. |
| **MaveDB** | Esposito et al., *Genome Biol.* 2019; Rubin et al., *Genome Biol.* 2025 ([10.1186/s13059-025-03476-y](https://doi.org/10.1186/s13059-025-03476-y)) | Curated community repository of >7M experimental variant effect measurements with standardized score sets and metadata. | Stores experimental assays rather than cross-paradigm zero-shot model comparisons, Top-K shortlist audits, or held-out score combination tests. |
| **FLIP** | Dallago et al., *NeurIPS Datasets & Benchmarks* 2021 ([FLIP](https://github.com/J-SNACKKB/FLIP)) | Standardized supervised train/test splits for fitness landscape inference (including an avGFP split). | Focuses on supervised fine-tuning splits rather than side-by-side auditing of modern zero-shot models (PoET, S3F-MSA, RSALOR, ESM3, SaProt, ProSST, ESM-C), tie-collapse diagnostics, or interactive offline reporting. |
| **Ad-hoc notebook** | Custom user scripts | Flexible one-off exploration. | Requires downloading multi-GB ProteinGym archives (1.91 GB in v1.3), filtering singles vs. multiples cleanly, handling ties identically across Spearman and fixed-budget Top-K cutoffs, avoiding position leakage when testing score combinations, and manually assembling shareable summaries. |

MutantPilot fills this exact gap in an **offline, deterministic, safety-bounded evaluator** restricted to approved archived non-pathogenic fluorescent reporter benchmarks (`avGFP` and `cgreGFP`, never pooled across assays): one workspace compares 12 cross-paradigm published zero-shot models plus the leakage-checked `Pair mean` local baseline on the exact same single-substitution records, flags tie collapse and shortlist divergence, audits held-out score combiners against a predeclared gate, and exports an offline report.

## Question and sources

**Question:** Which non-pathogenic fluorescent reporter benchmarks and published per-variant zero-shot predictions are verifiable in current public archives, what is the exact state of the art by assay, variant regime, and metric, where do models disagree or collapse into ties, and does combining published models beat the strongest single model on strictly position-grouped held-out splits?

### Verified primary data archives

All raw score files were inspected directly from Harvard Medical School's Marks Lab ProteinGym v1.3 release (`https://marks.hms.harvard.edu/proteingym/ProteinGym_v1.3/`) via HTTP Range requests and verified by SHA-256 (`scripts/build_evaluator_data.py`):

- **ProteinGym v1.3 manifest** (`OATML-Markslab/ProteinGym` `reference_files/DMS_substitutions.csv`, 217 DMS substitution assays total).
- **ProteinGym v1.3 zero-shot substitution scores** (`zero_shot_substitutions_scores.zip`, 1,911,045,703 bytes, consolidated into one CSV per DMS assay):
  - `GFP_AEQVI_Sarkisyan_2016.csv` (`avGFP`): byte range `253686227-295193933`, uncompressed 100,611,316 bytes, SHA-256 `112f862df40720855e1d6df902b0797f14b52e1ca97192fc441ccbd3b8bc80b9`. 51,714 total variants; **1,084 single substitutions across 233 positions** (`DMS_score` log-fluorescence 1.2989–4.1136, median 3.6493; `DMS_score_bin` singles: 993 functional / 91 non-functional; top-10% bright cutoff = 3.7557, 109 bright variants). Verified bit-aligned against tracked `results/gfp_rank_plot_inputs.csv` (max `DMS_score` difference `4.44e-16`; max `ESM1v_ensemble` difference `0.00e+00`).
  - `D7PM05_CLYGR_Somermeyer_2022.csv` (`cgreGFP`): byte range `183998550-203430048`, uncompressed 47,785,791 bytes, SHA-256 `ea5747bb7d85f97e18619ecd573adc8e37fc7c849f482664a9bb0091beb403bc`. 24,515 total variants; **1,169 single substitutions across 234 positions** (`DMS_score` linear fluorescence intensity 590.0–37,082.8, median 26,889.9; `DMS_score_bin` singles: 903 functional / 266 non-functional; top-10% bright cutoff = 31,402.35, 117 bright variants). Verified bit-aligned against `scripts/reproduce_cgregfp_comparison.py` (max `DMS_score` and `ESM1v_ensemble` difference `0.00e+00`).
- **ProteinGym GitHub leaderboard CSVs** (`OATML-Markslab/ProteinGym` `benchmarks/DMS_zero_shot/substitutions/{Spearman,Top_recall,NDCG}/DMS_substitutions_*_DMS_level.csv`).

### Fluorescent reporter coverage in ProteinGym v1.3

Inspecting all 217 assays in `DMS_substitutions.csv` and `DMS_ProteinGym_substitutions.zip` (43,021,128 bytes) confirms **five** non-pathogenic fluorescent reporter datasets in ProteinGym v1.3:

| Short name | ProteinGym `DMS_id` | Organism | Total variants | Single substitutions | Positions | Workspace status |
| --- | --- | --- | ---: | ---: | ---: | --- |
| **avGFP** | `GFP_AEQVI_Sarkisyan_2016` | *Aequorea victoria* | 51,714 | 1,084 | 233 | Included (approved archived reporter) |
| **cgreGFP** | `D7PM05_CLYGR_Somermeyer_2022` | *Clytia gregaria* | 24,515 | 1,169 | 234 | Included (approved archived reporter) |
| **amacGFP** | `Q8WTC7_9CNID_Somermeyer_2022` | *Aequorea macrodactyla* | 33,510 | 1,201 | 234 | Verified in v1.3; deferred to future expansion (#67) |
| **ppluGFP2** | `Q6WV12_9MAXI_Somermeyer_2022` | *Pontellina plumata* | 31,401 | 1,141 | 220 | Verified in v1.3; deferred to future expansion (#67) |
| **CreiLOV** | `PHOT_CHLRE_Chen_2023` | *Chlamydomonas reinhardtii* | 167,529 | 2,122 | 118 | Verified in v1.3 (flavin-binding LOV); deferred (#67) |

Both `avGFP` and `cgreGFP` carry ProteinGym `MSA_Neff_L_category = Low` (shallow natural multiple sequence alignment depth), making them an informative stress test of sequence-only vs. evolutionary and structural priors. Because `avGFP` reports log-fluorescence (1.30–4.11) and `cgreGFP` reports linear fluorescence intensity (590–37,083) on distinct wild-type backbones, **the two assays are never pooled**.

### Primary citations for datasets and curated models

- **avGFP dataset:** Sarkisyan, K. S. et al. *Local fitness landscape of the green fluorescent protein.* Nature 533, 397–401 (2016). [doi:10.1038/nature17995](https://doi.org/10.1038/nature17995)
- **cgreGFP (and amacGFP / ppluGFP2) dataset:** Gonzalez Somermeyer, L. et al. *Heterogeneity of the GFP fitness landscape and data-driven protein design.* eLife 11, e75842 (2022). [doi:10.7554/eLife.75842](https://doi.org/10.7554/eLife.75842)
- **ProteinGym benchmark:** Notin, P. et al. *ProteinGym: Large-Scale Benchmarks for Protein Fitness Prediction and Design.* NeurIPS Datasets & Benchmarks (2023). [proteingym.org](https://proteingym.org/)
- **PoET (200M):** Truong Jr., T. & Bepler, T. *PoET: A generative model of protein families as sequences-of-sequences.* NeurIPS (2023).
- **S3F-MSA:** Zhang, Z. et al. *Multi-Scale Representation Learning for Protein Fitness Prediction.* NeurIPS (2024).
- **RSALOR:** Tsishyn, M., Hermans, P., Rooman, M. & Pucci, F. *Residue conservation and solvent accessibility are (almost) all you need for predicting mutational effects in proteins.* Bioinformatics 41(6), btaf322 (2025). [doi:10.1093/bioinformatics/btaf322](https://doi.org/10.1093/bioinformatics/btaf322)
- **MSA Transformer:** Rao, R. et al. *MSA Transformer.* ICML (2021).
- **TranceptEVE L:** Notin, P. et al. *TranceptEVE: Combining family-specific and family-agnostic models of protein sequences for improved fitness prediction.* NeurIPS LMRL Workshop (2022). [doi:10.1101/2022.12.07.519495](https://doi.org/10.1101/2022.12.07.519495)
- **EVmutation:** Hopf, T. A. et al. *Mutation effects predicted from sequence co-variation.* Nature Biotechnology 35, 128–135 (2017). [doi:10.1038/nbt.3769](https://doi.org/10.1038/nbt.3769)
- **ESM-IF1:** Hsu, C. et al. *Learning inverse folding from millions of predicted structures.* ICML (2022).
- **ESM3 open (1.4B):** Hayes, T. et al. *Simulating 500 million years of evolution with a language model.* Science 387, 850–858 (2025). [doi:10.1126/science.ads0018](https://doi.org/10.1126/science.ads0018)
- **SaProt (650M):** Su, J. et al. *SaProt: Protein Language Modeling with Structure-aware Vocabulary.* ICLR (2024).
- **ProSST (K=4096):** Li, M. et al. *ProSST: Protein Language Modeling with Quantized Structure and Disentangled Attention.* NeurIPS (2024).
- **ESM-1v (ensemble):** Meier, J. et al. *Language models enable zero-shot prediction of the effects of mutations on protein function.* NeurIPS (2021).
- **ESM-C (600M):** EvolutionaryScale Team. *ESM Cambrian: Revealing the mysteries of proteins with unsupervised learning.* Technical Report (2024). [evolutionaryscale.ai/blog/esm-cambrian](https://www.evolutionaryscale.ai/blog/esm-cambrian)

## Method and findings

### 1. Archive completeness and leaderboard vs. downloadable score gaps

- The ProteinGym GitHub leaderboard lists **97 models** (`DMS_substitutions_Spearman_DMS_level.csv`; 96 non-missing on `avGFP`, 97 on `cgreGFP`).
- `ProteinGym_v1.3/zero_shot_substitutions_scores.zip` ships **95 model columns** for both `avGFP` and `cgreGFP`, with **100% non-missing coverage** across all 1,084 `avGFP` and 1,169 `cgreGFP` single substitutions.
- **Two leaderboard models are absent from the v1.3 score archive** and therefore cannot be audited per variant from the official v1.3 ZIP:
  1. `AIDO Protein-RAG (16B)` (leaderboard all-variant Spearman: `0.696` on `avGFP`, `0.664` on `cgreGFP`).
  2. `Protriever` (leaderboard all-variant Spearman: missing/NaN on `avGFP`, `0.674` on `cgreGFP`).

Rather than dumping all 95 columns (which include many near-duplicate checkpoints of ProSST, ProtSSN, RITA, ProGen2/3, and ESM-2), MutantPilot curates **12 published models** spanning 7 distinct modeling paradigms (homolog-conditioned autoregressive, structure+MSA hybrids, MSA masked pLM, autoregressive+MSA hybrid, Potts evolutionary coupling, structure-only/structure-aware pLMs, and sequence-only masked pLMs) plus the leakage-checked 5-fold position-grouped **`Pair mean`** local baseline (`results/gfp_published_panel_summary.csv`).

### 2. State of the art by assay, variant regime, and metric

Bright-hit recovery on single substitutions uses MutantPilot's predeclared **top-10% measured fluorescence threshold** per assay (`bright_count = ceil(N * 0.10)` = 109 bright variants on `avGFP`, random expected Top-20 = `2.0111`; 117 bright variants on `cgreGFP`, random expected Top-20 = `2.0017`) with exact fractional uniform tie-breaking at cutoff (`evaluate_avgfp_budget.top_weights`). (For reference, ProteinGym's binary `DMS_score_bin` marks 91.6% of `avGFP` singles and 77.2% of `cgreGFP` singles as `1`, measuring survival above dead fluorescence rather than top-decile brightness.)

#### `avGFP` (`GFP_AEQVI_Sarkisyan_2016`: 1,084 singles vs. 51,714 all variants)

| Model | Paradigm | Singles Spearman | All-variant PG Spearman | All-variant PG Top-10% Recall | Singles Top-20 hits (rand 2.01) | Singles Top-50 hits (rand 5.03) | Tied % (max tie) |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| **PoET (200M)** | Homolog autoregressive | **0.5692** | 0.714 | 0.301 | 9.00 | 15.00 | 0.2% (2) |
| **S3F-MSA** | Structure + surface + MSA | 0.5616 | 0.735 | **0.325** | 5.00 | 10.00 | 0.0% (1) |
| **RSALOR** | Structure RSA + MSA | 0.5324 | **0.737** | 0.319 | 4.00 | 10.00 | 62.4% (12) |
| **TranceptEVE L** | Autoregressive + EVE MSA | 0.5207 | 0.706 | 0.304 | 4.00 | 8.00 | 0.0% (1) |
| **ESM-IF1** | Structure inverse folding | 0.5127 | 0.713 | 0.308 | 5.00 | 14.00 | 0.0% (1) |
| **ESM3 open (1.4B)** | Multimodal seq + struct | 0.5070 | 0.697 | 0.307 | **10.00** | 13.00 | 23.2% (4) |
| **ProSST (K=4096)** | Structure-quantized pLM | 0.4963 | 0.710 | 0.266 | 2.00 | 8.00 | 0.0% (1) |
| **SaProt (650M)** | Structure-aware 3Di pLM | 0.4594 | 0.623 | 0.262 | 9.00 | **16.00** | 0.0% (1) |
| **MSA Transformer** | MSA masked pLM | 0.4560 | 0.661 | 0.298 | 8.00 | **16.00** | 0.0% (1) |
| **EVmutation** | Potts MSA coupling | 0.4519 | 0.644 | 0.275 | 5.00 | 13.00 | 61.0% (6) |
| **Pair mean (5-fold CV)** | Local assay baseline | 0.2191 | n/a | n/a | 4.00 | 7.00 | 80.3% (7) |
| **ESM-C (600M)** | Sequence-only masked pLM | 0.0574 | 0.130 | 0.089 | 2.00 | 5.22 | **96.2% (90)** |
| **ESM-1v (ensemble)** | Sequence-only masked pLM | 0.0466 | 0.103 | 0.086 | 3.00 | 4.00 | 0.0% (1) |

#### `cgreGFP` (`D7PM05_CLYGR_Somermeyer_2022`: 1,169 singles vs. 24,515 all variants)

| Model | Paradigm | Singles Spearman | All-variant PG Spearman | All-variant PG Top-10% Recall | Singles Top-20 hits (rand 2.00) | Singles Top-50 hits (rand 5.00) | Tied % (max tie) |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| **PoET (200M)** | Homolog autoregressive | **0.6348** | **0.687** | **0.415** | 8.00 | **18.00** | 0.5% (2) |
| **RSALOR** | Structure RSA + MSA | 0.6138 | 0.686 | 0.351 | 5.00 | 15.00 | 69.3% (32) |
| **MSA Transformer** | MSA masked pLM | 0.5939 | 0.657 | 0.381 | **10.00** | 17.00 | 0.0% (1) |
| **S3F-MSA** | Structure + surface + MSA | 0.5414 | 0.584 | 0.324 | 7.00 | 17.00 | 0.0% (1) |
| **TranceptEVE L** | Autoregressive + EVE MSA | 0.5262 | 0.618 | 0.330 | 8.00 | 16.00 | 0.0% (1) |
| **EVmutation** | Potts MSA coupling | 0.5114 | 0.625 | 0.361 | 5.74 | 11.55 | 22.2% (**93**) |
| **ProSST (K=4096)** | Structure-quantized pLM | 0.4997 | 0.631 | 0.317 | 4.00 | 10.00 | 0.0% (1) |
| **ESM-IF1** | Structure inverse folding | 0.4362 | 0.505 | 0.305 | 6.00 | 14.00 | 0.2% (2) |
| **ESM3 open (1.4B)** | Multimodal seq + struct | 0.4310 | 0.477 | 0.298 | 5.00 | **18.00** | 24.4% (5) |
| **Pair mean (5-fold CV)** | Local assay baseline | 0.3918 | n/a | n/a | 2.00 | 7.00 | 80.1% (6) |
| **SaProt (650M)** | Structure-aware 3Di pLM | 0.2763 | 0.345 | 0.198 | 1.00 | 13.00 | 0.0% (1) |
| **ESM-1v (ensemble)** | Sequence-only masked pLM | -0.0037 | 0.064 | 0.100 | 1.00 | 10.00 | 0.0% (1) |
| **ESM-C (600M)** | Sequence-only masked pLM | -0.0115 | 0.054 | 0.106 | 0.00 | 4.00 | **96.2% (98)** |

### 3. Key empirical findings that leaderboard tables hide

1. **All-variant leaderboard scores overstate single-substitution accuracy and shift model order.** On `avGFP`, `RSALOR` leads the all-variant leaderboard (`0.737`), followed by `S3F-MSA` (`0.735`), `PoET` (`0.714`), `ESM-IF1` (`0.713`), and `ProSST-4096` (`0.710`). On the 1,084 single substitutions alone, every model drops by 0.14–0.21 Spearman points (multi-mutant libraries contain a strong mutational-load gradient that boosts additive zero-shot scores), and `PoET` moves to #1 (`0.5692`) on both `avGFP` and `cgreGFP` (`0.6348`).
2. **Sequence-only masked pLMs collapse to near zero on both GFP single-substitution assays, whereas evolutionary (MSA/homolog) and 3D structure models reach 0.43–0.63.** Both `ESM-1v` (`0.0466` / `-0.0037`) and `ESM-C (600M)` (`0.0574` / `-0.0115`) sit near random and trail even the local position-grouped `Pair mean` baseline (`0.2191` / `0.3918`).
3. **Whole-list Spearman disagrees sharply with fixed-budget Top-20 bright hit recovery.** On `avGFP`, `ESM3` recovers `10/20` bright hits (5.0x random) and `SaProt (650M)` recovers `9/20`, despite mid-pack Spearman (`0.5070` and `0.4594`). Conversely, `ProSST (K=4096)` (`0.4963` Spearman) recovers only `2/20` bright hits (equal to random `2.01`), and `RSALOR` (`0.5324` Spearman) recovers `4/20`.
4. **Cross-assay transfer reversals are severe for structure-only pLMs.** `SaProt (650M)` achieves `9/20` bright hits on `avGFP` (`rho = 0.4594`) but collapses to `1/20` bright hits on `cgreGFP` (`rho = 0.2763`). Shortlist overlap among strong models is modest: `PoET`'s Top-20 shares only `5–6` variants with `S3F-MSA`, `RSALOR`, `MSA Transformer`, and `ESM3` on `avGFP`, and individual variants show >96 percentage-point rank spreads between strong models (e.g., `avGFP` `K85R`: `ESM3` 97.7th percentile vs. `EVmutation` 1.2nd percentile, measured 13.8th percentile; `cgreGFP` `W192G`: `TranceptEVE L` 100.0th vs. `ESM3` 3.4th, measured 16.3rd).
5. **Flat-score tie collapse silently distorts Top-K shortlists in several published models:**
   - **`ESM-C (600M)`** scores in ProteinGym v1.3 are quantized to `0.125` increments, leaving only 90–104 unique values across 1,084–1,169 variants (**96.2% tied**, max tie group 90–98), with tie blocks of 6–24 variants straddling Top-20, Top-50, and Top-100.
   - **`EVmutation` on `cgreGFP`** assigns an identical score (`879.97158`) to **93 variants across 16 unaligned N-/C-terminal and loop positions** (`2..7`, `156..157`, `215..216`, `230..235`), creating a single 93-way tie block that straddles Top-20, Top-50, and Top-100 simultaneously.
   - **`RSALOR`** has **62.4% tied** scores on `avGFP` (max tie 12) and **69.3% tied** on `cgreGFP` (max tie 32, including 9 variants tied at `0.0` across Top-100).
   - **`ESM3`** shows `1/128` (`0.0078125`) grid quantization (`23.2%–24.4%` tied, max tie 4–5).

### 4. Strictly leak-free held-out combiner audit

**Predeclared protocol (`results/gfp_combiner_audit.json`):**
- **Splits:** 30 position-grouped held-out test folds per assay (`6 seeds [42, 100..104] x 5 folds`), strictly zero shared residue positions between train and test.
- **Leak-free fitting:** Model ranking, empirical-CDF rank percentile transforms, z-score mean/SD parameters, convex blend weights (`w in {0.0, 0.1, ..., 1.0}`), and inner `Pair mean` cross-validation predictions are fit **strictly on training positions**.
- **Predeclared acceptance gate:** A combined score receives `PASS (Keep)` on a metric only if: (1) mean held-out gain over the training-selected strongest single published model exceeds `+0.01` Spearman or `+0.5` bright hits, (2) it wins on `>= 70%` of the 30 held-out splits, **and** (3) its mean held-out score exceeds the best oracle single published model on that metric. Otherwise it is marked `FAIL (Do not combine — use strongest single model)`.

#### Held-out combiner verdicts (primary criterion: models selected by training Spearman)

| Assay | Combiner | Spearman (delta / wins / verdict) | Top-20 bright hits (delta / wins / verdict) | Top-50 bright hits (delta / wins / verdict) |
| --- | --- | --- | --- | --- |
| **avGFP** | *Train-selected single (`PoET` 23, `S3F_MSA` 7)* | *0.5532 (oracle PoET 0.5675)* | *5.200 (oracle PoET 5.667)* | *10.167 (oracle S3F_MSA 11.400)* |
| avGFP | Top-2 equal rank average | 0.5989 (`+0.0458`, 30/30, **PASS**) | 5.150 (`-0.050`, 12/30, **FAIL**) | 11.633 (`+1.467`, 24/30, **PASS**) |
| avGFP | Top-2 equal z-score average | 0.6010 (`+0.0478`, 30/30, **PASS**) | 5.033 (`-0.167`, 8/30, **FAIL**) | 11.700 (`+1.533`, 25/30, **PASS**) |
| avGFP | Top-3 equal rank average | **0.6078** (`+0.0546`, 29/30, **PASS**) | 4.800 (`-0.400`, 11/30, **FAIL**) | 10.767 (`+0.600`, 17/30, **FAIL**) |
| avGFP | Top-2 convex grid blend | 0.5996 (`+0.0464`, 30/30, **PASS**) | 5.067 (`-0.133`, 8/30, **FAIL**) | 11.567 (`+1.400`, 24/30, **PASS**) |
| avGFP | Best single + Pair mean | 0.5558 (`+0.0026`, 20/30, **FAIL**) | 5.067 (`-0.133`, 1/30, **FAIL**) | 10.200 (`+0.033`, 4/30, **FAIL**) |
| **cgreGFP** | *Train-selected single (`PoET` 29, `RSALOR` 1)* | *0.6277 (oracle PoET 0.6323)* | *7.167 (oracle PoET 7.167)* | *15.000 (oracle PoET 15.033)* |
| cgreGFP | Top-2 equal rank average | 0.6591 (`+0.0314`, 26/30, **PASS**) | 6.833 (`-0.333`, 7/30, **FAIL**) | 14.378 (`-0.622`, 5/30, **FAIL**) |
| cgreGFP | Top-2 equal z-score average | 0.6576 (`+0.0298`, 25/30, **PASS**) | 6.867 (`-0.300`, 4/30, **FAIL**) | 14.300 (`-0.700`, 7/30, **FAIL**) |
| cgreGFP | Top-3 equal rank average | **0.6616** (`+0.0339`, 30/30, **PASS**) | 7.200 (`+0.033`, 9/30, **FAIL**) | 14.633 (`-0.367`, 9/30, **FAIL**) |
| cgreGFP | Top-2 convex grid blend | 0.6571 (`+0.0294`, 26/30, **PASS**) | 6.967 (`-0.200`, 5/30, **FAIL**) | 14.500 (`-0.500`, 7/30, **FAIL**) |
| cgreGFP | Best single + Pair mean | 0.6403 (`+0.0126`, 24/30, **PASS**) | 7.400 (`+0.233`, 14/30, **FAIL**) | 14.433 (`-0.567`, 5/30, **FAIL**) |

**Bottom line from the combiner audit:**
- **For fixed-budget Top-20 screening, combining FAILS across all 5 combiners on both `avGFP` and `cgreGFP` (0/10 passes), and FAILS across all 5 combiners on `cgreGFP` Top-50 (0/5 passes).** Averaging `PoET` with a second Spearman-ranked model (`S3F-MSA` or tie-heavy `RSALOR`) dilutes top-end bright picks; users screening a small Top-20 shortlist are better off sticking with the strongest single model.
- **For whole-list Spearman ordering, simple equal-weight rank or z-score averaging of the top 2–3 cross-paradigm models genuinely PASSES on both assays** (`+0.030` to `+0.055`, 83–100% fold wins, beating oracle single models). Learned convex weights (`top2_convex_grid`) add **zero** held-out benefit over simple equal weights.
- **Adding the local `Pair mean` baseline to the strongest published model fails on `avGFP` across all metrics** and only modestly passes whole-list Spearman on `cgreGFP` (`+0.0126`) while failing Top-20 and Top-50.
- *Metric-matched sensitivity diagnostic:* Selecting models by training Top-20 hits instead of training Spearman increases single-model selection variance (`train-selected single` drops to `5.083` on `avGFP` and `5.633` on `cgreGFP`), where equal-weight rank averaging (`top2_rank_avg`) recovers `6.400` (`avGFP`, 21/30 wins) and `7.283` (`cgreGFP`, 23/30 wins) while z-score averaging still fails on both assays.

## Follow-up

- Architecture and safety boundary decisions recorded in [bounded-reporter-evaluation.md](../decisions/bounded-reporter-evaluation.md).
- Reproducible data builder and offline verifier implemented in [build_evaluator_data.py](../../scripts/build_evaluator_data.py) and tested in [test_evaluator_data.py](../../tests/test_evaluator_data.py).
- Browser evaluation workspace (`demo/evaluate.html`) consumes `demo/evaluate-data.js` directly with zero backend dependencies.
- Future expansion to `amacGFP`, `ppluGFP2`, and `CreiLOV` remains tracked under Issue #67, preserving the strict non-pooling contract.
