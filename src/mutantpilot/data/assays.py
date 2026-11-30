"""The assays MutantPilot works with and their metadata.

The project uses a 15-assay subset of the ProteinGym substitution benchmark.
The subset is fixed in ``data/reference/assays.csv`` so that every run, on any
machine, sees the same panel. The table is a trimmed copy of the columns
MutantPilot needs from the ProteinGym reference file
(``reference_files/DMS_substitutions.csv`` in the ProteinGym repository),
including the wild-type sequence of every target.

The panel was chosen to vary the things that plausibly change how well a
mutation-effect model works:

* organism (bacteria, yeast-expressed human proteins, a virus, a thermophile),
* measured property (growth or resistance, enzymatic activity, binding,
  abundance, thermostability, aggregation),
* protein length (101-403 residues) and assay size (1.5k-7.3k variants),
* two assays of the same protein (beta-lactamase) and two orthologues of the
  same enzyme (indole-3-glycerol phosphate synthase), which make it possible to
  ask whether a model transfers between related targets.
"""

from __future__ import annotations

import functools
from dataclasses import dataclass

import pandas as pd

from mutantpilot.paths import reference_dir

ASSAY_TABLE_NAME = "assays.csv"

#: The curated panel, in a stable order (shortest target first).
ASSAY_IDS: tuple[str, ...] = (
    "CCDB_ECOLI_Tripathi_2016",
    "SUMO1_HUMAN_Weile_2017",
    "SYUA_HUMAN_Newberry_2020",
    "DYR_ECOLI_Nguyen_2023",
    "UBC9_HUMAN_Weile_2017",
    "ESTA_BACSU_Nutschel_2020",
    "TPMT_HUMAN_Matreyek_2018",
    "TRPC_SACS2_Chan_2017",
    "TRPC_THEMA_Chan_2017",
    "KKA2_KLEPN_Melnikov_2014",
    "BLAT_ECOLX_Firnberg_2014",
    "BLAT_ECOLX_Stiffler_2015",
    "R1AB_SARS2_Flynn_2022",
    "AMIE_PSEAE_Wrenbeck_2017",
    "PTEN_HUMAN_Mighell_2018",
)

#: Short labels for figures and tables.
ASSAY_SHORT_NAMES: dict[str, str] = {
    "AMIE_PSEAE_Wrenbeck_2017": "AMIE (amidase)",
    "BLAT_ECOLX_Firnberg_2014": "BLAT (Firnberg)",
    "BLAT_ECOLX_Stiffler_2015": "BLAT (Stiffler)",
    "CCDB_ECOLI_Tripathi_2016": "CcdB",
    "DYR_ECOLI_Nguyen_2023": "DHFR",
    "ESTA_BACSU_Nutschel_2020": "EstA",
    "KKA2_KLEPN_Melnikov_2014": "APH(3')-II",
    "PTEN_HUMAN_Mighell_2018": "PTEN",
    "R1AB_SARS2_Flynn_2022": "SARS-CoV-2 Mpro",
    "SUMO1_HUMAN_Weile_2017": "SUMO1",
    "SYUA_HUMAN_Newberry_2020": "alpha-synuclein",
    "TPMT_HUMAN_Matreyek_2018": "TPMT",
    "TRPC_SACS2_Chan_2017": "TrpC (S. acidocaldarius)",
    "TRPC_THEMA_Chan_2017": "TrpC (T. maritima)",
    "UBC9_HUMAN_Weile_2017": "UBC9",
}


@dataclass(frozen=True)
class AssayMetadata:
    """Everything the pipeline needs to know about one assay."""

    dms_id: str
    uniprot_id: str
    taxon: str
    source_organism: str
    molecule_name: str
    selection_assay: str
    selection_type: str
    target_seq: str
    seq_len: int
    n_single_mutants: int
    first_author: str
    year: int

    @property
    def short_name(self) -> str:
        return ASSAY_SHORT_NAMES.get(self.dms_id, self.dms_id)


@functools.lru_cache(maxsize=1)
def load_assay_table() -> pd.DataFrame:
    """Load the curated assay metadata table, indexed by assay id."""

    path = reference_dir() / ASSAY_TABLE_NAME
    if not path.exists():
        raise FileNotFoundError(
            f"Assay metadata table missing at {path}. "
            "Run `mutantpilot download --reference-only` to rebuild it."
        )
    table = pd.read_csv(path).set_index("DMS_id")
    missing = [a for a in ASSAY_IDS if a not in table.index]
    if missing:
        raise ValueError(f"Assay metadata table is missing assays: {missing}")
    return table


def assay_metadata(dms_id: str) -> AssayMetadata:
    """Return the metadata for one assay."""

    table = load_assay_table()
    if dms_id not in table.index:
        raise KeyError(f"Unknown assay '{dms_id}'. Known assays: {list(table.index)}")
    row = table.loc[dms_id]
    return AssayMetadata(
        dms_id=dms_id,
        uniprot_id=str(row["UniProt_ID"]),
        taxon=str(row["taxon"]),
        source_organism=str(row["source_organism"]),
        molecule_name=str(row["molecule_name"]),
        selection_assay=str(row["selection_assay"]),
        selection_type=str(row["selection_type"]),
        target_seq=str(row["target_seq"]),
        seq_len=int(row["seq_len"]),
        n_single_mutants=int(row["DMS_number_single_mutants"]),
        first_author=str(row["first_author"]),
        year=int(row["year"]),
    )


def all_assay_metadata(dms_ids: list[str] | tuple[str, ...] | None = None) -> list[AssayMetadata]:
    """Return metadata for the whole panel, or for the requested assays."""

    return [assay_metadata(a) for a in (dms_ids or ASSAY_IDS)]
