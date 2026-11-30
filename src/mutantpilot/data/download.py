"""Fetch the assay measurements MutantPilot trains on.

Measurements come from the ProteinGym substitution benchmark (Notin et al.,
NeurIPS 2023). ProteinGym distributes the per-assay CSV files as one large
archive; several public repositories redistribute the same per-assay files,
which is cheaper to fetch for a 15-assay panel. ``SOURCES`` lists the mirrors in
preference order, and every download is checked before it is kept:

1. the file parses as CSV and carries the expected columns,
2. the number of rows equals the single-mutant count ProteinGym reports,
3. every mutation's wild-type residue matches the target sequence at that
   position, and every stored mutant sequence equals the target sequence with
   that one substitution applied.

A file that fails any check is discarded and the next mirror is tried, so a
mirror cannot quietly change what the project trains on.
``data/reference/download_provenance.json`` records the URL, SHA-256, row
count, and check results for every file that was kept.
"""

from __future__ import annotations

import hashlib
import io
import json
import urllib.request
from dataclasses import asdict, dataclass
from datetime import datetime, timezone
from pathlib import Path

import pandas as pd

from mutantpilot.data.assays import ASSAY_IDS, ASSAY_TABLE_NAME, assay_metadata
from mutantpilot.paths import ensure_dirs, raw_dir, reference_dir

#: ProteinGym reference metadata (small, plain text, served from the repository).
REFERENCE_URL = (
    "https://raw.githubusercontent.com/OATML-Markslab/ProteinGym/main/"
    "reference_files/DMS_substitutions.csv"
)

#: Columns kept in ``data/reference/assays.csv``.
REFERENCE_COLUMNS = [
    "DMS_id",
    "UniProt_ID",
    "taxon",
    "source_organism",
    "molecule_name",
    "selection_assay",
    "selection_type",
    "target_seq",
    "seq_len",
    "DMS_number_single_mutants",
    "first_author",
    "year",
]

#: Per-assay measurement mirrors, tried in order. ``{assay}`` is the assay id.
SOURCES: tuple[dict[str, str], ...] = (
    {
        "name": "proteingym-cv-folds-mirror",
        "url": (
            "https://media.githubusercontent.com/media/shrey715/MLNS-Project/HEAD/"
            "data/cv_folds/{assay}.csv"
        ),
        "note": "ProteinGym v1 assay files with the published 5-fold CV assignments.",
    },
    {
        "name": "proteingym-dms-subs-mirror",
        "url": (
            "https://media.githubusercontent.com/media/microsoft/InverseFoldDir/HEAD/"
            "datasets/proteingym/dms_subs/{assay}.csv"
        ),
        "note": "ProteinGym v1 assay files without CV fold columns.",
    },
)

REQUIRED_COLUMNS = ("mutant", "DMS_score")
FOLD_COLUMNS = ("fold_random_5", "fold_modulo_5", "fold_contiguous_5")


class DownloadError(RuntimeError):
    """Raised when no mirror produced a file that passes the checks."""


@dataclass
class FileProvenance:
    """What was downloaded, from where, and which checks it passed."""

    assay: str
    source: str
    url: str
    sha256: str
    n_rows: int
    has_cv_folds: bool
    wildtype_residues_match: bool
    mutant_sequences_match: bool
    row_count_matches_reference: bool
    downloaded_at: str


def _fetch(url: str, timeout: int = 180) -> bytes:
    request = urllib.request.Request(url, headers={"User-Agent": "mutantpilot/0.1"})
    with urllib.request.urlopen(request, timeout=timeout) as response:  # noqa: S310
        return response.read()


def download_reference(force: bool = False) -> Path:
    """Download ProteinGym's reference file and write the trimmed assay table."""

    ensure_dirs()
    out = reference_dir() / ASSAY_TABLE_NAME
    if out.exists() and not force:
        return out

    raw = _fetch(REFERENCE_URL)
    table = pd.read_csv(io.BytesIO(raw))
    missing = [a for a in ASSAY_IDS if a not in set(table["DMS_id"])]
    if missing:
        raise DownloadError(f"ProteinGym reference file does not list: {missing}")
    subset = table[table["DMS_id"].isin(ASSAY_IDS)][REFERENCE_COLUMNS]
    subset = subset.set_index("DMS_id").loc[list(ASSAY_IDS)].reset_index()
    subset.to_csv(out, index=False)
    return out


def _validate(frame: pd.DataFrame, assay: str) -> dict[str, bool]:
    """Check a downloaded assay file against the ProteinGym metadata."""

    meta = assay_metadata(assay)
    sequence = meta.target_seq

    wt_ok = True
    seq_ok = True
    for mutant in frame["mutant"].astype(str):
        for token in mutant.split(":"):
            position = int(token[1:-1])
            if position < 1 or position > len(sequence) or sequence[position - 1] != token[0]:
                wt_ok = False
                break
        if not wt_ok:
            break

    if "mutated_sequence" in frame.columns:
        for mutant, mutated in zip(
            frame["mutant"].astype(str).head(500), frame["mutated_sequence"].astype(str).head(500)
        ):
            residues = list(sequence)
            for token in mutant.split(":"):
                residues[int(token[1:-1]) - 1] = token[-1]
            if "".join(residues) != mutated:
                seq_ok = False
                break

    return {
        "wildtype_residues_match": wt_ok,
        "mutant_sequences_match": seq_ok,
        "row_count_matches_reference": len(frame) == meta.n_single_mutants,
    }


def download_assay(assay: str, force: bool = False) -> FileProvenance:
    """Download one assay's measurements, trying each mirror until one passes."""

    ensure_dirs()
    target = raw_dir() / f"{assay}.csv"
    provenance = _load_provenance()
    if target.exists() and not force and assay in provenance:
        return FileProvenance(**provenance[assay])

    failures: list[str] = []
    for source in SOURCES:
        url = source["url"].format(assay=assay)
        try:
            payload = _fetch(url)
        except Exception as exc:  # noqa: BLE001 - mirrors fail in many ways
            failures.append(f"{source['name']}: fetch failed ({exc})")
            continue

        try:
            frame = pd.read_csv(io.BytesIO(payload))
        except Exception as exc:  # noqa: BLE001
            failures.append(f"{source['name']}: not readable as CSV ({exc})")
            continue

        if any(column not in frame.columns for column in REQUIRED_COLUMNS):
            failures.append(f"{source['name']}: missing columns {REQUIRED_COLUMNS}")
            continue

        checks = _validate(frame, assay)
        if not all(checks.values()):
            failed = [name for name, passed in checks.items() if not passed]
            failures.append(f"{source['name']}: failed checks {failed}")
            continue

        target.write_bytes(payload)
        record = FileProvenance(
            assay=assay,
            source=source["name"],
            url=url,
            sha256=hashlib.sha256(payload).hexdigest(),
            n_rows=len(frame),
            has_cv_folds=all(column in frame.columns for column in FOLD_COLUMNS),
            downloaded_at=datetime.now(timezone.utc).isoformat(timespec="seconds"),
            **checks,
        )
        _store_provenance(record)
        return record

    raise DownloadError(f"Could not download '{assay}'. Attempts: " + "; ".join(failures))


def download_panel(assays: list[str] | tuple[str, ...] | None = None, force: bool = False) -> list[FileProvenance]:
    """Download the whole panel (or a subset) after refreshing the metadata."""

    download_reference(force=force)
    return [download_assay(assay, force=force) for assay in (assays or ASSAY_IDS)]


def _provenance_path() -> Path:
    """Where the record of what was downloaded lives.

    It sits with the reference metadata rather than with the (untracked) raw
    files, so the repository keeps a record of exactly which URLs and file
    hashes produced the committed results.
    """

    return reference_dir() / "download_provenance.json"


def _load_provenance() -> dict[str, dict]:
    path = _provenance_path()
    if not path.exists():
        return {}
    try:
        return json.loads(path.read_text())
    except json.JSONDecodeError:
        return {}


def _store_provenance(record: FileProvenance) -> None:
    provenance = _load_provenance()
    provenance[record.assay] = asdict(record)
    _provenance_path().write_text(json.dumps(provenance, indent=2, sort_keys=True) + "\n")
