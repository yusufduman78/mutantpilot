const path = require("node:path");
const { pathToFileURL } = require("node:url");
const { test, expect } = require("@playwright/test");

const demo = name => pathToFileURL(path.resolve(__dirname, "../../demo", name)).href;

test("workspace opens one offline study at a time, with reproducible evidence links", async ({ page }) => {
  const problems = [];
  page.on("pageerror", e => problems.push(e.message));
  page.on("request", r => {
    if (/^https?:/.test(r.url())) problems.push(r.url());
  });
  await page.goto(demo("workspace.html"));
  await page.getByRole("link", { name: "compare four archived benchmarks" }).click();
  await expect(page.locator("#study")).toHaveText("avGFP [T1]");
  await expect(page.locator("#scope")).toContainText("1,084");
  await expect(page.locator("#scores .missing")).toHaveCount(2);
  await page.getByRole("link", { name: "cgreGFP" }).click();
  await expect(page.locator("#study")).toHaveText("cgreGFP [T2]");
  await expect(page.locator("#finding")).toHaveText("0 of 10 pairs reverse order");
  await expect(page.locator("#scores .missing")).toHaveCount(0);
  await expect(page.locator("#agreement")).toBeVisible();
  await page.getByRole("link", { name: "Yeast Hsp82" }).click();
  await expect(page).toHaveURL(demo("audit.html") + "#T3");
  await page.reload();
  await page.locator(".skip-link").focus();
  await page.keyboard.press("Enter");
  await expect(page.locator("#report")).toBeFocused();
  await expect(page).toHaveURL(demo("audit.html") + "#T3");
  await expect(page.locator("#study")).toHaveText("Yeast Hsp82 [T3]");
  await expect(page.locator("#finding")).toHaveText("2 of 6 pairs reverse order");
  await expect(page.locator("#exceptions li")).toHaveCount(2);
  await expect(page.locator("#agreement")).toBeHidden();
  await expect(page.locator("#scores tr")).toHaveCount(5);
  await expect(page.locator("#scores tr:last-child .missing")).toHaveCount(2);
  await expect(page.locator("#scope")).toContainText("single substitutions");
  await page.locator("summary").click();
  await expect(page.locator("details")).toContainText("90th percentile");
  await page.goBack();
  await expect(page.locator("#study")).toHaveText("cgreGFP [T2]");
  await expect(page.locator("#exceptions li")).toHaveCount(0);
  expect(problems).toEqual([]);
});

test("mobile view preserves ties, visible selection and table width", async ({ page }) => {
  await page.setViewportSize({ width: 360, height: 780 });
  await page.goto(demo("audit.html") + "#T4");
  const active = page.locator("#studies a[aria-current]");
  await expect(active).toHaveText("Yeast ubiquitin");
  await active.hover();
  await expect(active).toHaveCSS("background-color", "rgb(36, 89, 64)");
  await expect(page.locator("#exceptions li")).toHaveCount(4);
  await expect(page.locator("#legend")).toContainText("1 tied");
  await expect(page.locator("#exceptions li").first()).toContainText("Tie");
  await expect(page.locator("#finding")).toHaveText("3 of 10 pairs reverse order");
  expect(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth)).toBe(true);
});

test("missing bundle displays an error instead of an empty result", async ({ page }) => {
  await page.route("**/audit-catalog.js", route => route.abort());
  await page.goto(demo("audit.html"));
  await expect(page.getByRole("alert")).toBeVisible();
  await expect(page.locator("#report")).toBeHidden();
});

test("the offline guide cites the active study and highlights only the evidence for its question", async ({ page }) => {
  const external = [];
  page.on("request", request => {
    if (/^https?:/.test(request.url())) external.push(request.url());
  });
  await page.setViewportSize({ width: 360, height: 800 });
  await page.goto(demo("audit.html") + "#T3");
  const answer = page.locator("#answer");
  const marked = page.locator("#scores .evidence th");
  await expect(answer).toContainText("[T3] Yeast Hsp82");
  await expect(marked).toHaveText(["ESM-1v (ensemble)", "MSA Transformer (ensemble)"]);
  await page.getByRole("link", { name: "What is missing?" }).press("Enter");
  await expect(page).toHaveURL(demo("audit.html") + "#T3/coverage");
  await page.reload();
  await expect(answer).toContainText("4 have both values");
  await expect(marked).toHaveText(["Protriever"]);
  await page.getByRole("link", { name: "Yeast ubiquitin" }).click();
  await expect(answer).toContainText("[T4] Yeast ubiquitin");
  await expect(answer).not.toContainText("Protriever");
  await page.getByRole("link", { name: "Why count ties?" }).click();
  await expect(answer).toContainText("0.192 = 0.192");
  await expect(marked).toHaveText(["ESM-1v (ensemble)", "EVmutation"]);
  await page.getByRole("link", { name: "What can’t we tell?" }).click();
  await expect(marked).toHaveCount(0);
  await expect(answer).toContainText("cannot establish");
  await page.goBack();
  await expect(answer).toContainText("0.192 = 0.192");
  expect(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth)).toBe(true);
  expect(external).toEqual([]);
});

test("unknown citations do not display the first study and can be corrected", async ({ page }) => {
  await page.goto(demo("audit.html") + "#T99");
  await expect(page.getByRole("alert")).toContainText("Unknown evidence link");
  await expect(page.locator("#report")).toBeHidden();
  await page.getByRole("link", { name: "avGFP" }).click();
  await expect(page.locator("#answer")).toContainText("[T1] avGFP");
  await page.goto(demo("audit.html") + "#T1/invalid");
  await expect(page.getByRole("alert")).toBeVisible();
  await expect(page.locator("#report")).toBeHidden();
  await expect(page.locator("#studies [aria-current]")).toHaveCount(0);
});

test("a changed catalog cannot produce an explanation or a table", async ({ page }) => {
  const data = structuredClone(require("../../results/benchmark_catalog.json"));
  data.studies[2].audit.reverse = 0;
  await page.route("**/audit-catalog.js", route => route.fulfill({
    contentType: "text/javascript", body: "window.AUDIT_CATALOG = " + JSON.stringify(data),
  }));
  await page.goto(demo("audit.html") + "#T3");
  await expect(page.getByRole("alert")).toContainText("Cannot verify the catalog");
  await expect(page.locator("#report")).toBeHidden();
  await expect(page.locator("#scores tr")).toHaveCount(0);
  await expect(page.locator("#answer")).toBeEmpty();
});
