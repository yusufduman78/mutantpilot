const assert = require("node:assert/strict");
const { readFileSync } = require("node:fs");
const { join } = require("node:path");
const { test } = require("node:test");
const { runInNewContext } = require("node:vm");

const read = path => readFileSync(join(__dirname, "..", path), "utf8");
const window = {};
runInNewContext(read("demo/disagreement-data.js") + "\n" + read("demo/disagreement-logic.js"), { window });
const { methods, prepare, settings, compare } = window.DISAGREEMENT;
const data = window.DISAGREEMENT_DATA;
const folds = prepare(data);
const baseline = settings();
const near = (actual, expected) => assert.ok(Math.abs(actual - expected) < 1e-9, actual + " vs " + expected);

test("the full archived comparison reproduces the report and the one rounding tie", () => {
    const { rows, counts, closer, A, B } = compare(folds, baseline);
    assert.equal(rows.length, 1084);
    assert.deepEqual({ ...counts }, { A: 589, B: 494, tie: 1 });
    assert.deepEqual(closer, counts);
    const tie = rows.find(row => row.closer === "tie");
    assert.equal(tie.id, "N121S");
    near(tie.errorA, tie.errorB);
    near(A.rho, 0.222750997837499);
    near(B.rho, 0.051248210477774);
    near(A.hits, 3.11);
    near(B.hits, 2.8);
});

test("every fold matches its source records and the archived percentile columns", () => {
    const source = read("results/gfp_rank_plot_inputs.csv").trim().split(/\r?\n/).slice(1)
        .map(line => line.split(","));
    let total = 0;
    for (let fold = 1; fold <= 5; fold++) {
        const expected = new Map(source.filter(row => Number(row[0]) === fold)
            .map(row => [row[1], row.slice(5).map(Number)]));
        const { rows, A, B } = compare(folds, { ...baseline, fold });
        assert.equal(rows.length, expected.size);
        total += rows.length;
        for (const row of rows) {
            assert.equal(row.fold, fold);
            const [measured, pair, esm] = expected.get(row.id);
            near(row.rank.measured, measured);
            near(row.rank.pair_mean, pair);
            near(row.rank.esm1v, esm);
        }
        near(A.hits, [4, 3, 1.8, 4.5, 2.25][fold - 1]);
        near(B.hits, [2, 5, 2, 2, 3][fold - 1]);
        if (fold === 2) assert.ok(A.rho > B.rho && A.hits < B.hits);
    }
    assert.equal(total, 1084);
});

test("cutoff ties share credit and equal scores have equal ranks", () => {
    for (const rows of folds) {
        for (const key of ["measured", ...Object.keys(methods)]) {
            const sum = rows.reduce((total, row) => total + row.weight[key], 0);
            near(sum, key === "measured" ? Math.ceil(rows.length / 10) : 25);
        }
    }
    const cutoff = folds[2].filter(row => row.weight.pair_mean > 0 && row.weight.pair_mean < 1);
    assert.ok(cutoff.length > 1);
    for (const row of cutoff) {
        assert.equal(row.rank.pair_mean, cutoff[0].rank.pair_mean);
        assert.equal(row.weight.pair_mean, cutoff[0].weight.pair_mean);
    }
});

test("invalid or incomplete archives, duplicate IDs and entirely tied columns fail clearly", () => {
    assert.throws(() => prepare([...data, data[0]]), /Duplicate ID/);
    assert.throws(() => prepare(data.slice(1)), /1,084/);
    assert.throws(() => prepare([data[0].slice(1)]), /Missing archive fields/);
    for (const [index, value] of [[0, ""], [1, 0], [1, 1.5], [2, 999], [3, null], [4, "1.3"],
        [5, undefined], [6, NaN], [7, Infinity], [8, ""]]) {
        const record = [...data[0]];
        record[index] = value;
        assert.throws(() => prepare([record]), /Invalid/);
    }
    assert.throws(() => prepare(data.map(row => row.with(4, 1))), /varying scores for pair_mean/);
});

test("method or fold changes reset spotlights and selections, with rank axes for ESM on either side", () => {
    const stale = { ...baseline, selected: "N121S", spotlight: "favorB" };
    for (const a of Object.keys(methods)) {
        for (const b of Object.keys(methods)) {
            if (a === b) {
                assert.throws(() => settings(a, b), /different methods/);
                continue;
            }
            for (const fold of [0, 2]) {
                const next = { ...stale, ...settings(a, b, fold) };
                assert.equal(next.selected, null);
                assert.equal(next.spotlight, "all");
                assert.equal(compare(folds, next).rankMode, a === "esm1v" || b === "esm1v");
            }
        }
    }
    assert.throws(() => settings("ridge", "esm1v", 6), /Invalid fold/);
});

test("spotlights preserve the original ranks, cutoffs and fold metrics", () => {
    const full = compare(folds, baseline);
    for (const spotlight of ["budget", "favorB", "largest"]) {
        const view = compare(folds, { ...baseline, spotlight });
        const { rows, counts, bins } = view;
        assert.deepEqual(view.A, full.A);
        assert.deepEqual(view.B, full.B);
        assert.equal(bins.reduce((sum, n) => sum + n), rows.length);
        assert.equal(counts.A + counts.B + counts.tie, rows.length);
        if (spotlight === "budget") {
            assert.equal(rows.length, 248);
            assert.ok(rows.every(({ weight }) => weight.pair_mean || weight.esm1v));
            assert.ok(rows.some(({ weight }) => weight.measured && !weight.pair_mean));
            assert.ok(rows.some(({ weight }) => !weight.measured));
        } else if (spotlight === "favorB") {
            assert.equal(rows.length, 494);
            assert.ok(rows.every(row => row.errorB < row.errorA));
        } else {
            assert.equal(rows.length, 25);
            assert.equal(rows[0].gap, Math.max(...full.rows.map(row => row.gap)));
            assert.ok(rows.every((row, i) => !i || rows[i - 1].gap >= row.gap));
        }
    }
});
