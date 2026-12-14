const { mkdir, readFile } = require("node:fs/promises");
const os = require("node:os");
const path = require("node:path");
const { pathToFileURL } = require("node:url");
const { chromium, expect, test } = require("@playwright/test");

const demo = path.resolve(__dirname, "../../demo");
const evaluateUrl = pathToFileURL(path.join(demo, "evaluate.html")).href;
const workspaceUrl = pathToFileURL(path.join(demo, "workspace.html")).href;
const indexUrl = pathToFileURL(path.join(demo, "index.html")).href;

function watchOffline(page) {
  const problems = [];
  page.on("request", request => {
    if (!request.url().startsWith("file:") && !request.url().startsWith("blob:") && !request.url().startsWith("data:")) {
      problems.push("external request: " + request.url());
    }
  });
  page.on("pageerror", error => problems.push("pageerror: " + error.message));
  page.on("console", message => {
    if (message.type() === "error") problems.push("console error: " + message.text());
  });
  return problems;
}

test("bounded reporter evaluator loads offline, switches assays/budgets/slices/pairs/combiners, and exports valid reports", async ({ page }, testInfo) => {
  const problems = watchOffline(page);
  await page.setViewportSize({ width: 1440, height: 900 });
  await page.goto(evaluateUrl);

  // Verify default avGFP state
  await expect(page.locator("#eval-error")).toBeHidden();
  await expect(page.getByRole("heading", { level: 1 })).toContainText("archived GFP reporters");
  await expect(page.locator("#kpi-variants")).toHaveText("1,084");
  await expect(page.locator("#kpi-positions")).toHaveText("233");
  await expect(page.locator("#kpi-bright")).toHaveText("109");
  await expect(page.locator("#model-comparison-body tr")).toHaveCount(13);
  await expect(page.locator("#disagreement-callout")).toContainText("PoET (200M)");
  await expect(page.locator("#disagreement-callout")).toContainText("ESM3 open (1.4B)");

  // Default held-out combiner gate is Top-20 Bright Hits -> FAIL (0 / 5)
  await expect(page.locator("#combiner-verdict-banner")).toHaveAttribute("data-verdict", "FAIL");
  await expect(page.locator("#combiner-verdict-headline")).toContainText("Do Not Combine");
  await expect(page.locator("#combiner-verdict-headline")).toContainText("0 / 5");
  await expect(page.locator("#combiner-body tr")).toHaveCount(5);

  // Missing ProteinGym v1.3 leaderboard models explicitly listed
  await expect(page.locator("#audit-missing-list")).toContainText("AIDO Protein-RAG (16B)");
  await expect(page.locator("#audit-missing-list")).toContainText("Protriever");

  // Capture desktop QA screenshot for avGFP into temp dir (outside repo)
  const qaDir = path.join(os.tmpdir(), "mp-eval-qa");
  await mkdir(qaDir, { recursive: true });
  await page.screenshot({ path: path.join(qaDir, "avgfp-evaluate.png"), fullPage: true });

  // Switch held-out combiner metric to Whole-List Spearman -> PASS
  await page.locator('#combiner-metric-tabs button[data-metric="spearman"]').click();
  await expect(page.locator("#combiner-verdict-banner")).toHaveAttribute("data-verdict", "PASS");
  await expect(page.locator("#combiner-verdict-headline")).toContainText("4 / 5");

  // Switch back to Top-20 before switching to cgreGFP
  await page.locator('#combiner-metric-tabs button[data-metric="hits_top20"]').click();
  await expect(page.locator("#combiner-verdict-banner")).toHaveAttribute("data-verdict", "FAIL");

  // Switch dataset to cgreGFP -> non-pooled counts and EVmutation 93-way tie flag
  await page.locator("#eval-assay").selectOption("cgreGFP");
  await expect(page.locator("#kpi-variants")).toHaveText("1,169");
  await expect(page.locator("#kpi-positions")).toHaveText("234");
  await expect(page.locator("#kpi-bright")).toHaveText("117");
  await expect(page.locator("#audit-ties-note")).toContainText("93");
  await expect(page.locator("#audit-ties-body")).toContainText("93-way tie");
  await expect(page.locator("#combiner-verdict-banner")).toHaveAttribute("data-verdict", "FAIL");

  // Capture desktop QA screenshot for cgreGFP into temp dir
  await page.screenshot({ path: path.join(qaDir, "cgregfp-evaluate.png"), fullPage: true });

  // Switch screening budget 20 -> 50
  await page.locator("#eval-budget").selectOption("50");
  await expect(page.locator("#col-hits-label")).toHaveText("Top-50 Bright Hits");

  // Filter paradigm -> Structure-aware / Inverse folding (4 models)
  await page.locator("#eval-paradigm").selectOption("structure_only");
  await expect(page.locator("#model-comparison-body tr")).toHaveCount(4);
  await page.locator("#eval-paradigm").selectOption("all");
  await expect(page.locator("#model-comparison-body tr")).toHaveCount(13);

  // Switch evaluation slice to Fold 2 -> counts update to Fold 2 subset
  await page.locator("#eval-fold").selectOption("2");
  await expect(page.locator("#kpi-variants")).toHaveText("241");
  await page.locator("#eval-fold").selectOption("0");
  await expect(page.locator("#kpi-variants")).toHaveText("1,169");

  // Model A vs Model B switching, swap, and filter tabs
  await page.locator("#model-a").selectOption("S3F_MSA");
  await page.locator("#model-b").selectOption("SaProt_650M_AF2");
  await page.locator('#disagreement-filter-tabs button[data-view="onlyA"]').click();
  await expect(page.locator("#pair-variants-body tr").first()).toContainText("Only in A");
  await page.locator('#disagreement-filter-tabs button[data-view="largest"]').click();
  await expect(page.locator("#pair-variants-body tr")).toHaveCount(60);
  await page.locator("#swap-models-btn").click();
  await expect(page.locator("#model-a")).toHaveValue("SaProt_650M_AF2");
  await expect(page.locator("#model-b")).toHaveValue("S3F_MSA");

  // Toggle inline offline report preview (rendered safely in Shadow DOM)
  await page.locator("#preview-report-btn").click();
  await expect(page.locator("#report-preview-section")).toBeVisible();
  const previewText = await page.locator("#report-preview-host").evaluate(el => el.shadowRoot ? el.shadowRoot.textContent : "");
  expect(previewText).toContain("ea5747bb7d85f97e18619ecd573adc8e37fc7c849f482664a9bb0091beb403bc");
  expect(previewText).toContain("Do Not Combine");
  await page.locator("#close-preview-btn").click();
  await expect(page.locator("#report-preview-section")).toBeHidden();

  // Export offline HTML report and open it directly in fresh offline Chromium
  const htmlDownloadPromise = page.waitForEvent("download");
  await page.locator("#export-html-btn").click();
  const htmlDownload = await htmlDownloadPromise;
  expect(htmlDownload.suggestedFilename()).toBe("mutantpilot-eval-cgregfp-top50-all-singles.html");
  const savedHtml = testInfo.outputPath(htmlDownload.suggestedFilename());
  await htmlDownload.saveAs(savedHtml);
  const htmlText = await readFile(savedHtml, "utf8");
  expect(htmlText).toContain("cgreGFP (Somermeyer 2022)");
  expect(htmlText).toContain("ea5747bb7d85f97e18619ecd573adc8e37fc7c849f482664a9bb0091beb403bc");

  // Open exported HTML report in a fresh offline browser and verify zero network calls
  const browser = await chromium.launch();
  try {
    const reportPage = await browser.newPage({ offline: true });
    const reportProblems = watchOffline(reportPage);
    await reportPage.goto(pathToFileURL(savedHtml).href);
    await expect(reportPage.getByRole("heading", { level: 1 })).toContainText("cgreGFP");
    await expect(reportPage.locator(".verdict-title")).toContainText("Do Not Combine");
    expect(reportProblems).toEqual([]);
  } finally {
    await browser.close();
  }

  // Export JSON audit bundle
  const jsonDownloadPromise = page.waitForEvent("download");
  await page.locator("#export-json-btn").click();
  const jsonDownload = await jsonDownloadPromise;
  expect(jsonDownload.suggestedFilename()).toBe("mutantpilot-eval-cgregfp-top50-all-singles.json");
  const savedJson = testInfo.outputPath(jsonDownload.suggestedFilename());
  await jsonDownload.saveAs(savedJson);
  const parsedJson = JSON.parse(await readFile(savedJson, "utf8"));
  expect(parsedJson.selection.assay_id).toBe("cgreGFP");
  expect(parsedJson.selection.budget).toBe(50);
  expect(parsedJson.held_out_combiner_audit.overall_verdict).toBe("FAIL");

  // Verify zero horizontal overflow at 1280px and 1440px
  for (const width of [1440, 1280]) {
    await page.setViewportSize({ width, height: 900 });
    expect(await page.evaluate(() => document.documentElement.scrollWidth)).toBeLessThanOrEqual(width);
  }

  expect(problems).toEqual([]);
});

test("navigation from workspace.html and index.html reaches evaluate.html cleanly", async ({ page }) => {
  const problems = watchOffline(page);
  await page.setViewportSize({ width: 1280, height: 900 });

  await page.goto(workspaceUrl);
  await page.getByRole("link", { name: /Open model evaluator/i }).click();
  await expect(page).toHaveURL(/evaluate\.html$/);
  await expect(page.locator('nav [aria-current="page"]')).toHaveText("Evaluate");

  await page.goto(indexUrl);
  await page.getByRole("navigation", { name: "Workspace" }).getByRole("link", { name: "Evaluate", exact: true }).click();
  await expect(page).toHaveURL(/evaluate\.html$/);
  await expect(page.locator("#kpi-variants")).toHaveText("1,084");

  expect(problems).toEqual([]);
});
