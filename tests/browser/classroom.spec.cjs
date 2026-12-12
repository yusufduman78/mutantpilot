const { readFile } = require("node:fs/promises");
const path = require("node:path");
const { pathToFileURL } = require("node:url");
const { chromium, expect, test } = require("@playwright/test");

const demo = path.resolve(__dirname, "../../demo");
const entry = pathToFileURL(path.join(demo, "index.html")).href;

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
    await page.getByRole("button", { name: "Save study" }).click();
    await (await saved).saveAs(destination);
    return JSON.parse(await readFile(destination, "utf8"));
}

async function openStudy(page, source) {
    const chooser = page.waitForEvent("filechooser");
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

async function activateByKeyboard(page, target) {
    for (let step = 0; step < 30; step++) {
        await page.keyboard.press("Tab");
        if (await target.evaluate(element => element === document.activeElement)) {
            await page.keyboard.press("Enter");
            return;
        }
    }
    throw new Error(`Keyboard focus did not reach ${target}`);
}

test("the prepared study is keyboard operable at 390 px", async ({ page }) => {
    await page.setViewportSize({ width: 390, height: 844 });
    await page.goto(entry);
    await activateByKeyboard(page, page.getByRole("link", { name: "History study", exact: true }));
    await expect(page.getByRole("heading", { name: "Prepared scenarios" })).toBeVisible();
    await activateByKeyboard(page, page.getByRole("button", { name: "Load scenario" }));
    await assertSealedComparison(page, scenarios[0]);
    await activateByKeyboard(page, page.getByRole("button", { name: "Reveal measurements" }));
    await assertRevealedComparison(page, scenarios[0]);
    expect(await page.evaluate(() => document.documentElement.scrollWidth)).toBeLessThanOrEqual(390);
});

test("the workspace header is consistent and marks only the current page", async ({ page }) => {
    const pages = ["workspace.html", "history.html", "library.html", "index.html", "benchmark.html"];
    let expectedLinks;
    for (const file of pages) {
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
        expect(links.map(([href]) => href)).toEqual(expect.arrayContaining([...pages, "index.html#benchmark-title"]));
    }
});

test("model benchmarks work offline with the keyboard on both assays", async ({ page }) => {
    const network = [];
    page.on("request", request => {
        if (/^https?:/.test(request.url())) network.push(request.url());
    });
    await page.setViewportSize({ width: 390, height: 844 });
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
    await page.keyboard.press("ArrowDown");
    await expect(rows).toHaveText([
        "Random forest 4.000", "Amino-acid pair mean 3.110", "Pair mean + ESM-1v 3.000",
        "Published ESM-1v 2.800", "Random choice (expected) 2.560", "RidgeCV Not reported", "Gradient boosting Not reported",
    ]);
    expect(await page.evaluate(() => document.documentElement.scrollWidth)).toBeLessThanOrEqual(390);
    await page.keyboard.press("Shift+Tab");
    await page.keyboard.press("ArrowDown");
    await expect(rows).toHaveText([
        "Amino-acid pair mean 3.800", "Pair mean + ESM-1v 3.800", "Published ESM-1v 3.200", "Random choice (expected) 2.566",
    ]);
    await page.keyboard.press("Tab");
    await page.keyboard.press("ArrowUp");
    await expect(rows).toHaveText(["Pair mean + ESM-1v 0.4010", "Amino-acid pair mean 0.3969", "Published ESM-1v 0.0012"]);
    expect(network).toEqual([]);
});
