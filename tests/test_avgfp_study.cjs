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

runInNewContext(["explorer-data.js", "explorer-sources.js"].map((name) =>
    readFileSync(join(__dirname, "..", "demo", name), "utf8")).join("\n"), { window });
const explorer = window.GFP_EXPLORER;
const cgreGfpFolds = window.GFP_SOURCES.assays.cgreGFP.folds;

test("explorer records and fold summaries match both archived assays", () => {
    const records = explorer.readAvGfp(data);
    assert.equal(records.length, 1084);
    assert.equal(new Set(records.map(record => record.position)).size, 233);
    const archive = readFileSync(join(__dirname, "..", "results", "gfp_rank_vs_recovery.csv"), "utf8");
    const folded = archive.trim().split(/\r?\n/).slice(1).map(line => line.split(","))
        .filter(([, seed]) => seed === "42");
    for (const [assay, , fold, , positions, recordCount] of folded) {
        if (assay === "cgreGFP") {
            const expected = cgreGfpFolds.find(row => row.fold === Number(fold));
            assert.equal(expected.records, Number(recordCount));
            assert.equal(expected.positions, Number(positions));
        } else {
            const group = explorer.matchingRecords(records, "", Number(fold));
            assert.equal(group.length, Number(recordCount));
            assert.equal(new Set(group.map(record => record.position)).size, Number(positions));
        }
    }
    assert.equal(cgreGfpFolds.reduce((total, row) => total + row.records, 0), 1169);
    assert.equal(cgreGfpFolds.reduce((total, row) => total + row.positions, 0), 234);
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

test("explorer rejects missing, malformed and empty archived measurements", () => {
    assert.throws(() => explorer.readAvGfp(undefined), /unavailable/);
    const archive = json(data);
    const record = archive.folds[0].rows[0];
    const original = record.measured;
    for (const invalid of [Infinity, null, "2.0", 1e200]) {
        record.measured = invalid;
        assert.throws(() => explorer.readAvGfp(archive), /invalid measurement/);
    }
    record.measured = original;
    archive.folds[0].rows.push(record);
    assert.throws(() => explorer.readAvGfp(archive), /duplicate variant ID/);
    archive.folds[0].rows.splice(-2);
    // A short archive still loads; explorer-coverage.js reports the count mismatch instead.
    assert.equal(explorer.readAvGfp(archive).length, 1083);
    for (const fold of archive.folds) fold.rows = [];
    assert.throws(() => explorer.readAvGfp(archive), /no measurements/);
});

test("explorer rejects malformed IDs, missing scores and positions split between folds", () => {
    const archive = json(data);
    const [first, second] = archive.folds;
    const record = first.rows[0];
    first.rows[0] = { ...record, id: "bad" };
    assert.throws(() => explorer.readAvGfp(archive), /invalid variant ID/);
    first.rows[0] = { ...record, esm: null };
    assert.throws(() => explorer.readAvGfp(archive), /invalid ESM-1v score/);
    first.rows[0] = record;

    // Move a unique ID while keeping another measurement at its position in fold 1.
    const index = first.rows.findIndex((row, i) =>
        first.rows.some((other, j) => i !== j && row.id.slice(1, -1) === other.id.slice(1, -1)));
    assert.notEqual(index, -1);
    second.rows.push(...first.rows.splice(index, 1));
    assert.throws(() => explorer.readAvGfp(archive), /more than one test fold/);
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

test("study library recovers named drafts and protects existing records on failed import or write", async () => {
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
    const replay = await library.importRecord(legacy, "legacy.json");
    assert.equal(replay.title, "legacy");
    assert.equal(library.details(replay.kind, replay.snapshot).results.length, 0);
    await assert.rejects(() => library.importRecord(legacy, "duplicate.json"), /identical replay/);

    const firstFold = data.folds[0];
    const draft = {
        foldId: firstFold.id,
        datasetVersion: data.datasetVersion,
        budget: 10,
        histories: [firstFold.trainingIds.slice(0, 4), null],
        labels: ["A.csv", ""],
        revealed: false,
    };
    const custom = await library.save("Custom study", "history", { ...draft, hiddenOutcome: 12 });
    const backup = json(custom);
    assert.deepEqual(backup.snapshot.histories, json(draft.histories));
    assert.equal("hiddenOutcome" in backup.snapshot, false);
    await assert.rejects(() => library.importRecord(backup, "copy.json"), /same record|already in the library/);
    await assert.rejects(() => library.importRecord({ ...backup, version: 2 }, "bad.json"), /unsupported/);
    const prior = raw;
    failWrites = true;
    await assert.rejects(() => library.save("Renamed", "history", draft, custom), /Existing records were kept/);
    assert.equal(raw, prior);
    failWrites = false;
    const revealed = await library.save("Renamed", "history", { ...draft, revealed: true }, custom);
    assert.equal(revealed.id, custom.id);
    assert.equal(library.details(revealed.kind, revealed.snapshot).results.length, 2);
    assert.equal(library.list().length, 2);

    const latest = raw;
    await assert.rejects(() => library.save("Stale draft", "history", draft, custom), /changed since/);
    await assert.rejects(() => library.remove(custom), /changed since/);
    await assert.rejects(() => library.save("Older session", "history", draft, { id: custom.id }), /changed since/);
    assert.equal(raw, latest);
    const copy = await library.save("Draft copy", "history", draft);
    assert.notEqual(copy.id, custom.id);
    assert.equal(library.list().find(item => item.id === custom.id).snapshot.revealed, true);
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
    for (const text of [data.datasetVersion, "Sarkisyan", "report/mutantpilot-report.md", "Single-fold archived run",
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

test("restored library reports use the saved state and download failures preserve storage and active study", async () => {
    let stored = null;
    const localWindow = { ...window, crypto: require("node:crypto").webcrypto,
        localStorage: { getItem: () => stored, setItem: (_, value) => { stored = value; } } };
    const context = { window: localWindow, document: { createElement: () => ({}) }, Blob,
        URL: { createObjectURL() { throw new Error("Object URL unavailable"); } } };
    for (const name of ["study-library.js", "report-integrity.js", "report-export.js", "report-download.js"]) {
        runInNewContext(readFileSync(join(__dirname, "..", "demo", name), "utf8"), context);
    }
    const library = localWindow.MUTANTPILOT_LIBRARY;
    const selection = study.select(data, settings);
    for (const revealed of [false, true]) {
        const saved = await library.save("Library copy", "replay", study.save(data, selection, revealed));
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

const integrity = require("../demo/report-integrity.js");

test("versioned manifests cover the exact UTF-8 bytes without copying private metadata", async () => {
    const record = {
        title: 'Course <b>"A"</b> & β', kind: "replay",
        snapshot: study.save(data, study.select(data, settings), false),
        namedStudy: { id: "private-id", updatedAt: "2026-12-11T01:02:03Z" },
    };
    const { html } = report(record);
    assert.match(html, /Based on saved revision<\/dt><dd>2026-12-11T01:02:03.000Z/);
    assert.match(html, /Method version<\/dt><dd>pair-mean-v1/);
    assert.match(html, /Course &lt;b&gt;&quot;A&quot;&lt;\/b&gt; &amp; β/);
    assert(!html.includes("private-id"));
    const bytes = Buffer.from(html);
    const manifest = await integrity.manifest(bytes);
    const expected = require("node:crypto").createHash("sha256").update(bytes).digest("hex");
    assert.deepEqual(manifest, {
        format: "mutantpilot-report-manifest", version: 1, bytes: bytes.length, sha256: expected,
    });
    const text = JSON.stringify(manifest);
    assert.equal(await integrity.verify(bytes, text), expected);
    assert.deepEqual(await integrity.manifest(Buffer.from(report(record).html)), manifest);
    await assert.rejects(integrity.verify(Buffer.from(html.replace("Course", "course")), text), /Mismatch/);
    await assert.rejects(integrity.verify(Buffer.from(html + "\n"), text), /Mismatch/);
    const revealed = study.save(data, study.select(data, settings), true);
    await assert.rejects(integrity.verify(Buffer.from(report({ ...record, snapshot: revealed }).html), text), /Mismatch/);
});

test("legacy metadata is unavailable and old or malformed formats cannot claim verification", async () => {
    const snapshot = study.save(data, study.select(data, settings), false);
    const saved = { kind: "replay", format: "mutantpilot-study-record", snapshot };
    const { html } = report(saved);
    assert.match(html, /Saved revision<\/dt><dd>Unavailable/);
    assert.match(html, /Method version<\/dt><dd>Unavailable/);
    const legacy = Buffer.from(html.replace(integrity.marker, ""));
    const manifest = await integrity.manifest(legacy);
    await assert.rejects(integrity.verify(legacy, JSON.stringify(manifest)), /metadata unavailable/);
    for (const change of [{ version: 2 }, { format: "study" }, { extra: true }, { sha256: "invalid" }, { bytes: -1 }]) {
        await assert.rejects(integrity.verify(legacy, JSON.stringify({ ...manifest, ...change })), /Unsupported manifest/);
    }
    await assert.rejects(integrity.verify(legacy, "{"), /Cannot read/);
});

test("library and working revisions stay distinct, even when they share a title", async () => {
    const snapshot = study.save(data, study.select(data, settings), false);
    const saved = { kind: "replay", format: "mutantpilot-study-record", snapshot,
        title: "Shared name", methodVersion: snapshot.methodVersion, updatedAt: exportedAt };
    const newer = { ...saved, updatedAt: "2026-12-13T10:15:30.000Z" };
    const active = { title: saved.title, kind: "replay", snapshot, namedStudy: { updatedAt: saved.updatedAt } };
    const hashes = new Set();
    for (const record of [saved, newer, active]) {
        const { html } = report(record);
        assert(html.includes(record === active ? "Current workspace" : "Library revision"));
        hashes.add((await integrity.manifest(Buffer.from(html))).sha256);
    }
    assert.equal(hashes.size, 3);
});
