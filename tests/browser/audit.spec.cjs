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
