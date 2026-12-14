const assert = require("node:assert/strict");
const { test } = require("node:test");

const bundle = require("../demo/evaluate-data.js");
const logic = require("../demo/evaluate-logic.js");
const report = require("../demo/evaluate-report.js");

const near = (actual, expected, tol = 1e-4, label = "") => {
  assert.ok(
    Math.abs(actual - expected) <= tol,
    `${label}: expected ${expected}, got ${actual} (diff ${Math.abs(actual - expected)})`,
  );
};

test("evaluate-logic matches every precomputed Python summary metric on avGFP and cgreGFP", () => {
  for (const assayId of ["avGFP", "cgreGFP"]) {
    const assay = bundle.assays[assayId];
    for (const budget of bundle.budgets) {
      const res = logic.evaluateAssaySlice(bundle, {
        assayId,
        budget,
        fold: 0,
        paradigmFilter: "all",
      });
      assert.equal(res.slice.variantCount, assay.variant_count);
      assert.equal(res.slice.positionCount, assay.position_count);
      assert.equal(res.slice.brightCount, assay.bright_count);
      near(res.randomExpectedHits, assay.random_expected_hits[String(budget)], 1e-4, `${assayId} rand@${budget}`);

      for (const row of res.allRows) {
        const expected = assay.model_summaries[row.modelId];
        assert.ok(expected, `Missing precomputed summary for ${assayId}/${row.modelId}`);
        near(row.singleSpearman, expected.single_spearman, 1e-5, `${assayId}/${row.modelId} spearman`);
        near(row.hits, expected.hits[String(budget)], 1e-4, `${assayId}/${row.modelId} hits@${budget}`);
        near(row.hitRatePct, expected.hit_rate_pct[String(budget)], 2e-2, `${assayId}/${row.modelId} rate@${budget}`);
        near(row.enrichment, expected.enrichment[String(budget)], 2e-3, `${assayId}/${row.modelId} enrich@${budget}`);
        near(row.meanMeasuredTop, expected.mean_measured_top[String(budget)], 1e-3, `${assayId}/${row.modelId} meanTop@${budget}`);

        assert.equal(row.ties.unique_values, expected.ties.unique_values, `${assayId}/${row.modelId} unique`);
        assert.equal(row.ties.max_tie_group, expected.ties.max_tie_group, `${assayId}/${row.modelId} max_tie`);
        assert.equal(row.ties.tied_variants, expected.ties.tied_variants, `${assayId}/${row.modelId} tied_variants`);
        near(row.ties.tied_pct, expected.ties.tied_pct, 1e-2, `${assayId}/${row.modelId} tied_pct`);
        assert.equal(
          row.boundaryTieAtK,
          expected.ties.boundary_ties[String(budget)],
          `${assayId}/${row.modelId} boundary@${budget}`,
        );
      }
    }
  }
});

test("pairwise overlap and Spearman match precomputed matrices and surface real disagreements", () => {
  const avPair = logic.compareModels(bundle, {
    assayId: "avGFP",
    modelA: "PoET",
    modelB: "ESM3",
    budget: 20,
    fold: 0,
    viewMode: "union",
  });
  assert.equal(avPair.sharedCount, bundle.assays.avGFP.pairwise_overlap.top20.PoET.ESM3);
  assert.equal(avPair.sharedCount, 5);
  near(avPair.pairwiseSpearman, bundle.assays.avGFP.pairwise_spearman.PoET.ESM3, 1e-4, "avGFP PoET vs ESM3 rho");
  near(avPair.jaccardPct, (100 * 5) / 35, 1e-6, "avGFP Jaccard");
  assert.equal(avPair.totalMatching, 35);

  const onlyA = logic.compareModels(bundle, {
    assayId: "avGFP",
    modelA: "PoET",
    modelB: "ESM3",
    budget: 20,
    fold: 0,
    viewMode: "onlyA",
  });
  const onlyB = logic.compareModels(bundle, {
    assayId: "avGFP",
    modelA: "PoET",
    modelB: "ESM3",
    budget: 20,
    fold: 0,
    viewMode: "onlyB",
  });
  assert.equal(onlyA.totalMatching, 15);
  assert.equal(onlyB.totalMatching, 15);
  assert.ok(onlyA.variants.every(v => v.inTopA && !v.inTopB));
  assert.ok(onlyB.variants.every(v => v.inTopB && !v.inTopA));

  const largest = logic.compareModels(bundle, {
    assayId: "avGFP",
    modelA: "PoET",
    modelB: "ESM3",
    budget: 20,
    fold: 0,
    viewMode: "largest",
    maxRows: 25,
  });
  assert.equal(largest.variants.length, 25);
  for (let i = 1; i < largest.variants.length; i++) {
    assert.ok(largest.variants[i - 1].rankGap >= largest.variants[i].rankGap);
  }
});

test("fold slicing partitions residue positions cleanly with zero cross-fold leakage", () => {
  for (const assayId of ["avGFP", "cgreGFP"]) {
    const assay = bundle.assays[assayId];
    const seenPositions = new Set();
    let totalVariants = 0;
    for (let fold = 1; fold <= 5; fold++) {
      const res = logic.evaluateAssaySlice(bundle, { assayId, budget: 20, fold });
      assert.ok(res.slice.variantCount > 150);
      totalVariants += res.slice.variantCount;
      for (const pos of new Set(res.slice.positions)) {
        assert.ok(!seenPositions.has(pos), `Position ${pos} appeared in multiple folds of ${assayId}`);
        seenPositions.add(pos);
      }
      for (const row of res.allRows) {
        assert.ok(Number.isFinite(row.singleSpearman));
        assert.ok(Number.isFinite(row.hits) && row.hits >= 0 && row.hits <= 20);
        assert.equal(row.proteingymAllSpearman, null);
      }
    }
    assert.equal(totalVariants, assay.variant_count);
    assert.equal(seenPositions.size, assay.position_count);
  }
});

test("tie-collapse audit flags EVmutation 93-way tie on cgreGFP and ESMC-600M quantization", () => {
  const cg = logic.evaluateAssaySlice(bundle, { assayId: "cgreGFP", budget: 20, fold: 0 });
  const ev = cg.allRows.find(r => r.modelId === "EVmutation");
  const esmc = cg.allRows.find(r => r.modelId === "ESMC-600M");

  assert.equal(ev.ties.max_tie_group, 93);
  near(ev.ties.max_tie_score, 879.97158, 1e-4, "EVmutation tie score");
  assert.equal(ev.boundaryTieAtK, 93);
  assert.equal(ev.tieFlag, "boundary");

  assert.ok(esmc.ties.tied_pct > 95);
  assert.equal(esmc.ties.max_tie_group, 98);
});

test("metric disagreement callout detects Spearman vs Top-20 leader split on both assays", () => {
  const av = logic.evaluateAssaySlice(bundle, { assayId: "avGFP", budget: 20, fold: 0 });
  assert.equal(av.callout.hasDisagreement, true);
  assert.equal(av.callout.spearmanLeader.modelId, "PoET");
  assert.equal(av.callout.hitsLeader.modelId, "ESM3");

  const cg = logic.evaluateAssaySlice(bundle, { assayId: "cgreGFP", budget: 20, fold: 0 });
  assert.equal(cg.callout.hasDisagreement, true);
  assert.equal(cg.callout.spearmanLeader.modelId, "PoET");
  assert.equal(cg.callout.hitsLeader.modelId, "MSA_Transformer_ensemble");
});

test("held-out combiner gate correctly reflects FAIL on Top-20 and PASS on Spearman", () => {
  const avTop20 = logic.getCombinerAuditView(bundle, { assayId: "avGFP", metric: "hits_top20" });
  assert.equal(avTop20.overallVerdict, "FAIL");
  assert.equal(avTop20.passCount, 0);
  assert.equal(avTop20.totalCombiners, 5);
  assert.match(avTop20.headline, /Do Not Combine/);

  const cgTop20 = logic.getCombinerAuditView(bundle, { assayId: "cgreGFP", metric: "hits_top20" });
  assert.equal(cgTop20.overallVerdict, "FAIL");
  assert.equal(cgTop20.passCount, 0);

  const cgTop50 = logic.getCombinerAuditView(bundle, { assayId: "cgreGFP", metric: "hits_top50" });
  assert.equal(cgTop50.overallVerdict, "FAIL");
  assert.equal(cgTop50.passCount, 0);

  const avSpearman = logic.getCombinerAuditView(bundle, { assayId: "avGFP", metric: "spearman" });
  assert.equal(avSpearman.overallVerdict, "PASS");
  assert.equal(avSpearman.passCount, 4);
  const pairBlend = avSpearman.rows.find(r => r.id === "best_plus_pair_grid");
  assert.equal(pairBlend.verdict, "FAIL");

  const cgSpearman = logic.getCombinerAuditView(bundle, { assayId: "cgreGFP", metric: "spearman" });
  assert.equal(cgSpearman.overallVerdict, "PASS");
  assert.equal(cgSpearman.passCount, 5);
});

test("offline HTML and JSON report exports are self-contained, accurate, and XSS-safe", () => {
  assert.equal(
    report.escapeHtml(`<script>alert("x" & 'y')</script>`),
    "&lt;script&gt;alert(&quot;x&quot; &amp; &#39;y&#39;)&lt;/script&gt;",
  );

  const state = {
    assayId: "cgreGFP",
    budget: 20,
    fold: 0,
    paradigmFilter: "all",
    sortBy: "singleSpearman",
    sortDir: "desc",
    modelA: "PoET",
    modelB: "MSA_Transformer_ensemble",
    disagreementView: "union",
    combinerMetric: "hits_top20",
  };

  const { html, filename, payload } = report.createOfflineHtmlReport(bundle, state, logic, "2026-12-14T12:00:00Z");
  assert.equal(filename, "mutantpilot-eval-cgregfp-top20-all-singles.html");
  assert.ok(html.startsWith("<!doctype html>"));
  assert.ok(html.includes(bundle.provenance.members.cgreGFP.sha256));
  assert.ok(html.includes("AIDO Protein-RAG (16B)"));
  assert.ok(html.includes("Protriever"));
  assert.ok(html.includes("Do Not Combine"));
  assert.ok(!/<script\b/i.test(html), "Offline report must contain zero <script> tags");
  assert.ok(!/https?:\/\/[^\s"']*cdn/i.test(html), "Offline report must not load external CDNs");
  assert.ok(!/<link\b[^>]+href=["']https?:/i.test(html), "Offline report must not link external stylesheets");

  const jsonOut = report.createJsonExport(bundle, state, logic, "2026-12-14T12:00:00Z");
  assert.equal(jsonOut.filename, "mutantpilot-eval-cgregfp-top20-all-singles.json");
  const parsed = JSON.parse(jsonOut.json);
  assert.equal(parsed.selection.assay_id, "cgreGFP");
  assert.equal(parsed.provenance.sha256, bundle.provenance.members.cgreGFP.sha256);
  assert.equal(parsed.held_out_combiner_audit.overall_verdict, "FAIL");
  assert.equal(parsed.model_comparison.length, 13);
  assert.deepEqual(parsed.selection, payload.selection);
});
