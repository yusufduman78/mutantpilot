# MutantPilot course report draft

CENG461 Bioinformatics · Fall 2026 · Group 16

Yusuf Duman, Ahmet Emir Coşkun, and İshak Bedir Yorgancı

## Research question

For previously measured GFP variants, can a simple method that uses the original and replacement amino acids predict fluorescence more accurately than an overall training mean? How well does its ranking agree with the experiment compared with published ESM-1v scores?

## Data and method

We used 1,084 previously measured single substitutions at 233 positions in the green fluorescent protein (GFP) from *Aequorea victoria*. We took the fluorescence-derived `DMS_score` from a pinned copy of the Sarkisyan assay and matched the published ESM-1v scores to the measurements by variant ID. All 1,084 variants matched. [Original experiment](https://doi.org/10.1038/nature17995) · [Pinned measurements](https://huggingface.co/datasets/OATML-Markslab/ProteinGym_v0.1/blob/4a4a77b/ProteinGym_substitutions/GFP_AEQVI_Sarkisyan_2016.csv) · [Published score archive](https://github.com/OATML-Markslab/ProteinNPT#step-1-download-the-proteinnpt-data-files)

The source contains 51,714 records. We excluded 50,630 records with more than one substitution. Every record had a nonblank, unique ID and a finite score. [Measurement audit](research/2026-12-02-gfp-measured-baselines.md#measurement-preparation)

We split positions into five groups and tested each group using means calculated from the other four. This kept every measurement at a test position out of that round's training data. We compared four ways to calculate a mean. For the rank comparison, we used the same test variants for both methods, computed Spearman correlation in each round, and weighted the average by the number of test variants. [Full method and results](research/2026-12-02-gfp-measured-baselines.md)

## Results

| Predictor | Mean absolute error on held-out positions |
| --- | ---: |
| Overall training mean | 0.375738 |
| Mean for the original amino acid | 0.364138 |
| Mean for the replacement amino acid | 0.354076 |
| Mean for the amino acid pair | **0.346192** |

The pair method reduced mean absolute error by 7.9% relative to the overall training mean. Its weighted rank agreement was 0.223, compared with 0.051 for the published ESM-1v scores. It placed 589 variants closer to their measured rank. ESM-1v was closer for 494, and one tied. [Rank comparison figure](../results/gfp_rank_comparison.png)

## Interpretation and limitations

Using both amino acid identities reduced prediction error in this experiment. Both rank comparisons showed limited agreement. The pair method learned from measurements at other GFP positions, while the published ESM-1v score reflects a pre-trained sequence model. Overlap with its pretraining data is unverified. The results apply to this one assay and to variants with existing measurements.

## Reproduce the results

Run these commands from the repository root. The first two commands retrieve the pinned data and check its hashes. Matplotlib 3.9.4 was used for the figure.

```sh
python3 scripts/reproduce_gfp_baselines.py
python3 scripts/reproduce_gfp_rank_comparison.py --export-plot-inputs
python3 -m pip install matplotlib==3.9.4
python3 scripts/plot_gfp_rank_comparison.py
```

Teammate reproduction and feedback are tracked in [issue #7](https://github.com/yusufduman78/mutantpilot/issues/7).
