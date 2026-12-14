const test = require("node:test");
const assert = require("node:assert/strict");
const guide = require("../demo/audit-guide.js");
const catalog = require("../results/benchmark_catalog.json");

test("digest covers the entire reviewed catalog, including metadata and source links", async () => {
  assert.equal(await guide.verify(catalog), true);
  for (const change of [
    data => { data.studies[0].models[0].rho = 0; },
    data => { data.studies[2].audit.shared_models++; },
    data => { data.studies[1].anchor = "T1"; },
    data => { data.sources.Spearman.url = "https://example.invalid"; },
    data => { data.studies.reverse(); },
  ]) {
    const other = structuredClone(catalog);
    change(other);
    assert.equal(await guide.verify(other), false);
  }
});

test("each question has one study citation and references only that study's rows", () => {
  const before = JSON.stringify(catalog);
  for (const study of catalog.studies) {
    for (const topic of Object.keys(guide.questions)) {
      const hash = "#" + study.anchor + "/" + topic;
      assert.deepEqual(guide.select(catalog.studies, hash), { study, topic });
      const answer = guide.explain(study, topic);
      assert.equal(answer.citation, "[" + study.anchor + "]");
      assert.ok(answer.text.length > 0);
      assert.ok(answer.rows.every(name => study.models.some(m => m.name === name)));
    }
  }
  assert.equal(JSON.stringify(catalog), before);
});

test("unknown citations and questions cannot fall back to a different study", () => {
  for (const hash of ["#T99", "#T2/unknown", "#T1/T2", "#T2/limits/extra", "#T1/constructor"]) {
    assert.equal(guide.select(catalog.studies, hash), null);
  }
  assert.equal(guide.explain(catalog.studies[0], "unknown"), null);
  assert.equal(guide.select(catalog.studies, "").study.anchor, "T1");
  assert.equal(guide.select(catalog.studies, "#T4").topic, "finding");
});

test("explanations preserve direction, ties, missingness and the scope of the counts", () => {
  const [av, cg, hsp, ub] = catalog.studies;
  const reverse = guide.explain(hsp, "finding");
  assert.deepEqual(reverse.rows, ["ESM-1v (ensemble)", "MSA Transformer (ensemble)"]);
  assert.match(reverse.text, /0\.556 > 0\.490 and recall gives 0\.192 < 0\.199/);
  assert.match(guide.explain(ub, "ties").text, /0\.192 = 0\.192/);
  assert.match(guide.explain(cg, "finding").text, /10 of 10/);
  assert.match(guide.explain(av, "coverage").text, /4 have both values, giving 6 distinct pairs/);
  assert.deepEqual(guide.explain(hsp, "coverage").rows, ["Protriever"]);
  assert.deepEqual(guide.explain(cg, "coverage").rows, []);
  assert.match(guide.explain(av, "limits").text, /51,714 records, including 1,084/);
  assert.match(guide.explain(av, "limits").text, /cannot establish/);
});
