"use strict";

document.addEventListener("DOMContentLoaded", () => {
    const data = window.AVGFP_DEMO;
    const studies = window.AVGFP_STUDY;
    const form = document.querySelector("#config-form");
    const foldInput = document.querySelector("#fold");
    const trainingInput = document.querySelector("#training");
    const trainingHint = document.querySelector("#training-hint");
    const buildButton = document.querySelector("#build-button");
    const revealButton = document.querySelector("#reveal-button");
    const saveButton = document.querySelector("#save-study");
    const openButton = document.querySelector("#open-study");
    const studyFile = document.querySelector("#study-file");
    const studyStatus = document.querySelector("#study-status");
    const panel = document.querySelector("#shortlist-panel");
    const shortlist = document.querySelector("#shortlist-body");
    const caption = document.querySelector("#shortlist-caption");
    const summary = document.querySelector("#reveal-summary");
    const status = document.querySelector("#status-msg");
    const benchmark = document.querySelector("#benchmark-body");
    const methods = { pair: "amino acid pair mean", esm: "published ESM-1v scores" };
    const decimal = new Intl.NumberFormat("en", { minimumFractionDigits: 2, maximumFractionDigits: 2 });
    const scoreFormat = new Intl.NumberFormat("en", { minimumFractionDigits: 3, maximumFractionDigits: 3 });

    if (!data?.folds?.length || !data?.summary?.length || !studies) {
        buildButton.disabled = true;
        openButton.disabled = true;
        status.textContent = "The demo data is unavailable. Open the complete MutantPilot demo file.";
        caption.textContent = "The demo data could not be loaded.";
        return;
    }

    foldInput.replaceChildren(...data.folds.map((fold) =>
        new Option(`Fold ${fold.id} · ${fold.rows.length} variants`, fold.id)
    ));
    const chartMaximum = Math.ceil(Math.max(...data.summary.flatMap((row) =>
        [...Object.values(row.pair), row.esm, row.random])));
    const session = window.MUTANTPILOT_SESSION;
    const sessionStatus = document.querySelector("#workspace-session-status");
    let namedStudy = null;
    let selection = null;
    let revealed = false;

    function element(tag, className, content) {
        const node = document.createElement(tag);
        if (className) node.className = className;
        if (content !== undefined) node.textContent = content;
        return node;
    }

    function settings() {
        const input = new FormData(form);
        const method = input.get("method");
        return {
            foldId: Number(foldInput.value),
            budget: Number(input.get("budget")),
            method,
            trainingPercent: method === "pair" ? Number(trainingInput.value) : null,
        };
    }

    function setSettings({ foldId, method, budget, trainingPercent }) {
        foldInput.value = foldId;
        trainingInput.value = trainingPercent ?? 100;
        form.elements.budget.value = budget;
        form.elements.method.value = method;
        updateControls(settings());
    }

    function saveDraft() {
        const saved = session.write("replay", {
            datasetVersion: data.datasetVersion,
            namedStudy,
            settings: settings(),
            snapshot: selection ? studies.save(data, selection, revealed) : null,
        });
        sessionStatus.hidden = saved;
        if (!saved) sessionStatus.textContent = "Browser storage is unavailable. Save a JSON study before leaving this page.";
    }

    function restoreDraft() {
        const draft = session.read("replay");
        if (draft?.datasetVersion !== data.datasetVersion) return false;
        let restored;
        try {
            studies.select(data, draft.settings);
            if (draft.snapshot !== null) restored = studies.restore(data, draft.snapshot);
        } catch {
            return false;
        }
        namedStudy = session.namedStudy(draft);
        if (restored) {
            openSelection(restored);
        } else {
            setSettings(draft.settings);
            showEmptySelection();
        }
        return true;
    }

    function openSelection(restored) {
        selection = restored.selection;
        revealed = restored.revealed;
        const { fold, method, budget, trainingPercent } = selection;
        setSettings({ foldId: fold.id, method, budget, trainingPercent });
        renderSelection();
    }

    function updateControls({ foldId, method, budget, trainingPercent }) {
        const fold = data.folds.find((entry) => entry.id === foldId);
        trainingInput.disabled = method === "esm";
        trainingHint.textContent = method === "esm" ? "ESM-1v uses archived scores." :
            `${fold.trainingCounts[trainingPercent]} of ${fold.trainingIds.length} available training measurements.`;
        updateBenchmark(budget, trainingPercent ?? 100);
    }

    function updateBenchmark(budget, trainingPercent) {
        const results = data.summary.find((entry) => entry.budget === budget);
        const intro = element("p", "benchmark-budget", `${budget} selections per fold`);
        benchmark.replaceChildren(intro);

        const methods = [
            ["pair", `Pair mean · ${trainingPercent}% training`, results.pair[trainingPercent]],
            ["esm", "ESM-1v", results.esm], ["random", "Random choice", results.random],
        ];
        for (const [key, label, hits] of methods) {
            const result = element("div", `benchmark-row benchmark-row--${key}`);
            const track = element("div", "benchmark-track");
            const fill = element("span", "benchmark-fill");
            track.setAttribute("aria-hidden", "true");
            fill.style.width = `${100 * hits / chartMaximum}%`;
            track.append(fill);
            result.append(element("span", "benchmark-label", label),
                element("span", "benchmark-value", decimal.format(hits)), track);
            benchmark.append(result);
        }
    }

    function drawShortlist() {
        const { rows } = selection;
        const fragment = document.createDocumentFragment();
        for (const [index, variant] of rows.entries()) {
            const row = element("tr", revealed && variant.brightWeight > 0 ? "bright-row" : "");
            const identifier = element("th", "variant-id", variant.id);
            identifier.scope = "row";
            const observed = element("td", "observed-cell");
            if (revealed) {
                observed.append(element("span", "observed-value", scoreFormat.format(variant.measured)));
                if (variant.brightWeight > 0) {
                    const label = variant.brightWeight === 1 ? "Bright group" : "Cutoff tie";
                    observed.append(element("span", "result-tag result-tag--bright", label));
                }
            } else {
                observed.append(element("span", "result-tag result-tag--hidden", "Hidden"));
            }
            row.append(element("td", "rank-number", index + 1), identifier,
                element("td", "predicted-value", scoreFormat.format(variant.score)), observed);
            fragment.append(row);
        }
        shortlist.replaceChildren(fragment);
    }

    function buildShortlist() {
        const current = settings();
        selection = studies.select(data, current);
        revealed = false;
        studyStatus.textContent = "";
        updateControls(current);
        renderSelection();
    }

    function renderSelection() {
        saveDraft();
        const { budget, method, fold } = selection;
        const state = revealed ? "revealed" : "sealed";
        panel.dataset.state = state;
        summary.hidden = !revealed;
        revealButton.disabled = revealed;
        saveButton.disabled = false;
        caption.textContent = revealed ?
            `Measurements revealed for ${budget} selected variants in fold ${fold.id}.` :
            `${budget} variants ranked with ${methods[method]}. Measurements are hidden.`;
        drawShortlist();
        shortlist.closest(".table-wrap").scrollTop = 0;
        if (revealed) {
            const { brightHits, randomExpectedHits } = studies.result(selection);
            const hitText = Number.isInteger(brightHits) ? String(brightHits) : decimal.format(brightHits);
            document.querySelector("#hit-value").textContent = `${hitText} / ${budget}`;
            document.querySelector("#hit-details").textContent =
                `Bright hits in this shortlist. A random list of ${budget} would average ${decimal.format(randomExpectedHits)} bright hits in this fold.`;
        }
    }

    function showEmptySelection() {
        selection = null;
        revealed = false;
        revealButton.disabled = true;
        saveButton.disabled = true;
        summary.hidden = true;
        panel.dataset.state = "empty";
        studyStatus.textContent = "";
        updateControls(settings());
        caption.textContent = "Build the shortlist to apply your settings.";
        const row = element("tr", "empty-row");
        const prompt = element("td", "", "Your new shortlist will appear here.");
        prompt.colSpan = 4;
        row.append(prompt);
        shortlist.replaceChildren(row);
        status.textContent = "Settings updated. Build a new shortlist.";
        saveDraft();
    }

    form.addEventListener("change", showEmptySelection);

    form.addEventListener("submit", (event) => {
        event.preventDefault();
        buildShortlist();
        status.textContent = `Shortlist ready with ${selection.budget} variants. You can now reveal the measurements.`;
        document.querySelector("#shortlist-heading").focus();
    });

    revealButton.addEventListener("click", () => {
        if (!selection) return;
        revealed = true;
        studyStatus.textContent = "";
        renderSelection();
        summary.tabIndex = -1;
        summary.focus();
        status.textContent = "Measurements revealed.";
    });

    saveButton.addEventListener("click", () => {
        if (!selection) return;
        const snapshot = studies.save(data, selection, revealed);
        const blob = new Blob([`${JSON.stringify(snapshot, null, 2)}\n`], { type: "application/json" });
        const url = URL.createObjectURL(blob);
        const link = document.createElement("a");
        link.href = url;
        link.download = `avgfp-fold-${snapshot.testFold}-${snapshot.method}-${snapshot.budget}.json`;
        link.click();
        setTimeout(() => URL.revokeObjectURL(url), 1000);
        studyStatus.textContent = revealed ? "Saved the revealed result and shortlist." : "Saved the sealed shortlist.";
    });

    openButton.addEventListener("click", () => studyFile.click());
    studyFile.addEventListener("change", async () => {
        const file = studyFile.files[0];
        if (!file) return;
        try {
            const text = await file.text();
            if (file !== studyFile.files[0]) return;
            const restored = studies.restore(data, JSON.parse(text));
            namedStudy = null;
            openSelection(restored);
            studyStatus.textContent = revealed ? "Opened the saved study and result." : "Opened the sealed study.";
        } catch (error) {
            if (file === studyFile.files[0]) {
                studyStatus.textContent = error instanceof SyntaxError ? "This file is not valid JSON." : error.message;
            }
        } finally {
            if (file === studyFile.files[0]) studyFile.value = "";
        }
    });

    if (!restoreDraft()) buildShortlist();
    const activeStudy = () => selection ? {
        kind: "replay", namedStudy, snapshot: studies.save(data, selection, revealed),
    } : null;
    document.querySelector("#export-report").addEventListener("click", () => window.downloadStudyReport(
        () => ({ ...activeStudy(), title: document.querySelector("#library-title").value }), studyStatus));
    window.mountStudySave(document.querySelector("#named-study"), activeStudy, record => {
        namedStudy = { id: record.id, updatedAt: record.updatedAt };
        saveDraft();
    });
});
