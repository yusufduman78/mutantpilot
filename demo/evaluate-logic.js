"use strict";

(function (globalScope) {
  const FLOAT_TOL = 1e-12;

  const PARADIGM_FILTERS = [
    { id: "all", label: "All paradigms (13)" },
    { id: "msa_only", label: "MSA / Evolutionary (4)" },
    { id: "msa_hybrid", label: "MSA + Structure hybrid (2)" },
    { id: "structure_only", label: "Structure-aware / Inverse folding (4)" },
    { id: "sequence_only", label: "Sequence-only pLM (2)" },
    { id: "baseline", label: "Local baseline (1)" },
  ];

  const DEFAULT_MODEL_PAIRS = {
    avGFP: ["PoET", "ESM3"],
    cgreGFP: ["PoET", "MSA_Transformer_ensemble"],
  };

  function modelParadigmGroup(model) {
    if (model.is_baseline) return "baseline";
    if (model.uses_msa && model.uses_structure) return "msa_hybrid";
    if (model.uses_msa && !model.uses_structure) return "msa_only";
    if (!model.uses_msa && model.uses_structure) return "structure_only";
    return "sequence_only";
  }

  function matchesParadigmFilter(model, filterKey) {
    if (!filterKey || filterKey === "all") return true;
    return modelParadigmGroup(model) === filterKey;
  }

  // Exact ascending midrank percentiles in [0, 100], matching Python rank_percentiles().
  function rankPercentiles(values) {
    const n = values.length;
    if (n === 0) return [];
    if (n === 1) return [50.0];
    const order = Array.from({ length: n }, (_, i) => i).sort((a, b) => values[a] - values[b]);
    const result = new Array(n);
    for (let start = 0; start < n; ) {
      let end = start + 1;
      while (end < n && values[order[end]] === values[order[start]]) end++;
      const avgRank = (start + end - 1) / 2;
      const pct = (100.0 * avgRank) / (n - 1);
      for (let i = start; i < end; i++) {
        result[order[i]] = pct;
      }
      start = end;
    }
    return result;
  }

  // Exact descending competition/midrank positions (1 = highest score) for display.
  function descendingRanks(values) {
    const n = values.length;
    const order = Array.from({ length: n }, (_, i) => i).sort((a, b) => values[b] - values[a]);
    const ranks = new Array(n);
    for (let start = 0; start < n; ) {
      let end = start + 1;
      while (end < n && values[order[end]] === values[order[start]]) end++;
      // Midrank 1-indexed descending: e.g., tie for 1st & 2nd -> 1.5
      const midRank = (start + 1 + end) / 2;
      for (let i = start; i < end; i++) {
        ranks[order[i]] = midRank;
      }
      start = end;
    }
    return ranks;
  }

  // Exact tie-aware Spearman correlation matching Python spearman().
  function spearman(x, y) {
    const n = x.length;
    if (n !== y.length || n < 2) return NaN;
    const rx = rankPercentiles(x);
    const ry = rankPercentiles(y);
    let meanX = 0;
    let meanY = 0;
    for (let i = 0; i < n; i++) {
      meanX += rx[i];
      meanY += ry[i];
    }
    meanX /= n;
    meanY /= n;
    let num = 0;
    let denX = 0;
    let denY = 0;
    for (let i = 0; i < n; i++) {
      const dx = rx[i] - meanX;
      const dy = ry[i] - meanY;
      num += dx * dy;
      denX += dx * dx;
      denY += dy * dy;
    }
    if (denX === 0 || denY === 0) return 0;
    return num / Math.sqrt(denX * denY);
  }

  // Exact uniform tie-breaking Top-K weights matching evaluate_avgfp_budget.top_weights().
  function topWeights(values, budget) {
    const n = values.length;
    const weights = new Array(n).fill(0);
    if (n === 0 || budget <= 0) return weights;
    const k = Math.min(budget, n);
    const sorted = [...values].sort((a, b) => b - a);
    const cutoff = sorted[k - 1];
    let strictlyAbove = 0;
    let atCutoff = 0;
    for (let i = 0; i < n; i++) {
      if (values[i] > cutoff) strictlyAbove++;
      else if (values[i] === cutoff) atCutoff++;
    }
    const share = atCutoff > 0 ? (k - strictlyAbove) / atCutoff : 0;
    for (let i = 0; i < n; i++) {
      if (values[i] > cutoff) weights[i] = 1;
      else if (values[i] === cutoff) weights[i] = share;
    }
    return weights;
  }

  function expectedHits(predicted, relevance, budget) {
    const weights = topWeights(predicted, budget);
    let total = 0;
    for (let i = 0; i < weights.length; i++) {
      total += weights[i] * relevance[i];
    }
    return total;
  }

  function expectedMeanMeasured(predicted, measured, budget) {
    const k = Math.min(budget, predicted.length);
    if (k <= 0) return NaN;
    const weights = topWeights(predicted, k);
    let total = 0;
    for (let i = 0; i < weights.length; i++) {
      total += weights[i] * measured[i];
    }
    return total / k;
  }

  function computeTieAudit(values, budgets) {
    const n = values.length;
    const counts = new Map();
    for (let i = 0; i < n; i++) {
      const v = values[i];
      counts.set(v, (counts.get(v) || 0) + 1);
    }
    const uniqueValues = counts.size;
    let maxTieGroup = 0;
    let tiedVariants = 0;
    let maxTieScore = null;
    for (const [val, count] of counts.entries()) {
      if (count > maxTieGroup) {
        maxTieGroup = count;
        maxTieScore = val;
      }
      if (count >= 2) tiedVariants += count;
    }
    const tiedPct = n ? Math.round((10000 * tiedVariants) / n) / 100 : 0;
    const sortedDesc = [...values].sort((a, b) => b - a);
    const boundaryTies = {};
    for (const k of budgets) {
      if (k > n) {
        boundaryTies[String(k)] = 0;
        continue;
      }
      const cutoff = sortedDesc[k - 1];
      let above = 0;
      for (let i = 0; i < n; i++) {
        if (values[i] > cutoff) above++;
      }
      const atCut = counts.get(cutoff) || 0;
      boundaryTies[String(k)] = above < k && above + atCut > k ? atCut : 0;
    }
    return {
      unique_values: uniqueValues,
      max_tie_group: maxTieGroup,
      max_tie_score: maxTieGroup >= 2 ? maxTieScore : null,
      tied_variants: tiedVariants,
      tied_pct: tiedPct,
      boundary_ties: boundaryTies,
    };
  }

  // Deterministic Top-K ordering: score descending, mutant ID ascending on ties.
  function topKIndices(mutants, values, budget) {
    const k = Math.min(budget, mutants.length);
    const order = Array.from({ length: mutants.length }, (_, i) => i).sort((a, b) => {
      if (values[b] !== values[a]) return values[b] - values[a];
      return mutants[a] < mutants[b] ? -1 : mutants[a] > mutants[b] ? 1 : 0;
    });
    return order.slice(0, k);
  }

  function extractSlice(assay, fold) {
    const foldNum = Number(fold) || 0;
    const indices = [];
    const mutants = [];
    const positions = [];
    const measured = [];
    const dmsBin = [];
    const folds = [];
    const posSet = new Set();

    for (let i = 0; i < assay.variants.length; i++) {
      const row = assay.variants[i];
      if (foldNum !== 0 && row[5] !== foldNum) continue;
      indices.push(i);
      mutants.push(row[0]);
      positions.push(row[1]);
      measured.push(row[2]);
      dmsBin.push(row[4]);
      folds.push(row[5]);
      posSet.add(row[1]);
    }
    const n = indices.length;
    const brightCount = Math.ceil(n / 10);
    const relevance = topWeights(measured, brightCount);
    const sortedMeasured = [...measured].sort((a, b) => b - a);
    const brightCutoff = n > 0 ? sortedMeasured[brightCount - 1] : NaN;
    const isBright = relevance.map(w => w > 0);

    return {
      fold: foldNum,
      indices,
      mutants,
      positions,
      measured,
      dmsBin,
      folds,
      variantCount: n,
      positionCount: posSet.size,
      brightCount,
      brightCutoff,
      relevance,
      isBright,
    };
  }

  function sliceScoresForModel(assay, modelId, indices) {
    const full = assay.scores[modelId];
    if (!full) throw new Error("Missing score array for model: " + modelId);
    const arr = new Array(indices.length);
    for (let i = 0; i < indices.length; i++) {
      arr[i] = full[indices[i]];
    }
    return arr;
  }

  function buildMetricDisagreementCallout(rows, budget, assayName, sliceLabel) {
    const published = rows.filter(r => !r.isBaseline);
    const pool = published.length >= 2 ? published : rows;
    if (pool.length === 0) {
      return {
        hasDisagreement: false,
        headline: "No models match the active paradigm filter.",
        detail: "Select All paradigms or another category to compare whole-list Spearman against fixed-budget recovery.",
      };
    }
    const bySpearman = [...pool].sort((a, b) => b.singleSpearman - a.singleSpearman || b.hits - a.hits);
    const byHits = [...pool].sort((a, b) => b.hits - a.hits || b.singleSpearman - a.singleSpearman);
    const spearmanLeader = bySpearman[0];
    const hitsLeader = byHits[0];

    if (spearmanLeader.modelId !== hitsLeader.modelId) {
      const spearmanRankOfHitsLeader = bySpearman.findIndex(r => r.modelId === hitsLeader.modelId) + 1;
      return {
        hasDisagreement: true,
        spearmanLeader,
        hitsLeader,
        headline: `Whole-list rank and Top-${budget} shortlist disagree on ${assayName} (${sliceLabel}).`,
        detail:
          `${spearmanLeader.label} leads whole-list Spearman (${spearmanLeader.singleSpearman.toFixed(4)}) with ` +
          `${spearmanLeader.hits.toFixed(2)} / ${budget} bright hits (${spearmanLeader.enrichment.toFixed(2)}x random), ` +
          `whereas ${hitsLeader.label} leads Top-${budget} recovery with ${hitsLeader.hits.toFixed(2)} / ${budget} bright hits ` +
          `(${hitsLeader.enrichment.toFixed(2)}x random) despite ranking #${spearmanRankOfHitsLeader} by Spearman (${hitsLeader.singleSpearman.toFixed(4)}).`,
      };
    }

    // Check if there is still a sharp high-Spearman / low-Top-K divergence among top-half Spearman models.
    const topHalf = bySpearman.slice(0, Math.min(7, bySpearman.length));
    const lowestTopHalf = [...topHalf].sort((a, b) => a.hits - b.hits)[0];
    const spreadHits = spearmanLeader.hits - lowestTopHalf.hits;
    if (topHalf.length >= 3 && spreadHits >= Math.max(2, budget * 0.1)) {
      return {
        hasDisagreement: true,
        spearmanLeader,
        hitsLeader,
        headline: `${spearmanLeader.label} leads both metrics on ${assayName} (${sliceLabel}), but Top-${budget} recovery diverges sharply among strong Spearman models.`,
        detail:
          `${spearmanLeader.label} leads Spearman (${spearmanLeader.singleSpearman.toFixed(4)}) and Top-${budget} hits ` +
          `(${spearmanLeader.hits.toFixed(2)} / ${budget}), while ${lowestTopHalf.label} reaches ` +
          `${lowestTopHalf.singleSpearman.toFixed(4)} Spearman yet recovers only ${lowestTopHalf.hits.toFixed(2)} / ${budget} bright hits ` +
          `(${lowestTopHalf.enrichment.toFixed(2)}x random).`,
      };
    }

    return {
      hasDisagreement: false,
      spearmanLeader,
      hitsLeader,
      headline: `${spearmanLeader.label} leads both whole-list Spearman and Top-${budget} recovery on ${assayName} (${sliceLabel}).`,
      detail:
        `${spearmanLeader.label} achieves Spearman ${spearmanLeader.singleSpearman.toFixed(4)} and ` +
        `${spearmanLeader.hits.toFixed(2)} / ${budget} bright hits (${spearmanLeader.enrichment.toFixed(2)}x random).`,
    };
  }

  function evaluateAssaySlice(bundle, options) {
    const assayId = options.assayId;
    const assay = bundle.assays[assayId];
    if (!assay) throw new Error("Unknown approved reporter assay: " + assayId);
    const budget = Number(options.budget) || 20;
    const fold = Number(options.fold) || 0;
    const paradigmFilter = options.paradigmFilter || "all";
    const sortBy = options.sortBy || "singleSpearman";
    const sortDir = options.sortDir === "asc" ? "asc" : "desc";

    const slice = extractSlice(assay, fold);
    const effectiveBudget = Math.min(budget, slice.variantCount);
    const randomExpectedHits = (effectiveBudget * slice.brightCount) / slice.variantCount;
    const randomHitRatePct = (100.0 * slice.brightCount) / slice.variantCount;

    const allRows = bundle.models.map(model => {
      const vals = sliceScoresForModel(assay, model.id, slice.indices);
      const rho = spearman(slice.measured, vals);
      const hits = expectedHits(vals, slice.relevance, effectiveBudget);
      const hitRatePct = (100.0 * hits) / effectiveBudget;
      const enrichment = randomExpectedHits > 0 ? hits / randomExpectedHits : 0;
      const meanMeasuredTop = expectedMeanMeasured(vals, slice.measured, effectiveBudget);
      const ties = computeTieAudit(vals, bundle.budgets);
      const boundaryTieAtK = ties.boundary_ties[String(effectiveBudget)] || 0;
      const precomputed = assay.model_summaries[model.id];

      return {
        modelId: model.id,
        label: model.label,
        paradigm: model.paradigm,
        paradigmGroup: modelParadigmGroup(model),
        isBaseline: Boolean(model.is_baseline),
        usesMsa: Boolean(model.uses_msa),
        usesStructure: Boolean(model.uses_structure),
        year: model.year,
        citation: model.citation,
        url: model.url,
        matchedVariants: slice.variantCount,
        missingVariants: 0,
        coveragePct: 100.0,
        singleSpearman: rho,
        proteingymAllSpearman: fold === 0 && precomputed ? precomputed.proteingym_all_spearman : null,
        proteingymAllTopRecall: fold === 0 && precomputed ? precomputed.proteingym_all_top_recall : null,
        proteingymAllNdcg: fold === 0 && precomputed ? precomputed.proteingym_all_ndcg : null,
        regimeGap:
          fold === 0 && precomputed && precomputed.proteingym_all_spearman !== null
            ? precomputed.proteingym_all_spearman - rho
            : null,
        hits,
        hitRatePct,
        enrichment,
        meanMeasuredTop,
        ties,
        boundaryTieAtK,
        tieFlag:
          boundaryTieAtK > 0
            ? "boundary"
            : ties.tied_pct >= 50 || ties.max_tie_group >= 10
              ? "high"
              : ties.tied_pct >= 15
                ? "moderate"
                : "clean",
      };
    });

    const filteredRows = allRows.filter(row => matchesParadigmFilter(
      bundle.models.find(m => m.id === row.modelId),
      paradigmFilter,
    ));

    const getSortVal = row => {
      switch (sortBy) {
        case "label":
          return row.label.toLowerCase();
        case "proteingymAllSpearman":
          return row.proteingymAllSpearman === null ? -999 : row.proteingymAllSpearman;
        case "hits":
          return row.hits;
        case "enrichment":
          return row.enrichment;
        case "meanMeasuredTop":
          return row.meanMeasuredTop;
        case "tiedPct":
          return row.ties.tied_pct;
        case "singleSpearman":
        default:
          return row.singleSpearman;
      }
    };

    const sortedRows = [...filteredRows].sort((a, b) => {
      const va = getSortVal(a);
      const vb = getSortVal(b);
      if (typeof va === "string" && typeof vb === "string") {
        return sortDir === "asc" ? va.localeCompare(vb) : vb.localeCompare(va);
      }
      if (va === vb) return b.singleSpearman - a.singleSpearman;
      return sortDir === "asc" ? va - vb : vb - va;
    });

    const sliceLabel = fold === 0 ? "Full single-substitution panel" : `Fold ${fold} (held-out positions)`;
    const callout = buildMetricDisagreementCallout(filteredRows, effectiveBudget, assay.name, sliceLabel);

    // Build tie-collapse audit rows across ALL curated models for the selected slice (sorted by severity).
    const tieAuditRows = [...allRows].sort((a, b) => {
      const sev = r => (r.boundaryTieAtK > 0 ? 3 : r.ties.max_tie_group >= 10 ? 2 : r.ties.tied_pct >= 15 ? 1 : 0);
      return sev(b) - sev(a) || b.boundaryTieAtK - a.boundaryTieAtK || b.ties.max_tie_group - a.ties.max_tie_group || b.ties.tied_pct - a.ties.tied_pct;
    });

    return {
      assay,
      slice,
      sliceLabel,
      budget: effectiveBudget,
      requestedBudget: budget,
      randomExpectedHits,
      randomHitRatePct,
      allRows,
      rows: sortedRows,
      tieAuditRows,
      callout,
    };
  }

  function compareModels(bundle, options) {
    const assayId = options.assayId;
    const assay = bundle.assays[assayId];
    if (!assay) throw new Error("Unknown approved reporter assay: " + assayId);
    const modelAId = options.modelA;
    const modelBId = options.modelB;
    const modelA = bundle.models.find(m => m.id === modelAId);
    const modelB = bundle.models.find(m => m.id === modelBId);
    if (!modelA || !modelB) throw new Error("Unknown model ID in comparison");
    const budget = Number(options.budget) || 20;
    const fold = Number(options.fold) || 0;
    const viewMode = options.viewMode || "union";
    const maxRows = Number(options.maxRows) || 60;

    const slice = extractSlice(assay, fold);
    const k = Math.min(budget, slice.variantCount);
    const scoresA = sliceScoresForModel(assay, modelAId, slice.indices);
    const scoresB = sliceScoresForModel(assay, modelBId, slice.indices);

    const pctA = rankPercentiles(scoresA);
    const pctB = rankPercentiles(scoresB);
    const descRankA = descendingRanks(scoresA);
    const descRankB = descendingRanks(scoresB);
    const topAIdx = topKIndices(slice.mutants, scoresA, k);
    const topBIdx = topKIndices(slice.mutants, scoresB, k);
    const setA = new Set(topAIdx);
    const setB = new Set(topBIdx);

    let sharedCount = 0;
    let sharedBright = 0;
    let onlyABright = 0;
    let onlyBBright = 0;
    for (const idx of setA) {
      if (setB.has(idx)) {
        sharedCount++;
        if (slice.isBright[idx]) sharedBright++;
      } else if (slice.isBright[idx]) {
        onlyABright++;
      }
    }
    for (const idx of setB) {
      if (!setA.has(idx) && slice.isBright[idx]) {
        onlyBBright++;
      }
    }

    const unionCount = 2 * k - sharedCount;
    const jaccardPct = unionCount > 0 ? (100.0 * sharedCount) / unionCount : 0;
    const pairwiseRho = spearman(scoresA, scoresB);
    const rhoA = spearman(slice.measured, scoresA);
    const rhoB = spearman(slice.measured, scoresB);
    const hitsA = expectedHits(scoresA, slice.relevance, k);
    const hitsB = expectedHits(scoresB, slice.relevance, k);

    let maxRankGap = 0;
    const allVariants = new Array(slice.variantCount);
    for (let i = 0; i < slice.variantCount; i++) {
      const inA = setA.has(i);
      const inB = setB.has(i);
      const gap = Math.abs(pctA[i] - pctB[i]);
      if (gap > maxRankGap) maxRankGap = gap;
      const membership = inA && inB ? "shared" : inA ? "onlyA" : inB ? "onlyB" : "outside";
      allVariants[i] = {
        mutant: slice.mutants[i],
        position: slice.positions[i],
        fold: slice.folds[i],
        measuredScore: slice.measured[i],
        isBright: slice.isBright[i],
        scoreA: scoresA[i],
        scoreB: scoresB[i],
        rankA: descRankA[i],
        rankB: descRankB[i],
        pctA: pctA[i],
        pctB: pctB[i],
        rankGap: gap,
        inTopA: inA,
        inTopB: inB,
        membership,
      };
    }

    let filtered;
    if (viewMode === "onlyA") {
      filtered = allVariants
        .filter(v => v.membership === "onlyA")
        .sort((a, b) => a.rankA - b.rankA || b.rankGap - a.rankGap);
    } else if (viewMode === "onlyB") {
      filtered = allVariants
        .filter(v => v.membership === "onlyB")
        .sort((a, b) => a.rankB - b.rankB || b.rankGap - a.rankGap);
    } else if (viewMode === "largest") {
      filtered = [...allVariants]
        .sort((a, b) => b.rankGap - a.rankGap || b.measuredScore - a.measuredScore)
        .slice(0, maxRows);
    } else {
      // "union": all variants appearing in either Top-K shortlist, brightest & largest divergence first
      filtered = allVariants
        .filter(v => v.inTopA || v.inTopB)
        .sort((a, b) => {
          const order = m => (m === "shared" ? 2 : 0);
          return (
            order(a.membership) - order(b.membership) ||
            Number(b.isBright) - Number(a.isBright) ||
            b.rankGap - a.rankGap ||
            Math.min(a.rankA, a.rankB) - Math.min(b.rankA, b.rankB)
          );
        });
    }

    return {
      assayId,
      budget: k,
      fold,
      modelA,
      modelB,
      sameModel: modelAId === modelBId,
      sharedCount,
      unionCount,
      jaccardPct,
      pairwiseSpearman: pairwiseRho,
      rhoA,
      rhoB,
      hitsA,
      hitsB,
      sharedBright,
      onlyABright,
      onlyBBright,
      maxRankGap,
      viewMode,
      variants: filtered.slice(0, maxRows),
      totalMatching: filtered.length,
    };
  }

  function getCombinerAuditView(bundle, options) {
    const assayId = options.assayId;
    const metric = options.metric || "hits_top20";
    const audit = bundle.combiner_audit;
    const assayAudit = audit.assays[assayId];
    if (!assayAudit) throw new Error("Missing combiner audit for assay: " + assayId);

    const metricMeta = {
      hits_top20: {
        id: "hits_top20",
        label: "Top-20 Bright Hits",
        unit: "hits",
        decimals: 3,
        minGain: audit.protocol.acceptance_gate.hits_min_gain,
        minGainLabel: `+${audit.protocol.acceptance_gate.hits_min_gain} hits`,
      },
      hits_top50: {
        id: "hits_top50",
        label: "Top-50 Bright Hits",
        unit: "hits",
        decimals: 3,
        minGain: audit.protocol.acceptance_gate.hits_min_gain,
        minGainLabel: `+${audit.protocol.acceptance_gate.hits_min_gain} hits`,
      },
      spearman: {
        id: "spearman",
        label: "Whole-List Spearman ρ",
        unit: "Spearman",
        decimals: 4,
        minGain: audit.protocol.acceptance_gate.spearman_min_gain,
        minGainLabel: `+${audit.protocol.acceptance_gate.spearman_min_gain} Spearman`,
      },
    }[metric];
    if (!metricMeta) throw new Error("Unknown combiner audit metric: " + metric);

    const baselineMean = assayAudit.train_selected_single[metric];
    const oracle = assayAudit.oracle_best_single[metric];
    const modelLabel = id => {
      const m = bundle.models.find(item => item.id === id);
      return m ? m.label : id;
    };

    const combinerRows = audit.protocol.combiners.map(spec => {
      const entry = assayAudit.combiners[spec.id];
      const stats = entry.metrics[metric];
      return {
        id: spec.id,
        label: spec.label,
        description: spec.description,
        meanScore: stats.mean_score,
        baselineMean: stats.baseline_mean,
        meanDelta: stats.mean_delta,
        wins: stats.wins,
        ties: stats.ties,
        losses: stats.losses,
        winRatePct: stats.win_rate_pct,
        oracleModelId: stats.oracle_model_id,
        oracleModelLabel: modelLabel(stats.oracle_model_id),
        oracleMean: stats.oracle_mean,
        deltaVsOracle: stats.delta_vs_oracle,
        verdict: stats.verdict,
        recommendation: stats.recommendation,
        reason: stats.reason,
      };
    });

    const passingRows = combinerRows.filter(r => r.verdict === "PASS");
    const passCount = passingRows.length;
    const overallVerdict = passCount > 0 ? "PASS" : "FAIL";
    const bestPassing = [...passingRows].sort((a, b) => b.meanScore - a.meanScore)[0] || null;
    const bestOverall = [...combinerRows].sort((a, b) => b.meanScore - a.meanScore)[0] || null;

    const trainSelections = Object.entries(assayAudit.train_selected_model_counts)
      .sort((a, b) => b[1] - a[1])
      .map(([id, count]) => `${modelLabel(id)} (${count}/${assayAudit.total_splits})`)
      .join(", ");

    let headline;
    let explanation;
    if (overallVerdict === "FAIL") {
      headline = `Do Not Combine — Keep Strongest Single Model (${passCount} / ${combinerRows.length} combiners passed)`;
      explanation =
        `Across ${assayAudit.total_splits} position-grouped held-out splits on ${assayId} (zero shared residue positions), ` +
        `no combined score cleared the predeclared gate for ${metricMeta.label}. ` +
        `Training-selected single model averaged ${baselineMean.toFixed(metricMeta.decimals)} ` +
        `(oracle ${modelLabel(oracle.model_id)}: ${oracle.value.toFixed(metricMeta.decimals)}); ` +
        `highest combiner (${bestOverall.label}) averaged ${bestOverall.meanScore.toFixed(metricMeta.decimals)} ` +
        `(${bestOverall.meanDelta >= 0 ? "+" : ""}${bestOverall.meanDelta.toFixed(metricMeta.decimals)}, ${bestOverall.wins}/${assayAudit.total_splits} wins).`;
    } else {
      const learnedRow = combinerRows.find(r => r.id === "top2_convex_grid");
      const equalRankRow = combinerRows.find(r => r.id === "top2_rank_avg");
      const learnedNote =
        learnedRow && equalRankRow && learnedRow.meanScore <= equalRankRow.meanScore + 0.002
          ? " Learned convex weights added no meaningful gain over simple equal-weight averaging."
          : "";
      headline = `Equal-Weight Combining Cleared Gate (${passCount} / ${combinerRows.length} combiners passed)`;
      explanation =
        `Across ${assayAudit.total_splits} held-out splits on ${assayId}, ${bestPassing.label} led at ` +
        `${bestPassing.meanScore.toFixed(metricMeta.decimals)} (${bestPassing.meanDelta >= 0 ? "+" : ""}${bestPassing.meanDelta.toFixed(metricMeta.decimals)} ` +
        `over train-selected single ${baselineMean.toFixed(metricMeta.decimals)}, ${bestPassing.wins}/${assayAudit.total_splits} wins, beating oracle ` +
        `${modelLabel(oracle.model_id)} ${oracle.value.toFixed(metricMeta.decimals)}).${learnedNote}`;
    }

    return {
      assayId,
      metric: metricMeta,
      protocol: audit.protocol,
      totalSplits: assayAudit.total_splits,
      trainSelections,
      baselineMean,
      oracleModelId: oracle.model_id,
      oracleModelLabel: modelLabel(oracle.model_id),
      oracleMean: oracle.value,
      passCount,
      totalCombiners: combinerRows.length,
      overallVerdict,
      headline,
      explanation,
      rows: combinerRows,
      sensitivity: assayAudit.metric_matched_top20_sensitivity || null,
    };
  }

  const api = {
    FLOAT_TOL,
    PARADIGM_FILTERS,
    DEFAULT_MODEL_PAIRS,
    modelParadigmGroup,
    matchesParadigmFilter,
    rankPercentiles,
    descendingRanks,
    spearman,
    topWeights,
    expectedHits,
    expectedMeanMeasured,
    computeTieAudit,
    topKIndices,
    extractSlice,
    evaluateAssaySlice,
    compareModels,
    getCombinerAuditView,
  };

  if (typeof module !== "undefined" && module.exports) {
    module.exports = api;
  }
  if (globalScope) {
    globalScope.MUTANTPILOT_EVALUATE_LOGIC = api;
  }
})(typeof window !== "undefined" ? window : globalThis);
