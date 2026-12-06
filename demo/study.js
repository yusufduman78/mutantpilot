"use strict";

// A saved study is a portable snapshot of one replay against the bundled assay.
window.AVGFP_STUDY = (() => {
    const FORMAT = "mutantpilot-avgfp-study";
    const VERSION = 1;
    const METHOD_VERSIONS = { pair: "pair-mean-v1", esm: "protein-npt-esm1v-ensemble-v1" };

    function isKnownMethod(method) {
        return typeof method === "string" && Object.hasOwn(METHOD_VERSIONS, method);
    }

    function select(data, { foldId, method, budget, trainingPercent }) {
        const fold = data.folds.find((entry) => entry.id === foldId);
        if (!fold || !isKnownMethod(method) ||
            !data.summary.some((entry) => entry.budget === budget)) {
            throw new Error("The study contains an unknown fold, method, or budget.");
        }
        const usesPair = method === "pair";
        const hasSubset = Number.isInteger(trainingPercent) && Object.hasOwn(fold.trainingCounts, trainingPercent);
        if (usesPair ? !hasSubset : trainingPercent !== null) {
            throw new Error("The study contains an unknown training subset.");
        }
        const rows = fold.rows.map((row) => ({
            ...row, score: usesPair ? row.pair[trainingPercent] : row.esm,
        })).sort((left, right) => right.score - left.score || (left.id < right.id ? -1 : 1))
            .slice(0, budget);
        return { fold, method, budget, trainingPercent, rows };
    }

    function result(selection) {
        const { fold, rows, budget } = selection;
        return {
            brightHits: rows.reduce((total, row) => total + row.brightWeight, 0),
            randomExpectedHits: budget * fold.brightCount / fold.rows.length,
        };
    }

    function save(data, selection, revealed) {
        const { fold, method, budget, trainingPercent, rows } = selection;
        return {
            format: FORMAT,
            version: VERSION,
            datasetVersion: data.datasetVersion,
            method,
            methodVersion: METHOD_VERSIONS[method],
            testFold: fold.id,
            budget,
            training: trainingPercent === null ? null : {
                percent: trainingPercent,
                seed: trainingPercent === 100 ? null : data.trainingSeed,
                variants: fold.trainingIds.slice(0, fold.trainingCounts[trainingPercent]),
            },
            shortlist: rows.map(({ id, score }) => ({ id, score })),
            result: revealed ? result(selection) : null,
        };
    }

    function sameList(saved, expected, matches) {
        return Array.isArray(saved) && saved.length === expected.length &&
            expected.every((item, index) => matches(saved[index], item));
    }

    function restore(data, snapshot) {
        if (snapshot?.format !== FORMAT || snapshot.version !== VERSION) {
            throw new Error("Choose a study JSON file saved by this version of MutantPilot.");
        }
        if (snapshot.datasetVersion !== data.datasetVersion ||
            !isKnownMethod(snapshot.method) ||
            snapshot.methodVersion !== METHOD_VERSIONS[snapshot.method]) {
            throw new Error("This study uses a different dataset or method version.");
        }
        const selection = select(data, {
            foldId: snapshot.testFold, method: snapshot.method, budget: snapshot.budget,
            trainingPercent: snapshot.training?.percent ?? null,
        });
        const revealed = snapshot.result !== null;
        const expected = save(data, selection, revealed);
        const training = snapshot.training;
        const sameTraining = expected.training === null ? training === null :
            training?.percent === expected.training.percent && training.seed === expected.training.seed &&
            sameList(training.variants, expected.training.variants, (left, right) => left === right);
        const sameShortlist = sameList(snapshot.shortlist, expected.shortlist,
            (left, right) => left?.id === right.id && left.score === right.score);
        const sameResult = !revealed || (snapshot.result?.brightHits === expected.result.brightHits &&
            snapshot.result.randomExpectedHits === expected.result.randomExpectedHits);
        if (!sameTraining || !sameShortlist || !sameResult) {
            throw new Error("The study’s recorded subset, shortlist, or result did not match the archive.");
        }
        return { selection, revealed };
    }

    return { select, result, save, restore };
})();
