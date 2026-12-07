"use strict";

window.AVGFP_HISTORY = (() => {
    const archive = new Map(window.AVGFP_DEMO.folds.flatMap(fold =>
        fold.rows.map(row => [row.id, row])));

    function example(fold, percent) {
        const ids = fold.trainingIds.slice(0, fold.trainingCounts[percent]);
        return ["variant,measured", ...ids.map(id => id + "," + archive.get(id).measured)].join("\n") + "\n";
    }

    function parse(fold, csv) {
        const lines = csv.trim().split(/\r?\n/);
        // Both fields are single tokens. Accept optional spreadsheet quotes and spaces.
        const fields = line => line.split(",").map(value => value.trim().replace(/^"([^"]*)"$/, "$1"));
        if (fields(lines.shift()).join(",") !== "variant,measured" || !lines.length)
            throw new Error("Include the variant,measured header and at least one measurement.");
        const allowed = new Set(fold.trainingIds);
        const ids = new Set();
        for (const [i, line] of lines.entries()) {
            const [id, value, ...extra] = fields(line);
            const fail = message => { throw new Error("Row " + (i + 2) + ": " + message); };
            if (!allowed.has(id)) fail("unknown variant or held-out test record for this fold.");
            if (ids.has(id)) fail("duplicate variant.");
            if (extra.length || !/^[+-]?(?:\d+\.?\d*|\.\d+)(?:e[+-]?\d+)?$/i.test(value) ||
                Number(value) !== archive.get(id).measured) fail("use the original archived measurement.");
            ids.add(id);
        }
        return Array.from(ids, id => archive.get(id));
    }

    function select(fold, history, budget) {
        // Accumulate in archive order so rearranging the CSV cannot affect ties.
        const groups = new Map();
        for (const row of [...history].sort((a,b) => a.id.localeCompare(b.id, "en"))) {
            for (const key of ["all", row.id[0], row.id[0] + row.id.at(-1)]) {
                const group = groups.get(key) || { sum: 0, count: 0 };
                group.sum += row.measured;
                group.count++;
                groups.set(key, group);
            }
        }
        const rows = fold.rows.map(row => {
            const group = groups.get(row.id[0] + row.id.at(-1)) || groups.get(row.id[0]) || groups.get("all");
            return { ...row, score: group.sum / group.count };
        }).sort((a,b) => b.score - a.score || (a.id < b.id ? -1 : 1)).slice(0,budget);
        return { rows, fold, budget };
    }
    return { example, parse, select };
})();
