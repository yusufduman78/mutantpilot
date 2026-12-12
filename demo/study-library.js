"use strict";

window.MUTANTPILOT_LIBRARY = (() => {
    const KEY = "mutantpilot.study-library.v1";
    const FORMAT = "mutantpilot-study-record";
    const HISTORY_VERSION = "archive-pair-mean-v1";
    const data = window.AVGFP_DEMO;
    const study = window.AVGFP_STUDY;
    const history = window.AVGFP_HISTORY;

    function cleanTitle(value) {
        if (typeof value !== "string" || !value.trim() || value.trim().length > 80) {
            throw new Error("Enter a study title from 1 to 80 characters.");
        }
        return value.trim();
    }

    function details(kind, snapshot) {
        if (kind === "replay") {
            const restored = study.restore(data, snapshot);
            const selection = restored.selection;
            return {
                foldId: selection.fold.id, budget: selection.budget, revealed: restored.revealed,
                method: selection.method === "pair" ? "Amino-acid pair mean" : "Published ESM-1v",
                snapshot: study.save(data, selection, restored.revealed),
                results: restored.revealed ? [study.result(selection)] : [],
            };
        }
        if (kind !== "history") throw new Error("Unknown study type.");
        const { fold, histories } = history.restoreDraft(snapshot);
        if (!histories.some(Boolean)) throw new Error("Load at least one training history before saving.");
        return {
            foldId: fold.id, budget: snapshot.budget, revealed: snapshot.revealed,
            method: "Amino-acid pair mean · training history",
            snapshot: {
                datasetVersion: data.datasetVersion,
                foldId: fold.id,
                budget: snapshot.budget,
                scenarioId: typeof snapshot.scenarioId === "string" ? snapshot.scenarioId : "",
                histories: histories.map(rows => rows?.map(row => row.id) ?? null),
                labels: histories.map((_, index) => String(snapshot.labels?.[index] ?? "").slice(0, 256)),
                revealed: snapshot.revealed,
            },
            results: snapshot.revealed ? histories.map(rows => rows ?
                study.result(history.select(fold, rows, snapshot.budget)) : null) : [],
        };
    }

    function validate(record) {
        if (record?.format !== FORMAT || record.version !== 1 || record.assay !== "avGFP") {
            throw new Error("This file uses an unsupported study format, version, or assay.");
        }
        if (typeof record.id !== "string" || !/^[a-f0-9-]{36}$/i.test(record.id) ||
            typeof record.createdAt !== "string" || !Number.isFinite(Date.parse(record.createdAt)) ||
            typeof record.updatedAt !== "string" || !Number.isFinite(Date.parse(record.updatedAt))) {
            throw new Error("The study is missing its identity or timestamps.");
        }
        const info = details(record.kind, record.snapshot);
        const methodVersion = record.kind === "history" ? HISTORY_VERSION : info.snapshot.methodVersion;
        if (record.methodVersion !== methodVersion) throw new Error("This study uses a different method version.");
        return {
            format: FORMAT, version: 1, assay: "avGFP", id: record.id, methodVersion,
            title: cleanTitle(record.title), createdAt: record.createdAt, updatedAt: record.updatedAt,
            kind: record.kind, snapshot: info.snapshot,
        };
    }

    function records() {
        let saved;
        try {
            saved = JSON.parse(window.localStorage.getItem(KEY));
        } catch {
            throw new Error("The study library could not be read. Existing browser data was kept.");
        }
        if (saved === null) return [];
        if (!Array.isArray(saved)) throw new Error("The study library has an invalid format.");
        return saved;
    }

    function write(items) {
        try {
            window.localStorage.setItem(KEY, JSON.stringify(items));
        } catch {
            throw new Error("The browser could not save the library. Existing records were kept.");
        }
    }

    function list() {
        return records().slice().sort((a, b) => Date.parse(b?.updatedAt) - Date.parse(a?.updatedAt));
    }

    function save(title, kind, snapshot, id = null) {
        const all = records();
        const index = id === null ? -1 : all.findIndex(item => item?.id === id);
        if (id !== null && index === -1) throw new Error("This study was removed. Use Save as copy.");
        if (index !== -1 && all[index].kind !== kind) throw new Error("The saved study has a different type.");
        const now = new Date().toISOString();
        const item = validate({
            format: FORMAT, version: 1, assay: "avGFP", title, kind, snapshot,
            methodVersion: kind === "history" ? HISTORY_VERSION : snapshot?.methodVersion,
            id: id ?? window.crypto.randomUUID(),
            createdAt: index === -1 ? now : all[index].createdAt,
            updatedAt: now,
        });
        if (index === -1) all.push(item);
        else all[index] = item;
        write(all);
        return item;
    }

    function importRecord(value, filename) {
        if (value?.format === "mutantpilot-avgfp-study") {
            const { snapshot } = details("replay", value);
            const duplicate = records().some(item => item?.kind === "replay" &&
                JSON.stringify(item.snapshot) === JSON.stringify(snapshot));
            if (duplicate) throw new Error("An identical replay is already in the library.");
            return save(filename.replace(/\.json$/i, "").slice(0, 80) || "Imported replay", "replay", snapshot);
        }
        const all = records();
        const item = validate(value);
        if (all.some(record => record?.id === item.id)) {
            throw new Error("A record with this ID is already in the library.");
        }
        write([...all, item]);
        return item;
    }

    function remove(id) {
        write(records().filter(item => item?.id !== id));
    }

    return { details, importRecord, list, remove, save, validate };
})();
