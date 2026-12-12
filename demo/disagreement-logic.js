"use strict";

window.DISAGREEMENT = (() => {
    const methods = {
        pair_mean: "Pair mean",
        esm1v: "Published ESM-1v",
        ridge: "RidgeCV",
        gradient_boosting: "Gradient boosting",
        random_forest: "Random forest",
    };
    const keys = Object.keys(methods);
    const tolerance = 1e-9;

    // Use ascending midranks for Spearman and uniform tie-breaking at each cutoff.
    function rankColumn(rows, key, slots) {
        const sorted = [...rows].sort((a, b) => a.scores[key] - b.scores[key]);
        const n = rows.length;
        for (let start = 0; start < n;) {
            let end = start + 1;
            while (end < n && sorted[end].scores[key] === sorted[start].scores[key]) end++;
            if (end - start === n) throw new Error("Spearman requires varying scores for " + key);
            const centered = (start + end - n) / 2;
            const percentile = 100 * (0.5 + centered / (n - 1));
            const weight = Math.max(0, Math.min(1, (slots - (n - end)) / (end - start)));
            for (let i = start; i < end; i++) {
                sorted[i].rank[key] = percentile;
                sorted[i].weight[key] = weight;
            }
            start = end;
        }
    }

    function prepare(data) {
        const seen = new Set();
        const folds = Array.from({ length: 5 }, () => []);
        for (const entry of data) {
            if (!Array.isArray(entry) || entry.length !== 9) throw new Error("Missing archive fields");
            const [id, fold, position, measured, pair_mean, esm1v, ridge, gradient_boosting, random_forest] = entry;
            if (typeof id !== "string" || !/^[A-Z][1-9]\d*[A-Z]$/.test(id) ||
                position !== Number(id.slice(1, -1)) || !Number.isInteger(fold) || fold < 1 || fold > 5) {
                throw new Error("Invalid variant ID, position or fold");
            }
            if (seen.has(id)) throw new Error("Duplicate ID " + id);
            seen.add(id);
            const scores = { measured, pair_mean, esm1v, ridge, gradient_boosting, random_forest };
            if (!Object.values(scores).every(Number.isFinite)) throw new Error("Invalid score for " + id);
            folds[fold - 1].push({ id, fold, position, scores, rank: {}, weight: {} });
        }
        if (seen.size !== 1084) throw new Error("Expected 1,084 archived records");
        for (const rows of folds) {
            if (rows.length < 25) throw new Error("Missing or incomplete fold");
            rankColumn(rows, "measured", Math.ceil(rows.length / 10));
            for (const key of keys) rankColumn(rows, key, 25);
        }
        return folds;
    }

    function settings(a = "pair_mean", b = "esm1v", fold = 0) {
        if (!keys.includes(a) || !keys.includes(b) || a === b) throw new Error("Choose two different methods");
        if (!Number.isInteger(fold) || fold < 0 || fold > 5) throw new Error("Invalid fold");
        return { a, b, fold, spotlight: "all", selected: null };
    }

    function metrics(groups, key) {
        let weighted = 0, count = 0, hits = 0;
        for (const rows of groups) {
            let xy = 0, xx = 0, yy = 0;
            for (const { rank, weight } of rows) {
                // Within-fold percentiles have mean 50, including tied scores.
                const x = rank.measured - 50;
                const y = rank[key] - 50;
                xy += x * y;
                xx += x * x;
                yy += y * y;
                hits += weight.measured * weight[key];
            }
            weighted += rows.length * xy / Math.sqrt(xx * yy);
            count += rows.length;
        }
        return { rho: weighted / count, hits: hits / groups.length };
    }

    function compare(folds, { a, b, fold, spotlight }) {
        const groups = fold ? [folds[fold - 1]] : folds;
        let rows = groups.flat().map(row => {
            const { rank } = row;
            const errorA = Math.abs(rank.measured - rank[a]);
            const errorB = Math.abs(rank.measured - rank[b]);
            const closer = errorA + tolerance < errorB ? "A" : errorB + tolerance < errorA ? "B" : "tie";
            return { ...row, errorA, errorB, closer, gap: Math.abs(rank[a] - rank[b]) };
        });
        const total = rows.length;
        const closer = { A: 0, B: 0, tie: 0 };
        for (const row of rows) closer[row.closer]++;
        if (spotlight === "largest") {
            rows.sort((x, y) => y.gap - x.gap);
            const cutoff = rows[24].gap;
            rows = rows.filter(row => row.gap + tolerance >= cutoff);
        } else if (spotlight === "budget") {
            rows = rows.filter(({ weight }) => weight[a] || weight[b]);
            const difference = ({ weight }) => Math.abs(weight[a] - weight[b]);
            rows.sort((x, y) => y.weight.measured - x.weight.measured || difference(y) - difference(x));
        } else if (spotlight === "favorB") {
            rows = rows.filter(row => row.closer === "B");
            rows.sort((x, y) => (y.errorA - y.errorB) - (x.errorA - x.errorB));
        }
        const counts = { A: 0, B: 0, tie: 0 };
        const bins = Array(10).fill(0);
        for (const row of rows) {
            counts[row.closer]++;
            bins[Math.min(9, Math.floor((row.gap + tolerance) / 10))]++;
        }
        return {
            total, closer, rows, counts, bins, rankMode: a === "esm1v" || b === "esm1v",
            A: metrics(groups, a), B: metrics(groups, b),
        };
    }

    return { methods, prepare, settings, compare };
})();
