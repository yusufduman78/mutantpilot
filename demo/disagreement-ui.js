"use strict";

(() => {
    const { prepare, compare, settings, methods } = window.DISAGREEMENT;
    const byId = id => document.getElementById(id);
    const methodA = byId("method-a"), methodB = byId("method-b"), fold = byId("fold");
    const format = n => n.toLocaleString("en-US");
    const percent = n => n.toFixed(2) + "%";
    const credit = n => n === 0 ? "No" : n === 1 ? "Yes" : percent(100 * n);
    const brightness = n => n === 0 ? "Non-bright" : n === 1 ? "Bright" : percent(100 * n) + " bright";
    const hints = {
        all: "Select a variant to compare its errors.",
        largest: "The 25 widest gaps between predicted ranks, including ties at the boundary.",
        budget: "Either method has top-25 credit. Bright records come first. Compare A and B to find hits only one method recovered.",
        favorB: "These examples challenge a preference for A. B is closer to the measured rank, with the biggest advantages first.",
    };
    let archive, state, view;

    function renderSummary() {
        const { a, b, fold } = state;
        const { total, closer, A, B } = view;
        function card(title, left, right, note) {
            return `<div class="metric-tile metric"><h3>${title}</h3>
                <div><span class="a">A <strong>${left}</strong></span>
                <span class="b">B <strong>${right}</strong></span></div>
                <p>${note}</p></div>`;
        }
        byId("summary").innerHTML = `
            <h2>${fold ? "Fold " + fold + " only" : "Five-fold summary"} · ${format(total)} records</h2>
            <div class="metrics">
            ${card("Closer to measured rank", closer.A, closer.B, `${closer.tie} tied · lower absolute error wins`)}
            ${card(fold ? "Within-fold Spearman" : "Weighted Spearman", A.rho.toFixed(4), B.rho.toFixed(4),
                fold ? "Rank agreement in this fold" : "Rank agreement weighted by fold size")}
            ${card("Bright hits at 25", A.hits.toFixed(3), B.hits.toFixed(3),
                fold ? "Expected hits in this fold" : "Mean expected hits per fold")}
            </div>`;
        const [first, second] = A.rho > B.rho ? [methods[a], methods[b]] : [methods[b], methods[a]];
        const direction = Math.sign((A.rho - B.rho) * (A.hits - B.hits));
        const outcome = direction < 0 ? "recovers fewer bright records" :
            direction > 0 ? "also recovers more bright records" : "recovers the same number of bright records";
        byId("reading").textContent = `${first} ranks the full ${fold ? "fold" : "lists"} more accurately than ${second} ${direction < 0 ? "but" : "and"} ${outcome} at 25. Only changes across the shortlist cutoff can change who gets selected.`;
    }

    function renderPlot() {
        const { a, b } = state;
        const { rankMode, rows } = view;
        const values = row => rankMode ? row.rank : row.scores;
        const unit = rankMode ? "rank percentile" : "fluorescence";
        byId("plot-note").textContent = rankMode
            ? "ESM-1v uses a different scale. Both axes show within-fold percentiles."
            : "Both methods predict on the measured fluorescence scale. Higher scores mean brighter records.";
        byId("legend").innerHTML = `<span class="a">A · ${methods[a]}</span><span class="b">B · ${methods[b]}</span>`;
        const scores = rows.flatMap(row => [row.scores.measured, row.scores[a], row.scores[b]]);
        const low = rankMode ? 0 : Math.floor(Math.min(...scores));
        const high = rankMode ? 100 : Math.ceil(Math.max(...scores));
        const fraction = value => (value - low) / (high - low);
        const x = value => 62 + 410 * fraction(value);
        const y = value => 280 - 260 * fraction(value);
        const svg = [];
        const steps = rankMode ? 5 : high - low;
        for (let i = 0; i <= steps; i++) {
            const value = low + i * (high - low) / steps;
            const tick = value + (rankMode ? "%" : "");
            svg.push(`<path d="M62 ${y(value)}H472 M${x(value)} 20V280"/>
                <text x="${x(value)}" y="301">${tick}</text>
                <text x="54" y="${y(value) + 5}" class="y-tick">${tick}</text>`);
        }
        svg.push(`<text x="267" y="331">Measured ${unit}</text>
            <text transform="translate(14 150) rotate(-90)">Predicted ${unit}</text>
            <path class="diagonal" d="M62 280L472 20"/>`);
        for (const row of rows) {
            for (const key of [a, b]) {
                const value = values(row)[key];
                svg.push(`<circle data-id="${row.id}" class="${key === a ? "a" : "b"}"
                    cx="${x(values(row).measured)}" cy="${y(value)}" r="3.6">
                    <title>${row.id} · ${methods[key]} · ${rankMode ? percent(value) : value.toFixed(4)}</title></circle>`);
            }
        }
        byId("plot").innerHTML = svg.join("");
    }

    function renderDistribution() {
        const max = Math.max(...view.bins);
        byId("bars").innerHTML = view.bins.map((n, i) => `
            <div><span>${i * 10}–${i * 10 + 10}</span>
            <span class="track"><span style="width:${100 * n / max}%"></span></span>
            <strong>${n}</strong></div>`).join("");
        byId("distribution").innerHTML = view.bins.map((n, i) => `
            <tr><th scope="row">${10 * i} to ${i === 9 ? "100 inclusive" : "under " + (10 * i + 10)}</th>
            <td>${n}</td></tr>`).join("");
    }

    function renderRecords() {
        const { a, b } = state;
        const { rows, rankMode } = view;
        const value = (row, key) => rankMode ? percent(row.rank[key]) : row.scores[key].toFixed(4);
        byId("table-note").textContent = `${format(rows.length)} records · ${rankMode ? "within-fold percentiles" : "fluorescence scores"}. Top-25 columns show selection credit. A bright record earns a hit in proportion to that credit.`;
        byId("columns").innerHTML = `<tr>${["Variant", "Fold", "Bright 10%", "A top 25", "B top 25",
            "Measured", "A", "B", "Gap (pt)", "Closer"].map(label => `<th scope="col">${label}</th>`).join("")}</tr>`;
        byId("variants").innerHTML = rows.map(row => `
            <tr class="${row.weight.measured ? "bright-row" : ""}">
              <th scope="row"><button data-id="${row.id}">${row.id}</button></th>
              <td>${row.fold}</td><td>${brightness(row.weight.measured)}</td>
              <td>${credit(row.weight[a])}</td><td>${credit(row.weight[b])}</td>
              <td>${value(row, "measured")}</td><td>${value(row, a)}</td><td>${value(row, b)}</td>
              <td>${row.gap.toFixed(2)}</td><td>${row.closer}</td>
            </tr>`).join("");
        byId("variants").closest(".table-wrap").scrollTo(0, 0);
    }

    function renderDetail() {
        const { a, b, selected } = state;
        const row = view.rows.find(row => row.id === selected);
        if (!row) {
            byId("detail").innerHTML = `<h2 id="detail-title">Inspect a variant</h2>
                <p class="section-caption">Choose a point or a variant ID to see all five scores and compare the two rank errors.</p>`;
            return;
        }
        const { id, position, fold, weight, scores, rank, closer } = row;
        const lines = [a, b, ...Object.keys(methods).filter(key => key !== a && key !== b)].map(key => {
            const label = key === a ? "A · " : key === b ? "B · " : "";
            return `<tr><th scope="row">${label}${methods[key]}</th><td>${scores[key].toFixed(5)}</td>
                <td>${percent(rank[key])}</td><td>${Math.abs(rank[key] - rank.measured).toFixed(2)}</td></tr>`;
        });
        byId("detail").innerHTML = `<h2 id="detail-title">${id} · Position ${position} · Fold ${fold}</h2>
            <p class="section-caption">Measured ${scores.measured.toFixed(5)} · rank ${percent(rank.measured)} · Brightest 10% · ${credit(weight.measured)}</p>
            <p><strong>${closer === "tie" ? "Equal rank errors" : "Method " + closer + " is closer"}</strong> · A misses by ${row.errorA.toFixed(2)} and B by ${row.errorB.toFixed(2)} percentile points.</p>
            <table><thead><tr><th>Method</th><th>Score</th><th>Rank</th><th>Abs. error (pt)</th></tr></thead>
                <tbody>${lines.join("")}</tbody></table>
            <p class="field-hint">Top-25 selection credit · A ${credit(weight[a])} · B ${credit(weight[b])}</p>
            <p class="field-hint">Expected bright hits · A ${(weight[a] * weight.measured).toFixed(3)} · B ${(weight[b] * weight.measured).toFixed(3)}</p>
            <a href="#records">Return to records</a>`;
    }

    function select(event) {
        const target = event.target.closest("[data-id]");
        if (!target) return;
        state.selected = target.dataset.id;
        document.querySelectorAll("[data-id].selected").forEach(node => node.classList.remove("selected"));
        document.querySelectorAll(`[data-id="${state.selected}"]`).forEach(node => node.classList.add("selected"));
        renderDetail();
        byId("detail").focus({ preventScroll: true });
        byId("detail").scrollIntoView({ block: "nearest" });
    }

    function render() {
        view = compare(archive, state);
        methodA.value = state.a;
        methodB.value = state.b;
        fold.value = state.fold;
        for (const option of methodA.options) option.disabled = option.value === state.b;
        for (const option of methodB.options) option.disabled = option.value === state.a;
        for (const button of byId("spotlights").children) {
            button.setAttribute("aria-pressed", button.dataset.spot === state.spotlight);
        }
        const { rows, counts } = view;
        byId("scope").textContent = `${format(rows.length)} of ${format(view.total)} records · A closer ${counts.A} · B closer ${counts.B} · Tied ${counts.tie}. ${hints[state.spotlight]} Spotlights keep the full fold scores above.`;
        renderSummary();
        renderPlot();
        renderDistribution();
        renderRecords();
        renderDetail();
    }

    try {
        archive = prepare(window.DISAGREEMENT_DATA);
    } catch (error) {
        byId("failure").hidden = false;
        byId("failure").textContent = "Cannot load the archived comparison. " + error.message;
        return;
    }
    for (const select of [methodA, methodB]) {
        for (const [key, label] of Object.entries(methods)) select.add(new Option(label, key));
    }
    for (const select of [methodA, methodB, fold]) {
        select.addEventListener("change", () => {
            state = settings(methodA.value, methodB.value, Number(fold.value));
            render();
        });
    }
    byId("example").addEventListener("click", () => {
        state = settings("pair_mean", "esm1v", 2);
        state.spotlight = "budget";
        render();
        byId("summary").focus();
    });
    for (const button of byId("spotlights").children) {
        button.addEventListener("click", () => {
            state.spotlight = button.dataset.spot;
            state.selected = null;
            render();
        });
    }
    byId("plot").addEventListener("click", select);
    byId("variants").addEventListener("click", select);
    state = settings();
    render();
})();
