"""Shared primitives for the MutantPilot benchmark-audit data pipelines.

This module holds the small, dependency-light building blocks that every
benchmark data builder in this repository reuses, so the verification and
safety rules live in exactly one place:

  - SHA-256 verification of downloaded bytes (``sha256_hex`` / ``verify_sha256``)
  - a manifest/spec schema check (``validate_spec``)
  - a benign-only safety validator that rejects pathogen, toxin, virulence and
    antimicrobial-resistance datasets (``validate_benign``)
  - an exact assay ID check for separately reported datasets
    (``assert_assays_separated``)

Fetch functions are intentionally *not* here: each builder keeps its own fetch
routine (an HTTP Range member fetch for zipped archives, a whole-file fetch for
plain CSVs) and shares only the verification step above. The module uses the
standard library only so it can be imported by any builder without creating a
dependency cycle.
"""

import hashlib
import re

# --- SHA-256 verification -------------------------------------------------

def sha256_hex(data):
    """Return the hex SHA-256 digest of ``data`` (bytes)."""
    return hashlib.sha256(data).hexdigest()


def verify_sha256(data, expected_sha256, label):
    """Verify ``data`` hashes to ``expected_sha256``; return the digest.

    Raises ``RuntimeError`` with a descriptive message on mismatch. ``label``
    names the member or file being checked so the error is actionable.
    """
    digest = sha256_hex(data)
    if digest != expected_sha256:
        raise RuntimeError(
            f"SHA-256 mismatch for {label}: {digest} != {expected_sha256}"
        )
    return digest


# --- Manifest / spec schema ----------------------------------------------

def validate_spec(spec, required_fields):
    """Validate a single manifest entry.

    ``spec`` must be a mapping and must carry every name in ``required_fields``
    with a non-empty value. Raises ``ValueError`` otherwise. Returns ``spec``.
    """
    if not isinstance(spec, dict):
        raise ValueError(f"Manifest entry must be a mapping, got {type(spec).__name__}")
    for field in required_fields:
        if field not in spec:
            raise ValueError(f"Manifest entry missing required field: {field!r}")
        value = spec[field]
        if value is None or (isinstance(value, str) and not value.strip()) or (
            isinstance(value, (list, tuple, dict, set)) and not value
        ):
            raise ValueError(f"Manifest entry field {field!r} must not be empty")
    if "sha256" in spec:
        digest = spec["sha256"]
        if not isinstance(digest, str) or not re.fullmatch("[0-9a-f]{64}", digest):
            raise ValueError("Expected a lowercase SHA-256 digest")
    return spec


# --- Benign-only safety validator ----------------------------------------

# Whole-word tokens that mark a dataset as out of scope for this project. The
# scope is deliberately narrow: approved, already-characterized, non-pathogenic
# proteins only. Matching is word-boundary based and case-insensitive, so
# "toxin" is rejected while an assay readout that mentions a "cytotoxic
# substrate" is not caught by the unrelated substring.
_REJECT_TOKENS = (
    "pathogen",
    "pathogenic",
    "virulence",
    "virulent",
    "toxin",
    "antitoxin",
    "antimicrobial",
    "antibiotic",
    "bioweapon",
    "select agent",
)

_REJECT_PATTERNS = tuple(
    re.compile(r"\b" + re.escape(tok) + r"\b", re.IGNORECASE) for tok in _REJECT_TOKENS
)

# Fields whose free text is scanned for the reject tokens above. The assay
# readout is deliberately excluded: wording such as "uptake of a cytotoxic
# substrate" describes a benign transporter assay and must not be rejected.
_SAFETY_TEXT_FIELDS = ("species", "source_organism", "molecule_name", "name", "notes")

_ALLOWED_SAFETY_CLASSES = frozenset(
    {"benign_reporter", "benign_human", "benign_eukaryote", "benign_prokaryote"}
)


def validate_benign(spec):
    """Confirm a manifest entry describes an in-scope, benign dataset.

    Requires an explicit ``safety_class`` from the approved set and scans the
    descriptive text fields for pathogen / toxin / virulence / AMR tokens.
    Raises ``ValueError`` if the entry is out of scope. Returns ``spec``.
    """
    safety_class = spec.get("safety_class")
    if safety_class not in _ALLOWED_SAFETY_CLASSES:
        raise ValueError(
            f"Manifest entry {spec.get('id', '?')!r} has safety_class "
            f"{safety_class!r}, not one of {sorted(_ALLOWED_SAFETY_CLASSES)}"
        )
    for field in _SAFETY_TEXT_FIELDS:
        text = spec.get(field)
        if not isinstance(text, str):
            continue
        for pattern in _REJECT_PATTERNS:
            if pattern.search(text):
                raise ValueError(
                    f"Manifest entry {spec.get('id', '?')!r} rejected: field "
                    f"{field!r} matches out-of-scope token {pattern.pattern!r}"
                )
    return spec


# --- Non-pooling guard ----------------------------------------------------

def assert_assays_separated(present_ids, approved_ids, context="payload"):
    """Require each approved ID exactly once. This checks keys only."""
    present = set()
    for assay_id in present_ids:
        if assay_id in present:
            raise ValueError(f"Duplicate assay ID in {context}: {assay_id!r}")
        present.add(assay_id)
    approved = set(approved_ids)
    if present != approved:
        unexpected = sorted(present - approved)
        missing = sorted(approved - present)
        detail = []
        if unexpected:
            detail.append(f"unexpected={unexpected}")
        if missing:
            detail.append(f"missing={missing}")
        raise ValueError(
            f"Non-pooling guard failed for {context}: assays must be exactly "
            f"{sorted(approved)} ({'; '.join(detail)})."
        )
    return present
