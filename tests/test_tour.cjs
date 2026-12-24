const assert = require("node:assert/strict");
const { readFileSync } = require("node:fs");
const { join } = require("node:path");
const { test } = require("node:test");
const { runInNewContext } = require("node:vm");

const read = path => readFileSync(join(__dirname, "..", path), "utf8");
const window = {};
runInNewContext(read("demo/tour-logic.js"), { window });
const { steps, DONE, parse, isTourHash, hashFor, next, previous } = window.MUTANTPILOT_TOUR;

test("the introduction has six steps with unique ids and local links only", () => {
    assert.equal(steps.length, 6);
    assert.equal(new Set(steps.map(step => step.id)).size, steps.length);
    for (const step of steps) {
        assert.ok(step.title && step.body.length > 0, step.id);
        for (const link of step.links) assert.doesNotMatch(link.href, /^[a-z]+:/i, link.href);
    }
});

test("hashes round-trip and unknown or out-of-range hashes start at the beginning", () => {
    for (let index = 0; index < steps.length; index++) assert.equal(parse(hashFor(index)), index);
    assert.equal(parse(hashFor(DONE)), DONE);
    assert.ok(isTourHash("#step-3") && isTourHash("#done"));
    assert.ok(!isTourHash("#main-content") && !isTourHash(""));
    for (const hash of ["", "#", "#step-0", "#step-7", "#step-2x", "#intro", undefined]) assert.equal(parse(hash), 0, String(hash));
});

test("Next walks every step to completion and Back walks home without leaving the range", () => {
    let position = 0;
    const seen = [position];
    while (position !== DONE) seen.push(position = next(position));
    assert.deepEqual(seen, [0, 1, 2, 3, 4, 5, DONE]);
    assert.equal(next(DONE), DONE);
    assert.equal(previous(DONE), steps.length - 1);
    assert.equal(previous(0), 0);
});

test("the aggregate metric counts match the archived paired changes", () => {
    const context = { window: {} };
    runInNewContext(read("demo/metric-conflict-data.js"), context);
    const opposite = name => context.window.METRIC_CONFLICT_DATA.assays[name].repeats
        .filter(split => Math.sign(split.spearman) * Math.sign(split.hits) < 0).length;
    const text = steps.find(step => step.id === "metrics").body.join(" ");
    const data = steps.find(step => step.id === "data").body.join(" ");
    for (const [name, assay] of Object.entries(context.window.METRIC_CONFLICT_DATA.assays)) {
        assert.match(data, new RegExp(`${name} .*${assay.records.toLocaleString("en-US")} `), name);
    }
    assert.match(text, new RegExp(`${opposite("avGFP")} of 30 repeated avGFP splits`));
    assert.match(text, new RegExp(`${opposite("cgreGFP")} of 30 cgreGFP splits`));
});

test("the introduction never reads or writes browser storage", () => {
    for (const file of ["demo/tour-logic.js", "demo/tour-ui.js"]) {
        assert.doesNotMatch(read(file), /localStorage|sessionStorage|indexedDB|MUTANTPILOT_SESSION/, file);
    }
});
