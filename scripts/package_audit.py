"""Build an offline audit ZIP, or compare one with this checkout (--check).

Run: python3 scripts/package_audit.py MutantPilot-Audit.zip
Check: python3 scripts/package_audit.py --check MutantPilot-Audit.zip
"""

import argparse
import hashlib
import io
from html.parser import HTMLParser
from pathlib import Path
import posixpath
import re
from urllib.parse import unquote, urlsplit
from zipfile import ZipFile, ZipInfo

ROOT = Path(__file__).resolve().parents[1]


# Raw file pins for the frozen #67 snapshot at 45a2505, not a signature.
# Review all three together when adopting a new catalog revision.
PINS = {
    "results/benchmark_extract.csv": "358ab16f1d7810566f36025fe78c9d91cb8a005a98a6392a370486344fe06d4b",
    "results/benchmark_catalog.json": "f8466ba59bdf3a9c2b448e057e71ee6f729bfd8752a75ba5c03c3709704820d0",
    "demo/audit-catalog.js": "6c813a784103dd5500c4910fb699aa75c35f23514272e74a8cbce84b64fb3238",
}

# Pins for reviewed static evidence presentations and the local entry page.
# These detect unintended transcription/markup changes only. They do not
# authenticate upstream sources or independently verify scientific conclusions.
# Change a pin only after independent source review of the final file.
STATIC_EVIDENCE_PINS = {
    "demo/reporter-panel.html": "43b5a44963c3bcd4e65518e55d5b37c9a0f24799076d9b445fdf0e1eb255fca5",
    "demo/reporter-source-tables.html": "96610111f0976bf3e6ac46e63a11d67a65400429489f83b230c1959c6a5a23be",
    "demo/reporter-tape-av-gfp.html": "ae23a0c2cb5cab3ee4039e6a7c3cf249f795e7d399236af91b941b33dafa86b4",
    "demo/reporter-combingym-eqfp611.html": "6fd7d500b8cca594e5727f57b25382780bbfe3a6d329a2264009934cd6e41def",
    "MutantPilot-V2-Ac.html": "ea936deea8711f989810f9a30f5be0608d1a73dc14fd5027f2a631779be47458",
}
NOTE = "docs/research/2026-12-14-benchmark-audit-landscape.md"
ASSETS = (
    "MutantPilot-V2-Ac.html",
    "demo/audit.html",
    "demo/reporter-panel.html",
    "demo/reporter-source-tables.html",
    "demo/reporter-tape-av-gfp.html",
    "demo/reporter-combingym-eqfp611.html",
    "demo/styles.css",
    "demo/audit.css",
    "demo/audit-ui.js",
    "demo/audit-guide.js",
    "docs/benchmark-audit-quickstart.md",
    NOTE,
    *PINS,
)
START = b"""MutantPilot | Published benchmark audit only

Extract the entire ZIP first. Open demo/audit.html in a current browser.
See docs/benchmark-audit-quickstart.md for a worked example.

This package contains frozen study summaries only. Links to omitted sections
are marked or replaced in the packaged HTML and research note. Reproduction
commands in the note need the full checkout. External links need internet.

If local file verification fails, open a terminal in this extracted folder
(the one containing START-HERE.txt), then start a loopback server:
  macOS/Linux: python3 -m http.server 8001 --bind 127.0.0.1
  Windows:     py -3 -m http.server 8001 --bind 127.0.0.1
Open http://127.0.0.1:8001/demo/audit.html and press Ctrl+C when finished.
If the port is busy, use a different number in both places.

SHA256SUMS lists file digests for checking copy errors, not authenticity.
The source revision and table hashes are in results/benchmark_catalog.json.
"""


def audit_copy(name, data):
    """Change only navigation to full-checkout pages, never the source files."""
    if name == "demo/audit.html":
        return (data.replace(b'href="workspace.html"', b'href="../docs/benchmark-audit-quickstart.md"')
                .replace("\u2190 Workspace".encode(), b"Audit only: quickstart")
                .replace(b'<a href="evaluate.html">reporter evaluator</a>',
                         b"reporter evaluator (full checkout only)"))
    if name == NOTE:
        return (data.replace(b"[reporter evaluator](../../demo/evaluate.html)",
                             b"reporter evaluator (full checkout only)")
                .replace(b"[proposed decision](../decisions/reusable-benchmark-audit-tool.md)",
                         b"proposed decision (full checkout only)"))
    return data


class AuditPageLinks(HTMLParser):
    """Collect static HTML destinations; JavaScript routes are tested in the browser."""

    def __init__(self):
        super().__init__()
        self.links = []
        self.anchors = set()

    def handle_starttag(self, tag, attrs):
        for key, value in attrs:
            if key == "id":
                self.anchors.add(value)
            elif key in ("href", "src") and value is not None:
                if tag == "link" and key == "href" and value == "data:,":
                    continue  # Bundled inline favicon.
                self.links.append((value, tag == "a" and key == "href"))


def validate_offline_links(files):
    """Check static HTML and inline Markdown links against the ZIP contents."""
    pages = {}
    for name, data in files.items():
        if name.endswith(".html"):
            page = AuditPageLinks()
            page.feed(data.decode("utf-8"))
            page.close()
            pages[name] = (page.links, page.anchors)
        elif name.endswith(".md"):
            text = data.decode("utf-8")
            # The bundled notes use inline links and ATX (#) headings.
            links = [(url, True) for url in re.findall(r"\]\(([^ \t\n)]+)(?:[ \t]+[^)]*)?\)", text)]
            headings = re.findall(r"(?m)^#{1,6}[ \t]+(.+)$", text)
            anchors = {re.sub(r"[^\w -]", "", heading.lower()).strip().replace(" ", "-")
                       for heading in headings}
            pages[name] = (links, anchors)

    for name, (links, _) in pages.items():
        for url, is_citation in links:
            try:
                parts = urlsplit(url)
            except ValueError as error:
                raise ValueError(f"Invalid offline link in {name}: {url!r} ({error})") from error
            if is_citation and parts.scheme == "https" and parts.netloc:
                continue  # External citations are optional and never fetched.
            path = unquote(parts.path)
            fragment = unquote(parts.fragment)
            reason = None
            if parts.scheme or parts.netloc or path.startswith("/") or "\\" in path:
                reason = "not a relative bundled link or HTTPS citation"
            else:
                target = posixpath.normpath(posixpath.join(posixpath.dirname(name), path or posixpath.basename(name)))
                if target not in files:
                    reason = "target not in the audit bundle"
                elif fragment and target in pages and fragment not in pages[target][1]:
                    # These hashes are routes (tested in the browser), not IDs.
                    if target != "demo/audit.html" or not re.fullmatch(r"T[1-4](?:/[a-z]+)?", fragment):
                        reason = "static fragment not found"
            if reason:
                raise ValueError(f"Invalid offline link in {name}: {url!r} ({reason})")


def build_archive(root):
    """Ship only the explicit audit allowlist; never walk the checkout."""
    root = root.resolve()
    files = {"START-HERE.txt": START}
    for name in ASSETS:
        path = root / name
        if path.resolve() != path or not path.is_file():
            raise ValueError(f"Missing or linked asset: {name}")
        data = path.read_bytes()
        if not data:
            raise ValueError(f"Empty asset: {name}")
        if name in PINS and hashlib.sha256(data).hexdigest() != PINS[name]:
            raise ValueError(f"Frozen catalog checksum mismatch: {name}")
        if name in STATIC_EVIDENCE_PINS and hashlib.sha256(data).hexdigest() != STATIC_EVIDENCE_PINS[name]:
            raise ValueError(f"Frozen static evidence checksum mismatch: {name}")
        files[name] = audit_copy(name, data)

    validate_offline_links(files)
    files["SHA256SUMS"] = "".join(
        f"{hashlib.sha256(data).hexdigest()}  {name}\n"
        for name, data in sorted(files.items())
    ).encode("utf-8")
    # Fixed timestamps, permissions and stored bytes eliminate host metadata
    # and compressor-version differences. The workspace is only a few MB.
    buffer = io.BytesIO()
    with ZipFile(buffer, "w") as archive:
        for name, data in sorted(files.items()):
            info = ZipInfo("MutantPilot-Audit/" + name, date_time=(1980, 1, 1, 0, 0, 0))
            info.create_system = 3
            info.external_attr = 0o100644 << 16
            archive.writestr(info, data)
    return buffer.getvalue()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("archive", type=Path, help="Path to a new .zip file, or an existing one with --check")
    parser.add_argument("--check", action="store_true", help="Compare every byte without writing or extracting")
    args = parser.parse_args()
    if args.archive.suffix.lower() != ".zip":
        parser.error("Choose a .zip path")
    try:
        content = build_archive(ROOT)
        if args.check:
            if args.archive.stat().st_size != len(content) or args.archive.read_bytes() != content:
                raise ValueError("Archive differs from this checkout")
        else:
            with args.archive.open("xb") as output:
                output.write(content)
    except (OSError, ValueError) as error:
        parser.exit(1, f"Offline package error: {error}\n")
    print(f"{'Verified' if args.check else 'Created'} {args.archive}")
    print(f"SHA-256: {hashlib.sha256(content).hexdigest()}")


if __name__ == "__main__":
    main()
