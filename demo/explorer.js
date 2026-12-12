"use strict";

(() => {
    const pageSize = 20;
    const data = window.GFP_EXPLORER;
    const byId = id => document.getElementById(id);
    const assay = byId("assay");
    const search = byId("variant-search");
    const fold = byId("fold-filter");
    const previous = byId("previous-page");
    const next = byId("next-page");
    const count = new Intl.NumberFormat("en-US").format;
    const score = new Intl.NumberFormat("en-US", { minimumFractionDigits: 3, maximumFractionDigits: 3 }).format;
    let avGfp = null;
    let page = 0;

    function element(tag, content, className) {
        const node = document.createElement(tag);
        if (content !== undefined) node.textContent = content;
        if (className) node.className = className;
        return node;
    }

    function row(heading, values) {
        const tr = element("tr");
        const header = element("th", heading);
        header.scope = "row";
        tr.append(header, ...values.map(value => element("td", value)));
        return tr;
    }

    function renderDistribution(filtered) {
        const bins = data.histogram(filtered);
        const largest = Math.max(1, ...bins.map(bin => bin.count));
        const chart = [];
        const distributionRows = [];
        for (const bin of bins) {
            const interval = bin.lower.toFixed(2) + "–" + bin.upper.toFixed(2);
            const track = element("span", undefined, "distribution-track");
            const bar = element("span", undefined, "distribution-bar");
            bar.style.width = (bin.count / largest * 100) + "%";
            track.append(bar);
            const line = element("div", undefined, "distribution-row");
            line.append(element("span", interval), track, element("span", count(bin.count)));
            chart.push(line);
            distributionRows.push(row(interval, [count(bin.count)]));
        }

        const hasMatches = filtered.length > 0;
        const label = filtered.length === 1 ? " measurement." : " measurements.";
        byId("distribution-status").textContent = hasMatches
            ? count(filtered.length) + label + " Intervals use unrounded scores and exclude the upper bound."
            : "No measurements to chart.";
        byId("distribution").hidden = !hasMatches;
        byId("distribution-details").hidden = !hasMatches;
        byId("distribution").replaceChildren(...chart);
        byId("distribution-rows").replaceChildren(...distributionRows);
    }

    function renderRecords() {
        const filtered = data.matchingRecords(avGfp, search.value, Number(fold.value));
        const total = filtered.length;
        const start = page * pageSize;
        const end = Math.min(start + pageSize, total);
        const pages = Math.ceil(total / pageSize);
        let status = "No measurements match these filters.";
        if (total === 1) status = "1 matching measurement.";
        if (total > 1) {
            status = "Showing " + count(start + 1) + "–" + count(end) + " of " + count(total)
                + " measurements. Page " + (page + 1) + " of " + pages + ".";
        }
        byId("record-status").textContent = status;
        byId("no-records").hidden = total !== 0;
        byId("record-region").hidden = total === 0;
        byId("records").replaceChildren(...filtered.slice(start, end).map(record =>
            row(record.id, [record.position, record.fold, score(record.measurement)])
        ));
        byId("pagination").hidden = pages <= 1;
        previous.disabled = page === 0;
        next.disabled = page >= pages - 1;
        renderDistribution(filtered);
    }

    function clearFilters() {
        byId("filters").reset();
        page = 0;
        if (avGfp) renderRecords();
    }

    function renderAssay() {
        const showAvGfp = assay.value === "avGFP";
        byId("avgfp").hidden = !showAvGfp;
        byId("avgfp-source").hidden = !showAvGfp;
        byId("cgregfp").hidden = showAvGfp;
        byId("cgregfp-source").hidden = showAvGfp;

        const records = showAvGfp ? data.AVGFP.records : cgreGfpRecords;
        const positions = showAvGfp ? data.AVGFP.positions : cgreGfpPositions;
        byId("record-count").textContent = count(records);
        byId("position-count").textContent = count(positions);
        byId("matched-count").textContent = count(records) + " / " + count(records);
        clearFilters();
    }

    try {
        avGfp = data.readAvGfp(window.AVGFP_DEMO);
        byId("avgfp-explorer").hidden = false;
    } catch (error) {
        byId("archive-error").hidden = false;
        byId("archive-error").textContent = error.message;
    }

    const cgreGfpRecords = data.CGREGFP.reduce((sum, entry) => sum + entry.records, 0);
    const cgreGfpPositions = data.CGREGFP.reduce((sum, entry) => sum + entry.positions, 0);
    byId("cgregfp-folds").replaceChildren(...data.CGREGFP.map(entry =>
        row("Fold " + entry.fold, [entry.positions, count(entry.records)])
    ));

    function restartPage() {
        page = 0;
        renderRecords();
    }

    assay.addEventListener("change", renderAssay);
    search.addEventListener("input", restartPage);
    fold.addEventListener("change", restartPage);
    byId("filters").addEventListener("submit", event => event.preventDefault());
    byId("clear-filters").addEventListener("click", clearFilters);
    previous.addEventListener("click", () => {
        page--;
        renderRecords();
        if (previous.disabled) next.focus();
    });
    next.addEventListener("click", () => {
        page++;
        renderRecords();
        if (next.disabled) previous.focus();
    });

    renderAssay();
})();
