"use strict";

(() => {
    const data = window.AVGFP_DEMO;
    const history = window.AVGFP_HISTORY;
    const byId = id => document.getElementById(id);
    const foldInput = byId("fold");
    const budgetInput = byId("budget");
    const reveal = byId("reveal");
    const scenarios = window.AVGFP_SCENARIOS;
    const scenarioInput = byId("scenario");
    const scenarioStatus = byId("scenario-status");
    const scenarioDownloads = [
        [byId("scenario-download-a"), "history-a-10-percent.csv"],
        [byId("scenario-download-b"), "history-b-100-percent.csv"],
    ];
    const slots = [];
    let revealed = false;
    const fold = () => data.folds.find(item => item.id === Number(foldInput.value));
    for (const item of data.folds) foldInput.add(new Option(String(item.id), item.id));
    for (const item of scenarios) scenarioInput.add(new Option(item.label, item.id));

    function updateScenarioDownloads() {
        for (const [link, filename] of scenarioDownloads) {
            link.href = "scenarios/" + scenarioInput.value + "/" + filename;
        }
    }

    scenarioInput.addEventListener("change", updateScenarioDownloads);
    updateScenarioDownloads();

    function reset(slot) {
        slot.revision++;
        slot.history = null;
        slot.status.textContent = "Choose a CSV or load the examples above.";
        revealed = false;
    }

    function load(slot, csv, label) {
        slot.history = history.parse(fold(), csv);
        slot.status.textContent = label + " · " + slot.history.length + " past measurements";
        revealed = false;
    }

    function render() {
        const budget = Number(budgetInput.value);
        const selections = slots.map(slot => slot.history ? history.select(fold(), slot.history, budget) : null);
        const [a, b] = selections;
        const comparing = Boolean(a && b);
        const idsFromA = new Set(a?.rows.map(row => row.id));
        const sharedIds = new Set(b?.rows.filter(row => idsFromA.has(row.id)).map(row => row.id));

        for (const [index, slot] of slots.entries()) {
            const selection = selections[index];
            slot.preview.hidden = !selection;
            slot.list.replaceChildren();
            if (!selection) continue;
            slot.preview.textContent = ["First training records", ...slot.history.slice(0,3).map(row =>
                row.id + "   " + row.measured)].join("\n");
            for (const row of selection.rows) {
                const li = document.createElement("li");
                li.textContent = row.id + (revealed ? " · measured " + row.measured.toFixed(3) : "");
                if (comparing) {
                    const shared = sharedIds.has(row.id);
                    const badge = document.createElement("span");
                    badge.className = shared ? "comparison-label comparison-label--shared" : "comparison-label";
                    badge.textContent = shared ? "Shared" : slot.uniqueLabel;
                    li.append(" ", badge);
                }
                slot.list.append(li);
            }
        }

        byId("overlap").textContent = comparing ?
            sharedIds.size + " of " + budget + " choices appear in both lists. " +
                (budget - sharedIds.size) + " choices in each list are unique to that history." :
            "Load two histories to compare which records they select.";
        const firstSelection = a ?? b;
        reveal.disabled = !firstSelection || revealed;
        if (!revealed) {
            byId("outcome").textContent = "Test measurements are hidden.";
            return;
        }
        const study = window.AVGFP_STUDY;
        const summaries = slots.flatMap((slot, index) => {
            const selection = selections[index];
            if (!selection) return [];
            const hits = study.result(selection).brightHits.toFixed(2);
            return [slot.name + " recovered " + hits + " bright hits."];
        });
        const random = study.result(firstSelection).randomExpectedHits.toFixed(2);
        byId("outcome").textContent = summaries.join(" ") +
            " Random selection would average " + random + " for this fold and budget.";
    }

    for (const [name, uniqueLabel, percent] of [["History A", "Only in A", 10], ["History B", "Only in B", 100]]) {
        const card = document.createElement("section");
        card.className = "card";
        card.innerHTML = '<h2></h2><label></label><input type="file" accept=".csv,text/csv"><button class="button button-quiet">Download example CSV</button><p role="status"></p><pre hidden></pre><h3>Selected records</h3><ol></ol>';
        card.querySelector("h2").textContent = name;
        const file = card.querySelector("input");
        file.id = "csv-" + percent;
        const label = card.querySelector("label");
        label.htmlFor = file.id;
        label.textContent = "Upload CSV for " + name;
        const slot = { name, uniqueLabel, percent, file, status: card.querySelector("p"), preview: card.querySelector("pre"),
            list: card.querySelector("ol"), revision: 0 };
        slots.push(slot);
        reset(slot);
        file.onchange = async () => {
            const selected = file.files[0];
            if (!selected) return;
            scenarioStatus.textContent = "";
            reset(slot);
            slot.status.textContent = "Reading " + selected.name + "…";
            const revision = slot.revision;
            render();
            try {
                if (selected.size > 1024 * 1024) throw new Error("Choose a CSV smaller than 1 MiB.");
                const csv = await selected.text();
                if (revision !== slot.revision) return;
                load(slot, csv, selected.name);
            } catch (error) {
                if (revision === slot.revision) {
                    slot.file.value = "";
                    slot.status.textContent = error.message;
                }
            }
            render();
        };
        card.querySelector("button").onclick = () => {
            const link = document.createElement("a");
            link.href = URL.createObjectURL(new Blob([history.example(fold(),percent)], {type:"text/csv"}));
            link.download = "avgfp-fold-" + fold().id + "-history-" + percent + ".csv";
            link.click();
            setTimeout(() => URL.revokeObjectURL(link.href),1000);
        };
        byId("histories").append(card);
    }
    function loadExampleHistories() {
        for (const slot of slots) {
            slot.file.value = "";
            reset(slot);
            load(slot, history.example(fold(),slot.percent), slot.percent + "% example");
        }
        render();
    }

    byId("load-scenario").onclick = () => {
        const scenario = scenarios.find(item => item.id === scenarioInput.value);
        foldInput.value = scenario.fold;
        budgetInput.value = scenario.budget;
        loadExampleHistories();
        scenarioStatus.textContent = "Loaded both histories for " + scenario.label + ".";
    };
    byId("examples").onclick = () => {
        scenarioStatus.textContent = "";
        loadExampleHistories();
    };
    foldInput.onchange = () => {
        scenarioStatus.textContent = "";
        for (const slot of slots) {
            slot.file.value = "";
            reset(slot);
        }
        render();
    };
    budgetInput.onchange = () => {
        scenarioStatus.textContent = "";
        revealed = false;
        render();
    };
    reveal.onclick = () => { revealed = true; render(); };
    render();
})();
