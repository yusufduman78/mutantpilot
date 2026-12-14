"use strict";

(function () {
  const bundle = window.MUTANTPILOT_EVALUATE_DATA;
  const logic = window.MUTANTPILOT_EVALUATE_LOGIC;
  const reportGen = window.MUTANTPILOT_EVALUATE_REPORT;

  const $ = id => document.getElementById(id);

  const state = {
    assayId: "avGFP",
    budget: 20,
    fold: 0,
    paradigmFilter: "all",
    sortBy: "singleSpearman",
    sortDir: "desc",
    modelA: "PoET",
    modelB: "ESM3",
    disagreementView: "union",
    combinerMetric: "hits_top20",
    previewOpen: false,
  };

  function showError(message) {
    const el = $("eval-error");
    if (el) {
      el.textContent = message;
      el.hidden = false;
    }
  }

  function clearChildren(node) {
    while (node.firstChild) node.removeChild(node.firstChild);
  }

  function el(tag, attrs, ...children) {
    const node = document.createElement(tag);
    if (attrs) {
      for (const [key, value] of Object.entries(attrs)) {
        if (value === null || value === undefined || value === false) continue;
        if (key === "className") node.className = value;
        else if (key === "text") node.textContent = String(value);
        else if (key === "dataset") {
          for (const [dk, dv] of Object.entries(value)) node.dataset[dk] = String(dv);
        } else {
          node.setAttribute(key, String(value));
        }
      }
    }
    for (const child of children) {
      if (child === null || child === undefined || child === false) continue;
      if (typeof child === "string" || typeof child === "number") {
        node.appendChild(document.createTextNode(String(child)));
      } else {
        node.appendChild(child);
      }
    }
    return node;
  }

  function svgEl(tag, attrs, text) {
    const node = document.createElementNS("http://www.w3.org/2000/svg", tag);
    if (attrs) {
      for (const [key, value] of Object.entries(attrs)) {
        node.setAttribute(key, String(value));
      }
    }
    if (text !== undefined && text !== null) node.textContent = String(text);
    return node;
  }

  function fmtInt(n) {
    return Number(n).toLocaleString("en-US");
  }

  function fmtNum(val, decimals) {
    if (val === null || val === undefined || !Number.isFinite(Number(val))) return "n/a";
    return Number(val).toFixed(decimals);
  }

  function fmtSigned(val, decimals) {
    if (val === null || val === undefined || !Number.isFinite(Number(val))) return "n/a";
    const n = Number(val);
    return (n > 0 ? "+" : "") + n.toFixed(decimals);
  }

  function fmtRank(r) {
    return Number.isInteger(r) ? `#${r}` : `#${r.toFixed(1)}`;
  }

  function triggerDownload(content, filename, mimeType) {
    const blob = new Blob([content], { type: mimeType });
    const url = URL.createObjectURL(blob);
    const link = document.createElement("a");
    try {
      link.href = url;
      link.download = filename;
      document.body.appendChild(link);
      link.click();
      document.body.removeChild(link);
    } finally {
      setTimeout(() => URL.revokeObjectURL(url), 1000);
    }
  }

  function populateStaticControls() {
    const paradigmSelect = $("eval-paradigm");
    clearChildren(paradigmSelect);
    for (const item of logic.PARADIGM_FILTERS) {
      paradigmSelect.appendChild(el("option", { value: item.id, text: item.label }));
    }

    for (const selectId of ["model-a", "model-b"]) {
      const sel = $(selectId);
      clearChildren(sel);
      for (const m of bundle.models) {
        const suffix = m.is_baseline ? " [Local CV]" : "";
        sel.appendChild(el("option", { value: m.id, text: `${m.label}${suffix}` }));
      }
    }
    $("model-a").value = state.modelA;
    $("model-b").value = state.modelB;

    if (bundle.product_claim) $("eval-product-claim").textContent = bundle.product_claim;
    if (bundle.safety_boundary) $("eval-safety-text").textContent = bundle.safety_boundary;
  }

  function renderDualMetricChart(evalResult) {
    const host = $("dual-metric-chart");
    clearChildren(host);
    const rows = evalResult.rows;
    $("chart-meta-note").textContent =
      `${rows.length} model${rows.length === 1 ? "" : "s"} shown · Random Top-${evalResult.budget}: ` +
      `${evalResult.randomExpectedHits.toFixed(2)} hits (${evalResult.randomHitRatePct.toFixed(1)}%)`;

    if (rows.length === 0) {
      host.appendChild(el("p", { className: "eval-pair-note", text: "No models match the active paradigm filter." }));
      return;
    }

    const rowHeight = 32;
    const topPad = 28;
    const bottomPad = 22;
    const width = 940;
    const height = topPad + rows.length * rowHeight + bottomPad;

    const labelEndX = 188;
    const spStartX = 200;
    const spWidth = 275;
    const spMin = -0.05;
    const spMax = Math.max(0.68, ...rows.map(r => r.singleSpearman)) + 0.04;
    const spScale = val => spStartX + ((Math.max(spMin, Math.min(spMax, val)) - spMin) / (spMax - spMin)) * spWidth;
    const spZeroX = spScale(0);

    const hitStartX = 560;
    const hitWidth = 300;
    const hitMax = Math.max(55, Math.ceil((Math.max(...rows.map(r => r.hitRatePct)) + 5) / 10) * 10);
    const hitScale = pct => hitStartX + (Math.max(0, Math.min(hitMax, pct)) / hitMax) * hitWidth;
    const randX = hitScale(evalResult.randomHitRatePct);

    const svg = svgEl("svg", {
      viewBox: `0 0 ${width} ${height}`,
      role: "img",
      "aria-label": `Dual-metric comparison of whole-list Spearman and Top-${evalResult.budget} bright hit rate on ${evalResult.assay.name}`,
    });

    // Section headers
    svg.appendChild(svgEl("text", { x: spStartX, y: 15, fill: "#4a5d55", "font-size": 11, "font-weight": 700 }, "Whole-List Spearman ρ (singles)"));
    svg.appendChild(svgEl("text", { x: hitStartX, y: 15, fill: "#4a5d55", "font-size": 11, "font-weight": 700 }, `Top-${evalResult.budget} Bright Hit Rate (%)`));

    // Spearman zero baseline
    svg.appendChild(svgEl("line", {
      x1: spZeroX, y1: topPad - 6, x2: spZeroX, y2: height - bottomPad + 4,
      stroke: "#b8c8bb", "stroke-width": 1,
    }));

    // Random hit-rate vertical dashed line
    svg.appendChild(svgEl("line", {
      x1: randX, y1: topPad - 6, x2: randX, y2: height - bottomPad + 4,
      stroke: "#8a3c2f", "stroke-width": 1.5, "stroke-dasharray": "4 3",
    }));
    svg.appendChild(svgEl("text", {
      x: randX + 4, y: height - 5, fill: "#8a3c2f", "font-size": 10.5, "font-weight": 600,
    }, `Random (${evalResult.randomHitRatePct.toFixed(1)}%)`));

    // Spearman axis ticks
    for (const tick of [0, 0.25, 0.5]) {
      if (tick <= spMax) {
        const tx = spScale(tick);
        svg.appendChild(svgEl("text", {
          x: tx, y: height - 5, fill: "#4a5d55", "font-size": 10.5, "text-anchor": "middle",
        }, tick.toFixed(2)));
      }
    }

    rows.forEach((row, index) => {
      const y = topPad + index * rowHeight;
      const cy = y + 14;

      // Subtle alternating row stripe
      if (index % 2 === 1) {
        svg.appendChild(svgEl("rect", {
          x: 0, y: y - 2, width, height: rowHeight - 2, rx: 4, fill: "#eef1ea", opacity: 0.6,
        }));
      }

      // Model label
      const displayLabel = row.label.length > 24 ? row.label.slice(0, 23) + "…" : row.label;
      svg.appendChild(svgEl("text", {
        x: labelEndX, y: cy + 4, fill: "#172d25", "font-size": 12, "font-weight": 650, "text-anchor": "end",
      }, displayLabel));

      // Spearman track & bar
      svg.appendChild(svgEl("rect", {
        x: spStartX, y: y + 6, width: spWidth, height: 14, rx: 3, fill: "#dde3d9", opacity: 0.65,
      }));
      const xVal = spScale(row.singleSpearman);
      const barX = Math.min(spZeroX, xVal);
      const barW = Math.max(2, Math.abs(xVal - spZeroX));
      svg.appendChild(svgEl("rect", {
        x: barX, y: y + 6, width: barW, height: 14, rx: 3,
        fill: row.isBaseline ? "#a87628" : "#245940",
      }));
      svg.appendChild(svgEl("text", {
        x: spStartX + spWidth + 8, y: cy + 4, fill: "#172d25", "font-size": 11.5, "font-weight": 650,
      }, row.singleSpearman.toFixed(3)));

      // Hit rate track & bar
      svg.appendChild(svgEl("rect", {
        x: hitStartX, y: y + 6, width: hitWidth, height: 14, rx: 3, fill: "#dde3d9", opacity: 0.65,
      }));
      const hBarW = Math.max(2, hitScale(row.hitRatePct) - hitStartX);
      svg.appendChild(svgEl("rect", {
        x: hitStartX, y: y + 6, width: hBarW, height: 14, rx: 3,
        fill: row.isBaseline ? "#a87628" : "#28577c",
      }));
      svg.appendChild(svgEl("text", {
        x: hitStartX + hitWidth + 8, y: cy + 4, fill: "#172d25", "font-size": 11.5, "font-weight": 650,
      }, `${row.hits.toFixed(1)}/${evalResult.budget} (${row.hitRatePct.toFixed(0)}%)`));
    });

    host.appendChild(svg);
  }

  function renderComparisonPanel(evalResult) {
    // Callout
    const calloutBox = $("disagreement-callout");
    clearChildren(calloutBox);
    calloutBox.className = evalResult.callout.hasDisagreement ? "eval-callout" : "eval-callout eval-callout--aligned";
    calloutBox.appendChild(el("strong", { text: evalResult.callout.headline }));
    calloutBox.appendChild(document.createTextNode(evalResult.callout.detail));

    // Chart
    renderDualMetricChart(evalResult);

    // Column header updates & aria-sort
    $("col-hits-label").textContent = `Top-${evalResult.budget} Bright Hits`;
    document.querySelectorAll("#model-comparison-table thead th[data-sort]").forEach(th => {
      const key = th.getAttribute("data-sort");
      const indicator = th.querySelector(".eval-sort-indicator");
      if (key === state.sortBy) {
        th.setAttribute("aria-sort", state.sortDir === "asc" ? "ascending" : "descending");
        if (indicator) indicator.textContent = state.sortDir === "asc" ? "▲" : "▼";
      } else {
        th.setAttribute("aria-sort", "none");
        if (indicator) indicator.textContent = "⇅";
      }
    });

    // Table body
    const tbody = $("model-comparison-body");
    clearChildren(tbody);

    const spearmanLeaderId = evalResult.callout.spearmanLeader ? evalResult.callout.spearmanLeader.modelId : null;
    const hitsLeaderId = evalResult.callout.hitsLeader ? evalResult.callout.hitsLeader.modelId : null;

    if (evalResult.rows.length === 0) {
      tbody.appendChild(el("tr", { className: "empty-row" }, el("td", { colspan: 6, text: "No models match this paradigm filter." })));
      return;
    }

    for (const row of evalResult.rows) {
      const tags = [];
      if (row.isBaseline) tags.push(el("span", { className: "eval-pill eval-pill--baseline", text: "Local baseline" }));
      if (row.usesMsa) tags.push(el("span", { className: "eval-pill eval-pill--msa", text: "MSA" }));
      if (row.usesStructure) tags.push(el("span", { className: "eval-pill eval-pill--struct", text: "Structure" }));
      if (!row.isBaseline && !row.usesMsa && !row.usesStructure) {
        tags.push(el("span", { className: "eval-pill eval-pill--seq", text: "Seq-only" }));
      }
      if (row.modelId === spearmanLeaderId) {
        tags.push(el("span", { className: "eval-pill eval-pill--pass", text: "#1 Spearman" }));
      }
      if (row.modelId === hitsLeaderId) {
        tags.push(el("span", { className: "eval-pill eval-pill--pass", text: `#1 Top-${evalResult.budget}` }));
      }

      const modelCell = el(
        "td",
        null,
        el(
          "div",
          { className: "eval-model-cell" },
          el("div", { className: "eval-model-title" }, el("strong", { text: row.label }), ...tags),
          el("span", { className: "eval-model-paradigm", text: `${row.paradigm} · ${row.year}` }),
        ),
      );

      const spCell = el("td", { className: "num" }, el("strong", { text: row.singleSpearman.toFixed(4) }));

      let pgCell;
      if (row.proteingymAllSpearman !== null) {
        pgCell = el(
          "td",
          { className: "num" },
          el("span", { text: row.proteingymAllSpearman.toFixed(3) }),
          el("span", {
            className: "eval-submetric",
            text: `singles ${fmtSigned(-row.regimeGap, 3)}`,
          }),
        );
      } else {
        pgCell = el("td", { className: "num" }, el("span", { className: "eval-submetric", text: state.fold === 0 ? "n/a (local)" : "full panel only" }));
      }

      const hitsCell = el(
        "td",
        { className: "num" },
        el("strong", { text: `${row.hits.toFixed(2)} / ${evalResult.budget}` }),
        el("span", {
          className: "eval-submetric",
          text: `${row.hitRatePct.toFixed(1)}% · ${row.enrichment.toFixed(2)}x rand`,
        }),
      );

      const measDecimals = state.assayId === "cgreGFP" ? 1 : 3;
      const measCell = el("td", { className: "num", text: fmtNum(row.meanMeasuredTop, measDecimals) });

      let tieBadge;
      if (row.boundaryTieAtK > 0) {
        tieBadge = el("span", {
          className: "eval-pill eval-pill--fail",
          text: `Cutoff tie (${row.boundaryTieAtK}) · ${row.ties.tied_pct.toFixed(1)}%`,
        });
      } else if (row.ties.tied_pct >= 50 || row.ties.max_tie_group >= 10) {
        tieBadge = el("span", {
          className: "eval-pill eval-pill--warn",
          text: `${row.ties.tied_pct.toFixed(1)}% tied (max ${row.ties.max_tie_group})`,
        });
      } else if (row.ties.tied_pct >= 15) {
        tieBadge = el("span", {
          className: "eval-pill eval-pill--neutral",
          text: `${row.ties.tied_pct.toFixed(1)}% tied (max ${row.ties.max_tie_group})`,
        });
      } else {
        tieBadge = el("span", { className: "eval-pill eval-pill--pass", text: "Clean" });
      }

      const tr = el(
        "tr",
        { className: row.modelId === spearmanLeaderId || row.modelId === hitsLeaderId ? "eval-row-leader" : "" },
        modelCell,
        spCell,
        pgCell,
        hitsCell,
        measCell,
        el("td", null, tieBadge),
      );
      tbody.appendChild(tr);
    }
  }

  function renderDisagreementPanel(pairResult) {
    const metricsHost = $("pair-metrics");
    clearChildren(metricsHost);

    const tiles = [
      {
        label: `Shared Top-${pairResult.budget} overlap`,
        value: `${pairResult.sharedCount} / ${pairResult.budget} (${pairResult.jaccardPct.toFixed(1)}% Jaccard)`,
      },
      {
        label: "Pairwise rank Spearman",
        value: pairResult.pairwiseSpearman.toFixed(4),
      },
      {
        label: "Bright hits (Shared / A-only / B-only)",
        value: `${pairResult.sharedBright} / ${pairResult.onlyABright} / ${pairResult.onlyBBright}`,
      },
      {
        label: "Largest rank spread",
        value: `${pairResult.maxRankGap.toFixed(1)} pp`,
      },
    ];

    for (const tile of tiles) {
      metricsHost.appendChild(
        el(
          "div",
          { className: "metric-tile" },
          el("dt", { text: tile.label }),
          el("dd", { text: tile.value }),
        ),
      );
    }

    document.querySelectorAll("#disagreement-filter-tabs button").forEach(btn => {
      btn.setAttribute("aria-pressed", btn.dataset.view === state.disagreementView ? "true" : "false");
    });

    $("pair-col-a").textContent = `${pairResult.modelA.label} Rank & Score`;
    $("pair-col-b").textContent = `${pairResult.modelB.label} Rank & Score`;

    if (pairResult.sameModel) {
      $("pair-table-note").textContent = "Model A and Model B are identical — choose two different models to inspect disagreements.";
    } else {
      $("pair-table-note").textContent =
        `Showing ${pairResult.variants.length} of ${pairResult.totalMatching} matching variants ` +
        `(${pairResult.modelA.label}: ${pairResult.hitsA.toFixed(2)} hits vs. ${pairResult.modelB.label}: ${pairResult.hitsB.toFixed(2)} hits).`;
    }

    const tbody = $("pair-variants-body");
    clearChildren(tbody);

    if (pairResult.variants.length === 0) {
      tbody.appendChild(
        el("tr", { className: "empty-row" }, el("td", { colspan: 7, text: "No variants in this disagreement filter." })),
      );
      return;
    }

    const measDec = state.assayId === "cgreGFP" ? 1 : 4;
    for (const v of pairResult.variants) {
      let badge;
      if (v.membership === "shared") {
        badge = el("span", { className: "eval-pill eval-pill--pass", text: `Shared Top-${pairResult.budget}` });
      } else if (v.membership === "onlyA") {
        badge = el("span", { className: "eval-pill eval-pill--msa", text: `Only in A` });
      } else if (v.membership === "onlyB") {
        badge = el("span", { className: "eval-pill eval-pill--struct", text: `Only in B` });
      } else {
        badge = el("span", { className: "eval-pill eval-pill--neutral", text: "Outside Top-K" });
      }

      const measCell = el(
        "td",
        { className: "num" },
        el("span", { text: fmtNum(v.measuredScore, measDec) }),
        " ",
        v.isBright ? el("span", { className: "eval-pill eval-pill--pass", text: "Bright" }) : null,
      );

      tbody.appendChild(
        el(
          "tr",
          { className: v.isBright ? "bright-row" : "" },
          el("td", { className: "variant-id", text: v.mutant }),
          el("td", { className: "num", text: v.position }),
          measCell,
          el(
            "td",
            { className: "num" },
            el("strong", { text: fmtRank(v.rankA) }),
            el("span", { className: "eval-submetric", text: `${v.scoreA.toFixed(3)} (${v.pctA.toFixed(1)}%)` }),
          ),
          el(
            "td",
            { className: "num" },
            el("strong", { text: fmtRank(v.rankB) }),
            el("span", { className: "eval-submetric", text: `${v.scoreB.toFixed(3)} (${v.pctB.toFixed(1)}%)` }),
          ),
          el("td", { className: "num", text: `${v.rankGap.toFixed(1)} pp` }),
          el("td", null, badge),
        ),
      );
    }
  }

  function renderCombinerPanel(combView) {
    document.querySelectorAll("#combiner-metric-tabs button").forEach(btn => {
      btn.setAttribute("aria-pressed", btn.dataset.metric === state.combinerMetric ? "true" : "false");
    });

    const banner = $("combiner-verdict-banner");
    banner.setAttribute("data-verdict", combView.overallVerdict);
    $("combiner-verdict-stamp").textContent = combView.overallVerdict;
    $("combiner-verdict-headline").textContent = combView.headline;
    $("combiner-verdict-explanation").textContent = combView.explanation;

    const dec = combView.metric.decimals;
    const metaHost = $("combiner-meta");
    clearChildren(metaHost);
    metaHost.appendChild(
      el("span", null, "Train-selected single: ", el("strong", { text: `${combView.baselineMean.toFixed(dec)}` }), ` (${combView.trainSelections})`),
    );
    metaHost.appendChild(
      el("span", null, "Oracle best single: ", el("strong", { text: `${combView.oracleModelLabel} · ${combView.oracleMean.toFixed(dec)}` })),
    );
    metaHost.appendChild(
      el("span", null, "Predeclared gain threshold: ", el("strong", { text: `${combView.metric.minGainLabel} & ≥ ${combView.protocol.acceptance_gate.min_win_rate_pct}% wins` })),
    );

    const tbody = $("combiner-body");
    clearChildren(tbody);
    for (const row of combView.rows) {
      const verdictPill =
        row.verdict === "PASS"
          ? el("span", { className: "eval-pill eval-pill--pass", text: "PASS · Keep" })
          : el("span", { className: "eval-pill eval-pill--fail", text: "FAIL · Do not combine" });

      tbody.appendChild(
        el(
          "tr",
          { className: row.verdict === "PASS" ? "eval-row-leader" : "" },
          el(
            "td",
            null,
            el("strong", { text: row.label }),
            el("span", { className: "eval-submetric", text: row.description }),
          ),
          el("td", { className: "num" }, el("strong", { text: row.meanScore.toFixed(dec) })),
          el("td", { className: "num", text: fmtSigned(row.meanDelta, dec) }),
          el(
            "td",
            { className: "num" },
            el("strong", { text: `${row.wins} / ${combView.totalSplits}` }),
            el("span", { className: "eval-submetric", text: `${row.winRatePct.toFixed(1)}% (${row.ties}t / ${row.losses}l)` }),
          ),
          el("td", { className: "num", text: fmtSigned(row.deltaVsOracle, dec) }),
          el("td", null, verdictPill, el("span", { className: "eval-submetric", text: row.reason })),
        ),
      );
    }

    const protoBody = $("combiner-protocol-body");
    clearChildren(protoBody);
    protoBody.appendChild(
      el("p", {
        text:
          `Protocol: ${combView.totalSplits} held-out splits (${combView.protocol.seeds.length} seeds [${combView.protocol.seeds.join(", ")}] × ` +
          `${combView.protocol.folds_per_seed} folds) grouped strictly by residue position (zero shared positions between train and test). ` +
          `Bright definition: ${combView.protocol.bright_hit_definition}.`,
      }),
    );
    if (combView.sensitivity && combView.sensitivity.combiners) {
      const sensRank = combView.sensitivity.combiners.top2_rank_avg;
      const sensZ = combView.sensitivity.combiners.top2_zscore_avg;
      protoBody.appendChild(
        el("p", {
          text:
            `Metric-matched Top-20 diagnostic (selecting models by training Top-20 hits instead of training Spearman): ` +
            `train-selected single drops to ${fmtNum(combView.sensitivity.train_selected_single_mean, 3)} hits due to Top-20 selection noise; ` +
            `Top-2 equal rank avg reaches ${sensRank.mean_score.toFixed(3)} (${sensRank.wins}/30 wins, ${sensRank.verdict}), ` +
            `while Top-2 equal z-score avg stays ${sensZ.mean_score.toFixed(3)} (${sensZ.wins}/30 wins, ${sensZ.verdict}).`,
        }),
      );
    }
  }

  function renderAuditPanel(evalResult) {
    const assay = evalResult.assay;
    const prov = bundle.provenance.members[state.assayId];
    const multiExcluded = prov.total_rows - prov.single_substitutions;

    const dl = $("audit-provenance-dl");
    clearChildren(dl);
    const kvItems = [
      ["ProteinGym release", `${bundle.landscape_audit.proteingym_version} (${bundle.landscape_audit.downloadable_v13_models} downloadable / ${bundle.landscape_audit.leaderboard_models} leaderboard models)`],
      ["Archive member", prov.member],
      ["Single substitutions", `${fmtInt(prov.single_substitutions)} retained across ${prov.positions} positions (${fmtInt(multiExcluded)} multi-substitutions excluded from ${fmtInt(prov.total_rows)} rows)`],
      ["Readout scale", assay.readout],
      ["Curated selection", `12 cross-paradigm models chosen from ${bundle.landscape_audit.downloadable_v13_models} archived columns (avoiding near-duplicate checkpoint redundancy) + 1 leakage-checked Pair mean baseline`],
      ["SHA-256 checksum", null],
    ];
    for (const [k, v] of kvItems) {
      const dd = k === "SHA-256 checksum"
        ? el("dd", null, el("code", { className: "eval-code", text: prov.sha256 }))
        : el("dd", { text: v });
      dl.appendChild(el("div", null, el("dt", { text: k }), dd));
    }

    const missingList = $("audit-missing-list");
    clearChildren(missingList);
    for (const m of bundle.landscape_audit.missing_from_v13_zip) {
      const avText = m.avGFP_all_spearman === null ? "NaN" : m.avGFP_all_spearman.toFixed(3);
      const cgText = m.cgreGFP_all_spearman === null ? "NaN" : m.cgreGFP_all_spearman.toFixed(3);
      missingList.appendChild(
        el(
          "li",
          null,
          el("strong", { text: m.model }),
          ` (all-variant Spearman: avGFP ${avText}, cgreGFP ${cgText}) — ${m.note}`,
        ),
      );
    }

    const repBody = $("audit-reporters-body");
    clearChildren(repBody);
    for (const rep of bundle.landscape_audit.fluorescent_reporters_in_proteingym) {
      const badge = rep.included_in_workspace
        ? el("span", { className: "eval-pill eval-pill--pass", text: "Included" })
        : el("span", { className: "eval-pill eval-pill--neutral", text: "Deferred (#67)" });
      repBody.appendChild(
        el(
          "tr",
          { className: rep.short_name === state.assayId ? "eval-row-leader" : "" },
          el("td", null, el("strong", { text: rep.short_name }), el("span", { className: "eval-submetric", text: rep.species })),
          el("td", { className: "num", text: fmtInt(rep.single_substitutions) }),
          el("td", { className: "num", text: fmtInt(rep.total_variants) }),
          el("td", null, badge),
        ),
      );
    }

    // Tie collapse audit table
    $("audit-ties-boundary-col").textContent = `Top-${evalResult.budget} Cutoff Tie`;
    const boundaryCount = evalResult.tieAuditRows.filter(r => r.boundaryTieAtK > 0).length;
    const evRow = evalResult.tieAuditRows.find(r => r.modelId === "EVmutation");
    const extraWarning =
      state.assayId === "cgreGFP" && evRow && evRow.ties.max_tie_group >= 50
        ? ` Alert: EVmutation assigns an identical score (${evRow.ties.max_tie_score}) to ${evRow.ties.max_tie_group} unaligned terminal/loop variants on cgreGFP, straddling Top-20, Top-50, and Top-100.`
        : " Arbitrary tie-breaking (such as alphabetical variant order) can silently alter Top-K picks; MutantPilot computes exact uniform-tie expectations.";
    $("audit-ties-note").textContent =
      `${boundaryCount} model${boundaryCount === 1 ? "" : "s"} have ties straddling the Top-${evalResult.budget} cutoff on this slice.` + extraWarning;

    const tieBody = $("audit-ties-body");
    clearChildren(tieBody);
    for (const row of evalResult.tieAuditRows) {
      const cutoffCell =
        row.boundaryTieAtK > 0
          ? el("td", { className: "num" }, el("span", { className: "eval-pill eval-pill--fail", text: `${row.boundaryTieAtK}-way tie` }))
          : el("td", { className: "num", text: "None" });

      const maxTieText =
        row.ties.max_tie_group >= 10 && row.ties.max_tie_score !== null
          ? `${row.ties.max_tie_group} (at ${Number(row.ties.max_tie_score).toFixed(3)})`
          : String(row.ties.max_tie_group);

      tieBody.appendChild(
        el(
          "tr",
          { className: row.boundaryTieAtK > 0 ? "bright-row" : "" },
          el("td", null, el("strong", { text: row.label })),
          el("td", { className: "num", text: fmtInt(row.ties.unique_values) }),
          el("td", { className: "num", text: `${row.ties.tied_pct.toFixed(1)}%` }),
          el("td", { className: "num", text: maxTieText }),
          cutoffCell,
        ),
      );
    }
  }

  const PREVIEW_TAGS = new Set(
    "main header footer section div p h1 h2 h3 span strong code ul li dl dt dd table thead tbody tr th td".split(" "),
  );

  function cloneSafeReportNode(node, output) {
    if (node.nodeType === Node.TEXT_NODE) {
      output.appendChild(document.createTextNode(node.textContent));
      return;
    }
    if (node.nodeType !== Node.ELEMENT_NODE || !PREVIEW_TAGS.has(node.localName)) return;
    const copy = document.createElement(node.localName);
    for (const attr of ["class", "scope", "colspan"]) {
      if (node.hasAttribute(attr)) copy.setAttribute(attr, node.getAttribute(attr));
    }
    for (const child of node.childNodes) cloneSafeReportNode(child, copy);
    output.appendChild(copy);
  }

  function refreshReportPreview() {
    const host = $("report-preview-host");
    if (!host) return;
    const root = host.shadowRoot || host.attachShadow({ mode: "open" });
    if (!state.previewOpen) {
      root.replaceChildren();
      return;
    }
    const { html } = reportGen.createOfflineHtmlReport(bundle, state, logic, new Date());
    const parsed = new DOMParser().parseFromString(html, "text/html");
    const frag = document.createDocumentFragment();
    const styleEl = document.createElement("style");
    const sourceStyle = parsed.querySelector("style");
    styleEl.textContent = `:host { display: block; padding: 16px; color: #172d25; font: 15px/1.5 -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, Arial, sans-serif; }\n${sourceStyle ? sourceStyle.textContent : ""}`;
    frag.appendChild(styleEl);
    const mainEl = parsed.querySelector("main");
    if (mainEl) cloneSafeReportNode(mainEl, frag);
    root.replaceChildren(frag);
  }

  function renderAll() {
    const evalResult = logic.evaluateAssaySlice(bundle, {
      assayId: state.assayId,
      budget: state.budget,
      fold: state.fold,
      paradigmFilter: state.paradigmFilter,
      sortBy: state.sortBy,
      sortDir: state.sortDir,
    });

    // Update top KPIs & readout note (never pooled across assays!)
    $("kpi-variants").textContent = fmtInt(evalResult.slice.variantCount);
    $("kpi-positions").textContent = fmtInt(evalResult.slice.positionCount);
    $("kpi-bright").textContent = fmtInt(evalResult.slice.brightCount);
    $("eval-readout-note").textContent =
      `Active scale (${evalResult.assay.id}): ${evalResult.assay.readout} · Bright cutoff ≥ ` +
      `${fmtNum(evalResult.slice.brightCutoff, state.assayId === "cgreGFP" ? 1 : 4)}`;

    renderComparisonPanel(evalResult);

    const pairResult = logic.compareModels(bundle, {
      assayId: state.assayId,
      modelA: state.modelA,
      modelB: state.modelB,
      budget: state.budget,
      fold: state.fold,
      viewMode: state.disagreementView,
      maxRows: 60,
    });
    renderDisagreementPanel(pairResult);

    const combView = logic.getCombinerAuditView(bundle, {
      assayId: state.assayId,
      metric: state.combinerMetric,
    });
    renderCombinerPanel(combView);

    renderAuditPanel(evalResult);
    refreshReportPreview();
  }

  function bindEvents() {
    $("eval-assay").addEventListener("change", event => {
      state.assayId = event.target.value;
      const defaults = logic.DEFAULT_MODEL_PAIRS[state.assayId] || ["PoET", "ESM3"];
      state.modelA = defaults[0];
      state.modelB = defaults[1];
      $("model-a").value = state.modelA;
      $("model-b").value = state.modelB;
      $("export-status").textContent = "";
      renderAll();
    });

    $("eval-budget").addEventListener("change", event => {
      state.budget = Number(event.target.value);
      $("export-status").textContent = "";
      renderAll();
    });

    $("eval-fold").addEventListener("change", event => {
      state.fold = Number(event.target.value);
      $("export-status").textContent = "";
      renderAll();
    });

    $("eval-paradigm").addEventListener("change", event => {
      state.paradigmFilter = event.target.value;
      renderAll();
    });

    document.querySelectorAll("#model-comparison-table .eval-sort-btn").forEach(btn => {
      btn.addEventListener("click", () => {
        const key = btn.dataset.sortKey;
        if (state.sortBy === key) {
          state.sortDir = state.sortDir === "desc" ? "asc" : "desc";
        } else {
          state.sortBy = key;
          state.sortDir = key === "label" ? "asc" : "desc";
        }
        renderAll();
      });
    });

    $("model-a").addEventListener("change", event => {
      state.modelA = event.target.value;
      renderAll();
    });

    $("model-b").addEventListener("change", event => {
      state.modelB = event.target.value;
      renderAll();
    });

    $("swap-models-btn").addEventListener("click", () => {
      const tmp = state.modelA;
      state.modelA = state.modelB;
      state.modelB = tmp;
      $("model-a").value = state.modelA;
      $("model-b").value = state.modelB;
      renderAll();
    });

    document.querySelectorAll("#disagreement-filter-tabs button").forEach(btn => {
      btn.addEventListener("click", () => {
        state.disagreementView = btn.dataset.view;
        renderAll();
      });
    });

    document.querySelectorAll("#combiner-metric-tabs button").forEach(btn => {
      btn.addEventListener("click", () => {
        state.combinerMetric = btn.dataset.metric;
        renderAll();
      });
    });

    $("export-html-btn").addEventListener("click", () => {
      try {
        const { html, filename } = reportGen.createOfflineHtmlReport(bundle, state, logic, new Date());
        triggerDownload(html, filename, "text/html;charset=utf-8");
        $("export-status").textContent = `Offline HTML report ready: ${filename}`;
      } catch (err) {
        $("export-status").textContent = `Could not export HTML report: ${err.message}`;
      }
    });

    $("export-json-btn").addEventListener("click", () => {
      try {
        const { json, filename } = reportGen.createJsonExport(bundle, state, logic, new Date());
        triggerDownload(json, filename, "application/json;charset=utf-8");
        $("export-status").textContent = `JSON audit bundle ready: ${filename}`;
      } catch (err) {
        $("export-status").textContent = `Could not export JSON audit: ${err.message}`;
      }
    });

    const togglePreview = open => {
      state.previewOpen = open;
      $("report-preview-section").hidden = !open;
      $("preview-report-btn").setAttribute("aria-expanded", open ? "true" : "false");
      $("preview-report-btn").textContent = open ? "Hide preview" : "Preview report";
      refreshReportPreview();
    };

    $("preview-report-btn").addEventListener("click", () => togglePreview(!state.previewOpen));
    $("close-preview-btn").addEventListener("click", () => togglePreview(false));
  }

  function init() {
    if (!bundle || !logic || !reportGen) {
      showError("Could not load offline evaluation data bundle (evaluate-data.js / evaluate-logic.js / evaluate-report.js).");
      return;
    }
    try {
      populateStaticControls();
      bindEvents();
      renderAll();
    } catch (err) {
      showError("Failed to initialize Bounded Reporter Evaluation workspace: " + err.message);
    }
  }

  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", init);
  } else {
    init();
  }
})();
