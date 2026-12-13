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

    const FOLD_IDS = [1, 2, 3, 4, 5];
    const isPositive = value => isCount(value) && value > 0;

    // Sum fold summaries, or return null unless folds 1-5 each appear once with
    // positive counts and no more positions than records. Checking each fold keeps
    // offsetting errors from hiding behind correct totals.
    function countFolds(folds) {
        if (!Array.isArray(folds) || folds.length !== FOLD_IDS.length) return null;
        const seen = new Set();
        let records = 0;
        let positions = 0;
        for (const fold of folds) {
            if (!FOLD_IDS.includes(fold?.fold) || seen.has(fold.fold) || !isPositive(fold.records)
                || !isPositive(fold.positions) || fold.positions > fold.records) {
                return null;
            }
            seen.add(fold.fold);
            records += fold.records;
            positions += fold.positions;
        }
        return { records, positions };
    }

    const sixDigits = value => Number.isFinite(value) ? value.toFixed(6) : null;

    // Minimum, median and maximum measurement, as the build script rounds them.
    function scoreRange(records) {
        const scores = records.map(record => record.measurement).filter(Number.isFinite).sort((a, b) => a - b);
        if (scores.length === 0 || scores.length !== records.length) return null;
        const middle = scores.length / 2;
        const median = scores.length % 2 ? scores[Math.floor(middle)] : (scores[middle - 1] + scores[middle]) / 2;
        return [scores[0], median, scores.at(-1)];
    }

    function countRows(records) {
        if (!Array.isArray(records)) return null;
        return {
            records: records.length,
            positions: new Set(records.map(record => record.position)).size,
            scores: records.length,
            range: scoreRange(records),
        };
    }

    function compareRange(documented, actual) {
        const expected = Array.isArray(documented) && documented.length === 3 ? documented.map(sixDigits) : null;
        if (!expected || expected.includes(null)) {
            return { status: "unavailable", detail: "No documented range to compare with." };
        }
        if (!Array.isArray(actual)) {
            return { status: "unavailable", detail: "The loaded rows could not be read, so the range was not recomputed." };
        }
        const shown = actual.map(sixDigits);
        const text = values => values[0] + " to " + values[2] + ", median " + values[1];
        if (shown.some((value, index) => value !== expected[index])) {
            return {
                status: "mismatch",
                detail: "Loaded rows span " + text(shown) + "; the documentation states " + text(expected) + ".",
            };
        }
        return { status: "verified", detail: "Loaded rows span " + text(shown) + ", as documented." };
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
            } else if (status === "verified" && check.id === "range") {
                ({ status, detail } = compareRange(documented.score_range, counted?.range));
                if (status === "mismatch") warnings.push(detail);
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

    return { LABELS, isLink, sourceFor, countFolds, countRows, scoreRange, exclusions, assess };
})();
