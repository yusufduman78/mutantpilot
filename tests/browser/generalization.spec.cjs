const { existsSync } = require("node:fs");
const path = require("node:path");
const { fileURLToPath, pathToFileURL } = require("node:url");
const { expect, test } = require("@playwright/test");

const demo = path.resolve(__dirname, "../../demo");
const benchmark = pathToFileURL(path.join(demo, "benchmark.html")).href;

function watch(page) {
    const problems = [];
    page.on("request", request => {
        if (!request.url().startsWith("file:")) problems.push("request " + request.url());
    });
    page.on("pageerror", error => problems.push("page error " + error.message));
    page.on("console", message => {
        if (message.type() === "error") problems.push("console " + message.text());
    });
    return problems;
}

async function cellTexts(row) {
    return (await row.locator("th, td").allInnerTexts()).map(text => text.trim());
}

test("the generalization section renders offline and is keyboard accessible", async ({ page }) => {
    const problems = watch(page);
    await page.goto(benchmark);
    await page.locator("#generalization-details > summary").click();

    const section = page.getByRole("region", { name: "Does this result generalize?" });
    await expect(section.locator("#generalization-answer")).toContainText(
        "none was tested on the other protein");
    await expect(page.locator("#generalization-failure")).toBeHidden();

    const coverage = page.getByRole("table", { name: /Seed 42 results by assay and metric/ });
    await expect(coverage.locator("tbody tr")).toHaveCount(7);
    expect(await cellTexts(coverage.getByRole("row", { name: /^RidgeCV/ }))).toEqual([
        "RidgeCV", "Team-fitted estimate", "0.2888", "Not reported", "Not evaluated", "Not evaluated",
    ]);
    expect(await cellTexts(coverage.getByRole("row", { name: /^Published ESM-1v/ }))).toEqual([
        "Published ESM-1v", "Published score", "0.0512", "2.800", "0.0012", "3.200",
    ]);
    expect(await cellTexts(coverage.getByRole("row", { name: /^Random choice/ }))).toEqual([
        "Random choice (expected)", "Random expectation", "Not applicable", "2.560", "Not applicable", "2.566",
    ]);
    await expect(coverage.locator('[data-status="not-reported"]')).toHaveCount(2);
    await expect(coverage.locator('[data-status="not-evaluated"]')).toHaveCount(6);
    await expect(section.locator(".coverage-notes dt")).toHaveText(["Not reported", "Not evaluated", "Not applicable"]);
    const ridgeHits = coverage.getByRole("row", { name: /^RidgeCV/ }).locator("td").nth(2);
    await expect(ridgeHits).toHaveAccessibleDescription(/only the random forest ablation does/);

    const validation = page.getByRole("table", { name: /Validation unit, metric, source and repeats/ });
    await expect(validation.locator('tbody[data-scope="within"] tr[data-status="supported"]')).toHaveCount(5);
    const cross = validation.locator('tbody[data-scope="cross"] tr[data-status="not-run"]');
    await expect(cross).toHaveCount(1);
    await expect(cross).toContainText("No archived evidence");
    await expect(validation.locator('tbody[data-scope="within"] tr').nth(1))
        .toContainText("Original split (seed 42) + 30 reshuffled splits (seeds 100–129)");

    const literature = page.getByRole("table", { name: /Shown side by side, not pooled/ });
    await expect(literature.locator('tbody tr[data-comparable="false"]')).toHaveCount(2);
    await expect(literature.locator("tbody tr").first()).toContainText("51,714 records (1,084 single, 50,630 multiple substitutions)");
    await expect(literature.getByRole("link", { name: "0.103" })).toHaveAttribute("href",
        /^https:\/\/github\.com\/OATML-Markslab\/ProteinGym\/blob\/144fe22b07dfaeec2b366f2346203a9838a55b4c\//);

    // Each table sits in a focusable scroll region, reached and scrolled with the keyboard.
    // Narrow the viewport so at least one table overflows its region and the scroll can be checked.
    await page.setViewportSize({ width: 390, height: 844 });
    let scrolled = 0;
    for (const name of [/Seed 42 results/, /Validation unit/, /not pooled/]) {
        const region = page.getByRole("region", { name });
        await region.focus();
        await expect(region).toBeFocused();
        const scrolls = await region.evaluate(node => node.scrollWidth > node.clientWidth);
        await page.keyboard.press("ArrowRight");
        if (scrolls) {
            await expect.poll(() => region.evaluate(node => node.scrollLeft)).toBeGreaterThan(0);
            scrolled++;
        }
    }
    expect(scrolled).toBeGreaterThan(0);

    // Every local source link in the section resolves to a file in the checkout.
    const hrefs = await section.locator("a").evaluateAll(links => links.map(link => link.href));
    const local = hrefs.filter(href => href.startsWith("file:"));
    expect(local.length).toBeGreaterThan(5);
    for (const href of local) expect(existsSync(fileURLToPath(href.split("#")[0])), href).toBe(true);
    expect(problems).toEqual([]);
});

test("a malformed coverage bundle is reported without breaking the benchmark chart", async ({ page }) => {
    const problems = watch(page);
    await page.addInitScript(() => {
        let stored;
        Object.defineProperty(window, "GENERALIZATION_DATA", {
            configurable: true,
            get: () => stored,
            set: value => {
                delete value.methods.find(method => method.name === "RidgeCV").cells.avGFP.hits;
                stored = value;
            },
        });
    });
    await page.goto(benchmark);
    await expect(page.getByRole("alert")).toHaveText(
        "The coverage summary could not be shown: Missing RidgeCV avGFP hits. The benchmark chart above is unaffected.");
    await expect(page.locator("#generalization-content table")).toHaveCount(0);
    await expect(page.locator("#model-results li")).toHaveCount(6);
    await page.getByLabel("What to measure").selectOption("hits");
    await expect(page.locator("#model-results li")).toHaveCount(7);
    expect(problems).toEqual([]);
});
