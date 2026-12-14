"use strict";

(function (globalScope) {
  const ENTITIES = {
    "&": "&amp;",
    "<": "&lt;",
    ">": "&gt;",
    '"': "&quot;",
    "'": "&#39;",
  };

  function escapeHtml(value) {
    return String(value ?? "").replace(/[&<>"']/g, ch => ENTITIES[ch]);
  }

  function formatNumber(value, decimals) {
    if (value === null || value === undefined || !Number.isFinite(Number(value))) {
      return "n/a";
    }
    return Number(value).toFixed(decimals);
  }

  function formatSigned(value, decimals) {
    if (value === null || value === undefined || !Number.isFinite(Number(value))) {
      return "n/a";
    }
    const n = Number(value);
    const sign = n > 0 ? "+" : "";
    return sign + n.toFixed(decimals);
  }

  const REPORT_STYLES = `
    :root { color-scheme: light; color: #172d25; background: #f4f4ec; font: 15px/1.5 -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, Arial, sans-serif; }
    * { box-sizing: border-box; }
    body { margin: 0; padding: 24px 16px 48px; overflow-wrap: anywhere; }
    main { max-width: 960px; margin: 0 auto; display: grid; gap: 18px; }
    header.report-header { padding: 20px 24px; border-radius: 12px; background: #183c31; color: #fffefa; }
    header.report-header .kicker { margin: 0; color: #abddb3; font-size: 12px; font-weight: 700; letter-spacing: 0.08em; text-transform: uppercase; }
    header.report-header h1 { margin: 6px 0 8px; font: 500 28px/1.15 Georgia, serif; }
    header.report-header p.claim { margin: 0; color: #d4e5d9; font-size: 14px; }
    section.panel { padding: 18px 20px; border: 1px solid #dde3d9; border-radius: 10px; background: #fffefa; }
    h2 { margin: 0 0 10px; font-size: 18px; color: #183c31; }
    h3 { margin: 14px 0 8px; font-size: 15px; color: #172d25; }
    p { margin: 0 0 10px; }
    p:last-child { margin-bottom: 0; }
    .scope-box { padding: 12px 14px; border: 1px solid #b8c8bb; border-left: 4px solid #245940; border-radius: 8px; background: #f6f7f1; font-size: 13px; }
    .callout { padding: 12px 14px; border-radius: 8px; border: 1px solid #b0783a; background: #fbf1e4; margin-bottom: 12px; font-size: 14px; }
    .verdict-fail { padding: 14px 16px; border-radius: 8px; border: 1px solid #b84a39; border-left: 5px solid #9e2f20; background: #fdf0ed; margin-bottom: 12px; }
    .verdict-pass { padding: 14px 16px; border-radius: 8px; border: 1px solid #245940; border-left: 5px solid #183c31; background: #e8f3e8; margin-bottom: 12px; }
    .verdict-title { font-weight: 700; font-size: 15px; margin-bottom: 4px; }
    dl.meta { display: grid; grid-template-columns: repeat(auto-fit, minmax(180px, 1fr)); gap: 10px 16px; margin: 12px 0 0; }
    dl.meta > div { padding: 8px 10px; border: 1px solid #dde3d9; border-radius: 8px; background: #f6f7f1; }
    dl.meta dt { font-size: 12px; color: #4a5d55; }
    dl.meta dd { margin: 2px 0 0; font-weight: 700; font-variant-numeric: tabular-nums; }
    table { width: 100%; border-collapse: collapse; font-size: 13px; font-variant-numeric: tabular-nums; margin-top: 8px; }
    th, td { padding: 7px 8px; border-bottom: 1px solid #dde3d9; text-align: left; vertical-align: top; }
    thead th { background: #f6f7f1; color: #4a5d55; font-size: 12px; }
    .num { text-align: right; white-space: nowrap; }
    .badge { display: inline-block; padding: 1px 7px; border-radius: 999px; font-size: 11px; font-weight: 700; white-space: nowrap; }
    .badge-pass { background: #e8f3e8; color: #183c31; border: 1px solid #b8d8be; }
    .badge-fail { background: #fdf0ed; color: #8c2317; border: 1px solid #e6b8b0; }
    .badge-warn { background: #fbf1e4; color: #7a4b14; border: 1px solid #e0be8d; }
    .badge-neutral { background: #eef1ec; color: #4a5d55; border: 1px solid #d5ddd3; }
    code { font-family: ui-monospace, SFMono-Regular, Menlo, Consolas, monospace; font-size: 12px; background: #f6f7f1; padding: 1px 4px; border-radius: 4px; }
    footer { font-size: 12px; color: #4a5d55; text-align: center; padding-top: 8px; }
    @media print {
      @page { margin: 12mm; }
      :root { background: #ffffff; color: #000000; font-size: 10pt; }
      body { padding: 0; }
      header.report-header { background: #ffffff; color: #000000; border: 2px solid #183c31; }
      header.report-header .kicker, header.report-header p.claim { color: #172d25; }
      section.panel { break-inside: avoid; border: 1px solid #999; }
      thead { display: table-header-group; }
      tr { break-inside: avoid; }
    }
  `;

  function buildAuditPayload(bundle, state, logic, exportedAt) {
    const timestamp = new Date(exportedAt || Date.now()).toISOString();
    const evalResult = logic.evaluateAssaySlice(bundle, {
      assayId: state.assayId,
      budget: state.budget,
      fold: state.fold,
      paradigmFilter: state.paradigmFilter,
      sortBy: state.sortBy,
      sortDir: state.sortDir,
    });
    const pairResult = logic.compareModels(bundle, {
      assayId: state.assayId,
      modelA: state.modelA,
      modelB: state.modelB,
      budget: state.budget,
      fold: state.fold,
      viewMode: state.disagreementView || "union",
      maxRows: 25,
    });
    const combinerView = logic.getCombinerAuditView(bundle, {
      assayId: state.assayId,
      metric: state.combinerMetric || "hits_top20",
    });
    const memberProv = bundle.provenance.members[state.assayId];

    return {
      schema_version: "1.0",
      report_type: "mutantpilot-bounded-reporter-evaluation",
      exported_utc: timestamp,
      product_claim: bundle.product_claim,
      safety_boundary: bundle.safety_boundary,
      selection: {
        assay_id: state.assayId,
        assay_name: evalResult.assay.name,
        species: evalResult.assay.species,
        dms_id: evalResult.assay.dms_id,
        readout: evalResult.assay.readout,
        slice_fold: evalResult.slice.fold,
        slice_label: evalResult.sliceLabel,
        budget: evalResult.budget,
        paradigm_filter: state.paradigmFilter || "all",
        model_a: state.modelA,
        model_b: state.modelB,
        combiner_metric: combinerView.metric.id,
      },
      provenance: {
        proteingym_version: bundle.landscape_audit.proteingym_version,
        archive_url: bundle.provenance.archive_url,
        member: memberProv.member,
        sha256: memberProv.sha256,
        total_archive_rows: memberProv.total_rows,
        single_substitutions_retained: memberProv.single_substitutions,
        multi_substitutions_excluded: memberProv.total_rows - memberProv.single_substitutions,
        positions: memberProv.positions,
        missing_from_v13_zip: bundle.landscape_audit.missing_from_v13_zip,
      },
      slice_summary: {
        variants: evalResult.slice.variantCount,
        positions: evalResult.slice.positionCount,
        bright_count: evalResult.slice.brightCount,
        bright_cutoff_score: evalResult.slice.brightCutoff,
        random_expected_hits: evalResult.randomExpectedHits,
        random_hit_rate_pct: evalResult.randomHitRatePct,
      },
      metric_disagreement_callout: {
        has_disagreement: evalResult.callout.hasDisagreement,
        headline: evalResult.callout.headline,
        detail: evalResult.callout.detail,
      },
      model_comparison: evalResult.rows.map(r => ({
        model_id: r.modelId,
        label: r.label,
        paradigm: r.paradigm,
        is_baseline: r.isBaseline,
        uses_msa: r.usesMsa,
        uses_structure: r.usesStructure,
        single_spearman: Number(r.singleSpearman.toFixed(6)),
        proteingym_all_spearman: r.proteingymAllSpearman,
        hits_at_budget: Number(r.hits.toFixed(4)),
        hit_rate_pct: Number(r.hitRatePct.toFixed(2)),
        enrichment: Number(r.enrichment.toFixed(3)),
        mean_measured_top: Number(r.meanMeasuredTop.toFixed(4)),
        tied_pct: r.ties.tied_pct,
        max_tie_group: r.ties.max_tie_group,
        boundary_tie_at_budget: r.boundaryTieAtK,
      })),
      model_pair_disagreement: {
        model_a_label: pairResult.modelA.label,
        model_b_label: pairResult.modelB.label,
        shared_top_k: pairResult.sharedCount,
        budget: pairResult.budget,
        jaccard_pct: Number(pairResult.jaccardPct.toFixed(2)),
        pairwise_spearman: Number(pairResult.pairwiseSpearman.toFixed(4)),
        shared_bright_hits: pairResult.sharedBright,
        only_a_bright_hits: pairResult.onlyABright,
        only_b_bright_hits: pairResult.onlyBBright,
        max_rank_gap_pct: Number(pairResult.maxRankGap.toFixed(1)),
        view_mode: pairResult.viewMode,
        top_variants: pairResult.variants.map(v => ({
          mutant: v.mutant,
          position: v.position,
          measured_score: Number(v.measuredScore.toFixed(4)),
          is_bright: v.isBright,
          rank_a: v.rankA,
          score_a: Number(v.scoreA.toFixed(4)),
          rank_b: v.rankB,
          score_b: Number(v.scoreB.toFixed(4)),
          rank_gap_pct: Number(v.rankGap.toFixed(1)),
          membership: v.membership,
        })),
      },
      tie_audit: evalResult.tieAuditRows.map(r => ({
        model_id: r.modelId,
        label: r.label,
        unique_values: r.ties.unique_values,
        tied_variants: r.ties.tied_variants,
        tied_pct: r.ties.tied_pct,
        max_tie_group: r.ties.max_tie_group,
        boundary_tie_at_budget: r.boundaryTieAtK,
      })),
      held_out_combiner_audit: {
        metric_id: combinerView.metric.id,
        metric_label: combinerView.metric.label,
        total_splits: combinerView.totalSplits,
        overall_verdict: combinerView.overallVerdict,
        pass_count: combinerView.passCount,
        total_combiners: combinerView.totalCombiners,
        headline: combinerView.headline,
        explanation: combinerView.explanation,
        train_selected_single_mean: combinerView.baselineMean,
        train_selected_models: combinerView.trainSelections,
        oracle_single_model: combinerView.oracleModelLabel,
        oracle_single_mean: combinerView.oracleMean,
        combiners: combinerView.rows.map(c => ({
          id: c.id,
          label: c.label,
          mean_score: c.meanScore,
          mean_delta: c.meanDelta,
          wins: c.wins,
          ties: c.ties,
          losses: c.losses,
          win_rate_pct: c.winRatePct,
          delta_vs_oracle: c.deltaVsOracle,
          verdict: c.verdict,
          recommendation: c.recommendation,
        })),
      },
    };
  }

  function makeFilename(state, ext) {
    const assaySlug = String(state.assayId || "assay").toLowerCase().replace(/[^a-z0-9]+/g, "-");
    const budget = Number(state.budget) || 20;
    const foldNum = Number(state.fold) || 0;
    const sliceSlug = foldNum === 0 ? "all-singles" : `fold-${foldNum}`;
    return `mutantpilot-eval-${assaySlug}-top${budget}-${sliceSlug}.${ext}`;
  }

  function createOfflineHtmlReport(bundle, state, logic, exportedAt) {
    const payload = buildAuditPayload(bundle, state, logic, exportedAt);
    const sel = payload.selection;
    const prov = payload.provenance;
    const slice = payload.slice_summary;
    const pair = payload.model_pair_disagreement;
    const comb = payload.held_out_combiner_audit;
    const combDec = comb.metric_id === "spearman" ? 4 : 3;

    const modelRowsHtml = payload.model_comparison
      .map(r => {
        const tieBadge =
          r.boundary_tie_at_budget > 0
            ? `<span class="badge badge-warn">Cutoff tie (${escapeHtml(r.boundary_tie_at_budget)})</span>`
            : r.tied_pct >= 50
              ? `<span class="badge badge-warn">${formatNumber(r.tied_pct, 1)}% tied (max ${escapeHtml(r.max_tie_group)})</span>`
              : r.tied_pct >= 15
                ? `<span class="badge badge-neutral">${formatNumber(r.tied_pct, 1)}% tied</span>`
                : `<span class="badge badge-pass">Clean</span>`;
        const tag = r.is_baseline ? " (Local CV)" : "";
        return `<tr>
          <td><strong>${escapeHtml(r.label)}</strong>${escapeHtml(tag)}<br><small>${escapeHtml(r.paradigm)}</small></td>
          <td class="num">${formatNumber(r.single_spearman, 4)}</td>
          <td class="num">${r.proteingym_all_spearman === null ? "n/a" : formatNumber(r.proteingym_all_spearman, 3)}</td>
          <td class="num">${formatNumber(r.hits_at_budget, 2)} / ${escapeHtml(sel.budget)} (${formatNumber(r.hit_rate_pct, 1)}%)</td>
          <td class="num">${formatNumber(r.enrichment, 2)}x</td>
          <td class="num">${formatNumber(r.mean_measured_top, 3)}</td>
          <td>${tieBadge}</td>
        </tr>`;
      })
      .join("\n");

    const pairRowsHtml = pair.top_variants
      .map(v => {
        const memLabel =
          v.membership === "shared"
            ? "Shared Top-K"
            : v.membership === "onlyA"
              ? `Only in ${pair.model_a_label}`
              : v.membership === "onlyB"
                ? `Only in ${pair.model_b_label}`
                : "Rank gap";
        return `<tr>
          <td><strong>${escapeHtml(v.mutant)}</strong></td>
          <td class="num">${escapeHtml(v.position)}</td>
          <td class="num">${formatNumber(v.measured_score, 3)} ${v.is_bright ? '<span class="badge badge-pass">Bright</span>' : ""}</td>
          <td class="num">#${escapeHtml(v.rank_a)} (${formatNumber(v.score_a, 3)})</td>
          <td class="num">#${escapeHtml(v.rank_b)} (${formatNumber(v.score_b, 3)})</td>
          <td class="num">${formatNumber(v.rank_gap_pct, 1)} pp</td>
          <td>${escapeHtml(memLabel)}</td>
        </tr>`;
      })
      .join("\n");

    const combinerRowsHtml = comb.combiners
      .map(c => {
        const badge =
          c.verdict === "PASS"
            ? '<span class="badge badge-pass">PASS · Keep</span>'
            : '<span class="badge badge-fail">FAIL · Do not combine</span>';
        return `<tr>
          <td><strong>${escapeHtml(c.label)}</strong></td>
          <td class="num">${formatNumber(c.mean_score, combDec)}</td>
          <td class="num">${formatSigned(c.mean_delta, combDec)}</td>
          <td class="num">${escapeHtml(c.wins)} / ${escapeHtml(comb.total_splits)} (${formatNumber(c.win_rate_pct, 1)}%)</td>
          <td class="num">${formatSigned(c.delta_vs_oracle, combDec)}</td>
          <td>${badge}</td>
        </tr>`;
      })
      .join("\n");

    const missingHtml = prov.missing_from_v13_zip
      .map(
        m =>
          `<li><strong>${escapeHtml(m.model)}</strong> (avGFP all-variant Spearman: ${
            m.avGFP_all_spearman === null ? "missing/NaN" : formatNumber(m.avGFP_all_spearman, 3)
          }; cgreGFP all-variant Spearman: ${formatNumber(m.cgreGFP_all_spearman, 3)}) — ${escapeHtml(m.note)}</li>`,
      )
      .join("\n");

    const tieHighlights = payload.tie_audit
      .filter(t => t.boundary_tie_at_budget > 0 || t.tied_pct >= 15 || t.max_tie_group >= 4)
      .map(
        t => `<tr>
          <td><strong>${escapeHtml(t.label)}</strong></td>
          <td class="num">${escapeHtml(t.unique_values)}</td>
          <td class="num">${formatNumber(t.tied_pct, 1)}% (${escapeHtml(t.tied_variants)})</td>
          <td class="num">${escapeHtml(t.max_tie_group)}</td>
          <td class="num">${t.boundary_tie_at_budget > 0 ? `${escapeHtml(t.boundary_tie_at_budget)} at Top-${escapeHtml(sel.budget)}` : "None"}</td>
        </tr>`,
      )
      .join("\n");

    const title = `MutantPilot Evaluation Report · ${sel.assay_name} (Top ${sel.budget}, ${sel.slice_label})`;
    const html = `<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>${escapeHtml(title)}</title>
  <style>${REPORT_STYLES}</style>
</head>
<body>
  <main>
    <header class="report-header">
      <p class="kicker">MutantPilot · Bounded Offline Reporter Evaluation Report</p>
      <h1>${escapeHtml(sel.assay_name)} · Top-${escapeHtml(sel.budget)} Audit</h1>
      <p class="claim">${escapeHtml(payload.product_claim)}</p>
    </header>

    <section class="panel">
      <h2>Scope, Dataset &amp; Provenance</h2>
      <div class="scope-box"><strong>Safety &amp; scope boundary:</strong> ${escapeHtml(payload.safety_boundary)}</div>
      <dl class="meta">
        <div><dt>Approved Reporter Assay</dt><dd>${escapeHtml(sel.assay_name)}</dd></div>
        <div><dt>Evaluation Slice</dt><dd>${escapeHtml(sel.slice_label)}</dd></div>
        <div><dt>Single Substitutions</dt><dd>${escapeHtml(slice.variants)} (${escapeHtml(slice.positions)} positions)</dd></div>
        <div><dt>Top-10% Bright Cutoff</dt><dd>${escapeHtml(slice.bright_count)} bright (&ge; ${formatNumber(slice.bright_cutoff_score, 3)})</dd></div>
        <div><dt>Shortlist Budget / Random</dt><dd>Top ${escapeHtml(sel.budget)} (rand ${formatNumber(slice.random_expected_hits, 2)})</dd></div>
        <div><dt>Exported (UTC)</dt><dd>${escapeHtml(payload.exported_utc)}</dd></div>
      </dl>
      <p style="margin-top:12px;"><strong>Readout scale (never pooled):</strong> ${escapeHtml(sel.readout)}</p>
      <p><strong>ProteinGym ${escapeHtml(prov.proteingym_version)} source:</strong> <code>${escapeHtml(prov.member)}</code> · SHA-256 <code>${escapeHtml(prov.sha256)}</code> · ${escapeHtml(prov.single_substitutions_retained)} single substitutions retained (${escapeHtml(prov.multi_substitutions_excluded)} multi-substitutions excluded from ${escapeHtml(prov.total_archive_rows)} total rows).</p>
    </section>

    <section class="panel">
      <h2>1. Dual-Metric Model Comparison (Whole-List Rank vs. Top-${escapeHtml(sel.budget)} Shortlist)</h2>
      <div class="callout">
        <strong>${escapeHtml(payload.metric_disagreement_callout.headline)}</strong><br>
        ${escapeHtml(payload.metric_disagreement_callout.detail)}
      </div>
      <table>
        <thead>
          <tr>
            <th>Model &amp; Paradigm</th>
            <th class="num">Singles Spearman</th>
            <th class="num">PG All-Var ρ</th>
            <th class="num">Top-${escapeHtml(sel.budget)} Bright Hits</th>
            <th class="num">Enrichment</th>
            <th class="num">Mean Measured</th>
            <th>Tie / Collapse</th>
          </tr>
        </thead>
        <tbody>
          ${modelRowsHtml}
        </tbody>
      </table>
    </section>

    <section class="panel">
      <h2>2. Model Disagreement &amp; Shortlist Overlap (${escapeHtml(pair.model_a_label)} vs. ${escapeHtml(pair.model_b_label)})</h2>
      <dl class="meta">
        <div><dt>Shared Top-${escapeHtml(pair.budget)} Overlap</dt><dd>${escapeHtml(pair.shared_top_k)} / ${escapeHtml(pair.budget)} (${formatNumber(pair.jaccard_pct, 1)}% Jaccard)</dd></div>
        <div><dt>Pairwise Rank Spearman</dt><dd>${formatNumber(pair.pairwise_spearman, 4)}</dd></div>
        <div><dt>Bright Hits (Shared / A-only / B-only)</dt><dd>${escapeHtml(pair.shared_bright_hits)} / ${escapeHtml(pair.only_a_bright_hits)} / ${escapeHtml(pair.only_b_bright_hits)}</dd></div>
        <div><dt>Largest Rank Spread</dt><dd>${formatNumber(pair.max_rank_gap_pct, 1)} pp</dd></div>
      </dl>
      <h3>Top Disagreement Variants (showing ${escapeHtml(pair.top_variants.length)} rows)</h3>
      <table>
        <thead>
          <tr>
            <th>Variant</th>
            <th class="num">Pos</th>
            <th class="num">Measured</th>
            <th class="num">${escapeHtml(pair.model_a_label)}</th>
            <th class="num">${escapeHtml(pair.model_b_label)}</th>
            <th class="num">Rank Gap</th>
            <th>Shortlist Status</th>
          </tr>
        </thead>
        <tbody>
          ${pairRowsHtml}
        </tbody>
      </table>
    </section>

    <section class="panel">
      <h2>3. Held-Out Combiner Gate Audit (${escapeHtml(comb.metric_label)})</h2>
      <div class="${comb.overall_verdict === "PASS" ? "verdict-pass" : "verdict-fail"}">
        <div class="verdict-title">${escapeHtml(comb.overall_verdict)} · ${escapeHtml(comb.headline)}</div>
        <p>${escapeHtml(comb.explanation)}</p>
      </div>
      <p><strong>Train-selected single models across ${escapeHtml(comb.total_splits)} splits:</strong> ${escapeHtml(comb.train_selected_models)} (mean ${formatNumber(comb.train_selected_single_mean, combDec)}; oracle ${escapeHtml(comb.oracle_single_model)} ${formatNumber(comb.oracle_single_mean, combDec)}).</p>
      <table>
        <thead>
          <tr>
            <th>Candidate Combiner</th>
            <th class="num">Held-Out Mean</th>
            <th class="num">Delta vs. Single</th>
            <th class="num">Split Wins</th>
            <th class="num">vs. Oracle</th>
            <th>Gate Verdict</th>
          </tr>
        </thead>
        <tbody>
          ${combinerRowsHtml}
        </tbody>
      </table>
    </section>

    <section class="panel">
      <h2>4. Coverage Gaps &amp; Flat-Score Tie Collapse Audit</h2>
      <h3>Models on ProteinGym GitHub Leaderboard Missing from v1.3 Score ZIP</h3>
      <ul>${missingHtml}</ul>
      <h3>Models with Quantization / Flat-Score Ties on Active Slice</h3>
      <table>
        <thead>
          <tr>
            <th>Model</th>
            <th class="num">Unique Values</th>
            <th class="num">Tied Variants</th>
            <th class="num">Max Tie Block</th>
            <th class="num">Top-${escapeHtml(sel.budget)} Boundary Tie</th>
          </tr>
        </thead>
        <tbody>
          ${tieHighlights || '<tr><td colspan="5">No major tie collapse in this slice.</td></tr>'}
        </tbody>
      </table>
    </section>

    <footer>
      Generated offline by MutantPilot Bounded Reporter Evaluator · Zero external dependencies · Print to PDF directly from your browser.
    </footer>
  </main>
</body>
</html>`;

    return {
      html,
      filename: makeFilename(state, "html"),
      payload,
    };
  }

  function createJsonExport(bundle, state, logic, exportedAt) {
    const payload = buildAuditPayload(bundle, state, logic, exportedAt);
    return {
      json: JSON.stringify(payload, null, 2) + "\n",
      filename: makeFilename(state, "json"),
      payload,
    };
  }

  const api = {
    escapeHtml,
    buildAuditPayload,
    createOfflineHtmlReport,
    createJsonExport,
  };

  if (typeof module !== "undefined" && module.exports) {
    module.exports = api;
  }
  if (globalScope) {
    globalScope.MUTANTPILOT_EVALUATE_REPORT = api;
  }
})(typeof window !== "undefined" ? window : globalThis);
