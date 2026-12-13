"use strict";

// Counts how often the two metrics moved in different directions across the
// repeated archive splits. Read-only: it derives everything from the bundled
// per-split changes and never refits a model or edits a saved study.
window.METRIC_CONFLICT = (() => {
    // The generator zeroes changes within 1e-12, so use the same cutoff here.
    const tolerance = 1e-12;
    const categories = [
        { key: "bothImprove", label: "Both metrics improve" },
        { key: "bothDecline", label: "Both metrics decline" },
        { key: "opposite", label: "Opposite directions" },
        { key: "tied", label: "At least one metric unchanged" },
    ];

    function direction(value) {
        if (!Number.isFinite(value)) throw new Error("Invalid metric change");
        if (Math.abs(value) <= tolerance) return 0;
        return value > 0 ? 1 : -1;
    }

    function classify(change) {
        const spearman = direction(change.spearman);
        const hits = direction(change.hits);
        if (!spearman || !hits) return "tied";
        if (spearman > 0 && hits > 0) return "bothImprove";
        if (spearman < 0 && hits < 0) return "bothDecline";
        return "opposite";
    }

    function readChange(source, label) {
        if (!source || typeof source !== "object") throw new Error("Missing changes for " + label);
        for (const metric of ["spearman", "hits"]) {
            if (!Number.isFinite(source[metric])) {
                throw new Error("Invalid " + metric + " change for " + label);
            }
        }
        return { spearman: source.spearman, hits: source.hits };
    }

    function readRepeats(assay, name, expectedSeeds) {
        if (!Array.isArray(assay.repeats)) throw new Error("Missing repeats for " + name);
        const seen = new Set();
        const repeats = assay.repeats.map(entry => {
            if (!entry || !Number.isInteger(entry.seed)) {
                throw new Error("Invalid repeat ID for " + name);
            }
            if (seen.has(entry.seed)) throw new Error("Duplicate repeat ID " + entry.seed + " for " + name);
            seen.add(entry.seed);
            return { seed: entry.seed, ...readChange(entry, name + " split " + entry.seed) };
        });
        const missing = expectedSeeds.filter(seed => !seen.has(seed));
        if (missing.length) throw new Error("Missing repeat ID " + missing[0] + " for " + name);
        const extra = repeats.filter(repeat => !expectedSeeds.includes(repeat.seed));
        if (extra.length) throw new Error("Unexpected repeat ID " + extra[0].seed + " for " + name);
        repeats.sort((a, b) => a.seed - b.seed);
        return repeats;
    }

    // One panel per assay: the original split kept apart from the repeats.
    function prepare(bundle) {
        if (!bundle || typeof bundle !== "object") throw new Error("Missing archive bundle");
        const seeds = bundle.repeated_split_seeds;
        if (!Array.isArray(seeds) || !seeds.length || !seeds.every(Number.isInteger)) {
            throw new Error("Missing or invalid repeated split seeds");
        }
        if (new Set(seeds).size !== seeds.length) throw new Error("Duplicate repeated split seed");
        if (!Number.isInteger(bundle.original_split_seed) || seeds.includes(bundle.original_split_seed)) {
            throw new Error("Missing or invalid original split seed");
        }
        const names = Object.keys(bundle.assays || {});
        if (!names.length) throw new Error("Missing assay panels");
        const panels = names.map(name => {
            const assay = bundle.assays[name];
            if (!assay || !Number.isInteger(assay.records) || assay.records <= 0) {
                throw new Error("Missing record count for " + name);
            }
            const original = readChange(assay.original, name + " original split");
            const repeats = readRepeats(assay, name, seeds);
            return {
                name,
                records: assay.records,
                original: { seed: bundle.original_split_seed, ...original, category: classify(original) },
                repeats: repeats.map(repeat => ({ ...repeat, category: classify(repeat) })),
            };
        });
        return {
            budget: bundle.selection_budget,
            folds: bundle.folds_per_split,
            baseline: bundle.baseline_method,
            adjusted: bundle.adjusted_method,
            units: bundle.metric_units || {},
            sources: bundle.sources || {},
            panels,
        };
    }

    // Joint counts. Marginal counts cannot be combined into these, because a
    // split that improves one metric may lose on the other.
    function summarize(panel) {
        const counts = Object.fromEntries(categories.map(({ key }) => [key, 0]));
        const marginals = { spearman: { up: 0, down: 0, unchanged: 0 }, hits: { up: 0, down: 0, unchanged: 0 } };
        for (const repeat of panel.repeats) {
            counts[repeat.category]++;
            for (const metric of ["spearman", "hits"]) {
                const sign = direction(repeat[metric]);
                marginals[metric][sign > 0 ? "up" : sign < 0 ? "down" : "unchanged"]++;
            }
        }
        const total = panel.repeats.length;
        const rows = categories.map(({ key, label }) => ({
            key, label, count: counts[key], share: total ? counts[key] / total : 0,
        }));
        return { total, counts, marginals, rows, original: panel.original };
    }

    return { categories, tolerance, direction, classify, prepare, summarize };
})();
