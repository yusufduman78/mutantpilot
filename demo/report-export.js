"use strict";

const MUTANTPILOT_REPORT = (() => {
    const integrity = typeof module !== "undefined" && module.exports
        ? require("./report-integrity.js") : window.reportIntegrity;
    const styles = `
        :root { color-scheme: light; color: #172d25; background: #f6f5ed; font: 1rem/1.5 system-ui, sans-serif; }
        body { margin: 0; overflow-wrap: anywhere; }
        main { max-width: 52rem; padding: 1rem; margin: auto; }
        h1, h2, h3 { font-family: Georgia, serif; line-height: 1.15; }
        section { margin: 1rem 0; padding: 1rem; border: 1px solid #c9d6ca; background: #fffefa; }
        dl { display: grid; grid-template-columns: max-content 1fr; gap: .25rem 1rem; }
        dd { margin: 0; font-weight: 600; }
        table { width: 100%; border-collapse: collapse; font-variant-numeric: tabular-nums; }
        th, td { text-align: start; padding: .3em; border-bottom: 1px solid #c9d6ca; }
        thead { background: #e8f3e8; }
        .evidence { background: #e8f3e8; border-left: 4px solid #245940; }
        .evidence h2 { margin-top: 0; }
        .evidence p:last-child { margin-bottom: 0; }
        @media (max-width: 36rem) {
            dl { grid-template-columns: minmax(0, 1fr); }
            dd { margin-bottom: .5rem; }
        }
        @media print {
            @page { margin: 15mm; }
            :root { background: white; color: black; font-size: 10pt; }
            main, section { max-width: none; padding: 0; border: 0; background: white; }
            h1, h2, h3, thead { break-after: avoid; }
            thead { display: table-header-group; }
            tr, dl, .evidence, .sources { break-inside: avoid; }
            .shortlist { break-before: page; }
        }`;

    const entities = { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" };
    function escapeText(value) {
        return String(value).replace(/[&<>"']/g, character => entities[character]);
    }

    function portableLabel(value, fallback) {
        const label = typeof value === "string" ? value.trim() : "";
        // Imported titles and CSV labels can include a presenter's local path.
        return /file:\/+|[a-z]:[\\/]|\\\\|\/(?:users|home)\/|(?:^|\s)\/[\w.]/i.test(label)
            ? fallback : label || fallback;
    }

    function describe(record, { data, study, history }) {
        const { snapshot, kind } = record;
        if (kind === "replay") {
            const { selection, revealed } = study.restore(data, snapshot);
            const { fold, budget, trainingPercent } = selection;
            const pair = selection.method === "pair";
            const input = pair
                ? `${fold.trainingCounts[trainingPercent]} of ${fold.trainingIds.length} training records (${trainingPercent}%)`
                : `0 training records used for published scores (${fold.trainingIds.length} available)`;
            return {
                fold, budget, revealed, percentages: [trainingPercent ?? 100],
                method: "Archived selection replay / " + (pair ? "amino acid pair mean" : "published ESM-1v"),
                lists: [{ name: "Shortlist", input, selection }],
            };
        }
        if (kind !== "history") throw new Error("Unknown study type.");
        const { fold, histories } = history.restoreDraft(snapshot);
        const { budget, revealed } = snapshot;
        const lists = histories.flatMap((rows, index) => {
            if (!rows) return [];
            const name = index === 0 ? "History A" : "History B";
            const label = portableLabel(snapshot.labels?.[index], "Archived training subset");
            return [{
                name, input: `${label} · ${rows.length} of ${fold.trainingIds.length} training records`,
                selection: history.select(fold, rows, budget),
            }];
        });
        if (!lists.length) throw new Error("Load a training history before exporting a report.");
        const shared = lists.length === 2 ? history.sharedIds(lists[0].selection, lists[1].selection) : null;
        return { fold, budget, revealed, lists, shared, percentages: [10, 100],
            method: "Training-history replay / amino acid pair mean" };
    }

    function shortlist({ name, input, selection }, revealed, shared, study) {
        const headers = ["Rank", "Variant", "Predicted score"];
        if (shared) headers.push("Overlap");
        if (revealed) headers.push("Measured fluorescence", "Bright credit");
        const rows = selection.rows.map((row, index) => {
            const cells = [index + 1, row.id, row.score.toFixed(3)];
            if (shared) cells.push(shared.has(row.id) ? "Shared" : "Only in " + name);
            if (revealed) cells.push(row.measured, row.brightWeight);
            return "<tr>" + cells.map(value => `<td>${escapeText(value)}</td>`).join("") + "</tr>";
        });
        let outcome = "";
        if (revealed) {
            const { brightHits, randomExpectedHits } = study.result(selection);
            const rate = (100 * brightHits / selection.budget).toFixed(2);
            outcome = `<p>Observed bright hits: ${brightHits.toFixed(2)} of ${selection.budget}
                (${rate}% hit rate). Expected bright hits for random selection: ${randomExpectedHits.toFixed(2)}.</p>`;
        }
        return `<section class="shortlist"><h2>${name}</h2><p>${escapeText(input)}</p>${outcome}
            <table aria-label="${name} ranked variants"><thead><tr>${headers.map(label =>
                `<th scope="col">${label}</th>`).join("")}</tr></thead>
            <tbody>${rows.join("\n")}</tbody></table></section>`;
    }

    function evidenceSummary(record, services) {
        const saved = record.format === "mutantpilot-study-record";
        const timestamp = saved ? record.updatedAt : record.namedStudy?.updatedAt;
        const revision = typeof timestamp === "string" && Number.isFinite(Date.parse(timestamp))
            ? new Date(timestamp).toISOString() : "Unavailable";
        const origin = saved ? "Library revision" : "Current workspace";
        const methodVersion = saved ? record.methodVersion : record.kind === "replay"
            ? record.snapshot.methodVersion : services.historyVersion;
        const version = typeof methodVersion === "string" && /^[a-z0-9-]+-v[0-9]+$/.test(methodVersion)
            ? methodVersion : "Unavailable";
        return `<section class="evidence"><h2>Evidence summary</h2>
<dl><dt>Source</dt><dd>${origin} · Sarkisyan et al. (2016) · avGFP</dd>
<dt>${saved ? "Saved revision" : "Based on saved revision"}</dt><dd>${revision}</dd>
<dt>Method version</dt><dd>${escapeText(version)}</dd></dl>
<p>This replay covers one archived fold. The five-fold reference averages separate runs.
Random selection is an expectation across possible draws. These results cannot establish future experimental performance.</p>
<p><strong>Integrity not checked at export.</strong> Compare this HTML with its companion manifest in Workspace → Verify a workspace report. A match cannot establish authorship.</p></section>`;
    }

    function createReport(record, services, exportedAt) {
        if (!record?.snapshot) throw new Error("Build a shortlist or load a training history before exporting a report.");
        const { fold, budget, revealed, method, lists, shared, percentages } = describe(record, services);
        const title = portableLabel(record.title, `avGFP fold ${fold.id} ${record.kind === "replay" ? "selection replay" : "history study"}`);
        const state = revealed ? "Revealed" : "Sealed";
        const summary = services.data.summary.find(entry => entry.budget === budget);
        const reference = percentages.map(p => `Pair mean (${p}% training): ${summary.pair[p].toFixed(2)}`);
        reference.push(`Published ESM-1v: ${summary.esm.toFixed(2)}`, `Random selection: ${summary.random.toFixed(2)}`);
        const facts = [
            ["Assay", "avGFP"], ["Reveal state", state], ["Method", method], ["Test fold", fold.id],
            ["Selection budget", budget], ["Held-out test panel", `${fold.rows.length} records`],
            ["Exported (UTC)", new Date(exportedAt).toISOString()],
        ];
        const html = `<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
${integrity.marker}
<title>${escapeText(title)}</title><style>${styles}</style></head>
<body><main><header><p>MutantPilot · Workspace report</p><h1>${escapeText(title)}</h1></header>
${evidenceSummary(record, services)}
<section><h2>Single-fold archived run</h2>
<p>This workspace replay ranks archived avGFP substitutions with all positions in fold ${fold.id} held out.
The standalone model-training runner fits its own models in a separate experiment.</p>
<dl>${facts.map(([key, value]) => `<dt>${key}</dt><dd>${escapeText(value)}</dd>`).join("\n")}</dl>
<p>Equal prediction scores in each displayed list are ordered by variant ID.</p>
${revealed ? "<p>The top 10% of the test panel, rounded up, receive bright credit. Ties at the measured cutoff share the remaining credit. A credit of 1 is a full bright hit and 0 is outside the bright group.</p>"
        : "<p>Held-out measurements and single-fold outcomes are sealed.</p>"}
${shared ? `<p>Overlap: ${shared.size} of ${budget} shared selections. Each history has ${budget - shared.size} unique selections.</p>` : ""}
</section>
${lists.map(list => shortlist(list, revealed, shared, services.study)).join("\n")}
<section><h2>Five-fold reference benchmark</h2>
<p>Mean expected bright hits across all five test folds at ${budget} selections per fold.
These archive reference values average over equal prediction scores at the selection cutoff.
The single-fold run above uses the displayed ID-ordered list.</p>
<ul>${reference.map(item => `<li>${item}</li>`).join("")}</ul></section>
<section class="sources"><h2>Sources</h2><p>Sarkisyan et al. (2016), doi:10.1038/nature17995.
ProteinGym avGFP measurements and published ProteinNPT ESM-1v scores, archived in
<code>results/gfp_rank_plot_inputs.csv</code>.</p>
<p>Archive SHA-256 (datasetVersion): <code>${escapeText(services.data.datasetVersion)}</code></p>
<p>MutantPilot CENG461 course report, <code>report/mutantpilot-report.md</code>, “Overall ranking and fixed-budget recovery”.</p>
</section></main></body></html>`;
        const slug = title.toLowerCase().replace(/[^a-z0-9]+/g, "-").slice(0, 80).replace(/^-|-$/g, "") || "avgfp-study";
        return { html, filename: `${slug}-fold-${fold.id}-budget-${budget}-${state.toLowerCase()}-report.html` };
    }

    return { createReport };
})();

if (typeof window !== "undefined") window.MUTANTPILOT_REPORT = MUTANTPILOT_REPORT;
if (typeof module !== "undefined" && module.exports) module.exports = MUTANTPILOT_REPORT;
