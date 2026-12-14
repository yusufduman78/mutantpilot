#!/usr/bin/env node
// Build docs/course-report.pdf (A4) from docs/course-report.md.
//
// Requires pandoc (tested with 3.1.3 and 3.9) on PATH and Playwright with Chromium
// (tests/browser installs both; set CHROMIUM_PATH to use another Chromium).
//
//   node scripts/build_course_report_pdf.cjs
//
// Images are embedded from the repository. Relative links to other repository
// files become links to the same files on GitHub, so they still work in the PDF.
// GIFs are not embedded: the report shows a PNG poster and links to each GIF.

"use strict";

const { execFileSync } = require("node:child_process");
const fs = require("node:fs");
const os = require("node:os");
const path = require("node:path");

const ROOT = path.resolve(__dirname, "..");
const SOURCE = path.join(ROOT, "docs", "course-report.md");
const OUTPUT = path.join(ROOT, "docs", "course-report.pdf");
const REPO_URL = "https://github.com/yusufduman78/mutantpilot/blob/main/";

function loadPlaywright() {
  for (const candidate of ["playwright", path.join(ROOT, "tests", "browser", "node_modules", "playwright"),
    path.join(ROOT, "tests", "browser", "node_modules", "@playwright", "test")]) {
    try {
      return require(candidate);
    } catch (error) {
      if (error.code !== "MODULE_NOT_FOUND") throw error;
    }
  }
  throw new Error("Playwright not found: run npm --prefix tests/browser ci first.");
}

const CSS = `
@page { size: A4; margin: 18mm 16mm 20mm 16mm; }
body { font-family: "DejaVu Sans", "Segoe UI", Arial, sans-serif; font-size: 10.5pt; line-height: 1.45;
  color: #1f2933; max-width: none; margin: 0; }
h1 { font-size: 20pt; color: #0b3c5d; margin: 0 0 6pt; }
h2 { font-size: 14pt; color: #0b3c5d; border-bottom: 1px solid #c9d6df; padding-bottom: 3pt;
  margin-top: 18pt; break-after: avoid; }
h3 { font-size: 11.5pt; color: #0b3c5d; break-after: avoid; }
p, li { orphans: 3; widows: 3; }
a { color: #0f6e7a; text-decoration: none; word-break: break-word; }
code { font-family: "DejaVu Sans Mono", Consolas, monospace; font-size: 9pt; background: #f2f5f7;
  padding: 0 2pt; border-radius: 2pt; word-break: break-word; }
pre { background: #f2f5f7; padding: 6pt 8pt; font-size: 8.5pt; white-space: pre-wrap; break-inside: avoid; }
pre code { background: none; padding: 0; }
table { border-collapse: collapse; width: 100%; margin: 8pt 0; font-size: 9pt; break-inside: auto; }
tr, table:not(:has(img)), li:not(:has(ol, ul)) { break-inside: avoid; }
#research-question { break-before: page; }
th, td { border: 1px solid #c9d6df; padding: 2.4pt 5pt; vertical-align: top; }
th { background: #e8eef2; text-align: left; }
img { max-width: 100%; max-height: 120mm; display: block; margin: 6pt auto; break-inside: avoid; }
td img { max-height: 60mm; }
blockquote { border-left: 3pt solid #c9d6df; margin-left: 0; padding-left: 8pt; color: #52606d; }
`;

function rewriteLinks(html) {
  return html.replace(/href="([^"]+)"/g, (match, href) => {
    if (/^(https?:|mailto:|#)/.test(href)) return match;
    const [target, anchor] = href.split("#");
    if (path.resolve(ROOT, "docs", target) === SOURCE) return anchor ? `href="#${anchor}"` : match;
    const relative = path.relative(ROOT, path.resolve(ROOT, "docs", target)).split(path.sep).join("/");
    return `href="${REPO_URL}${relative}${anchor ? `#${anchor}` : ""}"`;
  });
}

async function main() {
  const workDir = fs.mkdtempSync(path.join(os.tmpdir(), "mutantpilot-report-"));
  const htmlPath = path.join(workDir, "course-report.html");
  const cssPath = path.join(workDir, "report.css");
  fs.writeFileSync(cssPath, CSS);
  execFileSync("pandoc", [
    SOURCE, "--from", "gfm", "--to", "html5", "--standalone", "--embed-resources",
    "--resource-path", path.join(ROOT, "docs"), "--css", cssPath,
    "--metadata", "pagetitle=MutantPilot course report", "--output", htmlPath,
  ], { stdio: "inherit" });
  fs.writeFileSync(htmlPath, rewriteLinks(fs.readFileSync(htmlPath, "utf8")));

  const { chromium } = loadPlaywright();
  const browser = await chromium.launch(process.env.CHROMIUM_PATH ? { executablePath: process.env.CHROMIUM_PATH } : {});
  try {
    const page = await browser.newPage();
    const external = [];
    page.on("request", (request) => {
      if (!/^(file|data):/.test(request.url())) external.push(request.url());
    });
    await page.goto(`file://${htmlPath}`, { waitUntil: "load" });
    if (external.length) throw new Error(`Report requested network resources: ${external.join(", ")}`);
    await page.pdf({
      path: OUTPUT, format: "A4", printBackground: true, preferCSSPageSize: true,
      displayHeaderFooter: true, headerTemplate: "<span></span>",
      footerTemplate: '<div style="width:100%;font-size:8px;color:#52606d;text-align:center;">'
        + 'MutantPilot · CENG461 · Group 16 · <span class="pageNumber"></span> / <span class="totalPages"></span></div>',
    });
  } finally {
    await browser.close();
    fs.rmSync(workDir, { recursive: true, force: true });
  }
  console.log(`Wrote ${path.relative(ROOT, OUTPUT)}`);
}

main().catch((error) => {
  console.error(error);
  process.exit(1);
});
