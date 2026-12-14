window.AUDIT_CATALOG = {
  "schema": 1,
  "scope": "one published assay at a time",
  "revision": "144fe22b07dfaeec2b366f2346203a9838a55b4c",
  "recall_percentile": 90,
  "extract_sha256": "358ab16f1d7810566f36025fe78c9d91cb8a005a98a6392a370486344fe06d4b",
  "sources": {
    "Spearman": {
      "url": "https://raw.githubusercontent.com/OATML-Markslab/ProteinGym/144fe22b07dfaeec2b366f2346203a9838a55b4c/benchmarks/DMS_zero_shot/substitutions/Spearman/DMS_substitutions_Spearman_DMS_level.csv",
      "sha256": "f432423b87f79ac9778dfac86e3d95be041d246bc618dc0a406b35b0b7466437"
    },
    "Top_recall": {
      "url": "https://raw.githubusercontent.com/OATML-Markslab/ProteinGym/144fe22b07dfaeec2b366f2346203a9838a55b4c/benchmarks/DMS_zero_shot/substitutions/Top_recall/DMS_substitutions_Top_recall_DMS_level.csv",
      "sha256": "ab9cee646fbc8a92728bff83f1eefc5bf0097b07a12bbe64db9715403305d7de"
    }
  },
  "studies": [
    {
      "id": "avgfp",
      "anchor": "T1",
      "dms_id": "GFP_AEQVI_Sarkisyan_2016",
      "name": "avGFP",
      "readout": "Fluorescence",
      "records": 51714,
      "singles": 1084,
      "paper": "https://doi.org/10.1038/nature17995",
      "models": [
        {
          "name": "ESM-1v (ensemble)",
          "rho": 0.103,
          "recall": 0.086
        },
        {
          "name": "EVmutation",
          "rho": 0.644,
          "recall": 0.275
        },
        {
          "name": "MSA Transformer (ensemble)",
          "rho": 0.661,
          "recall": 0.298
        },
        {
          "name": "PoET (200M)",
          "rho": 0.714,
          "recall": 0.301
        },
        {
          "name": "Protriever",
          "rho": null,
          "recall": null
        }
      ],
      "audit": {
        "shared_models": 4,
        "pairs": 6,
        "agree": 6,
        "reverse": 0,
        "tied": 0,
        "exceptions": []
      }
    },
    {
      "id": "cgregfp",
      "anchor": "T2",
      "dms_id": "D7PM05_CLYGR_Somermeyer_2022",
      "name": "cgreGFP",
      "readout": "Fluorescence",
      "records": 24515,
      "singles": 1169,
      "paper": "https://doi.org/10.7554/eLife.75842",
      "models": [
        {
          "name": "ESM-1v (ensemble)",
          "rho": 0.064,
          "recall": 0.1
        },
        {
          "name": "EVmutation",
          "rho": 0.625,
          "recall": 0.361
        },
        {
          "name": "MSA Transformer (ensemble)",
          "rho": 0.657,
          "recall": 0.381
        },
        {
          "name": "PoET (200M)",
          "rho": 0.687,
          "recall": 0.415
        },
        {
          "name": "Protriever",
          "rho": 0.674,
          "recall": 0.414
        }
      ],
      "audit": {
        "shared_models": 5,
        "pairs": 10,
        "agree": 10,
        "reverse": 0,
        "tied": 0,
        "exceptions": []
      }
    },
    {
      "id": "hsp82",
      "anchor": "T3",
      "dms_id": "HSP82_YEAST_Mishra_2016",
      "name": "Yeast Hsp82",
      "readout": "Growth · selection coefficient",
      "records": 4323,
      "singles": 4323,
      "paper": "https://doi.org/10.1016/j.celrep.2016.03.046",
      "models": [
        {
          "name": "ESM-1v (ensemble)",
          "rho": 0.556,
          "recall": 0.192
        },
        {
          "name": "EVmutation",
          "rho": 0.461,
          "recall": 0.182
        },
        {
          "name": "MSA Transformer (ensemble)",
          "rho": 0.49,
          "recall": 0.199
        },
        {
          "name": "PoET (200M)",
          "rho": 0.477,
          "recall": 0.162
        },
        {
          "name": "Protriever",
          "rho": null,
          "recall": null
        }
      ],
      "audit": {
        "shared_models": 4,
        "pairs": 6,
        "agree": 4,
        "reverse": 2,
        "tied": 0,
        "exceptions": [
          {
            "models": [
              "ESM-1v (ensemble)",
              "MSA Transformer (ensemble)"
            ],
            "outcome": "reverse"
          },
          {
            "models": [
              "EVmutation",
              "PoET (200M)"
            ],
            "outcome": "reverse"
          }
        ]
      }
    },
    {
      "id": "ubiquitin",
      "anchor": "T4",
      "dms_id": "RL40A_YEAST_Roscoe_2013",
      "name": "Yeast ubiquitin",
      "readout": "Growth · essential function",
      "records": 1195,
      "singles": 1195,
      "paper": "https://doi.org/10.1016/j.jmb.2013.01.032",
      "models": [
        {
          "name": "ESM-1v (ensemble)",
          "rho": 0.367,
          "recall": 0.192
        },
        {
          "name": "EVmutation",
          "rho": 0.402,
          "recall": 0.192
        },
        {
          "name": "MSA Transformer (ensemble)",
          "rho": 0.528,
          "recall": 0.233
        },
        {
          "name": "PoET (200M)",
          "rho": 0.464,
          "recall": 0.25
        },
        {
          "name": "Protriever",
          "rho": 0.498,
          "recall": 0.242
        }
      ],
      "audit": {
        "shared_models": 5,
        "pairs": 10,
        "agree": 6,
        "reverse": 3,
        "tied": 1,
        "exceptions": [
          {
            "models": [
              "ESM-1v (ensemble)",
              "EVmutation"
            ],
            "outcome": "tied"
          },
          {
            "models": [
              "MSA Transformer (ensemble)",
              "PoET (200M)"
            ],
            "outcome": "reverse"
          },
          {
            "models": [
              "MSA Transformer (ensemble)",
              "Protriever"
            ],
            "outcome": "reverse"
          },
          {
            "models": [
              "PoET (200M)",
              "Protriever"
            ],
            "outcome": "reverse"
          }
        ]
      }
    }
  ]
};
