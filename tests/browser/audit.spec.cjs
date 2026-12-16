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
  await expect(marked).toHaveAccessibleDescription("Highlighted evidence for the current question.");
  await expect(page.locator("#scores tr:not(.evidence) th[aria-describedby~=evidence-note]")).toHaveCount(0);
  await page.getByRole("link", { name: "Yeast ubiquitin" }).click();
  await expect(answer).toContainText("[T4] Yeast ubiquitin");
  await expect(answer).not.toContainText("Protriever");
  await page.getByRole("link", { name: "Why count ties?" }).click();
  await expect(answer).toContainText("0.192 = 0.192");
  await expect(marked).toHaveText(["ESM-1v (ensemble)", "EVmutation"]);
  await page.getByRole("link", { name: "What can’t we tell?" }).click();
  await expect(marked).toHaveCount(0);
  await expect(page.locator('#scores th[aria-describedby~="evidence-note"]')).toHaveCount(0);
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
  await page.locator(".skip-link").press("Enter");
  await expect(page.getByRole("alert")).toBeFocused();
  await expect(page).toHaveURL(demo("audit.html") + "#T99");
  await page.keyboard.press("Tab");
  await expect(page.getByRole("searchbox", { name: "Filter studies" })).toBeFocused();
  await page.keyboard.press("Tab");
  await expect(page.getByRole("link", { name: "avGFP", exact: true })).toBeFocused();
  await page.keyboard.press("Enter");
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
  await expect(page.getByRole("searchbox", { name: "Filter studies" })).toBeHidden();
  await expect(page.locator("#report")).toBeHidden();
  await expect(page.locator("#scores tr")).toHaveCount(0);
  await expect(page.locator("#answer")).toBeEmpty();
  await page.locator(".skip-link").press("Enter");
  await expect(page.getByRole("alert")).toBeFocused();
  await expect(page).toHaveURL(demo("audit.html") + "#T3");
});

test("keyboard study changes keep citations and source links aligned offline", async ({ page }) => {
  const { studies, sources } = require("../../results/benchmark_catalog.json");
  const problems = [];
  page.on("request", request => {
    if (/^https?:/.test(request.url())) problems.push(request.url());
  });
  page.on("pageerror", error => problems.push(error.message));
  page.on("console", message => {
    if (message.type() === "error") problems.push(message.text());
  });

  const url = demo("audit.html");
  await page.goto(url + "#" + studies.at(-1).anchor + "/limits");
  for (const { name, anchor, dms_id, paper } of studies) {
    await page.locator("#studies").getByRole("link", { name, exact: true }).press("Enter");
    await expect(page).toHaveURL(url + "#" + anchor);
    await expect(page.locator("#studies [aria-current]")).toHaveText(name);
    await page.locator('#questions a[href$="/coverage"]').press("Enter");
    await expect(page).toHaveURL(url + "#" + anchor + "/coverage");
    await expect(page.locator("#answer")).toContainText(`[${anchor}] ${name}`);
    await expect(page.locator("#identity")).toHaveText(dms_id);
    await expect(page.locator("#paper")).toHaveAttribute("href", paper);
    await expect(page.locator("#paper")).toHaveAccessibleDescription(`${name} [${anchor}]`);
  }
  await expect(page.locator("#rho-source")).toHaveAttribute("href", sources.Spearman.url);
  await expect(page.locator("#recall-source")).toHaveAttribute("href", sources.Top_recall.url);
  expect(problems).toEqual([]);
});

test("the audit's local source links resolve to the catalog and its exact extract", async ({ page }) => {
  const { createHash } = require("node:crypto");
  const { readFile } = require("node:fs/promises");
  await page.goto(demo("audit.html"));
  await expect(page.locator("#report")).toBeVisible();

  // Chromium may open file: links in a tab instead of issuing a download event.
  async function linkedFile(name, filename) {
    const link = page.getByRole("link", { name });
    await expect(link).toBeVisible();
    const url = new URL(await link.getAttribute("href"), page.url());
    expect(url.href).toBe(demo("../results/" + filename));
    return readFile(url);
  }

  const catalog = JSON.parse(await linkedFile(/Audit & hashes/, "benchmark_catalog.json"));
  expect(catalog).toEqual(require("../../results/benchmark_catalog.json"));
  const csv = await linkedFile(/Source extract/, "benchmark_extract.csv");
  expect(createHash("sha256").update(csv).digest("hex")).toBe(catalog.extract_sha256);
});

test("filters studies by citation metadata without selecting one", async ({ page }) => {
  await page.goto(demo("audit.html") + "#T3/limits");
  const search = page.getByRole("searchbox", { name: "Filter studies" });
  const studies = page.getByRole("navigation", { name: "Choose one study" }).getByRole("link");
  const status = page.getByRole("search", { name: "Studies" }).getByRole("status");
  const report = page.getByRole("region", { name: "Yeast Hsp82 [T3]" });
  await expect(studies).toHaveCount(4);

  for (const [query, names] of [
    ["  gRoWth    YEAST ", ["Yeast Hsp82", "Yeast ubiquitin"]],
    ["yEaSt    UbIqUiTiN", ["Yeast ubiquitin"]],
    ["hsp82_yeast_mishra_2016", ["Yeast Hsp82"]],
    ["t2", ["cgreGFP"]],
  ]) {
    await search.fill(query);
    await expect(studies).toHaveText(names);
    await expect(report).toBeVisible();
    await expect(page).toHaveURL(demo("audit.html") + "#T3/limits");
  }
  await expect(status).toContainText("The current study remains open below.");
});

test("keyboard filtering preserves deep links, active evidence and history offline", async ({ page }) => {
  const external = [];
  const errors = [];
  page.on("request", request => {
    if (/^https?:/.test(request.url())) external.push(request.url());
  });
  page.on("pageerror", error => errors.push(error.message));

  const url = demo("audit.html");
  await page.goto(url + "#T3/coverage");
  const answer = page.locator("#answer");
  const search = page.getByRole("searchbox", { name: "Filter studies" });
  const clear = page.getByRole("button", { name: "Clear filter" });
  const studies = page.getByRole("navigation", { name: "Choose one study" });
  await expect(answer).toContainText("[T3] Yeast Hsp82");
  const originalAnswer = await answer.textContent();
  await expect(clear).toBeDisabled();
  await search.fill("T4");
  await expect(answer).toHaveText(originalAnswer);
  await expect(page).toHaveURL(url + "#T3/coverage");
  await page.keyboard.press("Tab");
  await expect(clear).toBeFocused();
  await page.keyboard.press("Tab");
  await expect(studies.getByRole("link", { name: "Yeast ubiquitin" })).toBeFocused();
  await page.keyboard.press("Enter");
  await expect(page).toHaveURL(url + "#T4");
  await expect(answer).toContainText("[T4] Yeast ubiquitin");
  await page.goBack();
  await expect(answer).toHaveText(originalAnswer);
  await expect(search).toHaveValue("T4");
  await expect(studies.getByRole("link")).toHaveText(["Yeast ubiquitin"]);
  await search.press("Escape");
  await expect(search).toBeFocused();
  await expect(search).toHaveValue("");
  await expect(studies.getByRole("link")).toHaveCount(4);
  await expect(studies.locator('[aria-current="true"]')).toHaveText("Yeast Hsp82");
  await expect(page).toHaveURL(url + "#T3/coverage");
  expect(external).toEqual([]);
  expect(errors).toEqual([]);
});

test("an empty filter result is recoverable without dismissing the active study", async ({ page }) => {
  const url = demo("audit.html") + "#T4/ties";
  await page.goto(url);
  const search = page.getByRole("searchbox", { name: "Filter studies" });
  const clear = page.getByRole("button", { name: "Clear filter" });
  const links = page.getByRole("navigation", { name: "Choose one study" }).getByRole("link");
  const report = page.getByRole("region", { name: "Yeast ubiquitin [T4]" });
  await expect(links).toHaveCount(4);
  await search.fill("no matching study 123");
  await expect(links).toHaveCount(0);
  await expect(page.getByRole("search", { name: "Studies" }).getByRole("status")).toContainText("No studies match");
  await expect(report).toBeVisible();
  await expect(page).toHaveURL(url);
  await expect(search).toBeFocused();
  await page.keyboard.press("Tab");
  await expect(clear).toBeFocused();
  await page.keyboard.press("Enter");
  await expect(search).toBeFocused();
  await expect(search).toHaveValue("");
  await expect(clear).toBeDisabled();
  await expect(links).toHaveCount(4);
  await expect(page).toHaveURL(url);
});

test("copying file-based evidence shares the citation without a local path", async ({ page }) => {
  await page.addInitScript(() => {
    window.clipboardWrites = [];
    Object.defineProperty(navigator, "clipboard", {
      value: { writeText: async value => window.clipboardWrites.push(value) },
    });
  });
  const url = demo("audit.html") + "?local-note=not-for-sharing#T3/coverage";
  await page.goto(url);
  const copy = page.getByRole("button", { name: "Copy evidence link" });
  const status = page.getByRole("region", { name: "Evidence guide" }).getByRole("status");
  const fallback = page.getByRole("textbox", { name: "Evidence link for manual copying" });
  await expect(copy).toBeVisible();
  expect(await page.evaluate(() => window.clipboardWrites)).toEqual([]);
  await copy.press("Enter");
  await expect(status).toContainText("Relative evidence link copied");
  expect(await page.evaluate(() => window.clipboardWrites)).toEqual(["audit.html#T3/coverage"]);
  await expect(fallback).toBeHidden();
  await expect(page).toHaveURL(url);

  await page.getByRole("link", { name: "Yeast ubiquitin" }).press("Enter");
  await expect(page.locator("#answer")).toContainText("[T4]");
  await expect(status).toBeEmpty();
  await copy.press("Enter");
  await expect(status).toContainText("Relative evidence link copied");
  expect(await page.evaluate(() => window.clipboardWrites)).toEqual(["audit.html#T3/coverage", "audit.html#T4"]);
});

test("clipboard rejection offers the active citation as selected read-only text", async ({ page }) => {
  await page.addInitScript(() => {
    Object.defineProperty(navigator, "clipboard", {
      value: { writeText: async () => { throw new Error("Permission denied"); } },
    });
  });
  const url = demo("audit.html") + "#T4/ties";
  await page.goto(url);
  const copy = page.getByRole("button", { name: "Copy evidence link" });
  const status = page.getByRole("region", { name: "Evidence guide" }).getByRole("status");
  const fallback = page.getByRole("textbox", { name: "Evidence link for manual copying" });
  await expect(copy).toBeVisible();
  await expect(fallback).toBeHidden();
  await copy.press("Enter");
  await expect(status).toContainText("Automatic copying unavailable");
  await expect(fallback).toBeFocused();
  await expect(fallback).not.toBeEditable();
  await expect(fallback).toHaveValue("audit.html#T4/ties");
  expect(await fallback.evaluate(field => field.value.slice(field.selectionStart, field.selectionEnd))).toBe("audit.html#T4/ties");
  await expect(page).toHaveURL(url);

  await page.getByRole("link", { name: "What is missing?" }).press("Enter");
  await expect(page).toHaveURL(demo("audit.html") + "#T4/coverage");
  await expect(fallback).toBeHidden();
  await expect(status).toBeEmpty();
});

test("missing Web Crypto leaves search, evidence and copying unavailable", async ({ page }) => {
  await page.addInitScript(() => {
    Object.defineProperty(window.crypto, "subtle", { value: undefined });
  });
  const url = demo("audit.html") + "#T3/coverage";
  await page.goto(url);
  await expect(page.getByRole("alert")).toContainText("Cannot verify the catalog");
  await expect(page.getByRole("searchbox", { name: "Filter studies" })).toBeHidden();
  await expect(page.locator("#studies a")).toHaveCount(0);
  await expect(page.locator("#report")).toBeHidden();
  await expect(page.getByRole("button", { name: "Copy evidence link" })).toBeHidden();
  await page.locator(".skip-link").press("Enter");
  await expect(page.getByRole("alert")).toBeFocused();
  await expect(page).toHaveURL(url);
});

test.describe("static reporter panel", () => {
  test.use({ javaScriptEnabled: false });

  test("shows only archived study tables offline without scripts or inputs", async ({ page }) => {
    const external = [];
    page.on("request", request => {
      if (/^https?:/.test(request.url())) external.push(request.url());
    });
    const url = demo("reporter-panel.html");
    await page.goto(url);
    const studies = ["avGFP", "cgreGFP", "amacGFP", "ppluGFP2", "CreiLOV"];
    await expect(page.getByRole("heading", { level: 1, name: "Five fluorescent reporter assays" })).toBeVisible();
    await expect(page.getByRole("table")).toHaveCount(studies.length);
    const studyNav = page.getByRole("navigation", { name: "Reporter studies" });
    await expect(studyNav.getByRole("link")).toHaveText(studies);
    await studyNav.getByRole("link", { name: "CreiLOV", exact: true }).press("Enter");
    await expect(page).toHaveURL(url + "#CreiLOV");
    const table = name => page.getByRole("table", { name: name + " published scores", exact: true });
    const models = [
      "Site-Independent", "EVmutation", "DeepSequence (single)", "EVE (single)",
      "ESM-1v (ensemble)", "MSA Transformer (ensemble)", "PoET (200M)", "Protriever",
      "Unirep", "GEMME", "CARP (38M)", "SaProt (650M)",
    ];
    for (const study of studies) {
      await expect(page.getByRole("heading", { level: 2, name: study, exact: true })).toBeVisible();
      await expect(table(study).getByRole("columnheader")).toHaveText(["Model/version", "Spearman ρ", "Top 10% recall"]);
      await expect(table(study).getByRole("rowheader")).toHaveText(models);
      await expect(table(study)).toHaveAccessibleDescription(/full published archive.*not the twelve shown here/i);
    }

    const modelCells = (study, name) => table(study).getByRole("row").filter({
      has: page.getByRole("rowheader", { name, exact: true }),
    }).getByRole("cell");

    // Independent checks of already published aggregate cells, not recalculated values.
    await expect(modelCells("amacGFP", "EVmutation")).toHaveText(["0.368", "0.207"]);
    await expect(modelCells("ppluGFP2", "EVmutation")).toHaveText(["0.393", "0.145"]);
    await expect(modelCells("CreiLOV", "EVmutation")).toHaveText(["0.44", "0.396"]);
    await expect(modelCells("ppluGFP2", "SaProt (650M)")).toHaveText(["0.072", "0.11"]);
    await expect(modelCells("CreiLOV", "Unirep")).toHaveText(["0.654", "0.401"]);
    await expect(modelCells("avGFP", "Protriever")).toHaveText(["Unreported", "Unreported"]);
    await expect(page.getByRole("cell", { name: "Unreported", exact: true })).toHaveCount(2);
    await expect(page.locator("script, iframe, form, input, button, select, textarea")).toHaveCount(0);
    expect(external).toEqual([]);
  });

  test("opens the full source appendix offline and keeps each source table separate", async ({ page }) => {
    const external = [];
    page.on("request", request => {
      if (/^https?:/.test(request.url())) external.push(request.url());
    });
    const panelUrl = demo("reporter-panel.html");
    const appendixUrl = demo("reporter-source-tables.html");
    await page.goto(panelUrl);
    await page.getByRole("link", { name: "Published appendix · all 97 source columns" }).press("Enter");
    await expect(page).toHaveURL(appendixUrl);
    await expect(page.getByRole("heading", { level: 1, name: "Full published fluorescent reporter tables" })).toBeVisible();
    await expect(page.getByRole("table")).toHaveCount(0);

    const { sources } = require("../../results/benchmark_catalog.json");
    // Physical CSV lines verified in both hash-pinned tables by exact DMS ID.
    const provenance = [
      ["avGFP", "GFP_AEQVI_Sarkisyan_2016", 69, "10.1038/nature17995"],
      ["cgreGFP", "D7PM05_CLYGR_Somermeyer_2022", 48, "10.7554/eLife.75842"],
      ["amacGFP", "Q8WTC7_9CNID_Somermeyer_2022", 148, "10.7554/eLife.75842"],
      ["ppluGFP2", "Q6WV12_9MAXI_Somermeyer_2022", 145, "10.7554/eLife.75842"],
      ["CreiLOV", "PHOT_CHLRE_Chen_2023", 126, "10.1021/acssynbio.2c00662"],
    ];
    function sourceRowUrl(metric, line) {
      const [owner, repository, revision, ...file] = new URL(sources[metric].url).pathname.slice(1).split("/");
      return "https://github.com/" + [owner, repository, "blob", revision, ...file].join("/") +
        "?plain=1#L" + line;
    }
    await expect(page.getByText("Unreported means a blank cell in the source, not zero.", { exact: true })).toBeVisible();
    await expect(page.getByText(/does not recalculate, pool, or rank results and does not establish transfer between assays/)).toBeVisible();

    for (const [study, id, line, doi] of provenance) {
      const section = page.getByRole("region", { name: study, exact: true });
      await expect(section.getByText(id, { exact: true })).toBeVisible();
      const toggle = section.getByText("Show " + study + " published scores", { exact: true });
      await toggle.press("Enter");
      await expect(page.getByRole("table")).toHaveCount(1);
      const spearman = section.getByRole("link", { name: "Published Spearman row for " + study, exact: true });
      const recall = section.getByRole("link", { name: "Published Top recall row for " + study, exact: true });
      const paper = section.getByRole("link", { name: "Original assay paper for " + study, exact: true });
      await expect(spearman).toHaveAttribute("href", sourceRowUrl("Spearman", line));
      await expect(recall).toHaveAttribute("href", sourceRowUrl("Top_recall", line));
      await expect(paper).toHaveAttribute("href", "https://doi.org/" + doi);
      await page.keyboard.press("Tab");
      await expect(spearman).toBeFocused();
      const table = section.getByRole("table", { name: study + " published scores", exact: true });
      await expect(table.getByRole("columnheader")).toHaveText(["Model/version", "Spearman ρ", "Top 10% recall"]);
      const rows = table.getByRole("rowheader");
      await expect(rows).toHaveCount(97);
      await expect(rows.first()).toHaveText("Site-Independent");
      await expect(rows.last()).toHaveText("Protriever");
      await expect(table.getByRole("cell", { name: "Unreported", exact: true })).toHaveCount(study === "avGFP" ? 2 : 0);
      if (study === "avGFP") {
        const row = table.getByRole("row").filter({ has: page.getByRole("rowheader", { name: "Protriever", exact: true }) });
        await expect(row.getByRole("cell")).toHaveText(["Unreported", "Unreported"]);
      }
      await toggle.press("Enter");
      await expect(table).toBeHidden();
    }

    await expect(page.locator("script, iframe, form, input, button, select, textarea")).toHaveCount(0);
    await page.getByRole("link", { name: "Back to the 12-column reporter panel" }).press("Enter");
    await expect(page).toHaveURL(panelUrl);
    expect(external).toEqual([]);
  });

  test("keeps the TAPE fluorescence test protocol and its published metric separate", async ({ page }) => {
    const external = [];
    page.on("request", request => {
      if (/^https?:/.test(request.url())) external.push(request.url());
    });
    const panelUrl = demo("reporter-panel.html");
    await page.goto(panelUrl);
    await page.getByRole("link", { name: "TAPE avGFP · separate test protocol", exact: true }).press("Enter");
    await expect(page).toHaveURL(demo("reporter-tape-av-gfp.html"));
    await expect(page.getByRole("heading", { level: 1, name: "TAPE avGFP fluorescence test set" })).toBeVisible();
    await expect(page.getByText(/held-out test set.*log-fluorescence intensity.*not top-decile recall/)).toBeVisible();
    await expect(page.getByText(/same underlying avGFP assay.*different protocol.*not pooled or directly compared/)).toBeVisible();
    await expect(page.getByRole("table")).toHaveCount(1);
    const table = page.getByRole("table", { name: "TAPE Table 2 · Fluorescence", exact: true });
    await expect(table.getByRole("columnheader")).toHaveText(["Method", "Spearman ρ"]);
    await expect(table.locator('th[scope="rowgroup"]')).toHaveText(["No Pretrain", "Pretrain", "Baseline features"]);
    await expect(table.locator('th[scope="row"]')).toHaveText([
      "Transformer", "LSTM", "ResNet", "Transformer", "LSTM", "ResNet",
      "Bepler et al. [11]", "Alley et al. [12]", "One-hot", "Alignment",
    ]);
    await expect(table.getByRole("cell")).toHaveText(["0.22", "0.21", "-0.28", "0.68", "0.67", "0.21", "0.33", "0.67", "0.14", "N/A"]);
    await expect(table).toHaveAccessibleDescription(/N\/A is shown as published, not treated as zero/);

    const proceedings = "https://proceedings.neurips.cc/paper_files/paper/2019/file/37f65c068b7723cd7809ee2d31d7861c-Paper.pdf";
    await expect(page.getByRole("link", { name: "Table 2: published fluorescence results" })).toHaveAttribute("href", proceedings + "#page=8");
    await expect(page.getByRole("link", { name: "Task 4: fluorescence test protocol" })).toHaveAttribute("href", proceedings + "#page=5");
    await expect(page.getByRole("link", { name: "Original avGFP assay: Sarkisyan et al." })).toHaveAttribute("href", "https://doi.org/10.1038/nature17995");
    await expect(page.locator("script, iframe, form, input, button, select, textarea")).toHaveCount(0);
    await page.getByRole("link", { name: "Back to the ProteinGym reporter panel" }).press("Enter");
    await expect(page).toHaveURL(panelUrl);
    await expect(page.getByRole("table")).toHaveCount(5);
    expect(external).toEqual([]);
  });

  test("keeps the three published eqFP611 readouts separate and preserves a real zero", async ({ page }) => {
    const external = [];
    page.on("request", request => {
      if (/^https?:/.test(request.url())) external.push(request.url());
    });
    const panelUrl = demo("reporter-panel.html");
    await page.goto(panelUrl);
    await page.getByRole("link", { name: "CombinGym eqFP611 · separate optical readouts", exact: true }).press("Enter");
    await expect(page).toHaveURL(demo("reporter-combingym-eqfp611.html"));
    await expect(page.getByRole("heading", { level: 1, name: "CombinGym eqFP611 fluorescence readouts" })).toBeVisible();
    await expect(page.getByText(/one reporter study.*three separate optical readouts/i)).toBeVisible();
    await expect(page.getByText(/Combined fluorescence is the publisher.s outcome label/i)).toBeVisible();
    await expect(page.getByText(/not pooled.*directly compared.*ProteinGym or TAPE/)).toBeVisible();
    await expect(page.getByText(/NDCG .* is not ProteinGym Top 10% recall.*does not report recall/)).toBeVisible();
    await expect(page.getByText("0-vs-rest", { exact: true })).toBeVisible();
    await expect(page.getByRole("table")).toHaveCount(6);

    const outcomes = [
      ["blue", "Blue fluorescence", "27–31", ["-0.38", "-0.46", "0.43", "0.22", "0.50"], ["0.06", "0.06", "0.62", "0.13", "0.71"]],
      ["combined", "Combined fluorescence", "32–36", ["-0.07", "-0.15", "0.22", "0.05", "0.25"], ["0.45", "0.41", "0.61", "0.12", "0.69"]],
      ["red", "Red fluorescence", "37–41", ["0.18", "0.22", "-0.34", "0", "-0.29"], ["0.57", "0.52", "0.05", "0.21", "0.05"]],
    ];
    const labels = ["EVmutation", "DeepSequence", "ESM-1b", "ESM-1v", "BLOSUM62"];
    for (const [id, name, rows, spearman, ndcg] of outcomes) {
      const section = page.locator("#" + id);
      await expect(section.getByText("fluorescence_" + id + " · Sheet1 rows " + rows, { exact: true })).toBeVisible();
      await expect(section.getByRole("heading", { level: 2, name, exact: true })).toBeVisible();
      await expect(section.getByRole("table")).toHaveCount(2);
      for (const [metric, column, values] of [["Spearman", "Spearman ρ", spearman], ["NDCG", "NDCG (as published)", ndcg]]) {
        const table = section.getByRole("table", { name: name + " · published " + metric, exact: true });
        await expect(table.getByRole("columnheader")).toHaveText(["Published baseline label", column]);
        await expect(table.getByRole("rowheader")).toHaveText(labels);
        await expect(table.getByRole("cell")).toHaveText(values);
      }
    }
    const redSpearman = page.getByRole("table", { name: "Red fluorescence · published Spearman", exact: true });
    const measuredZero = redSpearman.getByRole("row").filter({
      has: page.getByRole("rowheader", { name: "ESM-1v", exact: true }),
    }).getByRole("cell");
    await expect(measuredZero).toHaveText("0");
    const workbook = "https://github.com/sitonglab/CombinGym/blob/c5dccd514a9acfe1089a5f1555faea98afd78019/Benchmarks/Spearman/0-vs-rest_Spearman.xlsx";
    await expect(page.getByRole("link", { name: "Pinned CombinGym Spearman workbook" })).toHaveAttribute("href", workbook);
    await expect(page.getByRole("link", { name: "Pinned CombinGym NDCG workbook" })).toHaveAttribute("href", workbook.replace("/Spearman/0-vs-rest_Spearman.xlsx", "/NDCG/0-vs-rest_NDCG.xlsx"));
    await expect(page.getByText("7bd7f8e68abcbb9cee10a9faa04eb2c362ecac205830051a0e8f93b2c6c43712", { exact: true })).toBeVisible();
    await expect(page.getByText("6e5c9d4022ddc9061e1e77d8891fcd7c8c7c13b417b394acd36b006b368aa066", { exact: true })).toBeVisible();
    await expect(page.getByRole("link", { name: "CombinGym preprint (version 1)" })).toHaveAttribute("href", "https://www.biorxiv.org/content/10.64898/2026.03.24.714074v1");
    await expect(page.getByRole("link", { name: /Original optical assay/ })).toHaveAttribute("href", "https://doi.org/10.1038/s41467-019-12130-8");
    await expect(page.getByRole("cell", { name: /Unreported|N\/A/ })).toHaveCount(0);
    await expect(page.locator("script, iframe, form, input, button, select, textarea")).toHaveCount(0);
    await page.getByRole("link", { name: "Back to the ProteinGym reporter panel" }).press("Enter");
    await expect(page).toHaveURL(demo("reporter-panel.html"));
    await expect(page.getByRole("table")).toHaveCount(5);
    expect(external).toEqual([]);
  });
});
