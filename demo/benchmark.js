"use strict";

// Aggregate values transcribed from the linked course report and avGFP baseline
// note. The five position folds are the original split, seed 42.
const benchmarkAssays = {
    avGFP: {
        records: 1084,
        methods: [
            { name: "Amino-acid pair mean", rank: 0.2228, hits: 3.110 },
            { name: "Pair mean + ESM-1v", rank: 0.2392, hits: 3.000 },
            { name: "Published ESM-1v", rank: 0.0512, hits: 2.800, style: "esm" },
            { name: "RidgeCV", rank: 0.2888 },
            { name: "Gradient boosting", rank: 0.2829 },
            { name: "Random forest", rank: 0.3174, hits: 4.000 },
            { name: "Random choice (expected)", hits: 2.560, style: "random" },
        ],
    },
    cgreGFP: {
        records: 1169,
        methods: [
            { name: "Amino-acid pair mean", rank: 0.3969, hits: 3.800 },
            { name: "Pair mean + ESM-1v", rank: 0.4010, hits: 3.800 },
            { name: "Published ESM-1v", rank: 0.0012, hits: 3.200, style: "esm" },
            { name: "Random choice (expected)", hits: 2.566, style: "random" },
        ],
    },
};
const benchmarkMetrics = {
    rank: {
        title: "Overall rank agreement",
        note: "Spearman correlation, weighted by the number of test records in each fold.",
        scale: 1,
        precision: 4,
        explanation: "Spearman measures how closely the full predicted order matches the measured order. A score of 1 means perfect agreement, 0 means no rank association, and negative scores indicate an inverse association. The two assays were evaluated separately.",
    },
    hits: {
        title: "Bright hits in 25 choices",
        note: "Mean number of bright records in a 25-record shortlist per test fold.",
        scale: 5,
        precision: 3,
        explanation: "A bright hit is in the top 10% of its fold by measured fluorescence, rounded up to a whole record. Ties at the brightness and selection cutoffs share credit. Each fold counts equally. The random baseline is an expected value.",
    },
};

const assayInput = document.querySelector("#assay");
const metricInput = document.querySelector("#metric");
const modelResults = document.querySelector("#model-results");

function modelRow(method, metricKey, metric) {
    const row = document.createElement("li");
    row.className = "benchmark-row";
    if (method.style) row.classList.add("benchmark-row--" + method.style);

    const label = document.createElement("span");
    label.className = "benchmark-label";
    label.textContent = method.name;
    const value = document.createElement("span");
    value.className = "benchmark-value";
    const score = method[metricKey];
    value.textContent = score?.toFixed(metric.precision) ?? "Not reported";
    row.append(label, " ", value);

    if (score !== undefined) {
        const track = document.createElement("span");
        track.className = "benchmark-track";
        track.setAttribute("aria-hidden", "true");
        const fill = document.createElement("span");
        fill.className = "benchmark-fill";
        fill.style.width = (100 * score / metric.scale) + "%";
        track.append(fill);
        row.append(track);
    }
    return row;
}

function renderBenchmark() {
    const assay = benchmarkAssays[assayInput.value];
    const metricKey = metricInput.value;
    const metric = benchmarkMetrics[metricKey];
    const methods = assay.methods.filter(method => metricKey !== "rank" || method.rank !== undefined);
    methods.sort((a, b) => (b[metricKey] ?? -Infinity) - (a[metricKey] ?? -Infinity));

    document.querySelector("#results-title").textContent = metric.title;
    document.querySelector("#metric-note").textContent = metric.note;
    document.querySelector("#cohort-label").textContent =
        assayInput.value + " · " + assay.records.toLocaleString("en") + " measured records · five held-out-position folds (seed 42)";
    document.querySelector("#benchmark-status").textContent =
        assayInput.value + " · " + metric.title + ". Results updated.";
    document.querySelector("#chart-scale").textContent = "Bars show 0 to " + metric.scale;
    document.querySelector("#method-note").textContent = metric.explanation;
    document.querySelector("#av-source").hidden = assayInput.value !== "avGFP";
    document.querySelector("#forest-source").hidden = assayInput.value !== "avGFP" || metricKey !== "hits";
    modelResults.replaceChildren(...methods.map(method => modelRow(method, metricKey, metric)));
}

assayInput.addEventListener("change", renderBenchmark);
metricInput.addEventListener("change", renderBenchmark);
renderBenchmark();
