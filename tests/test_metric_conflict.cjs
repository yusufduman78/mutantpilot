const assert = require("node:assert/strict");
const { readFileSync } = require("node:fs");
const { join } = require("node:path");
const { test } = require("node:test");
const { runInNewContext } = require("node:vm");

const read = path => readFileSync(join(__dirname, "..", path), "utf8");
const window = {};
runInNewContext(read("demo/metric-conflict-data.js") + "\n" + read("demo/metric-conflict-logic.js"), { window });
const { prepare, summarize, classify, direction, tolerance, categories } = window.METRIC_CONFLICT;
const data = window.METRIC_CONFLICT_DATA;
const clone = value => JSON.parse(JSON.stringify(value));
// Bundle values come from a separate VM realm, so compare plain copies.
const plain = clone;

function synthetic(repeats, overrides = {}) {
    return {
        selection_budget: 25,
        folds_per_split: 5,
        original_split_seed: 42,
        repeated_split_seeds: repeats.map(repeat => repeat.seed),
        baseline_method: "Baseline",
        adjusted_method: "Adjusted",
        metric_units: { spearman: "change in rho", hits: "change in hits" },
        assays: {
            testGFP: {
                records: 10,
                original: { spearman: 0.1, hits: 0.1 },
                repeats,
                ...overrides,
            },
        },
    };
}

test("the archived repeats reproduce the published opposite-direction counts", () => {
    const archive = prepare(data);
    assert.equal(archive.baseline, "Amino-acid pair mean");
    assert.equal(archive.adjusted, "Pair mean + ESM-1v");
    assert.deepEqual(plain(archive.panels.map(panel => panel.name)), ["avGFP", "cgreGFP"]);

    const expected = {
        avGFP: { bothImprove: 11, bothDecline: 1, opposite: 18, tied: 0 },
        cgreGFP: { bothImprove: 17, bothDecline: 3, opposite: 10, tied: 0 },
    };
    for (const panel of archive.panels) {
        const summary = summarize(panel);
        assert.equal(summary.total, 30, panel.name);
        assert.deepEqual(plain(summary.counts), expected[panel.name], panel.name);
        const sum = summary.rows.reduce((total, row) => total + row.count, 0);
        assert.equal(sum, summary.total, panel.name + " rows must cover every split");
        assert.deepEqual(plain(summary.rows.map(row => row.key)),
            plain(categories.map(category => category.key)));
    }
});

test("marginal counts match the archived sensitivity summary and do not imply the joint counts", () => {
    const archive = prepare(data);
    const archived = JSON.parse(read("results/gfp_archived_sensitivity.json"));
    for (const panel of archive.panels) {
        const summary = summarize(panel);
        for (const metric of ["spearman", "hits"]) {
            const repeats = archived.paired_changes[panel.name][metric].repeats;
            assert.equal(summary.marginals[metric].up, repeats.higher, panel.name + " " + metric);
            assert.equal(summary.marginals[metric].down, repeats.lower, panel.name + " " + metric);
            assert.equal(summary.marginals[metric].unchanged, repeats.tied, panel.name + " " + metric);
        }
        // Both metrics improved in more splits than improved together.
        const bothMarginals = Math.min(summary.marginals.spearman.up, summary.marginals.hits.up);
        assert.ok(summary.counts.bothImprove <= bothMarginals, panel.name);
        // cgreGFP improved each metric in 22 splits but both together in only 17.
        if (panel.name === "cgreGFP") assert.ok(summary.counts.bothImprove < bothMarginals);
    }
});

test("the original split is kept apart from the repeats and can be a tie", () => {
    const archive = prepare(data);
    const [avGFP, cgreGFP] = archive.panels;
    assert.equal(avGFP.original.seed, 42);
    assert.equal(avGFP.original.category, "opposite");
    assert.ok(avGFP.original.spearman > 0 && avGFP.original.hits < 0);
    assert.equal(cgreGFP.original.category, "tied");
    assert.equal(cgreGFP.original.hits, 0);
    for (const panel of archive.panels) {
        assert.ok(!panel.repeats.some(repeat => repeat.seed === panel.original.seed));
        assert.equal(summarize(panel).original, panel.original);
    }
});

test("sign convention, tolerance and classification cover every direction pair", () => {
    assert.equal(direction(tolerance), 0);
    assert.equal(direction(2 * tolerance), 1);
    assert.equal(direction(-2 * tolerance), -1);
    assert.throws(() => direction(NaN), /Invalid metric change/);
    assert.equal(classify({ spearman: 1, hits: 1 }), "bothImprove");
    assert.equal(classify({ spearman: -1, hits: -1 }), "bothDecline");
    assert.equal(classify({ spearman: 1, hits: -1 }), "opposite");
    assert.equal(classify({ spearman: -1, hits: 1 }), "opposite");
    for (const change of [{ spearman: 0, hits: 1 }, { spearman: 1, hits: 0 }, { spearman: 0, hits: 0 }]) {
        assert.equal(classify(change), "tied");
    }
});

test("synthetic summaries count each outcome, including ties and an empty panel", () => {
    const repeats = [
        { seed: 1, spearman: 0.2, hits: 0.3 },
        { seed: 2, spearman: -0.2, hits: -0.3 },
        { seed: 3, spearman: 0.2, hits: -0.3 },
        { seed: 4, spearman: -0.2, hits: 0.3 },
        { seed: 5, spearman: 0.2, hits: 0 },
    ];
    const summary = summarize(prepare(synthetic(repeats)).panels[0]);
    assert.equal(summary.total, 5);
    assert.deepEqual(plain(summary.counts), { bothImprove: 1, bothDecline: 1, opposite: 2, tied: 1 });
    assert.deepEqual(plain(summary.rows.map(row => row.share)), [0.2, 0.2, 0.4, 0.2]);
    assert.deepEqual(plain(summary.marginals.hits), { up: 2, down: 2, unchanged: 1 });

    // A panel with no repeats must not divide by zero when reporting shares.
    assert.throws(() => prepare(synthetic([])), /repeated split seeds/);
    const empty = prepare(synthetic([{ seed: 1, spearman: 0.2, hits: 0.3 }]));
    empty.panels[0].repeats = [];
    const emptySummary = summarize(empty.panels[0]);
    assert.equal(emptySummary.total, 0);
    assert.deepEqual(plain(emptySummary.rows.map(row => row.share)), [0, 0, 0, 0]);
});

test("missing, duplicated, unexpected and malformed repeat IDs fail clearly", () => {
    const repeats = [
        { seed: 1, spearman: 0.2, hits: 0.3 },
        { seed: 2, spearman: -0.2, hits: -0.3 },
    ];
    const missing = synthetic(repeats);
    missing.repeated_split_seeds = [1, 2, 3];
    assert.throws(() => prepare(missing), /Missing repeat ID 3 for testGFP/);

    const unexpected = synthetic(repeats);
    unexpected.repeated_split_seeds = [1];
    assert.throws(() => prepare(unexpected), /Unexpected repeat ID 2 for testGFP/);

    const duplicated = synthetic([...repeats, { seed: 1, spearman: 0.1, hits: 0.1 }]);
    duplicated.repeated_split_seeds = [1, 2];
    assert.throws(() => prepare(duplicated), /Duplicate repeat ID 1 for testGFP/);

    for (const seed of [null, "1", 1.5, undefined]) {
        assert.throws(() => prepare(synthetic([{ seed, spearman: 0.2, hits: 0.3 }])),
            /Invalid repeat ID for testGFP|repeated split seeds/);
    }
    for (const bad of [{ spearman: NaN, hits: 0 }, { spearman: 0, hits: Infinity }, { spearman: 0 }]) {
        assert.throws(() => prepare(synthetic([{ seed: 1, ...bad }])), /Invalid (spearman|hits) change/);
    }
    assert.throws(() => prepare(synthetic([{ seed: 1, spearman: 0, hits: 0 }], { repeats: null })),
        /Missing repeats for testGFP/);
});

test("mismatched repeat IDs between the two assay panels fail", () => {
    const mismatched = clone(data);
    mismatched.assays.cgreGFP.repeats[0].seed = 999;
    assert.throws(() => prepare(mismatched), /repeat ID 100 for cgreGFP/);

    const renumbered = clone(data);
    renumbered.assays.avGFP.repeats.pop();
    assert.throws(() => prepare(renumbered), /Missing repeat ID 129 for avGFP/);
});

test("a malformed bundle, original split or record count fails before rendering", () => {
    assert.throws(() => prepare(null), /Missing archive bundle/);
    assert.throws(() => prepare({ repeated_split_seeds: [1], original_split_seed: 42 }), /Missing assay panels/);
    const duplicateSeeds = synthetic([{ seed: 1, spearman: 0.2, hits: 0.3 }]);
    duplicateSeeds.repeated_split_seeds = [1, 1];
    assert.throws(() => prepare(duplicateSeeds), /Duplicate repeated split seed/);
    const overlapping = synthetic([{ seed: 42, spearman: 0.2, hits: 0.3 }]);
    assert.throws(() => prepare(overlapping), /Missing or invalid original split seed/);
    for (const records of [0, -1, 1.5, "10", undefined]) {
        assert.throws(() => prepare(synthetic([{ seed: 1, spearman: 0.2, hits: 0.3 }], { records })),
            /Missing record count for testGFP/);
    }
    assert.throws(() => prepare(synthetic([{ seed: 1, spearman: 0.2, hits: 0.3 }], { original: null })),
        /Missing changes for testGFP original split/);
});
