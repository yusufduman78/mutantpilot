"use strict";

(() => {
    const library = window.MUTANTPILOT_LIBRARY;
    const session = window.MUTANTPILOT_SESSION;
    const byId = id => document.getElementById(id);
    const list = byId("library-records");
    const status = byId("library-status");
    const compare = byId("compare-records");
    const comparison = byId("comparison");
    const picked = new Set();

    function node(tag, text, className) {
        const element = document.createElement(tag);
        if (text !== undefined) element.textContent = text;
        if (className) element.className = className;
        return element;
    }

    function act(label, run) {
        const button = node("button", label, "button button-quiet");
        button.type = "button";
        button.addEventListener("click", async () => {
            try {
                await run();
            } catch (error) {
                status.textContent = error.message;
            }
        });
        return button;
    }

    function openRecord(record, info) {
        const replay = record.kind === "replay";
        const draft = replay ? {
            datasetVersion: info.snapshot.datasetVersion,
            settings: { foldId: info.foldId, method: info.snapshot.method, budget: info.budget,
                trainingPercent: info.snapshot.training?.percent ?? null },
            snapshot: info.snapshot,
        } : info.snapshot;
        const namedStudy = { id: record.id, updatedAt: record.updatedAt };
        if (!session.write(record.kind, { ...draft, namedStudy })) {
            throw new Error("Browser session storage is unavailable. Export this study to keep a copy.");
        }
        window.location.href = replay ? "index.html" : "history.html";
    }

    function exportRecord(record) {
        const blob = new Blob([JSON.stringify(record, null, 2)], { type: "application/json" });
        const url = URL.createObjectURL(blob);
        const link = node("a");
        link.href = url;
        const name = record.title.toLowerCase().replace(/[^a-z0-9]+/g, "-").replace(/^-|-$/g, "");
        link.download = (name || "mutantpilot-study") + ".json";
        link.click();
        setTimeout(() => URL.revokeObjectURL(url), 1000);
    }

    function render() {
        list.replaceChildren();
        comparison.hidden = true;
        picked.clear();
        compare.disabled = true;
        try {
            const stored = library.list();
            if (!stored.length) list.append(node("p", "Save a named study from a replay or import an existing JSON file."));
            for (const raw of stored) {
                const card = node("article", undefined, "card");
                list.append(card);
                let record, info;
                try {
                    record = library.validate(raw);
                    info = library.details(record.kind, record.snapshot);
                } catch (error) {
                    card.append(node("h3", String(raw?.title || "Unavailable study")),
                        node("p", error.message));
                    continue;
                }

                card.append(node("h3", record.title),
                    node("p", `avGFP · fold ${info.foldId} · ${info.budget} selections · ${info.revealed ? "Revealed" : "Sealed"}`),
                    node("p", info.method),
                    node("p", new Date(record.updatedAt).toLocaleString("en")));
                const label = node("label");
                const checkbox = node("input");
                checkbox.type = "checkbox";
                checkbox.addEventListener("change", () => {
                    if (checkbox.checked) picked.add(record.id);
                    else picked.delete(record.id);
                    compare.disabled = picked.size !== 2;
                    comparison.hidden = true;
                });
                label.append(checkbox, " Compare ", record.title);
                const actions = node("div", undefined, "library-toolbar");
                actions.append(
                    act("Reopen", () => openRecord(record, info)),
                    act("Rename", async () => {
                        const title = window.prompt("Study title", record.title);
                        if (title === null) return;
                        await library.save(title, record.kind, record.snapshot, record);
                        render();
                        status.textContent = "Study renamed.";
                    }),
                    act("Save as copy", async () => {
                        await library.save(record.title.slice(0, 73) + " (copy)", record.kind, record.snapshot);
                        render();
                        status.textContent = "Saved a copy.";
                    }),
                    act("Export JSON", () => exportRecord(record)),
                    act("Export HTML report", () => window.downloadStudyReport(() => record, status)),
                    act("Remove", async () => {
                        if (!window.confirm(`Remove “${record.title}” from this browser?`)) return;
                        await library.remove(record);
                        render();
                        status.textContent = "Study removed.";
                    }),
                );
                card.append(label, actions);
            }
        } catch (error) {
            status.textContent = error.message;
        }
    }

    compare.addEventListener("click", () => {
        try {
            const records = library.list().filter(record => picked.has(record?.id)).map(library.validate);
            if (records.length !== 2) throw new Error("Select two saved studies.");
            const [left, right] = records.map(record => library.details(record.kind, record.snapshot));
            const sameCohort = records[0].assay === records[1].assay &&
                left.snapshot.datasetVersion === right.snapshot.datasetVersion &&
                left.foldId === right.foldId && left.budget === right.budget;
            comparison.hidden = false;
            const summary = byId("comparison-summary");
            const results = byId("comparison-results");
            results.replaceChildren();
            if (!sameCohort) {
                summary.textContent = "Choose studies with the same assay, archive, test fold and budget.";
            } else if (records[0].kind !== records[1].kind) {
                summary.textContent = "Choose two selection replays or two history comparisons.";
            } else if (!left.revealed || !right.revealed) {
                summary.textContent = "Outcomes stay hidden until both studies are saved after reveal.";
            } else {
                summary.textContent = `Same avGFP test fold ${left.foldId} and budget of ${left.budget}.`;
                for (const [index, info] of [left, right].entries()) {
                    const hits = info.results.map((result, position) => result ?
                        (records[index].kind === "history" ? `History ${position === 0 ? "A" : "B"} ` : "") +
                        result.brightHits.toFixed(2) : "No history");
                    results.append(node("li", `${records[index].title} · ${hits.join(" / ")} bright hits`));
                }
            }
            byId("comparison-heading").focus();
        } catch (error) {
            status.textContent = error.message;
        }
    });

    const fileInput = byId("record-file");
    byId("import-record").addEventListener("click", () => fileInput.click());
    fileInput.addEventListener("change", async () => {
        const file = fileInput.files[0];
        if (!file) return;
        try {
            if (file.size > 1024 * 1024) throw new Error("Choose a study JSON file smaller than 1 MiB.");
            const item = await library.importRecord(JSON.parse(await file.text()), file.name);
            render();
            status.textContent = `Imported “${item.title}”.`;
        } catch (error) {
            status.textContent = error instanceof SyntaxError ? "This file is not valid JSON." : error.message;
        } finally {
            fileInput.value = "";
        }
    });
    window.addEventListener("storage", render);
    render();
})();
