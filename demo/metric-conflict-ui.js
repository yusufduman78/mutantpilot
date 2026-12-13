"use strict";

(() => {
    const { prepare, summarize } = window.METRIC_CONFLICT;
    const container = document.getElementById("metric-conflict");
    const failure = document.getElementById("conflict-failure");
    const signed = (value, digits) => (value > 0 ? "+" : value < 0 ? "−" : "") + Math.abs(value).toFixed(digits);
    const digits = metric => (metric === "spearman" ? 4 : 3);
    const percent = share => (100 * share).toFixed(0) + "%";

    function element(tag, className, text) {
        const node = document.createElement(tag);
        if (className) node.className = className;
        if (text !== undefined) node.textContent = text;
        return node;
    }

    function changeText(change) {
        return "Spearman " + signed(change.spearman, digits("spearman"))
            + " · bright hits " + signed(change.hits, digits("hits"));
    }

    function bars(summary) {
        const list = element("ul", "conflict-bars");
        list.setAttribute("aria-hidden", "true");
        for (const row of summary.rows) {
            const item = element("li", "conflict-bar");
            const value = row.count + " / " + summary.total;
            item.append(element("span", "conflict-bar-label", row.label), " ");
            item.append(element("span", "conflict-bar-value", value));
            const track = element("span", "conflict-bar-track");
            const fill = element("span", "conflict-bar-fill");
            // One scale for every panel: the share of all repeats, not the panel's own peak.
            fill.style.width = (Math.round(1000 * row.share) / 10) + "%";
            track.append(fill);
            item.append(track);
            list.append(item);
        }
        return list;
    }

    function table(summary, name) {
        const wrap = element("div", "table-wrap");
        const node = element("table", "conflict-table");
        const caption = element("caption", null,
            name + " · how the two metrics moved together across "
            + summary.total + " repeated splits");
        const head = element("thead");
        const headRow = element("tr");
        for (const [label, scope] of [["Outcome across a split", "col"], ["Splits", "col"], ["Share", "col"]]) {
            const cell = element("th", null, label);
            cell.scope = scope;
            headRow.append(cell);
        }
        head.append(headRow);
        const body = element("tbody");
        for (const row of summary.rows) {
            const tr = element("tr");
            const header = element("th", null, row.label);
            header.scope = "row";
            tr.append(header, element("td", null, String(row.count)), element("td", null, percent(row.share)));
            body.append(tr);
        }
        const foot = element("tfoot");
        const footRow = element("tr");
        const footHeader = element("th", null, "All repeated splits");
        footHeader.scope = "row";
        footRow.append(footHeader, element("td", null, String(summary.total)), element("td", null, "100%"));
        foot.append(footRow);
        node.append(caption, head, body, foot);
        wrap.append(node);
        return wrap;
    }

    function marginalNote(summary) {
        const { spearman, hits } = summary.marginals;
        return "Counted one metric at a time, Spearman improved in " + spearman.up + " of " + summary.total
            + " splits and bright hits in " + hits.up + " of " + summary.total
            + ". Those two counts cannot be combined into the joint outcomes above, because a split that"
            + " improves one metric can lose on the other.";
    }

    function panelView(panel) {
        const summary = summarize(panel);
        const section = element("section", "card conflict-panel");
        const titleId = "conflict-" + panel.name + "-title";
        const heading = element("h3", null, panel.name + " · " + panel.records.toLocaleString("en") + " measured records");
        heading.id = titleId;
        section.setAttribute("aria-labelledby", titleId);
        section.append(heading);
        section.append(element("p", "section-caption",
            "Original split (seed " + panel.original.seed + "), kept separate from the repeats: "
            + changeText(panel.original) + "."
            + (panel.original.category === "tied"
                ? " One metric is unchanged in this split, so it counts as a tie rather than a direction."
                : "")));
        section.append(bars(summary));
        section.append(table(summary, panel.name));
        section.append(element("p", "field-hint", marginalNote(summary)));
        return section;
    }

    let archive;
    try {
        archive = prepare(window.METRIC_CONFLICT_DATA);
    } catch (error) {
        failure.hidden = false;
        failure.textContent = "Cannot load the archived metric comparison. " + error.message;
        container.replaceChildren();
        return;
    }

    document.getElementById("conflict-methods").textContent =
        "Both metrics compare " + archive.adjusted + " against " + archive.baseline
        + " on the same " + archive.folds + " held-out-position folds per split, and a positive"
        + " change means " + archive.adjusted + " scored higher. Spearman covers each whole"
        + " held-out fold and is weighted by the number of test records in it. Bright hits count"
        + " a shortlist of " + archive.budget + " selections per fold, averaged equally over the"
        + " folds.";
    container.replaceChildren(...archive.panels.map(panelView));
})();
