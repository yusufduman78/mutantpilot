const { execFileSync, spawn } = require("node:child_process");
const { once } = require("node:events");
const { cp, mkdir, readFile, writeFile } = require("node:fs/promises");
const path = require("node:path");
const { createInterface } = require("node:readline");
const { pathToFileURL } = require("node:url");
const { chromium, expect, test } = require("@playwright/test");

const demo = path.resolve(__dirname, "../../demo");
const entry = pathToFileURL(path.join(demo, "index.html")).href;
const workspacePages = [
    "workspace.html", "explorer.html", "history.html", "index.html", "library.html", "benchmark.html", "disagreement.html",
];
const studyTitle = `Class <b>"A"</b> & 'B'`;

const scenarios = [
    { fold: "1", budget: "10", counts: [84, 840], shared: 0, hits: [0, 1], random: "1.02" },
    { fold: "2", budget: "25", counts: [88, 880], shared: 3, hits: [2, 3], random: "2.57" },
];

function csvPath(scenario, side) {
    const name = side === "A" ? "history-a-10-percent.csv" : "history-b-100-percent.csv";
    return path.join(demo, "scenarios", `fold-${scenario.fold}-budget-${scenario.budget}`, name);
}

async function openNewStudy(page) {
    await page.goto(entry);
    await page.getByRole("link", { name: "History study", exact: true }).click();
    await expect(page.getByRole("heading", { name: "Prepared scenarios" })).toBeVisible();
}

// Secondary controls live in collapsed <details>; open one before using what it holds.
async function openDetails(page, selector) {
    const details = page.locator(selector);
    if (!(await details.evaluate(node => node.open))) await details.locator(":scope > summary").click();
}

async function uploadHistory(page, side, file) {
    await page.getByLabel(`Upload CSV for History ${side}`).setInputFiles(file);
}

function historyPanel(page, side) {
    return page.locator("#histories > section").filter({
        has: page.getByRole("heading", { name: `History ${side}`, exact: true }),
    });
}

async function assertSealedComparison(page, scenario) {
    const budget = Number(scenario.budget);
    for (const [index, side] of ["A", "B"].entries()) {
        const panel = historyPanel(page, side);
        await expect(panel.getByRole("status")).toContainText(`${scenario.counts[index]} past measurements`);
        await expect(panel.locator("li")).toHaveCount(budget);
        await expect(panel.getByText(/ · measured /)).toHaveCount(0);
        await expect(panel.getByText("Shared", { exact: true })).toHaveCount(scenario.shared);
        await expect(panel.getByText(`Only in ${side}`, { exact: true })).toHaveCount(budget - scenario.shared);
    }
    await expect(page.locator("#overlap")).toContainText(`${scenario.shared} of ${budget} choices appear in both lists`);
    await expect(page.locator("#outcome")).toHaveText("Test measurements are hidden.");
    await expect(page.getByRole("button", { name: "Reveal measurements" })).toBeEnabled();
}

async function assertRevealedComparison(page, scenario) {
    for (const [index, side] of ["A", "B"].entries()) {
        const panel = historyPanel(page, side);
        await expect(panel.getByText(/ · measured /)).toHaveCount(Number(scenario.budget));
        await expect(page.locator("#outcome")).toContainText(
            `History ${side} recovered ${scenario.hits[index].toFixed(2)} bright hits.`,
        );
    }
    await expect(page.locator("#outcome")).toContainText(`Random selection would average ${scenario.random}`);
    await expect(page.getByRole("button", { name: "Reveal measurements" })).toBeDisabled();
}

for (const scenario of scenarios) {
    test(`fold ${scenario.fold} at budget ${scenario.budget} matches its CSV files and preset`, async ({ page }) => {
        await openNewStudy(page);
        await page.getByLabel("Scenario", { exact: true }).selectOption(
            `fold-${scenario.fold}-budget-${scenario.budget}`,
        );
        await page.getByRole("button", { name: "Load scenario" }).click();
        await expect(page.getByLabel("Test fold")).toHaveValue(scenario.fold);
        await expect(page.getByLabel("Selection budget")).toHaveValue(scenario.budget);
        await assertSealedComparison(page, scenario);
        const sealedLists = await page.locator("#histories ol").allTextContents();
        await page.getByRole("button", { name: "Reveal measurements" }).click();
        await assertRevealedComparison(page, scenario);

        await page.reload();
        await openDetails(page, "#own-csv");
        await page.getByLabel("Test fold").selectOption(scenario.fold);
        await page.getByLabel("Selection budget").selectOption(scenario.budget);
        await uploadHistory(page, "A", csvPath(scenario, "A"));
        await uploadHistory(page, "B", csvPath(scenario, "B"));
        await assertSealedComparison(page, scenario);
        await expect(page.locator("#histories ol")).toHaveText(sealedLists);
        await page.getByRole("button", { name: "Reveal measurements" }).click();
        await assertRevealedComparison(page, scenario);
    });
}

test("invalid historical inputs clear stale results and allow a valid retry", async ({ page }) => {
    await openNewStudy(page);
    await page.getByRole("button", { name: "Load scenario" }).click();
    await assertSealedComparison(page, scenarios[0]);

    await openDetails(page, "#own-csv");
    await page.getByLabel("Test fold").selectOption("2");
    await expect(page.locator("#histories li")).toHaveCount(0);
    await expect(page.getByRole("button", { name: "Reveal measurements" })).toBeDisabled();
    await uploadHistory(page, "A", csvPath(scenarios[0], "A"));
    await expect(historyPanel(page, "A").getByRole("status")).toContainText("held-out test record");
    await uploadHistory(page, "A", {
        name: "malformed.csv",
        mimeType: "text/csv",
        buffer: Buffer.from("unexpected_header\n"),
    });
    await expect(historyPanel(page, "A").getByRole("status")).toContainText("Include the variant,measured header");
    await expect(page.locator("#histories li")).toHaveCount(0);
    await expect(page.getByRole("button", { name: "Reveal measurements" })).toBeDisabled();

    await page.getByLabel("Selection budget").selectOption("25");
    await uploadHistory(page, "A", csvPath(scenarios[1], "A"));
    await uploadHistory(page, "B", csvPath(scenarios[1], "B"));
    await assertSealedComparison(page, scenarios[1]);
});

async function saveStudy(page, destination) {
    const saved = page.waitForEvent("download");
    await openDetails(page, "#study-menu");
    await page.getByRole("button", { name: "Save study" }).click();
    await (await saved).saveAs(destination);
    return JSON.parse(await readFile(destination, "utf8"));
}

async function openStudy(page, source) {
    const chooser = page.waitForEvent("filechooser");
    await openDetails(page, "#study-menu");
    await page.getByRole("button", { name: "Open study" }).click();
    await (await chooser).setFiles(source);
}

async function inFreshBrowser(check) {
    const browser = await chromium.launch();
    try {
        await check(await browser.newPage({ offline: true }));
    } finally {
        await browser.close();
    }
}

test("v1 sealed and revealed studies reopen after Chromium restarts", async ({}, testInfo) => {
    const sealedPath = testInfo.outputPath("sealed.json");
    const revealedPath = testInfo.outputPath("revealed.json");
    let ids;
    let hits;

    await inFreshBrowser(async page => {
        await page.goto(entry);
        await page.getByLabel("Test fold").selectOption("2");
        await page.getByRole("button", { name: /Build shortlist/ }).click();
        ids = await page.locator("#shortlist-body .variant-id").allTextContents();
        expect(ids.length).toBe(25);
        const sealed = await saveStudy(page, sealedPath);
        expect(sealed.version).toBe(1);
        expect(sealed.result).toBeNull();

        await page.getByRole("button", { name: "Reveal measurements" }).click();
        hits = await page.locator("#hit-value").innerText();
        const revealed = await saveStudy(page, revealedPath);
        expect(revealed.result).not.toBeNull();
        expect(revealed.shortlist).toEqual(sealed.shortlist);
    });

    await inFreshBrowser(async page => {
        await page.goto(entry);
        await openStudy(page, sealedPath);
        await expect(page.locator("#study-status")).toHaveText("Opened the sealed study.");
        await expect(page.getByLabel("Test fold")).toHaveValue("2");
        await expect(page.locator("#shortlist-body .variant-id")).toHaveText(ids);
        await expect(page.locator("#shortlist-body .observed-value")).toHaveCount(0);
        await expect(page.locator("#reveal-summary")).toBeHidden();

        await openStudy(page, revealedPath);
        await expect(page.locator("#study-status")).toHaveText("Opened the saved study and result.");
        await expect(page.locator("#shortlist-body .variant-id")).toHaveText(ids);
        await expect(page.locator("#shortlist-body .observed-value")).toHaveCount(25);
        await expect(page.locator("#hit-value")).toHaveText(hits);
    });
});

async function tabTo(page, target) {
    for (let step = 0; step < 30; step++) {
        await page.keyboard.press("Tab");
        if (await target.evaluate(element => element === document.activeElement)) {
            return;
        }
    }
    throw new Error(`Keyboard focus did not reach ${target}`);
}

async function activateByKeyboard(page, target) {
    await tabTo(page, target);
    await page.keyboard.press("Enter");
}

test("the prepared study is keyboard operable", async ({ page }) => {
    await page.goto(entry);
    await activateByKeyboard(page, page.getByRole("link", { name: "History study", exact: true }));
    await expect(page.getByRole("heading", { name: "Prepared scenarios" })).toBeVisible();
    await activateByKeyboard(page, page.getByRole("button", { name: "Load scenario" }));
    await assertSealedComparison(page, scenarios[0]);
    await activateByKeyboard(page, page.getByRole("button", { name: "Reveal measurements" }));
    await assertRevealedComparison(page, scenarios[0]);
});

function trackNetworkRequests(page) {
    const requests = [];
    page.on("request", request => {
        if (/^https?:/.test(request.url())) requests.push(request.url());
    });
    return requests;
}

test("the workspace header is consistent and marks only the current page", async ({ page }) => {
    const requests = trackNetworkRequests(page);
    let expectedLinks;
    for (const file of workspacePages) {
        await page.goto(pathToFileURL(path.join(demo, file)).href);
        const header = page.getByRole("banner");
        await expect(header.locator(".wordmark")).toHaveAttribute("href", "workspace.html");
        const nav = header.getByRole("navigation", { name: "Workspace" });
        await expect(nav.locator('[aria-current="page"]')).toHaveAttribute("href", file);
        await expect(nav.getByRole("link", { name: "Model benchmarks" })).toHaveAttribute("href", "benchmark.html");
        const links = await nav.getByRole("link").evaluateAll(items =>
            items.map(item => [item.getAttribute("href"), item.textContent]));
        expectedLinks ??= links;
        expect(links).toEqual(expectedLinks);
        expect(links.map(([href]) => href)).toEqual(expect.arrayContaining([...workspacePages, "index.html#benchmark-title"]));
    }
    expect(requests).toEqual([]);
});

test("archived disagreements work offline and reset record selection on comparison changes", async ({ page }) => {
    const errors = [];
    page.on("request", request => {
        if (/^https?:/.test(request.url())) errors.push(request.url());
    });
    page.on("pageerror", error => errors.push(error.message));
    await page.addInitScript(() => {
        for (const key of ["localStorage", "sessionStorage", "indexedDB"]) {
            Object.defineProperty(window, key, { get() { throw new Error("Unexpected access to " + key); } });
        }
    });
    await page.goto(pathToFileURL(path.join(demo, "workspace.html")).href);
    await activateByKeyboard(page, page.getByRole("link", { name: "Compare predictions" }));
    await expect(page.locator("#summary strong")).toHaveText(["589", "494", "0.2228", "0.0512", "3.110", "2.800"]);
    await expect(page.locator("#summary")).toContainText("1 tied");
    await page.getByRole("button", { name: "Compare fold 2 shortlists" }).click();
    await expect(page.locator("#variants tr")).toHaveCount(48);
    await page.locator("#variants button").first().press("Enter");
    await expect(page.locator("#detail tbody tr")).toHaveCount(5);
    await expect(page.locator("#plot circle.selected")).toHaveCount(2);
    await page.getByLabel("Method B", { exact: true }).selectOption("ridge");
    await expect(page.locator("#plot")).toContainText("Predicted fluorescence");
    await expect(page.locator("#detail tbody")).toHaveCount(0);
    await expect(page.locator("#variants tr")).toHaveCount(204);
    await page.getByRole("button", { name: "Largest rank disagreements" }).click();
    await page.locator("#plot circle").last().click();
    await expect(page.locator("#detail tbody tr")).toHaveCount(5);
    await page.getByLabel("Test fold").selectOption("3");
    await expect(page.locator("#detail tbody")).toHaveCount(0);
    await expect(page.locator("#variants tr")).toHaveCount(216);
    await expect(page.getByRole("button", { name: "All records" })).toHaveAttribute("aria-pressed", "true");
    expect(errors).toEqual([]);
});

test("model benchmarks work offline with the keyboard on both assays", async ({ page }) => {
    const network = trackNetworkRequests(page);
    await page.goto(pathToFileURL(path.join(demo, "workspace.html")).href);
    const review = page.getByRole("region", { name: "Review the results" });
    await activateByKeyboard(page, review.getByRole("link", { name: /model benchmarks/i }));
    const rows = page.locator("#model-results li");
    await expect(rows).toHaveText([
        "Random forest 0.3174", "RidgeCV 0.2888", "Gradient boosting 0.2829",
        "Pair mean + ESM-1v 0.2392", "Amino-acid pair mean 0.2228", "Published ESM-1v 0.0512",
    ]);
    const assay = page.getByLabel("Fluorescence assay");
    const metric = page.getByLabel("What to measure");
    await activateByKeyboard(page, page.getByRole("link", { name: "Skip to benchmarks" }));
    await page.keyboard.press("Tab");
    await expect(assay).toBeFocused();
    await page.keyboard.press("Tab");
    await expect(metric).toBeFocused();
    await metric.selectOption("hits");
    await expect(rows).toHaveText([
        "Random forest 4.000", "Amino-acid pair mean 3.110", "Pair mean + ESM-1v 3.000",
        "Published ESM-1v 2.800", "Random choice (expected) 2.560", "RidgeCV Not reported", "Gradient boosting Not reported",
    ]);
    await page.keyboard.press("Shift+Tab");
    await expect(assay).toBeFocused();
    await assay.selectOption("cgreGFP");
    await expect(rows).toHaveText([
        "Amino-acid pair mean 3.800", "Pair mean + ESM-1v 3.800", "Published ESM-1v 3.200", "Random choice (expected) 2.566",
    ]);
    await page.keyboard.press("Tab");
    await expect(metric).toBeFocused();
    await metric.selectOption("rank");
    await expect(rows).toHaveText(["Pair mean + ESM-1v 0.4010", "Amino-acid pair mean 0.3969", "Published ESM-1v 0.0012"]);
    expect(network).toEqual([]);
});

test("metric direction conflicts render offline for both assays", async ({ page }) => {
    const network = trackNetworkRequests(page);
    const errors = [];
    page.on("pageerror", error => errors.push(error.message));
    await page.goto(pathToFileURL(path.join(demo, "benchmark.html")).href);
    await openDetails(page, "#conflict-details");

    const section = page.getByRole("region", { name: "Do the two metrics agree?" });
    await expect(section.getByText(/a positive change means Pair mean \+ ESM-1v scored higher/)).toBeVisible();
    // The method line must keep the two metrics apart: Spearman is weighted over the whole fold,
    // the budget of 25 belongs to the hit count, which is averaged equally over folds.
    await expect(section.getByText(
        /Spearman covers each whole held-out fold and is weighted by the number of test records in it/))
        .toBeVisible();
    await expect(section.getByText(
        /Bright hits count a shortlist of 25 selections per fold, averaged equally over the folds/))
        .toBeVisible();
    await expect(page.locator("#conflict-failure")).toBeHidden();

    const expected = {
        avGFP: { records: "1,084", counts: ["11", "1", "18", "0"], shares: ["37%", "3%", "60%"], marginals: [29, 11] },
        cgreGFP: { records: "1,169", counts: ["17", "3", "10", "0"], shares: ["57%", "10%", "33%"], marginals: [22, 22] },
    };
    const labels = ["Both metrics improve", "Both metrics decline", "Opposite directions", "At least one metric unchanged"];
    const widths = {};
    for (const [assay, panel] of Object.entries(expected)) {
        const view = page.getByRole("region", { name: new RegExp("^" + assay + " ") });
        await expect(view.getByRole("heading", { level: 3 }))
            .toHaveText(`${assay} \u00b7 ${panel.records} measured records`);
        // The bars are decorative; the table carries the same counts for assistive technology.
        const table = view.getByRole("table");
        await expect(table).toHaveAccessibleName(
            `${assay} \u00b7 how the two metrics moved together across 30 repeated splits`);
        for (const [index, label] of labels.entries()) {
            const row = table.getByRole("row").filter({ has: page.getByRole("rowheader", { name: label, exact: true }) });
            await expect(row.getByRole("cell").first()).toHaveText(panel.counts[index]);
            if (panel.shares[index]) await expect(row.getByRole("cell").last()).toHaveText(panel.shares[index]);
        }
        const total = table.getByRole("row").filter({
            has: page.getByRole("rowheader", { name: "All repeated splits", exact: true }),
        });
        await expect(total.getByRole("cell").first()).toHaveText("30");
        const counted = await view.locator(".conflict-bar-value").allTextContents();
        expect(counted).toEqual(panel.counts.map(count => `${count} / 30`));
        expect(counted.reduce((sum, value) => sum + Number(value.split(" / ")[0]), 0)).toBe(30);
        // Every bar is measured against all 30 repeats, so equal counts draw equally in both panels.
        widths[assay] = await view.locator(".conflict-bar-fill").evaluateAll(
            fills => fills.map(fill => fill.style.width));
        expect(widths[assay]).toEqual(panel.counts.map(
            count => `${Math.round((1000 * Number(count)) / 30) / 10}%`));
        const [rank, hits] = panel.marginals;
        await expect(view.getByText(
            `Counted one metric at a time, Spearman improved in ${rank} of 30 splits and bright hits in ${hits} of 30.`,
            { exact: false })).toBeVisible();
    }

    // The original split stays out of the repeat counts and can tie on one metric.
    const avGFP = page.getByRole("region", { name: /^avGFP / });
    await expect(avGFP.getByText("Original split (seed 42)")).toBeVisible();
    await expect(avGFP.getByText(/Spearman \+0\.0164 \u00b7 bright hits \u22120\.110\./)).toBeVisible();
    await expect(page.getByRole("region", { name: /^cgreGFP / })
        .getByText(/bright hits 0\.000\. One metric is unchanged in this split/)).toBeVisible();
    // 18 of 30 and 17 of 30 must not both fill their track: the two panels share one scale.
    expect(widths.avGFP[2]).not.toBe(widths.cgreGFP[0]);
    // Equal counts draw equally across panels, which a per-panel maximum would not give.
    expect(widths.avGFP[3]).toBe(widths.cgreGFP[3]);
    await expect(section.getByText(/Repeats reuse the same measured records/)).toBeVisible();
    await expect(section.getByRole("link", { name: "Metric direction research note" }))
        .toHaveAttribute("href", "../docs/research/2026-12-13-metric-direction-conflicts.md");

    // The chart above keeps working, and a broken bundle leaves it alone.
    await expect(page.locator("#model-results li").first()).toHaveText("Random forest 0.3174");
    await page.evaluate(() => {
        window.METRIC_CONFLICT_DATA.assays.avGFP.repeats.pop();
        document.getElementById("metric-conflict").replaceChildren();
    });
    await page.addScriptTag({ path: path.join(demo, "metric-conflict-ui.js") });
    await expect(page.locator("#conflict-failure")).toHaveText(/Missing repeat ID 129 for avGFP/);
    await expect(page.locator(".conflict-panel")).toHaveCount(0);
    await expect(page.locator("#model-results li").first()).toHaveText("Random forest 0.3174");

    expect(network).toEqual([]);
    expect(errors).toEqual([]);
});

test("the offline explorer filters, resets and switches assays", async ({ page }) => {
    const external = [];
    page.on("request", request => {
        if (!request.url().startsWith("file:")) external.push(request.url());
    });
    await page.goto(new URL("workspace.html", entry).href);
    await activateByKeyboard(page, page.getByRole("link", { name: "Open dataset explorer" }));
    await expect(page.locator('nav [aria-current="page"]')).toHaveText("Dataset explorer");
    await expect(page.locator(".explorer-overview dd")).toHaveText(["1,084", "233", "1,084 / 1,084"]);

    const search = page.getByRole("searchbox");
    const fold = page.getByLabel("Original test fold", { exact: true });
    await activateByKeyboard(page, page.getByRole("link", { name: "Skip to dataset explorer" }));
    await page.keyboard.press("Tab");
    await expect(page.getByLabel("Assay", { exact: true })).toBeFocused();
    await tabTo(page, search);
    await page.keyboard.type("k3q");
    await page.keyboard.press("Tab");
    await expect(fold).toBeFocused();
    await fold.selectOption("3");
    await expect(fold).toHaveValue("3");
    await expect(page.locator("#records th")).toHaveText(["K3Q"]);
    await activateByKeyboard(page, page.locator("#distribution-details summary"));
    await expect(page.getByRole("table", { name: "Score distribution" })).toBeVisible();
    const counts = await page.locator("#distribution-rows td").allTextContents();
    expect(counts).toHaveLength(12);
    expect(counts.reduce((sum, value) => sum + Number(value), 0)).toBe(1);
    await expect(page.locator(".distribution-row > span:last-child")).toHaveText(counts);

    await search.fill("no match");
    await expect(page.locator("#no-records")).toContainText("clear the filters");
    await expect(page.locator("#distribution-details")).toBeHidden();
    await activateByKeyboard(page, page.getByRole("button", { name: "Clear filters" }));
    await expect(page.locator("#record-status")).toContainText("of 1,084 measurements. Page 1");
    await fold.selectOption("1");
    await search.fill("1");
    await page.getByRole("button", { name: "Next" }).click();
    await expect(page.locator("#record-status")).toContainText("Page 2");
    await page.locator("#assay").selectOption("cgreGFP");
    await expect(page.locator(".explorer-overview dd")).toHaveText(["1,169", "234", "1,169 / 1,169"]);
    await expect(page.locator("#avgfp")).toBeHidden();
    await expect(page.locator("#cgregfp-folds tr")).toHaveCount(5);
    await page.locator("#assay").selectOption("avGFP");
    await expect(search).toHaveValue("");
    await expect(fold).toHaveValue("");
    await expect(page.locator("#record-status")).toContainText("of 1,084 measurements. Page 1");
    expect(external).toEqual([]);
});

test("the explorer labels source evidence for both assays and reaches it by keyboard", async ({ page }) => {
    const external = [];
    page.on("request", request => {
        if (!request.url().startsWith("file:")) external.push(request.url());
    });
    await page.goto(new URL("explorer.html", entry).href);
    await openDetails(page, "#source-evidence");
    const details = page.locator("#source-details");
    const statuses = page.locator("#coverage-rows .check-status");
    await expect(page.locator("#coverage-warning")).toBeHidden();
    await expect(details).toContainText("Sarkisyan, K. S., et al.");
    await expect(details).toContainText("ProteinGym v0.1, revision 4a4a77b");
    await expect(details).toContainText("1,084 measurements at 233 positions");
    await expect(details).toContainText("51,714");
    await expect(details).toContainText("50,630 · Rows with multiple substitutions");
    await expect(details).toContainText("Variant rows.");
    await expect(statuses).toHaveText([
        ...Array(5).fill("Locally verified"), ...Array(3).fill("Documented upstream"), ...Array(2).fill("Unavailable"),
    ]);
    await expect(page.getByRole("rowheader", { name: "Retained records match the documented total" })
        .locator("xpath=..")).toContainText("1,084 counted, 1,084 documented.");

    const assay = page.getByLabel("Assay", { exact: true });
    await assay.focus();
    await assay.selectOption("cgreGFP");
    await expect(details).toContainText("Somermeyer, L. G., et al.");
    await expect(details).toContainText("1,169 measurements at 234 positions");
    await expect(details).toContainText("Fold summaries only.");
    await expect(details.locator("div").filter({ hasText: "Source rows" })).toContainText("Not documented");
    await expect(details.locator("div").filter({ hasText: "Exclusions" }))
        .toContainText("A missing count does not mean that no records were excluded.");
    await expect(details).not.toContainText(/Exclusions\s*0\b/);
    await expect(statuses).toHaveText([
        "Locally verified", "Locally verified", ...Array(3).fill("Documented upstream"), "Unavailable", "Unavailable",
    ]);
    await expect(page.locator("#coverage-rows tr").first()).toContainText("1,169 counted, 1,169 documented.");
    const evidence = page.locator("#coverage-rows a").first();
    await tabTo(page, evidence);
    await expect(evidence).toHaveText("cgreGFP source audit");
    expect(external).toEqual([]);
});

test("the explorer warns about mismatched or missing source metadata and stays usable", async ({ page }, testInfo) => {
    const copy = testInfo.outputPath("demo");
    await cp(demo, copy, { recursive: true });
    const sourcesFile = path.join(copy, "explorer-sources.js");
    const bundle = await readFile(sourcesFile, "utf8");
    const sources = JSON.parse(bundle.slice(bundle.indexOf("{"), bundle.lastIndexOf("}") + 1));
    sources.assays.avGFP.documented.records = 1085;
    delete sources.assays.avGFP.documented.exclusions;
    // Relabelling fold 1 as fold 0 keeps the 1,169 / 234 totals, so only the per-fold check can catch it.
    sources.assays.cgreGFP.folds[0].fold = 0;
    await writeFile(sourcesFile, "window.GFP_SOURCES = " + JSON.stringify(sources) + ";\n");
    const dataFile = path.join(copy, "data.js");
    const archive = await readFile(dataFile, "utf8");
    expect(archive.split('"measured": 4.11357579525,')).toHaveLength(2);
    await writeFile(dataFile, archive.replace('"measured": 4.11357579525,', '"measured": 4.2,'));
    await page.goto(pathToFileURL(path.join(copy, "explorer.html")).href);
    // The warning must show while Source evidence is still collapsed.
    await expect(page.locator("#coverage-warning")).toBeVisible();
    await openDetails(page, "#source-evidence");

    const warning = page.locator("#coverage-warning");
    await expect(warning).toBeVisible();
    await expect(warning).toHaveText("avGFP coverage needs attention. Bundled data hold 1,084 records; the documentation "
        + "states 1,085. Loaded rows span 1.298941 to 4.200000, median 3.649322; the documentation states 1.298941 "
        + "to 4.113576, median 3.649322. The rest of the explorer still works.");
    await expect(page.getByRole("alert").filter({ hasText: "needs attention" })).toHaveCount(1);
    await expect(page.locator("#coverage-rows .check-status").first()).toHaveText("Does not match");
    await expect(page.getByRole("rowheader", { name: "Measured score range matches the documented range" })
        .locator("xpath=..").locator(".check-status")).toHaveText("Does not match");
    await expect(page.locator("#source-details div").filter({ hasText: "Exclusions" })).toContainText("Not documented.");
    await page.getByRole("searchbox").fill("K3Q");
    await expect(page.locator("#records th")).toHaveText(["K3Q"]);

    await page.getByLabel("Assay", { exact: true }).selectOption("cgreGFP");
    await expect(page.locator("#fold-error")).toBeVisible();
    await expect(page.locator("#fold-table")).toBeHidden();
    await expect(page.locator(".explorer-overview dd")).toHaveText(["Unavailable", "Unavailable", "1,169 / 1,169"]);
    await expect(page.locator("#coverage-rows .check-status")).toHaveText([
        "Unavailable", "Unavailable", ...Array(3).fill("Documented upstream"), "Unavailable", "Unavailable",
    ]);
    await expect(warning).toBeHidden();

    await writeFile(sourcesFile, "");
    await page.reload();
    await expect(warning).toContainText("Source evidence for this assay is unavailable.");
    await expect(page.locator("#source-details")).toContainText("Not documented");
    await expect(page.locator("#records tr")).toHaveCount(20);
    await expect(page.locator(".explorer-overview dd")).toHaveText(["1,084", "233", "1,084 / 1,084"]);
});

test("viewing archived measurements leaves a classroom study sealed", async ({ page }) => {
    await openNewStudy(page);
    await page.getByRole("button", { name: "Load scenario" }).click();
    await assertSealedComparison(page, scenarios[0]);
    await page.getByRole("link", { name: "Dataset explorer", exact: true }).click();
    await expect(page.locator("#records tr")).toHaveCount(20);
    await page.getByRole("link", { name: "History study", exact: true }).click();
    await assertSealedComparison(page, scenarios[0]);
});

async function exportReport(page, testInfo, state) {
    const saved = page.waitForEvent("download");
    if (await page.locator("#study-menu").count()) await openDetails(page, "#study-menu");
    await page.getByRole("button", { name: "Export HTML report" }).click();
    const download = await saved;
    const filename = download.suggestedFilename();
    expect(filename.endsWith(`-${state}-report.html`)).toBe(true);
    const file = testInfo.outputPath(filename);
    await download.saveAs(file);
    return file;
}

for (const scenario of scenarios) {
    test(`fold ${scenario.fold} exports sealed and revealed offline HTML reports`, async ({ page }, testInfo) => {
        await page.goto(new URL("workspace.html", entry).href);
        await page.getByRole("link", { name: `Open fold ${scenario.fold} study` }).click();
        await assertSealedComparison(page, scenario);
        await page.getByLabel("Study title").fill(studyTitle);
        const sealed = await readFile(await exportReport(page, testInfo, "sealed"), "utf8");
        const escaped = "Class &lt;b&gt;&quot;A&quot;&lt;/b&gt; &amp; &#39;B&#39;";
        expect(sealed).toContain(`<title>${escaped}</title>`);
        expect(sealed).toContain(`<h1>${escaped}</h1>`);
        expect(sealed).not.toContain(studyTitle);
        expect(sealed).toContain("<dd>Sealed</dd>");
        expect(sealed).not.toMatch(/Measured fluorescence|Bright credit|brightWeight|Observed bright hits|hit rate/i);
        expect(sealed).not.toContain("Expected bright hits for random selection");
        const measurements = await page.evaluate(fold => {
            const heldOut = window.AVGFP_DEMO.folds.find(item => item.id === fold);
            return heldOut.rows.map(row => String(row.measured));
        }, Number(scenario.fold));
        expect(measurements.filter(score => sealed.includes(score))).toEqual([]);
        await assertSealedComparison(page, scenario);
        await page.getByRole("button", { name: "Reveal measurements" }).click();
        await assertRevealedComparison(page, scenario);
        const revealed = await exportReport(page, testInfo, "revealed");

        await inFreshBrowser(async report => {
            const requests = trackNetworkRequests(report);
            await report.goto(pathToFileURL(revealed).href);
            await expect(report).toHaveTitle(studyTitle);
            await expect(report.getByRole("heading", { level: 1 })).toHaveText(studyTitle);
            await expect(report.getByText("Revealed", { exact: true })).toBeVisible();
            const budget = Number(scenario.budget);
            await expect(report.getByText(`Overlap: ${scenario.shared} of ${budget} shared selections.`)).toBeVisible();
            for (const [index, side] of ["A", "B"].entries()) {
                const section = report.locator("section").filter({
                    has: report.getByRole("heading", { name: `History ${side}` }),
                });
                const hits = scenario.hits[index];
                await expect(section).toContainText(
                    `Observed bright hits: ${hits.toFixed(2)} of ${budget} (${(100 * hits / budget).toFixed(2)}% hit rate). ` +
                    `Expected bright hits for random selection: ${scenario.random}.`,
                );
                await expect(section.locator("tbody tr")).toHaveCount(budget);
                await expect(section.getByText("Shared", { exact: true })).toHaveCount(scenario.shared);
                await expect(section.getByRole("columnheader", { name: "Measured fluorescence" })).toBeVisible();
            }
            expect(requests).toEqual([]);
        });
    });
}

const launcherTest = test.extend({
    origin: async ({}, use) => {
        const python = process.env.PYTHON || (process.platform === "win32" ? "python" : "python3");
        const launcher = path.resolve(demo, "../scripts/launch_workspace.py");
        const server = spawn(python, [launcher, "--port", "0"], { windowsHide: true });
        let log = "";
        server.stderr.setEncoding("utf8").on("data", chunk => { log += chunk; });
        const lines = createInterface({ input: server.stdout });
        try {
            await once(server, "spawn");
            for await (const line of lines) {
                const match = line.match(/^Open (http:\/\/127\.0\.0\.1:\d+)\//);
                if (match) {
                    await use(match[1]);
                    return;
                }
            }
            throw new Error(`Launcher exited before printing its loopback URL. ${log}`);
        } finally {
            lines.close();
            server.kill();
        }
    },
});

async function allowOnlyLauncher(context, origin, errors) {
    await context.route("**/*", route => {
        const url = route.request().url();
        if (new URL(url).origin === origin) return route.continue();
        errors.push(url);
        return route.abort();
    });
    context.on("console", message => {
        if (message.type() === "error") errors.push(message.text());
    });
    context.on("weberror", error => errors.push(error.error().message));
    context.on("response", response => {
        if (response.status() >= 400) errors.push(`${response.status()} ${response.url()}`);
    });
    await context.setOffline(false);
}

launcherTest("the loopback launcher serves all seven views through the workspace header", async ({ page, origin }) => {
    const errors = [];
    await allowOnlyLauncher(page.context(), origin, errors);
    await page.goto(origin + "/");
    const nav = page.getByRole("navigation", { name: "Workspace" });
    const home = origin + "/demo/workspace.html";
    await expect(page).toHaveURL(home);
    for (const file of [...workspacePages.slice(1), "workspace.html"]) {
        await nav.locator(`a[href="${file}"]`).click();
        await expect(page).toHaveURL(origin + "/demo/" + file);
        await expect(nav.locator('[aria-current="page"]')).toHaveAttribute("href", file);
        await expect(page.getByRole("heading", { level: 1 })).toBeVisible();
    }
    await nav.getByRole("link", { name: "Reference benchmark" }).click();
    await expect(page).toHaveURL(origin + "/demo/index.html#benchmark-title");
    await expect(page.locator("#benchmark-title")).toBeInViewport();
    expect(errors).toEqual([]);
});

launcherTest("stale tabs keep the newer named study and can save a copy", async ({ page, origin }) => {
    const errors = [];
    const context = page.context();
    await allowOnlyLauncher(context, origin, errors);
    await page.goto(origin + "/");
    await page.getByRole("link", { name: "Open fold 2 study" }).click();
    await page.getByLabel("Study title").fill("Shared study");
    await page.getByRole("button", { name: "Save named study" }).click();
    await expect(page.locator(".library-save [role=status]")).toContainText("Shared study");

    const newer = await context.newPage();
    await newer.goto(origin + "/demo/library.html");
    await newer.getByRole("button", { name: "Reopen" }).click();
    await newer.getByRole("button", { name: "Reveal measurements" }).click();
    await newer.getByRole("button", { name: "Save named study" }).click();
    await expect(newer.locator(".library-save [role=status]")).toContainText("Shared study");

    await page.getByRole("button", { name: "Save named study" }).click();
    await expect(page.locator(".library-save [role=status]")).toContainText("This study changed since it was opened.");
    await expect(page.locator("#outcome")).toHaveText("Test measurements are hidden.");
    await page.getByLabel("Study title").fill("Older draft");
    await page.getByRole("button", { name: "Save as copy" }).click();
    await expect(page.locator(".library-save [role=status]")).toContainText("Older draft");

    await page.getByRole("link", { name: "Saved studies", exact: true }).click();
    const card = name => page.getByRole("article").filter({ has: page.getByRole("heading", { name, exact: true }) });
    await expect(card("Shared study")).toContainText("Revealed");
    await expect(card("Older draft")).toContainText("Sealed");
    await expect(page.getByRole("article")).toHaveCount(2);
    expect(errors).toEqual([]);
});

launcherTest("named histories survive a Chromium restart and comparisons require two reveals", async ({ origin }, testInfo) => {
    const profile = testInfo.outputPath("profile");
    const errors = [];
    const scenario = scenarios[1];
    async function withProfile(check) {
        const context = await chromium.launchPersistentContext(profile, { offline: true, serviceWorkers: "block" });
        try {
            await allowOnlyLauncher(context, origin, errors);
            const page = context.pages()[0];
            await page.goto(origin + "/");
            await check(page);
        } finally {
            await context.close();
        }
    }

    let lists;
    await withProfile(async page => {
        await page.getByRole("link", { name: "Open fold 2 study" }).click();
        await assertSealedComparison(page, scenario);
        lists = await page.locator("#histories ol").allTextContents();
        await page.getByLabel("Study title").fill(studyTitle);
        await page.getByRole("button", { name: "Save named study" }).click();
        await expect(page.locator(".library-save [role=status]")).toContainText(studyTitle);
    });

    await withProfile(async page => {
        const library = page.getByRole("link", { name: "Saved studies", exact: true });
        const card = name => page.getByRole("article").filter({
            has: page.getByRole("heading", { name, exact: true }),
        });
        const original = card(studyTitle);
        const copy = card("Second run");
        const compare = async () => {
            await original.getByRole("checkbox").check();
            await copy.getByRole("checkbox").check();
            await page.getByRole("button", { name: "Compare two studies" }).click();
        };
        await library.click();
        await expect(original).toContainText("fold 2 · 25 selections · Sealed");
        await expect(original.locator("h3 > *")).toHaveCount(0);
        await original.getByRole("button", { name: "Save as copy" }).click();
        page.once("dialog", dialog => dialog.accept("Second run"));
        await card(studyTitle + " (copy)").getByRole("button", { name: "Rename" }).click();
        await expect(copy).toContainText("Sealed");

        await original.getByRole("button", { name: "Reopen" }).click();
        await expect(page.getByLabel("Study title")).toHaveValue(studyTitle);
        await expect(page.getByLabel("Test fold")).toHaveValue(scenario.fold);
        await expect(page.getByLabel("Selection budget")).toHaveValue(scenario.budget);
        await assertSealedComparison(page, scenario);
        await expect(page.locator("#histories ol")).toHaveText(lists);
        await page.getByRole("button", { name: "Reveal measurements" }).click();
        await assertRevealedComparison(page, scenario);
        await page.getByRole("button", { name: "Save named study" }).click();
        await library.click();
        await expect(original).toContainText("Revealed");
        await expect(copy).toContainText("Sealed");
        await compare();
        await expect(page.locator("#comparison-summary")).toHaveText(
            "Outcomes stay hidden until both studies are saved after reveal.",
        );
        await expect(page.locator("#comparison-results")).toBeEmpty();

        await copy.getByRole("button", { name: "Reopen" }).click();
        await assertSealedComparison(page, scenario);
        // Use the second CSV on both sides so the comparison must distinguish the two records.
        await uploadHistory(page, "A", csvPath(scenario, "B"));
        await expect(page.locator("#overlap")).toContainText("25 of 25");
        await page.getByRole("button", { name: "Reveal measurements" }).click();
        await page.getByRole("button", { name: "Save named study" }).click();
        await library.click();
        await compare();
        await expect(page.locator("#comparison-summary")).toHaveText("Same avGFP test fold 2 and budget of 25.");
        await expect(page.locator("#comparison-results li")).toHaveText([
            "Second run · History A 3.00 / History B 3.00 bright hits",
            `${studyTitle} · History A 2.00 / History B 3.00 bright hits`,
        ]);
        page.once("dialog", dialog => dialog.accept());
        await copy.getByRole("button", { name: "Remove" }).click();
        await expect(page.locator("#library-status")).toHaveText("Study removed.");
        await page.reload();
        await expect(page.getByRole("article")).toHaveCount(1);
        await expect(original).toContainText("Revealed");
    });
    expect(errors).toEqual([]);
});

test("an archived Python study can be generated and opened offline from the workspace", async ({ page }, testInfo) => {
    const python = process.env.MUTANTPILOT_RESEARCH_PYTHON;
    test.skip(!python, "Set MUTANTPILOT_RESEARCH_PYTHON to run the pinned model-fit smoke test.");
    test.setTimeout(60_000);
    const runner = path.resolve(demo, "../scripts/run_avgfp_study.py");
    const output = testInfo.outputPath("avgfp-study.html");
    await mkdir(path.dirname(output), { recursive: true });
    const args = [runner, "--fold", "1", "--budget", "25", "--output", output];
    expect(execFileSync(python, args, { encoding: "utf8", timeout: 45_000 })).toContain("Evaluated 244 held-out records");
    const html = await readFile(output, "utf8");
    expect(() => execFileSync(python, args, { encoding: "utf8", stdio: "pipe" })).toThrow(/already exists/);
    expect(await readFile(output, "utf8")).toBe(html);

    const requests = [];
    page.on("request", request => {
        if (/^https?:/.test(request.url())) requests.push(request.url());
    });
    await page.goto(pathToFileURL(path.join(demo, "workspace.html")).href);
    await openDetails(page, "#advanced");
    const picker = page.getByLabel("Choose an avGFP study report");
    await picker.setInputFiles(output);
    const frame = page.locator("#generated-report-host");
    await expect(frame.getByRole("heading", { name: "avGFP study, fold 1" })).toBeVisible();
    await expect(frame.getByText("840 records · 186 positions")).toBeVisible();
    await expect(frame.getByText("244 records · 47 positions")).toBeVisible();
    await expect(frame.getByRole("table", { name: "Random forest shortlist" }).locator("tbody tr")).toHaveCount(25);
    await expect(frame.getByText("3e7d61d3653fbabfdd02f639b59ee95a2d44961f51f4c9274a6c50d7575e98ef")).toBeVisible();
    const comparison = frame.getByRole("heading", { name: "Held-out model comparison" });
    await expect(comparison).toBeHidden();
    await frame.getByText("Reveal measurements and model comparison").click();
    await expect(comparison).toBeVisible();
    await expect(frame.getByRole("row", { name: /Random choice/ })).toContainText("2.561");
    await expect(frame.getByRole("table", { name: "Measurements for the shown shortlist" }).locator("tbody tr")).toHaveCount(25);
    await picker.setInputFiles({
        name: "wrong.html",
        mimeType: "text/html",
        buffer: Buffer.from("<h1>Different report format</h1>"),
    });
    await expect(page.locator("#generated-report-status")).toContainText("Choose an HTML report");
    await expect(comparison).toBeVisible();
    expect(requests).toEqual([]);
});

test("every view renders at 1280 px without horizontal overflow or console errors", async ({ page }, testInfo) => {
    const problems = [];
    page.on("pageerror", error => problems.push("page error " + error.message));
    page.on("console", message => {
        if (message.type() === "error") problems.push("console " + message.text());
    });
    page.on("request", request => {
        if (!request.url().startsWith("file:")) problems.push("request " + request.url());
    });
    await page.setViewportSize({ width: 1280, height: 900 });
    for (const file of workspacePages) {
        await page.goto(pathToFileURL(path.join(demo, file)).href);
        await expect(page.getByRole("heading", { level: 1 })).toBeVisible();
        expect(await page.evaluate(() => document.documentElement.scrollWidth), file).toBeLessThanOrEqual(1280);
        // Folded sections must fit too once they are opened.
        for (const summary of await page.locator("details > summary").all()) {
            if (await summary.isVisible()) await summary.click();
        }
        expect(await page.evaluate(() => document.documentElement.scrollWidth), file + " expanded").toBeLessThanOrEqual(1280);
        await page.screenshot({ path: testInfo.outputPath(file.replace(".html", ".png")), fullPage: true });
    }
    expect(problems).toEqual([]);
});

test("a sealed workspace export verifies offline without rendering the submitted HTML", async ({ page }, testInfo) => {
    const requests = trackNetworkRequests(page);
    const home = new URL("workspace.html", entry).href;
    await page.goto(home);
    await page.getByRole("link", { name: "Open fold 1 study" }).click();
    await page.getByLabel("Study title").fill(studyTitle);
    const file = await exportReport(page, testInfo, "sealed");
    const event = page.waitForEvent("download");
    await page.getByRole("link", { name: "Download verification manifest" }).click();
    const download = await event;
    expect(download.suggestedFilename()).toMatch(/-sealed-report\.manifest\.json$/);
    const companion = testInfo.outputPath(download.suggestedFilename());
    await download.saveAs(companion);
    const html = await readFile(file, "utf8");
    const metadata = JSON.parse(await readFile(companion, "utf8"));
    expect(metadata.sha256).toEqual(require("node:crypto").createHash("sha256").update(html).digest("hex"));
    expect(Object.keys(metadata).sort()).toEqual(["bytes", "format", "sha256", "version"]);
    expect(html).toContain("archive-pair-mean-v1");

    await page.goto(home);
    await openDetails(page, "#check-report");
    const status = page.locator("#check-status");
    const report = page.locator("#check-html");
    const manifest = page.locator("#check-manifest");
    await report.setInputFiles(file);
    await expect(status).toContainText("unavailable");
    await manifest.setInputFiles(companion);
    await expect(status).toContainText("Match.");
    await expect(status).toContainText(metadata.sha256);
    await page.setViewportSize({ width: 360, height: 800 });
    const panel = page.locator("#check-report");
    expect(await panel.evaluate(node => node.scrollWidth <= node.clientWidth)).toBe(true);
    expect(await status.evaluate(node => node.scrollWidth <= node.clientWidth)).toBe(true);
    await report.setInputFiles({ name: "changed.html", mimeType: "text/html",
        buffer: Buffer.from(html.replace("Class", "class")) });
    await expect(status).toContainText("Mismatch");
    await report.setInputFiles({ name: "older.html", mimeType: "text/html",
        buffer: Buffer.from('<main id="unexpected-report"><img src="https://example.invalid/old"></main>') });
    await expect(page.locator("#unexpected-report")).toHaveCount(0);
    await expect(page.locator("#generated-report-host")).toBeHidden();
    await report.setInputFiles(file);
    await expect(status).toContainText("Match.");
    await manifest.setInputFiles({ name: "bad.json", mimeType: "application/json", buffer: Buffer.from("{}") });
    await expect(status).toContainText("Unsupported manifest");
    await manifest.setInputFiles([]);
    await expect(status).toContainText("Not verified");
    expect(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth)).toBe(true);
    expect(requests).toEqual([]);
});

test("replay report keeps its evidence summary in print and exposes the companion download", async ({ page }, testInfo) => {
    await page.goto(entry);
    const file = await exportReport(page, testInfo, "sealed");
    await expect(page.getByRole("link", { name: "Download verification manifest" })).toBeVisible();
    await page.goto(pathToFileURL(file).href);
    await page.emulateMedia({ media: "print" });
    await expect(page.locator(".evidence")).toHaveCSS("break-inside", "avoid");
    await expect(page.locator(".evidence")).toContainText("Integrity not checked at export");
    await expect(page.locator(".evidence")).toContainText("Random selection is an expectation");
    await expect(page.locator(".evidence")).toContainText("Unavailable");
    await expect(page.locator("script, iframe")).toHaveCount(0);
    await page.pdf({ path: testInfo.outputPath("workspace-print.pdf"), format: "A4" });
});
