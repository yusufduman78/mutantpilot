"use strict";

// Compares the documented source totals with what the bundled data actually hold.
// A field missing from the documentation is reported as not documented, never as zero.
window.GFP_COVERAGE = (() => {
    const LABELS = {
        verified: "Locally verified",
        documented: "Documented upstream",
        unavailable: "Unavailable",
        mismatch: "Does not match",
    };
    const COMPARED = {
        records: { documented: "records", noun: "records" },
        positions: { documented: "positions", noun: "positions" },
        scores: { documented: "matched_scores", noun: "records with an ESM-1v score" },
    };
    const count = new Intl.NumberFormat("en-US").format;

    const isCount = value => Number.isSafeInteger(value) && value >= 0;
    const isText = value => typeof value === "string" && value.trim() !== "";
    // Only repository-relative and HTTPS links are rendered from the bundle.
    const isLink = value => isText(value?.label) && typeof value.href === "string"
        && /^(https:\/\/|\.\.\/)[^\s]+$/.test(value.href);

    function sourceFor(sources, assay) {
        const entry = sources?.assays?.[assay];
        return entry && typeof entry === "object" ? entry : null;
    }

    // Sum fold summaries, or return null if any fold is malformed or repeated.
    function countFolds(folds) {
        if (!Array.isArray(folds) || folds.length === 0) return null;
        const seen = new Set();
        let records = 0;
        let positions = 0;
        for (const fold of folds) {
            if (!isCount(fold?.fold) || seen.has(fold.fold) || !isCount(fold.records) || !isCount(fold.positions)) {
                return null;
            }
            seen.add(fold.fold);
            records += fold.records;
            positions += fold.positions;
        }
        return { records, positions };
    }

    function countRows(records) {
        if (!Array.isArray(records)) return null;
        return {
            records: records.length,
            positions: new Set(records.map(record => record.position)).size,
            scores: records.length,
        };
    }

    function exclusions(documented) {
        const sourceRows = isCount(documented?.source_rows) ? documented.source_rows : null;
        const list = documented?.exclusions;
        const valid = Array.isArray(list) && list.every(item => isText(item?.reason) && isCount(item.count));
        return { sourceRows, items: valid ? list : null };
    }

    function assess(entry, counted) {
        const documented = entry?.documented ?? {};
        const warnings = [];
        const checks = [];
        for (const check of Array.isArray(entry?.checks) ? entry.checks : []) {
            if (!isText(check?.label)) continue;
            let status = LABELS[check.status] && check.status !== "mismatch" ? check.status : "unavailable";
            let detail = isText(check.detail) ? check.detail : "";
            const compared = COMPARED[check.id];
            if (status === "verified" && compared) {
                const expected = documented[compared.documented];
                const actual = counted?.[check.id];
                if (!isCount(expected)) {
                    status = "unavailable";
                    detail = "No documented total to compare with.";
                } else if (!isCount(actual)) {
                    status = "unavailable";
                    detail = "The bundled data could not be counted.";
                } else if (actual !== expected) {
                    status = "mismatch";
                    detail = "Bundled data hold " + count(actual) + " " + compared.noun
                        + "; the documentation states " + count(expected) + ".";
                    warnings.push(detail);
                } else {
                    detail = count(actual) + " counted, " + count(expected) + " documented. " + detail;
                }
            } else if (status === "verified" && check.id === "folds" && !counted) {
                status = "unavailable";
                detail = "The bundled data could not be read.";
            }
            const evidence = (Array.isArray(check.evidence) ? check.evidence : []).filter(isLink);
            checks.push({ id: check.id, label: check.label, status, statusLabel: LABELS[status], detail, evidence });
        }

        const excluded = exclusions(documented);
        if (excluded.sourceRows !== null && excluded.items && isCount(documented.records)) {
            const removed = excluded.items.reduce((sum, item) => sum + item.count, 0);
            if (excluded.sourceRows - removed !== documented.records) {
                warnings.push("The documented source rows minus exclusions (" + count(excluded.sourceRows - removed)
                    + ") differ from the documented retained records (" + count(documented.records) + ").");
            }
        }
        if (!entry) warnings.push("Source evidence for this assay is unavailable.");
        else if (checks.length === 0) warnings.push("No coverage checks are documented for this assay.");
        return { checks, warnings, exclusions: excluded };
    }

    return { LABELS, isLink, sourceFor, countFolds, countRows, exclusions, assess };
})();
