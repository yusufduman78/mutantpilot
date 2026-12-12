const assert = require("node:assert/strict");
const { readFileSync } = require("node:fs");
const { join } = require("node:path");
const { test } = require("node:test");
const { runInNewContext } = require("node:vm");

const window = {};
const source = ["data.js", "study.js"].map((name) =>
    readFileSync(join(__dirname, "..", "demo", name), "utf8")).join("\n");
runInNewContext(source, { window });
const { AVGFP_DEMO: data, AVGFP_STUDY: study } = window;
const settings = { foldId: 3, method: "pair", trainingPercent: 25, budget: 10 };
const json = (value) => JSON.parse(JSON.stringify(value));

runInNewContext(readFileSync(join(__dirname, "..", "demo", "explorer-data.js"), "utf8"), { window });
const explorer = window.GFP_EXPLORER;

test("explorer records and fold summaries match both archived assays", () => {
    const records = explorer.readAvGfp(data);
    assert.equal(records.length, 1084);
    assert.equal(new Set(records.map(record => record.position)).size, 233);
    const archive = readFileSync(join(__dirname, "..", "results", "gfp_rank_vs_recovery.csv"), "utf8");
    const folded = archive.trim().split(/\r?\n/).slice(1).map(line => line.split(","))
        .filter(([, seed]) => seed === "42");
    for (const [assay, , fold, , positions, recordCount] of folded) {
        if (assay === "cgreGFP") {
            const expected = explorer.CGREGFP.find(row => row.fold === Number(fold));
            assert.equal(expected.records, Number(recordCount));
            assert.equal(expected.positions, Number(positions));
        } else {
            const group = explorer.matchingRecords(records, "", Number(fold));
            assert.equal(group.length, Number(recordCount));
            assert.equal(new Set(group.map(record => record.position)).size, Number(positions));
        }
    }
    assert.equal(explorer.CGREGFP.reduce((total, row) => total + row.records, 0), 1169);
    assert.equal(explorer.CGREGFP.reduce((total, row) => total + row.positions, 0), 234);
});

test("explorer filters and bins use the same observed records", () => {
    const records = explorer.readAvGfp(data);
    const matches = explorer.matchingRecords(records, " k3q ", 3);
    assert.equal(matches.length, 1);
    assert.equal(matches[0].id, "K3Q");
    assert.equal(explorer.matchingRecords(records, "K3Q", 1).length, 0);
    const fold = explorer.matchingRecords(records, "", 3);
    const bins = explorer.histogram(fold);
    assert.equal(bins.reduce((total, bin) => total + bin.count, 0), fold.length);
    const edges = explorer.histogram([{ measurement: 1.25 }, { measurement: 1.5 }, { measurement: 4.249 }]);
    assert.equal(edges[0].count, 1);
    assert.equal(edges[1].count, 1);
    assert.equal(edges.at(-1).count, 1);
    assert(explorer.histogram([]).every(bin => bin.count === 0));
});

test("explorer rejects missing, malformed and incomplete archived measurements", () => {
    assert.throws(() => explorer.readAvGfp(undefined), /unavailable/);
    const archive = json(data);
    const record = archive.folds[0].rows[0];
    const original = record.measured;
    for (const invalid of [Infinity, null, "2.0", 1e200]) {
        record.measured = invalid;
        assert.throws(() => explorer.readAvGfp(archive), /invalid or duplicate measurement/);
    }
    record.measured = original;
    archive.folds[0].rows.push(record);
    assert.throws(() => explorer.readAvGfp(archive), /duplicate measurement/);
    archive.folds[0].rows.splice(-2);
    assert.throws(() => explorer.readAvGfp(archive), /incomplete/);
});

test("fractional training never includes held-out positions", () => {
    const selection = study.select(data, settings);
    const saved = json(study.save(data, selection, false));
    const position = (variant) => variant.slice(1, -1);
    const heldOut = new Set(selection.fold.rows.map((row) => position(row.id)));
    assert.equal(saved.training.seed, 1000);
    assert.equal(saved.training.variants.length, 217);
    assert.equal(new Set(saved.training.variants).size, 217);
    assert(saved.training.variants.every((variant) => !heldOut.has(position(variant))));
});

test("sealed and revealed studies round-trip with identical selections", () => {
    const selection = study.select(data, settings);
    for (const revealed of [false, true]) {
        const saved = json(study.save(data, selection, revealed));
        const restored = study.restore(data, saved);
        assert.equal(restored.revealed, revealed);
        assert.deepEqual(json(study.save(data, restored.selection, restored.revealed)), saved);
        assert(saved.shortlist.every((row) => Object.keys(row).join() === "id,score"));
        assert.equal(saved.result !== null, revealed);
    }
});

test("published ESM-1v scores record no training subset", () => {
    const selection = study.select(data, { ...settings, method: "esm", trainingPercent: null });
    const saved = json(study.save(data, selection, true));
    assert.equal(saved.training, null);
    assert.equal(study.restore(data, saved).selection.method, "esm");
});

test("imports require a string method identifier", () => {
    const selection = study.select(data, { ...settings, method: "esm", trainingPercent: null });
    const saved = json(study.save(data, selection, false));
    assert.throws(
        () => study.restore(data, { ...saved, method: ["pair"], methodVersion: "pair-mean-v1" }),
        /method version/,
    );
});

test("imports reject inconsistent versions, training IDs, shortlist scores, or results", () => {
    const saved = json(study.save(data, study.select(data, settings), true));
    assert.throws(() => study.restore(data, { ...saved, datasetVersion: "other" }), /version/);
    assert.throws(() => study.restore(data, { ...saved, methodVersion: "other" }), /version/);
    for (const change of [
        { training: { ...saved.training, variants: saved.training.variants.slice(1) } },
        { shortlist: saved.shortlist.map((row) => ({ ...row, score: row.score + 1 })) },
        { result: { ...saved.result, brightHits: saved.result.brightHits + 1 } },
    ]) {
        assert.throws(() => study.restore(data, { ...saved, ...change }), /did not match/);
    }
});

runInNewContext(readFileSync(join(__dirname, "..", "demo", "history.js"), "utf8"), { window });
const history = window.AVGFP_HISTORY;
test("uploaded example histories reproduce the archived shortlists across folds", () => {
    for (const fold of data.folds) {
        for (const percent of [10, 100]) {
            const rows = history.parse(fold, history.example(fold, percent));
            assert.equal(rows.length, fold.trainingCounts[percent]);
            const actual = history.select(fold, rows, 25);
            const reference = study.select(data, { foldId: fold.id, method: "pair", budget: 25, trainingPercent: percent });
            assert.deepEqual(json(actual.rows.map(r => r.id)), json(reference.rows.map(r => r.id)));
        }
    }
});
test("CSV validation rejects held-out records, changed measurements and duplicate records", () => {
    const fold = data.folds[0];
    const [header, first] = history.example(fold, 10).split("\n");
    const held = fold.rows[0];
    for (const line of [held.id + "," + held.measured, first.split(",")[0] + ",999", first + "\n" + first]) {
        assert.throws(() => history.parse(fold, header + "\n" + line));
    }
    assert.equal(history.parse(fold, header + "\r\n" + first).length, 1);
});

runInNewContext(readFileSync(join(__dirname, "..", "demo", "scenarios", "catalog.js"), "utf8"), { window });

test("prepared scenario files match their in-app examples and documented results", () => {
    const expected = {
        "fold-1-budget-10": { hits: [0, 1], random: "1.02", shared: 0 },
        "fold-2-budget-25": { hits: [2, 3], random: "2.57", shared: 3 },
    };
    assert.deepEqual(json(window.AVGFP_SCENARIOS.map((scenario) => scenario.id)), Object.keys(expected));
    for (const scenario of window.AVGFP_SCENARIOS) {
        const fold = data.folds.find((item) => item.id === scenario.fold);
        const files = ["history-a-10-percent.csv", "history-b-100-percent.csv"];
        const selections = files.map((name, index) => {
            const percent = index === 0 ? 10 : 100;
            const csv = readFileSync(join(__dirname, "..", "demo", "scenarios", scenario.id, name), "utf8");
            assert.equal(csv.replace(/\r\n/g, "\n"), history.example(fold, percent));
            return history.select(fold, history.parse(fold, csv), scenario.budget);
        });
        const [first, second] = selections;
        const firstIds = new Set(first.rows.map((row) => row.id));
        assert.equal(second.rows.filter((row) => firstIds.has(row.id)).length, expected[scenario.id].shared);
        assert.deepEqual(selections.map((selection) => study.result(selection).brightHits), expected[scenario.id].hits);
        assert.equal(study.result(first).randomExpectedHits.toFixed(2), expected[scenario.id].random);
    }
});
