"use strict";

// The explorer reads the same pinned avGFP artifact as the existing demo.
window.GFP_EXPLORER = (() => {
    const AVGFP = { records: 1084, positions: 233 };
    const CGREGFP = [
        { fold: 1, positions: 47, records: 237 },
        { fold: 2, positions: 47, records: 241 },
        { fold: 3, positions: 47, records: 225 },
        { fold: 4, positions: 47, records: 233 },
        { fold: 5, positions: 46, records: 233 },
    ];
    const BINS_PER_UNIT = 4;
    const FIRST_BIN = 5; // 1.25 inclusive
    const LAST_BIN = 16; // 4.25 exclusive

    function readAvGfp(data) {
        if (!Array.isArray(data?.folds) || data.folds.length !== 5) {
            throw new Error("The bundled avGFP measurements are unavailable.");
        }
        const folds = new Set();
        const variants = new Set();
        const positionFolds = new Map();
        const records = [];
        for (const fold of data.folds) {
            const id = fold?.id;
            if (!Number.isInteger(id) || id < 1 || id > 5 || folds.has(id) || !Array.isArray(fold.rows)) {
                throw new Error("The archive has an invalid or duplicate test fold.");
            }
            folds.add(id);
            for (const row of fold.rows) {
                const match = typeof row?.id === "string" && /^[A-Z]([1-9]\d*)[A-Z]$/.exec(row.id);
                if (!match || !Number.isSafeInteger(Number(match[1]))) {
                    throw new Error("The avGFP archive has an invalid variant ID in fold " + id + ".");
                }
                if (variants.has(row.id)) {
                    throw new Error("The avGFP archive has a duplicate variant ID: " + row.id + ".");
                }
                if (!Number.isFinite(row.measured) || row.measured < FIRST_BIN / BINS_PER_UNIT
                    || row.measured >= (LAST_BIN + 1) / BINS_PER_UNIT) {
                    throw new Error("The avGFP archive has an invalid measurement for " + row.id + ".");
                }
                if (!Number.isFinite(row.esm)) {
                    throw new Error("The avGFP archive has an invalid ESM-1v score for " + row.id + ".");
                }
                const position = Number(match[1]);
                if (positionFolds.has(position) && positionFolds.get(position) !== id) {
                    throw new Error("The avGFP archive assigns position " + position
                        + " to more than one test fold (" + positionFolds.get(position) + " and " + id + ").");
                }
                variants.add(row.id);
                positionFolds.set(position, id);
                records.push({ id: row.id, position, fold: id, measurement: row.measured });
            }
        }
        if (records.length !== AVGFP.records || positionFolds.size !== AVGFP.positions) {
            throw new Error("The bundled avGFP archive is incomplete.");
        }
        return records.sort((left, right) => left.position - right.position || left.id.localeCompare(right.id));
    }

    function matchingRecords(records, query, fold) {
        const text = query.trim().toUpperCase();
        return records.filter(record => (!fold || record.fold === fold) && record.id.includes(text));
    }

    function histogram(records) {
        const bins = Array.from({ length: LAST_BIN - FIRST_BIN + 1 }, (_, index) => ({
            lower: (FIRST_BIN + index) / BINS_PER_UNIT,
            upper: (FIRST_BIN + index + 1) / BINS_PER_UNIT,
            count: 0,
        }));
        for (const record of records) {
            const bucket = Math.floor(record.measurement * BINS_PER_UNIT) - FIRST_BIN;
            bins[bucket].count++;
        }
        return bins;
    }

    return { AVGFP, CGREGFP, readAvGfp, matchingRecords, histogram };
})();
