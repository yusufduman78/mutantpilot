const assert = require("node:assert/strict");
const { readFileSync } = require("node:fs");
const { join } = require("node:path");
const { test } = require("node:test");
const { runInNewContext } = require("node:vm");

const read = path => readFileSync(join(__dirname, "..", path), "utf8");
const window = {};
runInNewContext(["demo/data.js", "demo/explorer-data.js", "demo/explorer-sources.js", "demo/explorer-coverage.js"]
    .map(read).join("\n"), { window, Intl });
const { GFP_SOURCES: sources, GFP_COVERAGE: coverage, GFP_EXPLORER: explorer, AVGFP_DEMO: archive } = window;
const clone = value => JSON.parse(JSON.stringify(value));
// Values built inside the vm context carry its prototypes, so compare plain copies.
const same = (actual, expected, message) => assert.deepEqual(clone(actual), expected, message);
const statuses = report => Object.fromEntries(report.checks.map(check => [check.id, check.status]));

// A small synthetic source entry, independent of the real archive.
function fixture(documented) {
    return {
        documented,
        folds: [1, 2, 3, 4, 5].map(fold => ({ fold, positions: fold === 1 ? 2 : 1, records: fold === 1 ? 3 : 2 })),
        checks: [
            { id: "records", label: "Records", status: "verified", detail: "Counted.", evidence: [] },
            { id: "positions", label: "Positions", status: "verified", detail: "Counted.", evidence: [] },
            { id: "source", label: "Source rows", status: "documented", detail: "Audit.", evidence: [] },
            { id: "rows", label: "Rows", status: "unavailable", detail: "Not bundled.", evidence: [] },
        ],
    };
}

test("the bundled archive matches every documented total for both assays", () => {
    const counted = {
        avGFP: coverage.countRows(explorer.readAvGfp(archive)),
        cgreGFP: coverage.countFolds(sources.assays.cgreGFP.folds),
    };
    same({ ...counted.avGFP }, { records: 1084, positions: 233, scores: 1084, range: clone(counted.avGFP.range) });
    same(counted.avGFP.range.map(value => value.toFixed(6)), ["1.298941", "3.649322", "4.113576"]);
    same({ ...counted.cgreGFP }, { records: 1169, positions: 234 });
    for (const assay of ["avGFP", "cgreGFP"]) {
        const report = coverage.assess(sources.assays[assay], counted[assay]);
        same(report.warnings, [], assay);
        assert(report.checks.every(check => check.status !== "mismatch"), assay);
        for (const label of ["verified", "documented", "unavailable"]) {
            assert(report.checks.some(check => check.status === label), assay + " has a " + label + " check");
        }
    }
    const av = coverage.assess(sources.assays.avGFP, counted.avGFP);
    assert.equal(av.exclusions.sourceRows, 51714);
    same(av.exclusions.items.map(item => item.count), [50630]);
    assert.equal(statuses(av).records, "verified");
    assert.match(av.checks.find(check => check.id === "records").detail, /^1,084 counted, 1,084 documented\./);
    assert.equal(statuses(av).range, "verified");
    assert.equal(av.checks.find(check => check.id === "range").detail,
        "Loaded rows span 1.298941 to 4.113576, median 3.649322, as documented.");
});

test("cgreGFP is labelled as fold summaries with no inferred exclusions", () => {
    const entry = sources.assays.cgreGFP;
    assert.equal(entry.access, "fold_summaries");
    assert.equal(sources.assays.avGFP.access, "rows");
    assert.equal(entry.documented.source_rows, undefined);
    assert.equal(entry.documented.exclusions, undefined);
    const report = coverage.assess(entry, coverage.countFolds(entry.folds));
    same({ ...report.exclusions }, { sourceRows: null, items: null });
    assert.equal(statuses(report).scores, "documented");
    assert.equal(statuses(report).source, "unavailable");
    assert.equal(statuses(report).rows, "unavailable");
});

test("matching synthetic metadata keeps every check at its documented status", () => {
    const entry = fixture({ records: 11, positions: 6, source_rows: 14, exclusions: [{ reason: "Multi", count: 3 }] });
    const report = coverage.assess(entry, coverage.countFolds(entry.folds));
    same(report.warnings, []);
    same(statuses(report), { records: "verified", positions: "verified", source: "documented", rows: "unavailable" });
    same(report.checks.map(check => check.statusLabel),
        ["Locally verified", "Locally verified", "Documented upstream", "Unavailable"]);
});

test("inconsistent synthetic metadata raises readable warnings without hiding other checks", () => {
    const entry = fixture({ records: 12, positions: 6, source_rows: 14, exclusions: [{ reason: "Multi", count: 3 }] });
    const report = coverage.assess(entry, coverage.countFolds(entry.folds));
    assert.equal(statuses(report).records, "mismatch");
    assert.equal(statuses(report).positions, "verified");
    assert.equal(report.checks.length, 4);
    same(report.warnings, [
        "Bundled data hold 11 records; the documentation states 12.",
        "The documented source rows minus exclusions (11) differ from the documented retained records (12).",
    ]);
    // A real archive with one dropped row still loads and reports the mismatch.
    const short = clone(archive);
    short.folds[2].rows.pop();
    const shortReport = coverage.assess(sources.assays.avGFP, coverage.countRows(explorer.readAvGfp(short)));
    same(shortReport.warnings, [
        "Bundled data hold 1,083 records; the documentation states 1,084.",
        "Bundled data hold 1,083 records with an ESM-1v score; the documentation states 1,084.",
        "Loaded rows span 1.298941 to 4.113576, median 3.649349; the documentation states 1.298941 to 4.113576, "
            + "median 3.649322.",
    ]);
});

test("missing synthetic metadata is reported as not documented, never as zero", () => {
    const entry = fixture({ positions: 6 });
    const report = coverage.assess(entry, coverage.countFolds(entry.folds));
    assert.equal(statuses(report).records, "unavailable");
    assert.equal(report.checks[0].detail, "No documented total to compare with.");
    same({ ...report.exclusions }, { sourceRows: null, items: null });
    same(report.warnings, []);

    const malformed = coverage.exclusions({ source_rows: -1, exclusions: [{ reason: "Multi" }] });
    same({ ...malformed }, { sourceRows: null, items: null });
    const documentedNone = coverage.exclusions({ source_rows: 9, exclusions: [] });
    same(documentedNone.items, []);

    const noData = coverage.assess(entry, null);
    assert.equal(statuses(noData).positions, "unavailable");
    assert.equal(noData.checks[1].detail, "The bundled data could not be counted.");

    same(coverage.assess(null, null).warnings, ["Source evidence for this assay is unavailable."]);
    assert.equal(coverage.sourceFor(undefined, "avGFP"), null);
    same(coverage.assess({ documented: {} }, null).warnings,
        ["No coverage checks are documented for this assay."]);
});

test("fold summaries and links are validated before use", () => {
    assert.equal(coverage.countFolds([]), null);
    assert.equal(coverage.countFolds(undefined), null);
    assert.equal(coverage.countFolds([{ fold: 1, positions: 2, records: 3 }, { fold: 1, positions: 2, records: 3 }]), null);
    assert.equal(coverage.countFolds([{ fold: 1, positions: 2, records: "3" }]), null);
    assert.equal(coverage.countFolds([{ fold: 1, positions: 2, records: -3 }]), null);
    const real = sources.assays.cgreGFP.folds;
    same({ ...coverage.countFolds(real) }, { records: 1169, positions: 234 });
    // Each corruption keeps the 1,169 / 234 totals, so only per-fold checks can catch it.
    const corrupt = change => { const folds = clone(real); change(folds); return folds; };
    for (const [name, folds] of [
        ["fold 0 instead of fold 1", corrupt(folds => { folds[0].fold = 0; })],
        ["fold 6 instead of fold 5", corrupt(folds => { folds[4].fold = 6; })],
        ["negative records offset elsewhere", corrupt(folds => { folds[0].records = -1; folds[1].records += 238; })],
        ["zero positions offset elsewhere", corrupt(folds => { folds[0].positions = 0; folds[1].positions += 47; })],
        ["more positions than records", corrupt(folds => {
            folds[0].records = 40; folds[0].positions = 47 + 10; folds[1].records += 197; folds[1].positions -= 10;
        })],
        ["a sixth fold", [...clone(real), { fold: 6, positions: 1, records: 1 }]],
        ["a missing fold", clone(real).slice(1)],
    ]) {
        assert.equal(coverage.countFolds(folds), null, name);
        const report = coverage.assess({ ...sources.assays.cgreGFP, folds }, coverage.countFolds(folds));
        assert.equal(statuses(report).records, "unavailable", name);
        assert.equal(statuses(report).positions, "unavailable", name);
    }
    const entry = fixture({ records: 11, positions: 6 });
    entry.checks[0].status = "certain";
    entry.checks[1].status = "mismatch";
    entry.checks[2].evidence = [
        { label: "Audit", href: "../docs/audit.md" },
        { label: "Script", href: "javascript:alert(1)" },
        { label: "Remote", href: "https://doi.org/10.7554/eLife.75842" },
        { label: "", href: "../x" },
    ];
    const report = coverage.assess(entry, coverage.countFolds(entry.folds));
    assert.equal(statuses(report).records, "unavailable");
    assert.equal(statuses(report).positions, "unavailable");
    same(report.checks[2].evidence.map(link => link.label), ["Audit", "Remote"]);
});

test("the score range is recomputed from the loaded rows, not trusted from the build", () => {
    const entry = sources.assays.avGFP;
    const noRows = coverage.assess(entry, null);
    assert.equal(statuses(noRows).range, "unavailable");
    assert.equal(noRows.checks.find(check => check.id === "range").detail,
        "The loaded rows could not be read, so the range was not recomputed.");

    const changed = clone(archive);
    const brightest = changed.folds.flatMap(fold => fold.rows).reduce((a, b) => (b.measured > a.measured ? b : a));
    brightest.measured = 4.2;
    const report = coverage.assess(entry, coverage.countRows(explorer.readAvGfp(changed)));
    assert.equal(statuses(report).range, "mismatch");
    assert.equal(statuses(report).records, "verified");
    same(report.warnings, ["Loaded rows span 1.298941 to 4.200000, median 3.649322; "
        + "the documentation states 1.298941 to 4.113576, median 3.649322."]);

    const missing = coverage.assess({ ...entry, documented: { ...entry.documented, score_range: undefined } },
        coverage.countRows(explorer.readAvGfp(archive)));
    assert.equal(statuses(missing).range, "unavailable");
    same(coverage.scoreRange([{ measurement: 3 }, { measurement: 1 }, { measurement: 2 }, { measurement: 10 }]), [1, 2.5, 10]);
    assert.equal(coverage.scoreRange([]), null);
});

test("every bundled evidence link points to a tracked file or an HTTPS source", () => {
    for (const entry of Object.values(sources.assays)) {
        const links = [...entry.evidence, ...entry.checks.flatMap(check => check.evidence)];
        assert(links.length > 0);
        for (const link of links) {
            assert(coverage.isLink(link), link.href);
            if (link.href.startsWith("../")) {
                assert.doesNotThrow(() => read(link.href.slice(3).split("#")[0]), link.href);
            }
        }
    }
});
