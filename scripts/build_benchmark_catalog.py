"""Rebuild a four-study audit from a pinned extract of published aggregate tables."""

import argparse
import csv
import hashlib
import io
import json
from itertools import combinations
from math import isfinite
from pathlib import Path
from urllib.request import urlopen

ROOT = Path(__file__).resolve().parents[1]
EXTRACT = ROOT / "results/benchmark_extract.csv"
CATALOG = ROOT / "results/benchmark_catalog.json"
BUNDLE = ROOT / "demo/audit-catalog.js"
REVISION = "144fe22b07dfaeec2b366f2346203a9838a55b4c"
BASE = f"https://raw.githubusercontent.com/OATML-Markslab/ProteinGym/{REVISION}/"
DIGESTS = {
    "Spearman": "f432423b87f79ac9778dfac86e3d95be041d246bc618dc0a406b35b0b7466437",
    "Top_recall": "ab9cee646fbc8a92728bff83f1eefc5bf0097b07a12bbe64db9715403305d7de",
}
EXTRACT_SHA256 = "358ab16f1d7810566f36025fe78c9d91cb8a005a98a6392a370486344fe06d4b"
# Shared with demo/audit-guide.js. Review both pins together; never infer them from local outputs.
CATALOG_SHA256 = "b47572b6b93f0a16698e8bbca4388957d7912e4de4f3c06b1a1170ecd8b2e489"
MODELS = ("ESM-1v (ensemble)", "EVmutation", "MSA Transformer (ensemble)", "PoET (200M)", "Protriever")
# Exact archive row IDs are the allowlist. Readout labels follow the pinned DMS reference.
STUDIES = {
    "avgfp": ("GFP_AEQVI_Sarkisyan_2016", "avGFP", "Fluorescence", 51714, 1084, "10.1038/nature17995"),
    "cgregfp": ("D7PM05_CLYGR_Somermeyer_2022", "cgreGFP", "Fluorescence", 24515, 1169, "10.7554/eLife.75842"),
    "hsp82": ("HSP82_YEAST_Mishra_2016", "Yeast Hsp82", "Growth · selection coefficient",
              4323, 4323, "10.1016/j.celrep.2016.03.046"),
    "ubiquitin": ("RL40A_YEAST_Roscoe_2013", "Yeast ubiquitin", "Growth · essential function",
                  1195, 1195, "10.1016/j.jmb.2013.01.032"),
}
FIELDS = ["study", "dms_id", "records", "model", *DIGESTS]


def source_url(metric):
    return BASE + f"benchmarks/DMS_zero_shot/substitutions/{metric}/DMS_substitutions_{metric}_DMS_level.csv"


def verify(data, expected, label):
    if hashlib.sha256(data).hexdigest() != expected:
        raise ValueError(f"Checksum mismatch for {label}")


def extract_tables(tables):
    """Read only the published assay-level scores. Empty table cells stay empty."""
    rows = {}
    for metric, digest in DIGESTS.items():
        verify(tables[metric], digest, metric)
        for row in csv.DictReader(io.StringIO(tables[metric].decode("utf-8"))):
            rows[metric, row["DMS ID"]] = row
    stream = io.StringIO()
    writer = csv.writer(stream, lineterminator="\n")
    writer.writerow(FIELDS)
    for key, (dms_id, _, _, count, _, _) in STUDIES.items():
        pair = [rows[m, dms_id] for m in DIGESTS]
        if any(int(r["Number of Mutants"]) != count for r in pair):
            raise ValueError(f"Conflicting denominators for {key}")
        for model in MODELS:
            writer.writerow([key, dms_id, count, model, *(r[model] for r in pair)])
    return stream.getvalue().encode()


def score(value, lower):
    if value == "":
        return None
    number = float(value)
    if not isfinite(number) or not lower <= number <= 1:
        raise ValueError(f"Invalid published value {value!r}")
    return number


def compare(models):
    """Count pairwise order reversals only where both measures were published."""
    shared = [r for r in models if r["rho"] is not None and r["recall"] is not None]
    counts = {"agree": 0, "reverse": 0, "tied": 0}
    exceptions = []
    for a, b in combinations(shared, 2):
        product = (a["rho"] - b["rho"]) * (a["recall"] - b["recall"])
        outcome = "tied" if product == 0 else "agree" if product > 0 else "reverse"
        counts[outcome] += 1
        if outcome != "agree":
            exceptions.append({"models": [a["name"], b["name"]], "outcome": outcome})
    return {"shared_models": len(shared), "pairs": sum(counts.values()),
            **counts, "exceptions": exceptions}


def catalog(data):
    reader = csv.DictReader(io.StringIO(data.decode("utf-8")))
    if reader.fieldnames != FIELDS:
        raise ValueError("Unexpected extract columns")
    groups = {key: {} for key in STUDIES}
    for row in reader:
        key, model = row["study"], row["model"]
        if key not in STUDIES or model not in MODELS or model in groups[key] or None in row or None in row.values():
            raise ValueError("Unexpected or duplicate study/model key")
        dms_id, _, _, count, _, _ = STUDIES[key]
        if row["dms_id"] != dms_id or row["records"] != str(count):
            raise ValueError(f"Incorrect study identity or record count for {key}")
        groups[key][model] = {"name": model, "rho": score(row["Spearman"], -1),
                              "recall": score(row["Top_recall"], 0)}
    panels = []
    for index, (key, spec) in enumerate(STUDIES.items(), 1):
        if set(groups[key]) != set(MODELS):
            raise ValueError(f"Incomplete model panel for {key}")
        dms_id, name, readout, count, singles, doi = spec
        models = [groups[key][model] for model in MODELS]
        panels.append({"id": key, "anchor": f"T{index}", "dms_id": dms_id, "name": name,
                       "readout": readout, "records": count, "singles": singles,
                       "paper": f"https://doi.org/{doi}", "models": models, "audit": compare(models)})
    verify(data, EXTRACT_SHA256, EXTRACT.name)
    return {"schema": 1, "scope": "one published assay at a time", "revision": REVISION,
            "recall_percentile": 90, "extract_sha256": EXTRACT_SHA256,
            "sources": {m: {"url": source_url(m), "sha256": h} for m, h in DIGESTS.items()},
            "studies": panels}


def outputs(data):
    manifest = catalog(data)
    # On this frozen panel the compact UTF-8 encoding matches the guide's JSON.stringify.
    # Verify the entire document, including metadata not present in the CSV, before either write.
    compact = json.dumps(manifest, ensure_ascii=False, allow_nan=False, separators=(",", ":"))
    verify(compact.encode("utf-8"), CATALOG_SHA256, "reviewed catalog")
    encoded = json.dumps(manifest, indent=2, ensure_ascii=False, allow_nan=False)
    return {CATALOG: (encoded + "\n").encode(),
            BUNDLE: ("window.AUDIT_CATALOG = " + encoded + ";\n").encode()}


def verify_checkout_assets():
    """Reject linked or non-regular archive assets before reading any bytes."""
    for path in (EXTRACT, CATALOG, BUNDLE):
        if not path.is_relative_to(ROOT) or path.resolve() != path or not path.is_file():
            raise ValueError(f"Missing, linked, or non-regular benchmark asset: {path.name}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="Fail on stale output without writing files")
    parser.add_argument("--verify-source", action="store_true", help="Recheck pinned public aggregate tables online")
    args = parser.parse_args()
    if args.check:
        verify_checkout_assets()
    data = EXTRACT.read_bytes()
    if args.verify_source:
        tables = {}
        for metric in DIGESTS:
            with urlopen(source_url(metric), timeout=30) as response:
                tables[metric] = response.read()
        if extract_tables(tables) != data:
            raise ValueError("Published tables differ from the local extract")
    for path, content in outputs(data).items():
        if args.check:
            if path.read_bytes() != content:
                raise ValueError(f"Stale catalog output {path.name}")
        else:
            path.write_bytes(content)
    print(f"Checked {len(STUDIES)} published studies, {len(MODELS)} model columns each.")


if __name__ == "__main__":
    main()
