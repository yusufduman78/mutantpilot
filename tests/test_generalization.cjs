const assert = require("node:assert/strict");
const { readFileSync } = require("node:fs");
const { join } = require("node:path");
const { test } = require("node:test");
const { runInNewContext } = require("node:vm");

const read = path => readFileSync(join(__dirname, "..", path), "utf8");
const window = {};
runInNewContext(read("demo/generalization-data.js") + "\n" + read("demo/generalization-logic.js"), { window });
const { prepare, formatCell, compareProtocols, summarize } = window.GENERALIZATION;
const data = window.GENERALIZATION_DATA;
const plain = value => JSON.parse(JSON.stringify(value));
const copy = () => plain(data);
const view = prepare(data);
const method = (name, bundleView = view) => bundleView.methods.find(entry => entry.name === name);
const shown = (name, assay, metric) => formatCell(method(name).cells[assay][metric], metric);

test("the coverage table reproduces the published seed 42 values", () => {
    const expected = {
        "Amino-acid pair mean": { avGFP: ["0.2228", "3.110"], cgreGFP: ["0.3969", "3.800"] },
        "Pair mean + ESM-1v": { avGFP: ["0.2392", "3.000"], cgreGFP: ["0.4010", "3.800"] },
        "Published ESM-1v": { avGFP: ["0.0512", "2.800"], cgreGFP: ["0.0012", "3.200"] },
        "RidgeCV": { avGFP: ["0.2888", "Not reported"], cgreGFP: ["Not evaluated", "Not evaluated"] },
        "Gradient boosting": { avGFP: ["0.2829", "Not reported"], cgreGFP: ["Not evaluated", "Not evaluated"] },
        "Random forest": { avGFP: ["0.3174", "4.000"], cgreGFP: ["Not evaluated", "Not evaluated"] },
        "Random choice (expected)": { avGFP: ["Not applicable", "2.560"], cgreGFP: ["Not applicable", "2.566"] },
    };
    assert.deepEqual(plain(view.methods.map(entry => entry.name)), Object.keys(expected));
    for (const [name, assays] of Object.entries(expected)) {
        for (const [assay, [rank, hits]] of Object.entries(assays)) {
            assert.equal(shown(name, assay, "spearman"), rank, name + " " + assay + " Spearman");
            assert.equal(shown(name, assay, "hits"), hits, name + " " + assay + " hits");
        }
    }
    assert.deepEqual(plain(view.assays.map(({ name, records, positions }) => [name, records, positions])),
        [["avGFP", 1084, 233], ["cgreGFP", 1169, 234]]);
});

test("each method is labelled as team-fitted, published or random", () => {
    assert.deepEqual(plain(Object.fromEntries(view.methods.map(entry => [entry.name, entry.kind]))), {
        "Amino-acid pair mean": "team-fitted",
        "Pair mean + ESM-1v": "team-fitted",
        "Published ESM-1v": "published",
        "RidgeCV": "team-fitted",
        "Gradient boosting": "team-fitted",
        "Random forest": "team-fitted",
        "Random choice (expected)": "random",
    });
    assert.equal(method("Published ESM-1v").kindLabel, "Published score");
});

test("missing RidgeCV and boosting hit counts stay missing rather than zero", () => {
    for (const name of ["RidgeCV", "Gradient boosting"]) {
        const cell = method(name).cells.avGFP.hits;
        assert.equal(cell.status, "not-reported");
        assert.equal(cell.value, undefined);
        assert.match(cell.reason, /random forest ablation/);
        assert.notEqual(formatCell(cell, "hits"), "0.000");
    }
    assert.deepEqual(plain(summarize(view).counts),
        { "reported": 18, "not-reported": 2, "not-evaluated": 6, "not-applicable": 2 });
});

test("a method missing from an assay is reported as a data error, not as a blank", () => {
    const bundle = copy();
    delete bundle.methods.find(entry => entry.name === "RidgeCV").cells.avGFP.hits;
    assert.throws(() => prepare(bundle), /Missing RidgeCV avGFP hits/);

    const valueless = copy();
    delete valueless.methods[0].cells.cgreGFP.spearman.value;
    assert.throws(() => prepare(valueless), /Missing value for Amino-acid pair mean cgreGFP spearman/);

    const smuggled = copy();
    smuggled.methods.find(entry => entry.name === "RidgeCV").cells.avGFP.hits.value = 0;
    assert.throws(() => prepare(smuggled), /Unexpected value/);

    const unexplained = copy();
    delete unexplained.methods.find(entry => entry.name === "Gradient boosting").cells.cgreGFP.hits.reason;
    assert.throws(() => prepare(unexplained), /Missing reason/);

    const duplicate = copy();
    duplicate.methods.push(duplicate.methods[0]);
    assert.throws(() => prepare(duplicate), /Duplicate method/);

    const unknown = copy();
    unknown.methods[0].kind = "transfer";
    assert.throws(() => prepare(unknown), /Unknown kind/);
});

test("the published ProteinGym scores use an incompatible protocol and are never pooled", () => {
    const rows = view.literature.rows;
    assert.deepEqual(plain(rows.map(row => [row.assay, row.published.value, row.published.records,
        row.published.singles, row.published.multiples])),
    [["avGFP", 0.103, 51714, 1084, 50630], ["cgreGFP", 0.064, 24515, 1169, 23346]]);
    assert.deepEqual(plain(rows.map(row => row.team.value.toFixed(4))), ["0.0512", "0.0012"]);
    for (const row of rows) {
        assert.equal(row.comparable, false);
        assert.deepEqual(plain(row.differences), ["records scored", "averaging"]);
        assert.equal(row.team.records, row.published.singles);
    }
    assert.equal(summarize(view).pooled, 0);
    assert.match(view.literature.commit, /^[0-9a-f]{40}$/);
});

test("a comparison with a matching protocol is supported", () => {
    const protocol = { metric: "Spearman", record_set: "single substitutions", averaging: "fold weighted", records: 1084 };
    assert.deepEqual(plain(compareProtocols(protocol, { ...protocol })), { comparable: true, differences: [] });
    assert.deepEqual(plain(compareProtocols(protocol, { ...protocol, metric: "NDCG" }).differences), ["metric"]);
    assert.deepEqual(plain(compareProtocols(protocol, { ...protocol, records: 1083 }).differences), ["record count"]);
    assert.throws(() => compareProtocols(protocol, { records: 1084 }), /Incomplete protocol/);

    const bundle = copy();
    const row = bundle.literature.rows[0];
    row.published = { ...row.published, records: row.team.records, protocol: { ...row.team.protocol } };
    const matched = prepare(bundle).literature.rows[0];
    assert.equal(matched.comparable, true);
    assert.equal(summarize(prepare(bundle)).pooled, 1);
});

test("validation units separate within-panel holdouts from cross-protein testing", () => {
    const { within, cross } = view.comparisons;
    assert.ok(within.every(row => row.status === "supported" && row.splits > 0 && row.sources.length));
    assert.deepEqual(plain(within.map(row => [row.assays.join("+"), row.splits])),
        [["avGFP", 31], ["cgreGFP", 31], ["avGFP", 1], ["avGFP", 6], ["avGFP+cgreGFP", 1]]);
    assert.match(within[0].repeats, /seed 42\) \+ 30 reshuffled splits \(seeds 100–129\)/);
    assert.match(within[3].repeats, /\+ 5 reshuffled splits \(seeds 100–104\)/);
    assert.match(within[4].repeats, /^50 training draws at each of 10%, 25%, 50%/);
    for (const row of within) assert.match(row.unit, /same assay|each assay fitted separately/);
    assert.deepEqual(plain(cross.map(row => [row.status, row.splits, row.sources.length])), [["not-run", 0, 0]]);
    assert.equal(summarize(view).crossSupported, 0);

    const claimed = copy();
    claimed.comparisons.cross[0].status = "supported";
    assert.throws(() => prepare(claimed), /Cross-protein comparison without evidence/);

    const hollow = copy();
    hollow.comparisons.within[0].sources = [];
    assert.throws(() => prepare(hollow), /Unsupported within-panel comparison/);

    const empty = copy();
    empty.comparisons.cross = [];
    assert.throws(() => prepare(empty), /Missing cross-protein comparisons/);
});

test("every linked archive source exists in the checkout", () => {
    const sources = new Set();
    for (const entry of view.methods) {
        for (const cells of Object.values(entry.cells)) {
            for (const cell of Object.values(cells)) if (cell.source) sources.add(cell.source);
        }
    }
    for (const row of view.comparisons.within) row.sources.forEach(source => sources.add(source));
    for (const row of view.literature.rows) sources.add(row.team.source);
    sources.add(view.literature.extract);
    for (const source of sources) assert.ok(read(source).length > 0, source);
});
