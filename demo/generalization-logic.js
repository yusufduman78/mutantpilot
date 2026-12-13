"use strict";

// Checks and formats the generalization bundle. Read-only: it never refits a
// model, edits a study or combines scores from different protocols.
(function (root) {
    const metrics = {
        spearman: { label: "Weighted Spearman", precision: 4 },
        hits: { label: "Bright hits in 25 choices", precision: 3 },
    };
    const statuses = {
        "reported": "Reported",
        "not-reported": "Not reported",
        "not-evaluated": "Not evaluated",
        "not-applicable": "Not applicable",
    };
    const protocolFields = [
        ["metric", "metric"],
        ["record_set", "records scored"],
        ["averaging", "averaging"],
    ];

    function fail(message) {
        throw new Error(message);
    }

    function readCell(cell, label) {
        if (!cell || typeof cell !== "object") fail("Missing " + label);
        if (!Object.hasOwn(statuses, cell.status)) fail("Unknown status for " + label);
        if (cell.status === "reported") {
            if (!Number.isFinite(cell.value)) fail("Missing value for " + label);
            if (typeof cell.source !== "string" || !cell.source) fail("Missing source for " + label);
            return { status: cell.status, value: cell.value, source: cell.source };
        }
        if (cell.value !== undefined) fail("Unexpected value for " + label);
        if (typeof cell.reason !== "string" || !cell.reason) fail("Missing reason for " + label);
        return { status: cell.status, reason: cell.reason };
    }

    function formatCell(cell, metric) {
        if (cell.status !== "reported") return statuses[cell.status];
        return cell.value.toFixed(metrics[metric].precision);
    }

    // Two scores are comparable only when the metric, the records scored and
    // the averaging all match. Anything else stays side by side, never pooled.
    function compareProtocols(left, right) {
        if (!left || !right) fail("Missing protocol");
        const differences = protocolFields
            .filter(([key]) => {
                if (typeof left[key] !== "string" || typeof right[key] !== "string") fail("Incomplete protocol");
                return left[key] !== right[key];
            })
            .map(([, label]) => label);
        // A different record set already implies a different count; say it once.
        if (left.records !== right.records && !differences.includes("records scored")) differences.push("record count");
        return { comparable: differences.length === 0, differences };
    }

    function readScore(score, label) {
        if (!score || !Number.isFinite(score.value) || score.value < -1 || score.value > 1) {
            fail("Invalid score for " + label);
        }
        if (!Number.isInteger(score.records) || score.records <= 0) fail("Missing record count for " + label);
        if (typeof score.source !== "string" || !score.source) fail("Missing source for " + label);
        return { ...score, protocol: { ...score.protocol, records: score.records } };
    }

    function readComparison(row, scope) {
        if (!row || typeof row.question !== "string" || !row.question) fail("Missing comparison question");
        if (!Array.isArray(row.assays) || !row.assays.length) fail("Missing assays for " + row.question);
        if (!Number.isInteger(row.splits) || row.splits < 0) fail("Missing split count for " + row.question);
        if (!Array.isArray(row.sources)) fail("Missing sources for " + row.question);
        const supported = scope === "within";
        if (supported && (row.status !== "supported" || !row.splits || !row.sources.length)) {
            fail("Unsupported within-panel comparison: " + row.question);
        }
        // A cross-protein row may only claim support with evidence behind it.
        if (!supported && row.status === "supported" && (!row.splits || !row.sources.length)) {
            fail("Cross-protein comparison without evidence: " + row.question);
        }
        return { ...row };
    }

    function prepare(bundle) {
        if (!bundle || typeof bundle !== "object") fail("Missing generalization bundle");
        const assays = Object.keys(bundle.assays || {});
        if (!assays.length) fail("Missing assays");
        for (const assay of assays) {
            const info = bundle.assays[assay];
            if (!Number.isInteger(info?.records) || info.records <= 0) fail("Missing record count for " + assay);
        }
        const kinds = bundle.kinds || {};
        if (!Array.isArray(bundle.methods) || !bundle.methods.length) fail("Missing methods");
        const names = new Set();
        const methods = bundle.methods.map(method => {
            if (!method || typeof method.name !== "string" || !method.name) fail("Missing method name");
            if (names.has(method.name)) fail("Duplicate method " + method.name);
            names.add(method.name);
            if (!Object.hasOwn(kinds, method.kind)) fail("Unknown kind for " + method.name);
            const cells = {};
            for (const assay of assays) {
                cells[assay] = {};
                for (const metric of Object.keys(metrics)) {
                    cells[assay][metric] = readCell(method.cells?.[assay]?.[metric],
                        method.name + " " + assay + " " + metric);
                }
            }
            return { name: method.name, kind: method.kind, kindLabel: kinds[method.kind], cells };
        });

        const groups = bundle.comparisons || {};
        if (!Array.isArray(groups.within) || !groups.within.length) fail("Missing within-panel comparisons");
        if (!Array.isArray(groups.cross) || !groups.cross.length) fail("Missing cross-protein comparisons");
        const comparisons = {
            within: groups.within.map(row => readComparison(row, "within")),
            cross: groups.cross.map(row => readComparison(row, "cross")),
        };

        const literature = bundle.literature || {};
        if (!Array.isArray(literature.rows) || !literature.rows.length) fail("Missing published comparison");
        const published = literature.rows.map(row => {
            if (!assays.includes(row?.assay)) fail("Unknown assay in published comparison");
            const team = readScore(row.team, row.assay + " archive score");
            const external = readScore(row.published, row.assay + " published score");
            return { ...row, team, published: external, ...compareProtocols(team.protocol, external.protocol) };
        });

        return {
            assays: assays.map(name => ({ name, ...bundle.assays[name] })),
            methods,
            comparisons,
            literature: { ...literature, rows: published },
        };
    }

    // Counts what the table shows, so tests and the page summary agree.
    function summarize(view) {
        const counts = Object.fromEntries(Object.keys(statuses).map(status => [status, 0]));
        for (const method of view.methods) {
            for (const assay of view.assays) {
                for (const metric of Object.keys(metrics)) counts[method.cells[assay.name][metric].status]++;
            }
        }
        const crossSupported = view.comparisons.cross.filter(row => row.status === "supported").length;
        return { counts, crossSupported, pooled: view.literature.rows.filter(row => row.comparable).length };
    }

    root.GENERALIZATION = { metrics, statuses, prepare, formatCell, compareProtocols, summarize };
})(typeof window === "undefined" ? globalThis : window);
