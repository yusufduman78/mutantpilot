"use strict";

document.addEventListener("DOMContentLoaded", () => {
    const data = window.AVGFP_DEMO;
    const form = document.querySelector("#config-form");
    const foldInput = document.querySelector("#fold");
    const buildButton = document.querySelector("#build-button");
    const revealButton = document.querySelector("#reveal-button");
    const panel = document.querySelector("#shortlist-panel");
    const shortlist = document.querySelector("#shortlist-body");
    const caption = document.querySelector("#shortlist-caption");
    const summary = document.querySelector("#reveal-summary");
    const status = document.querySelector("#status-msg");
    const benchmark = document.querySelector("#benchmark-body");
    const methods = { pair: "amino acid pair mean", esm: "published ESM-1v scores" };
    const decimal = new Intl.NumberFormat("en", { minimumFractionDigits: 2, maximumFractionDigits: 2 });
    const scoreFormat = new Intl.NumberFormat("en", { minimumFractionDigits: 3, maximumFractionDigits: 3 });

    if (!data?.folds?.length || !data?.summary?.length) {
        buildButton.disabled = true;
        revealButton.disabled = true;
        status.textContent = "The demo data is unavailable. Open the complete MutantPilot demo file.";
        caption.textContent = "The demo data could not be loaded.";
        return;
    }

    foldInput.replaceChildren(...data.folds.map((fold) =>
        new Option(`Fold ${fold.id} · ${fold.rows.length} variants`, fold.id)
    ));
    const chartMaximum = Math.ceil(Math.max(...data.summary.flatMap((row) => [row.pair, row.esm, row.random])));
    let selection = null;

    function element(tag, className, content) {
        const node = document.createElement(tag);
        if (className) node.className = className;
        if (content !== undefined) node.textContent = content;
        return node;
    }

    function settings() {
        const input = new FormData(form);
        return {
            fold: data.folds.find((entry) => entry.id === Number(foldInput.value)),
            budget: Number(input.get("budget")),
            method: input.get("method"),
        };
    }

    function updateBenchmark({ budget }) {
        const results = data.summary.find((entry) => entry.budget === budget);
        const intro = element("p", "benchmark-budget", `${budget} selections per fold`);
        benchmark.replaceChildren(intro);

        for (const [key, label] of [["pair", "Pair mean"], ["esm", "ESM-1v"], ["random", "Random choice"]]) {
            const result = element("div", `benchmark-row benchmark-row--${key}`);
            const track = element("div", "benchmark-track");
            const fill = element("span", "benchmark-fill");
            track.setAttribute("aria-hidden", "true");
            fill.style.width = `${100 * results[key] / chartMaximum}%`;
            track.append(fill);
            result.append(element("span", "benchmark-label", label),
                element("span", "benchmark-value", decimal.format(results[key])), track);
            benchmark.append(result);
        }
    }

    function drawShortlist(revealed) {
        const { rows, method } = selection;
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
                element("td", "predicted-value", scoreFormat.format(variant[method])), observed);
            fragment.append(row);
        }
        shortlist.replaceChildren(fragment);
    }

    function buildShortlist() {
        const current = settings();
        const rows = [...current.fold.rows].sort((left, right) =>
            right[current.method] - left[current.method] || left.id.localeCompare(right.id, "en")
        ).slice(0, current.budget);
        selection = { ...current, rows };
        updateBenchmark(current);
        summary.hidden = true;
        revealButton.disabled = false;
        panel.dataset.state = "sealed";
        caption.textContent = `${rows.length} variants ranked with ${methods[current.method]}. Measurements are hidden.`;
        drawShortlist(false);
        shortlist.closest(".table-wrap").scrollTop = 0;
    }

    form.addEventListener("change", () => {
        selection = null;
        revealButton.disabled = true;
        summary.hidden = true;
        panel.dataset.state = "empty";
        updateBenchmark(settings());
        caption.textContent = "Build the shortlist to apply your settings.";
        const row = element("tr", "empty-row");
        const prompt = element("td", "", "Your new shortlist will appear here.");
        prompt.colSpan = 4;
        row.append(prompt);
        shortlist.replaceChildren(row);
        status.textContent = "Settings updated. Build a new shortlist.";
    });

    form.addEventListener("submit", (event) => {
        event.preventDefault();
        buildShortlist();
        status.textContent = `Shortlist ready with ${selection.budget} variants. You can now reveal the measurements.`;
        document.querySelector("#shortlist-heading").focus();
    });

    revealButton.addEventListener("click", () => {
        if (!selection) return;
        const { fold, rows, budget } = selection;
        const brightHits = rows.reduce((total, variant) => total + variant.brightWeight, 0);
        const randomHits = budget * fold.brightCount / fold.rows.length;
        const hitText = Number.isInteger(brightHits) ? String(brightHits) : decimal.format(brightHits);

        drawShortlist(true);
        shortlist.closest(".table-wrap").scrollTop = 0;
        panel.dataset.state = "revealed";
        caption.textContent = `Measurements revealed for ${budget} selected variants in fold ${fold.id}.`;
        document.querySelector("#hit-value").textContent = `${hitText} / ${budget}`;
        document.querySelector("#hit-details").textContent =
            `Bright hits in this shortlist. A random list of ${budget} would average ${decimal.format(randomHits)} bright hits in this fold.`;
        summary.hidden = false;
        summary.tabIndex = -1;
        summary.focus();
        revealButton.disabled = true;
        status.textContent = `Measurements revealed. ${hitText} bright hits out of ${budget} selections.`;
    });

    buildShortlist();
});
