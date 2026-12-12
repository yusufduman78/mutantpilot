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

test("history drafts restore eligible subsets and reject stale or invalid inputs", () => {
    const fold = data.folds[0];
    const subset = fold.trainingIds.slice(0, 8);
    const draft = {
        foldId: fold.id,
        budget: 10,
        datasetVersion: data.datasetVersion,
        histories: [subset, null],
        revealed: false,
    };
    const restored = history.restoreDraft(draft);
    assert.equal(restored.fold.id, fold.id);
    assert.deepEqual(json(restored.histories[0].map(row => row.id)), json(subset));
    assert.equal(restored.histories[1], null);
    assert.throws(() => history.restoreDraft({ ...draft, datasetVersion: "stale" }), /current archive/);
    assert.throws(() => history.restoreDraft({ ...draft, histories: [[fold.rows[0].id], null] }), /invalid historical/);
    assert.throws(() => history.restoreDraft({ ...draft, histories: [[subset[0], subset[0]], null] }), /invalid historical/);
    assert.throws(() => history.restoreDraft({ ...draft, histories: [null, null], revealed: true }), /no|does not/);
});

test("study library recovers named drafts and protects existing records on failed import or write", () => {
    let raw = null;
    let failWrites = false;
    window.crypto = require("node:crypto").webcrypto;
    window.localStorage = {
        getItem: () => raw,
        setItem: (_, value) => {
            if (failWrites) throw new Error("quota");
            raw = value;
        },
    };
    runInNewContext(readFileSync(join(__dirname, "..", "demo", "study-library.js"), "utf8"), { window });
    const library = window.MUTANTPILOT_LIBRARY;
    const legacy = json(study.save(data, study.select(data, settings), false));
    const replay = library.importRecord(legacy, "legacy.json");
    assert.equal(replay.title, "legacy");
    assert.equal(library.details(replay.kind, replay.snapshot).results.length, 0);
    assert.throws(() => library.importRecord(legacy, "duplicate.json"), /identical replay/);

    const firstFold = data.folds[0];
    const draft = {
        foldId: firstFold.id,
        datasetVersion: data.datasetVersion,
        budget: 10,
        histories: [firstFold.trainingIds.slice(0, 4), null],
        labels: ["A.csv", ""],
        revealed: false,
    };
    const custom = library.save("Custom study", "history", { ...draft, hiddenOutcome: 12 });
    const backup = json(custom);
    assert.deepEqual(backup.snapshot.histories, json(draft.histories));
    assert.equal("hiddenOutcome" in backup.snapshot, false);
    assert.throws(() => library.importRecord(backup, "copy.json"), /same record|already in the library/);
    assert.throws(() => library.importRecord({ ...backup, version: 2 }, "bad.json"), /unsupported/);
    const prior = raw;
    failWrites = true;
    assert.throws(() => library.save("Renamed", "history", draft, custom.id), /Existing records were kept/);
    assert.equal(raw, prior);
    failWrites = false;
    const revealed = library.save("Renamed", "history", { ...draft, revealed: true }, custom.id);
    assert.equal(revealed.id, custom.id);
    assert.equal(library.details(revealed.kind, revealed.snapshot).results.length, 2);
    assert.equal(library.list().length, 2);
});

const { createReport } = require("../demo/report-export.js");
const exportedAt = "2026-12-12T10:15:30.000Z";
const report = record => createReport(record, { data, study, history }, exportedAt);

function verifyReport({ html, filename }, fold, budget, revealed) {
    const state = revealed ? "Revealed" : "Sealed";
    assert(filename.endsWith(`-fold-${fold.id}-budget-${budget}-${state.toLowerCase()}-report.html`));
    for (const [name, value] of [
        ["Assay", "avGFP"], ["Test fold", fold.id], ["Selection budget", budget],
        ["Held-out test panel", `${fold.rows.length} records`], ["Reveal state", state], ["Exported (UTC)", exportedAt],
    ]) assert(html.includes(`<dt>${name}</dt><dd>${value}</dd>`), name);
    for (const text of [data.datasetVersion, "Sarkisyan", "docs/course-report.md", "Single-fold archived run",
        "standalone model-training runner", "Five-fold reference benchmark"]) assert(html.includes(text), text);
    assert.match(html, /<style>[\s\S]*@media print[\s\S]*thead \{ display: table-header-group; \}/);
    assert.doesNotMatch(html, /<(?:script|link|img|iframe|object|embed)\b|\bsrc\s*=|https?:\/\/|url\(|@import|[A-Z]:[\\/]|\/(?:Users|home)\/|file:\/\//i);
    const reference = data.summary.find(item => item.budget === budget);
    assert(html.includes(`Random selection: ${reference.random.toFixed(2)}</li>`));
    if (!revealed) {
        assert.doesNotMatch(html, /Observed bright hits|Expected bright hits for random selection|hit rate|Measured fluorescence|Bright credit|brightWeight/i);
        for (const row of fold.rows) assert(!html.includes(String(row.measured)), `Leaked measurement for ${row.id}`);
    }
}

function verifyList(html, name, selection, revealed, overlap) {
    const section = html.split(`<section class="shortlist"><h2>${name}</h2>`)[1].split("</section>")[0];
    const rows = [...section.matchAll(/<tbody>([\s\S]*?)<\/tbody>/g)];
    assert.equal(rows.length, 1);
    const cells = [...rows[0][1].matchAll(/<tr>(.*?)<\/tr>/g)].map(match =>
        [...match[1].matchAll(/<td>(.*?)<\/td>/g)].map(cell => cell[1]));
    assert.deepEqual(cells, json(selection.rows.map((row, i) => {
        const expected = [String(i + 1), row.id, row.score.toFixed(3)];
        if (overlap) expected.push(overlap.has(row.id) ? "Shared" : "Only in " + name);
        if (revealed) expected.push(String(row.measured), String(row.brightWeight));
        return expected;
    })));
    if (revealed) {
        const { brightHits, randomExpectedHits } = study.result(selection);
        assert(section.includes(`Observed bright hits: ${brightHits.toFixed(2)} of ${selection.budget}`));
        assert(section.includes(`(${(100 * brightHits / selection.budget).toFixed(2)}% hit rate)`));
        assert(section.includes(`Expected bright hits for random selection: ${randomExpectedHits.toFixed(2)}`));
        assert(html.includes("Ties at the measured cutoff share the remaining credit"));
    }
}

for (const scenario of window.AVGFP_SCENARIOS) {
    test(`${scenario.id} reports reproduce both CSV lists, overlap and revealed screen results`, () => {
        const fold = data.folds.find(item => item.id === scenario.fold);
        const labels = ["history-a-10-percent.csv", "history-b-100-percent.csv"];
        const inputs = labels.map(file => history.parse(fold,
            readFileSync(join(__dirname, "..", "demo", "scenarios", scenario.id, file), "utf8")));
        const [a, b] = inputs.map(rows => history.select(fold, rows, scenario.budget));
        const overlap = new Set(a.rows.filter(row => b.rows.some(other => other.id === row.id)).map(row => row.id));
        for (const revealed of [false, true]) {
            const snapshot = { datasetVersion: data.datasetVersion, foldId: fold.id, budget: scenario.budget,
                labels, histories: inputs.map(rows => rows.map(row => row.id)), revealed };
            const output = report({ kind: "history", title: scenario.label, snapshot });
            verifyReport(output, fold, scenario.budget, revealed);
            assert(output.html.includes("Training-history replay / amino acid pair mean"));
            assert(output.html.includes(`Overlap: ${overlap.size} of ${scenario.budget} shared selections. Each history has ${scenario.budget - overlap.size} unique selections.`));
            for (const [index, selection] of [a, b].entries()) {
                assert(output.html.includes(`${labels[index]} · ${inputs[index].length} of ${fold.trainingIds.length} training records`));
                verifyList(output.html, index ? "History B" : "History A", selection, revealed, overlap);
            }
        }
    });
}

test("single-fold reports preserve the active title, ranking method, training count and reveal state", () => {
    for (const method of ["pair", "esm"]) {
        const selection = study.select(data, { ...settings, method, trainingPercent: method === "esm" ? null : 25 });
        for (const revealed of [false, true]) {
            const record = { kind: "replay", title: "Instructor copy", snapshot: study.save(data, selection, revealed) };
            const output = report(record);
            verifyReport(output, selection.fold, selection.budget, revealed);
            verifyList(output.html, "Shortlist", selection, revealed);
            assert(output.html.includes("<h1>Instructor copy</h1>"));
            assert(output.filename.startsWith("instructor-copy-fold-3-budget-10-"));
            assert(output.html.includes(method === "esm" ? "0 training records used" : "217 of 868 training records (25%)"));
            const percent = selection.trainingPercent ?? 100;
            const benchmark = data.summary.find(item => item.budget === selection.budget);
            assert(output.html.includes(`Pair mean (${percent}% training): ${benchmark.pair[percent].toFixed(2)}`));
        }
    }
});

test("sealed file is byte-identical when every held-out measurement and bright outcome changes", () => {
    const selection = study.select(data, settings);
    const record = { kind: "replay", snapshot: study.save(data, selection, false) };
    const altered = json(data);
    const fold = altered.folds.find(item => item.id === settings.foldId);
    fold.brightCount = 999;
    fold.rows.forEach((row, index) => { row.measured = 123456 + index; row.brightWeight = 0.912345; });
    assert.equal(createReport(record, { data: altered, study, history }, exportedAt).html, report(record).html);
});

test("report titles and imported CSV labels are escaped as text and local paths are omitted", () => {
    const title = `<script>alert("xss")</script> & <b>"bold"</b> 'test'`;
    const escaped = "&lt;script&gt;alert(&quot;xss&quot;)&lt;/script&gt; &amp; &lt;b&gt;&quot;bold&quot;&lt;/b&gt; &#39;test&#39;";
    const fold = data.folds[0];
    const snapshot = { datasetVersion: data.datasetVersion, foldId: fold.id, budget: 5, revealed: true,
        labels: ["", title], histories: [null, fold.trainingIds.slice(0, 3)] };
    const output = report({ kind: "history", title, snapshot });
    assert(output.html.includes(`<h1>${escaped}</h1>`));
    assert(output.html.includes(`<p>${escaped} · 3 of`));
    assert.match(output.filename, /^[a-z0-9-]+\.html$/);
    verifyReport(output, fold, 5, true);
    for (const path of ["C:\\Users\\Alice\\a.csv", "/Users/alice/a.csv", "/home/alice/a.csv", "file:///private/a.csv"]) {
        const portable = report({ kind: "history", title: path, snapshot: { ...snapshot, labels: ["", path] } });
        assert(!portable.html.includes(path));
        assert(!portable.filename.includes("alice"));
    }
});

test("restored library reports use the saved state and download failures preserve storage and active study", () => {
    let stored = null;
    const localWindow = { ...window, crypto: require("node:crypto").webcrypto,
        localStorage: { getItem: () => stored, setItem: (_, value) => { stored = value; } } };
    const context = { window: localWindow, document: { createElement: () => ({}) }, Blob,
        URL: { createObjectURL() { throw new Error("Object URL unavailable"); } } };
    for (const name of ["study-library.js", "report-export.js", "report-download.js"]) {
        runInNewContext(readFileSync(join(__dirname, "..", "demo", name), "utf8"), context);
    }
    const library = localWindow.MUTANTPILOT_LIBRARY;
    const selection = study.select(data, settings);
    for (const revealed of [false, true]) {
        const saved = library.save("Library copy", "replay", study.save(data, selection, revealed));
        const record = library.validate(library.list().find(item => item.id === saved.id));
        const before = stored;
        const active = JSON.stringify(record);
        const output = report(record);
        verifyReport(output, selection.fold, selection.budget, revealed);
        verifyList(output.html, "Shortlist", selection, revealed);
        assert(output.html.includes("<h1>Library copy</h1>"));
        const status = {};
        localWindow.downloadStudyReport(() => record, status);
        assert.match(status.textContent, /Could not export HTML report.*Object URL unavailable/);
        localWindow.downloadStudyReport(() => null, status);
        assert.match(status.textContent, /Build a shortlist/);
        assert.throws(() => report({ ...record, snapshot: { ...record.snapshot, datasetVersion: "stale" } }), /version/);
        assert.equal(JSON.stringify(record), active);
        assert.equal(stored, before);
    }
});
