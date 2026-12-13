"use strict";

// Renders the "Does this result generalize?" section from the bundled archive
// summary. If the bundle is missing or malformed, only this section reports it.
(() => {
    const section = document.getElementById("generalization");
    if (!section) return;
    const failure = document.getElementById("generalization-failure");
    const content = document.getElementById("generalization-content");
    const format = n => n.toLocaleString("en-US");

    function element(tag, text, className) {
        const node = document.createElement(tag);
        if (text !== undefined) node.textContent = text;
        if (className) node.className = className;
        return node;
    }

    function link(href, text) {
        const anchor = element("a", text);
        // Archive paths are relative to the repository root; the page lives in demo/.
        anchor.href = /^https:\/\//.test(href) ? href : "../" + href;
        return anchor;
    }

    function headerRow(labels) {
        const row = element("tr");
        for (const label of labels) {
            const cell = element("th", label);
            cell.scope = "col";
            row.append(cell);
        }
        return row;
    }

    function table(id, captionText, labels) {
        const wrap = element("div", undefined, "table-wrap generalization-table");
        wrap.tabIndex = 0;
        wrap.setAttribute("role", "region");
        wrap.setAttribute("aria-labelledby", id + "-caption");
        const node = element("table");
        node.id = id;
        const caption = element("caption", captionText);
        caption.id = id + "-caption";
        const head = element("thead");
        head.append(headerRow(labels));
        node.append(caption, head);
        wrap.append(node);
        return { wrap, node };
    }

    function renderCoverage(view, { metrics, statuses, formatCell }) {
        // One visible note per distinct reason, linked from every cell it explains.
        const notes = new Map();
        const reasons = [];
        const statusLabel = cell => statuses[cell.status];
        const noteId = cell => {
            let index = reasons.indexOf(cell.status + "\u0000" + cell.reason);
            if (index < 0) index = reasons.push(cell.status + "\u0000" + cell.reason) - 1;
            return "coverage-note-" + (index + 1);
        };
        const labels = ["Method", "Kind"];
        for (const assay of view.assays) {
            for (const metric of Object.values(metrics)) labels.push(assay.name + " · " + metric.label);
        }
        const { wrap, node } = table("coverage-table",
            "Seed " + view.seed + " results by assay and metric. Missing values are labelled, never shown as zero.",
            labels);
        const body = element("tbody");
        for (const method of view.methods) {
            const row = element("tr");
            const name = element("th", method.name);
            name.scope = "row";
            row.append(name, element("td", method.kindLabel, "kind kind--" + method.kind));
            for (const assay of view.assays) {
                for (const metric of Object.keys(metrics)) {
                    const cell = method.cells[assay.name][metric];
                    const td = element("td", formatCell(cell, metric));
                    td.dataset.status = cell.status;
                    if (cell.status === "reported") {
                        td.className = "number";
                    } else {
                        td.className = "missing";
                        td.setAttribute("aria-describedby", noteId(cell));
                        notes.set(noteId(cell), cell);
                    }
                    row.append(td);
                }
            }
            body.append(row);
        }
        node.append(body);
        const list = element("dl", undefined, "coverage-notes");
        for (const [id, cell] of notes) {
            const term = element("dt", statusLabel(cell));
            const detail = element("dd", cell.reason);
            detail.id = id;
            list.append(term, detail);
        }
        return [wrap, list];
    }

    function renderComparisons(view) {
        const { wrap, node } = table("validation-table",
            "Validation unit, metric, source and repeats for each comparison in the archive.",
            ["Question", "Assay", "Validation unit", "Metric", "Repeats", "Source"]);
        const groups = [
            ["within", "Within one panel: held-out positions of the same protein"],
            ["cross", "Independent test on a different protein"],
        ];
        for (const [key, title] of groups) {
            const body = element("tbody");
            body.dataset.scope = key;
            const groupRow = element("tr", undefined, "group-row");
            const groupCell = element("th", title);
            groupCell.colSpan = 6;
            groupCell.scope = "colgroup";
            groupRow.append(groupCell);
            body.append(groupRow);
            for (const comparison of view.comparisons[key]) {
                const row = element("tr");
                row.dataset.status = comparison.status;
                const question = element("th", comparison.question);
                question.scope = "row";
                const sources = element("td");
                if (comparison.sources.length) {
                    const list = element("ul", undefined, "cell-links");
                    for (const source of comparison.sources) {
                        const item = element("li");
                        item.append(link(source, source.replace(/^results\//, "")));
                        list.append(item);
                    }
                    sources.append(list);
                } else {
                    sources.textContent = "No archived evidence";
                    sources.className = "missing";
                }
                row.append(question,
                    element("td", comparison.assays.join(", ")),
                    element("td", comparison.unit, comparison.status === "not-run" ? "missing" : undefined),
                    element("td", comparison.metrics),
                    element("td", comparison.repeats),
                    sources);
                body.append(row);
            }
            node.append(body);
        }
        return wrap;
    }

    function renderLiterature(view) {
        const literature = view.literature;
        const { wrap, node } = table("literature-table",
            "Published zero-shot ESM-1v Spearman beside this archive’s value. Shown side by side, not pooled.",
            ["Assay", "This archive", "ProteinGym", "Comparable?"]);
        const body = element("tbody");
        for (const row of literature.rows) {
            const tr = element("tr");
            tr.dataset.comparable = String(row.comparable);
            const assay = element("th", row.assay);
            assay.scope = "row";
            const team = element("td");
            team.append(element("strong", row.team.value.toFixed(4)),
                element("span", format(row.team.records) + " single substitutions, scored within held-out folds", "detail"));
            const published = element("td");
            const source = link(row.published.source, row.published.value.toFixed(3));
            published.append(source, element("span",
                format(row.published.records) + " records (" + format(row.published.singles) + " single, "
                + format(row.published.multiples) + " multiple substitutions), one ranking", "detail"));
            const verdict = element("td", row.comparable
                ? "Yes"
                : "No: different " + row.differences.join(" and "), row.comparable ? undefined : "missing");
            tr.append(assay, team, published, verdict);
            body.append(tr);
        }
        node.append(body);
        return wrap;
    }

    function render(view, logic) {
        const summary = logic.summarize(view);
        const lead = element("p", undefined, "generalization-lead");
        lead.id = "generalization-answer";
        lead.textContent = summary.crossSupported
            ? summary.crossSupported + " cross-protein test is archived. Check its validation unit below before quoting it."
            : "The archive supports claims within each panel only. Every fitted model was trained and tested on held-out "
                + "positions of the same GFP, and none was tested on the other protein. The cgreGFP results repeat the "
                + "protocol with separate fits, so they are a second within-panel study, not a transfer test.";

        const parts = [
            lead,
            element("h3", "Which methods were scored on which assay?"),
            element("p", "Team-fitted estimates learned from the assay’s own training folds. Published scores are zero-shot ESM-1v values fitted on neither assay. Random expectations are calculated, not sampled. "
                + summary.counts["not-reported"] + " cells are not reported and "
                + summary.counts["not-evaluated"] + " are not evaluated.", "section-caption"),
            ...renderCoverage(view, logic),
            element("h3", "How was each comparison validated?"),
            element("p", "Repeats reuse the same measured records, so they show sensitivity to the split, not independent replication.", "section-caption"),
            renderComparisons(view),
            element("h3", "What could a broader literature comparison establish?"),
            element("p", "ProteinGym publishes a zero-shot ESM-1v Spearman for both assays. It could show whether ESM-1v’s weak ranking here is specific to our single-substitution subset. A matching comparison would need ProteinGym scores restricted to the same single substitutions, folds and weighting, which the published table does not provide. It cannot test whether our fitted models transfer to another protein.", "section-caption"),
            renderLiterature(view),
        ];
        const sources = element("p", undefined, "field-hint");
        sources.append("Published values: ", link(view.literature.paper, "ProteinGym (NeurIPS 2023)"),
            ", table at commit " + view.literature.commit.slice(0, 7) + ", transcribed in ",
            link(view.literature.extract, view.literature.extract.replace(/^results\//, "")), ".");
        parts.push(sources);
        content.replaceChildren(...parts);
    }

    try {
        const logic = window.GENERALIZATION;
        if (!logic) throw new Error("Missing generalization logic");
        const view = logic.prepare(window.GENERALIZATION_DATA);
        view.seed = window.GENERALIZATION_DATA.original_split_seed;
        render(view, logic);
    } catch (error) {
        content.replaceChildren();
        failure.textContent = "The coverage summary could not be shown: " + error.message
            + ". The benchmark chart above is unaffected.";
        failure.hidden = false;
    }
})();
