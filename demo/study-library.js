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

    async function withWriteLock(update) {
        const locks = window.navigator?.locks;
        // File-based demos may have an opaque origin. The revision check still applies.
        if (!locks || window.location?.protocol === "file:") return update();
        return locks.request(KEY, update);
    }

    function currentIndex(all, revision) {
        const index = all.findIndex(item => item?.id === revision.id);
        if (index === -1) throw new Error("This study was removed. Use Save as copy.");
        if (all[index].updatedAt !== revision.updatedAt) {
            throw new Error("This study changed since it was opened. Reopen it or use Save as copy.");
        }
        return index;
    }

    function storeStudy(all, title, kind, snapshot, index) {
        const previous = all[index];
        if (previous && previous.kind !== kind) throw new Error("The saved study has a different type.");
        const currentTime = Date.now();
        const previousTime = previous ? Date.parse(previous.updatedAt) : 0;
        const now = new Date(Math.max(currentTime, previousTime + 1)).toISOString();
        const item = validate({
            format: FORMAT, version: 1, assay: "avGFP", title, kind, snapshot,
            methodVersion: kind === "history" ? HISTORY_VERSION : snapshot?.methodVersion,
            id: previous?.id ?? window.crypto.randomUUID(),
            createdAt: previous?.createdAt ?? now,
            updatedAt: now,
        });
        if (index === -1) all.push(item);
        else all[index] = item;
        write(all);
        return item;
    }

    function save(title, kind, snapshot, revision = null) {
        return withWriteLock(() => {
            const all = records();
            const index = revision === null ? -1 : currentIndex(all, revision);
            return storeStudy(all, title, kind, snapshot, index);
        });
    }

    function importRecord(value, filename) {
        return withWriteLock(() => {
            const all = records();
            if (value?.format === "mutantpilot-avgfp-study") {
                const { snapshot } = details("replay", value);
                const duplicate = all.some(item => item?.kind === "replay" &&
                    JSON.stringify(item.snapshot) === JSON.stringify(snapshot));
                if (duplicate) throw new Error("An identical replay is already in the library.");
                const title = filename.replace(/\.json$/i, "").slice(0, 80) || "Imported replay";
                return storeStudy(all, title, "replay", snapshot, -1);
            }
            const item = validate(value);
            if (all.some(record => record?.id === item.id)) {
                throw new Error("A record with this ID is already in the library.");
            }
            write([...all, item]);
            return item;
        });
    }

    function remove(revision) {
        return withWriteLock(() => {
            const all = records();
            all.splice(currentIndex(all, revision), 1);
            write(all);
        });
    }

    return { HISTORY_VERSION, details, importRecord, list, remove, save, validate };
})();
