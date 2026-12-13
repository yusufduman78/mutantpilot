"use strict";

(() => {
    const pageSize = 20;
    const data = window.GFP_EXPLORER;
    const coverage = window.GFP_COVERAGE;
    const sources = window.GFP_SOURCES;
    const byId = id => document.getElementById(id);
    const assay = byId("assay");
    const search = byId("variant-search");
    const fold = byId("fold-filter");
    const previous = byId("previous-page");
    const next = byId("next-page");
    const count = new Intl.NumberFormat("en-US").format;
    const score = new Intl.NumberFormat("en-US", { minimumFractionDigits: 3, maximumFractionDigits: 3 }).format;
    let avGfp = null;
    let avGfpCounts = null;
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

    function link(target) {
        const anchor = element("a", target.label);
        anchor.href = target.href;
        return anchor;
    }

    function detail(term, ...content) {
        const group = element("div");
        const description = element("dd");
        description.append(...content);
        group.append(element("dt", term), description);
        return group;
    }

    function exclusionText(excluded) {
        const missing = "Not documented. A missing count does not mean that no records were excluded.";
        if (!excluded.items) return missing;
        if (excluded.items.length === 0) return "None documented as excluded.";
        return excluded.items.map(item => count(item.count) + " · " + item.reason).join("; ");
    }

    function renderSource(name, entry, report) {
        const documented = entry?.documented ?? {};
        const retained = Number.isSafeInteger(documented.records) && Number.isSafeInteger(documented.positions)
            ? count(documented.records) + " measurements at " + count(documented.positions) + " positions"
            : "Not documented";
        const citationLink = { label: entry?.citation?.text, href: entry?.citation?.href };
        const citation = coverage.isLink(citationLink) ? link(citationLink) : entry?.citation?.text || "Not documented";
        const release = [entry?.release || "Not documented"];
        const releaseLink = { label: "Pinned source", href: entry?.release_href };
        if (entry?.release && coverage.isLink(releaseLink)) release.push(" ", link(releaseLink));
        const sourceRows = report.exclusions.sourceRows;
        byId("source-details").replaceChildren(
            detail("Citation", citation),
            detail("Release and version", ...release),
            detail("Measured property", entry?.property || "Not documented"),
            detail("Retained (documented)", retained),
            detail("Source rows", sourceRows === null ? "Not documented" : count(sourceRows)),
            detail("Exclusions", exclusionText(report.exclusions)),
            detail("Data in this bundle", entry?.access_text || "Not documented"),
        );
        const evidence = Array.isArray(entry?.evidence) ? entry.evidence.filter(coverage.isLink) : [];
        byId("source-links").replaceChildren(...evidence.map(link));
        byId("source-links").hidden = evidence.length === 0;

        byId("coverage-rows").replaceChildren(...report.checks.map(check => {
            const cell = element("td");
            cell.append(element("span", check.statusLabel, "check-status check-" + check.status));
            if (check.detail) cell.append(element("span", check.detail, "check-detail"));
            if (check.evidence.length) {
                const links = element("span", undefined, "check-evidence");
                links.append(...check.evidence.map(link));
                cell.append(links);
            }
            const tr = element("tr");
            const header = element("th", check.label);
            header.scope = "row";
            tr.append(header, cell);
            return tr;
        }));

        const warning = byId("coverage-warning");
        warning.hidden = report.warnings.length === 0;
        warning.textContent = report.warnings.length
            ? name + " coverage needs attention. " + report.warnings.join(" ") + " The rest of the explorer still works."
            : "";
    }

    function renderAssay() {
        const showAvGfp = assay.value === "avGFP";
        byId("avgfp").hidden = !showAvGfp;
        byId("cgregfp").hidden = showAvGfp;

        const entry = coverage.sourceFor(sources, assay.value);
        const counted = showAvGfp ? avGfpCounts : coverage.countFolds(entry?.folds);
        const report = coverage.assess(entry, counted);
        const unknown = "Unavailable";
        byId("record-count").textContent = counted ? count(counted.records) : unknown;
        byId("position-count").textContent = counted ? count(counted.positions) : unknown;
        const matched = showAvGfp ? avGfpCounts?.scores : entry?.documented?.matched_scores;
        const total = showAvGfp ? avGfpCounts?.records : entry?.documented?.records;
        byId("matched-count").textContent = Number.isSafeInteger(matched) && Number.isSafeInteger(total)
            ? count(matched) + " / " + count(total)
            : "Not documented";
        renderSource(assay.value, entry, report);
        clearFilters();
    }

    try {
        avGfp = data.readAvGfp(window.AVGFP_DEMO);
        avGfpCounts = coverage.countRows(avGfp);
        byId("avgfp-explorer").hidden = false;
    } catch (error) {
        byId("archive-error").hidden = false;
        byId("archive-error").textContent = error.message;
    }

    const cgreGfpFolds = coverage.sourceFor(sources, "cgreGFP")?.folds;
    if (coverage.countFolds(cgreGfpFolds)) {
        byId("cgregfp-folds").replaceChildren(...cgreGfpFolds.map(entry =>
            row("Fold " + entry.fold, [entry.positions, count(entry.records)])
        ));
    } else {
        byId("fold-error").hidden = false;
        byId("fold-table").hidden = true;
    }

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
