// Convert the editable course report to the Gazi FBE course-report PDF.
// Requires Pandoc 3.8 and Typst 0.15.1 (set TYPST_PATH to a custom executable).
//   node scripts/build_course_report_pdf.cjs

"use strict";

const { execFileSync } = require("node:child_process");
const fs = require("node:fs");
const path = require("node:path");

const ROOT = path.resolve(__dirname, "..");
const DOCS = path.join(ROOT, "docs");
const SOURCE = path.join(DOCS, "course-report.md");
const OUTPUT = path.join(DOCS, "course-report.pdf");
const REPO_URL = "https://github.com/yusufduman78/mutantpilot/blob/main/";

function convert(markdown) {
  const typst = execFileSync("pandoc", [
    "--from=markdown+pipe_tables+table_captions+implicit_figures",
    "--to=typst", "--shift-heading-level-by=-1",
  ], { input: markdown, encoding: "utf8", maxBuffer: 4 * 1024 * 1024 });

  let chapter = 0;
  return typst
    .replace(/#link\("([^"]+)"\)/g, (match, href) => {
      if (/^(https?:|mailto:|#)/.test(href)) return match;
      const [target, anchor] = href.split("#");
      const relative = path.relative(ROOT, path.resolve(DOCS, target)).split(path.sep).join("/");
      return `#link("${REPO_URL}${relative}${anchor ? `#${anchor}` : ""}")`;
    })
    .replace(/^= (References|Appendix [AB][^\n]*)$/gm,
      (_, heading) => `#heading(level: 1, numbering: none)[${heading.toUpperCase()}]`)
    .replace(/^= (.+)\n(<[^>]+>)$/gm, (_, heading, label) => {
      chapter += 1;
      return `= ${heading.toUpperCase()}\n${label}\n#set figure(numbering: n => "${chapter}." + str(n))`;
    })
    .replace(/^== (Offline verification suite.*|Full two-assay research reproduction|Optional sequence-feature ablation.*)$/gm,
      (_, heading) => {
        const number = heading.startsWith("Offline") ? 1 : heading.startsWith("Full") ? 2 : 3;
        return `#heading(level: 2, numbering: none)[A.${number}. ${heading}]`;
      });
}

function main() {
  const source = fs.readFileSync(SOURCE, "utf8");
  const title = source.match(/^# (.+)$/m)[1];
  const subtitle = source.match(/^CENG461 .+$/m)[0];
  const authors = ["Yusuf Duman", "Ahmet Emir Coşkun", "İshak Bedir Yorgancı"];
  const abstract = source.match(/## Abstract\n([\s\S]+?)\n## Özet/)[1];
  const ozet = source.match(/## Özet\n([\s\S]+?)\n## Introduction/)[1];
  const body = source.slice(source.indexOf("## Introduction"));
  const input = path.join(DOCS, `.course-report-${process.pid}.typ`);

  // The generated Typst file lives alongside the Markdown so relative image
  // references work. It is removed even when compilation fails.
  const typst = [
    '#import "../scripts/templates/course-report.typ": report',
    '#show: body => report(',
    `  ${JSON.stringify(title)},`,
    `  (${authors.map((author) => JSON.stringify(author)).join(", ")}),`,
    `  ${JSON.stringify(subtitle)},`,
    `  [${convert(abstract)}],`,
    `  [${convert(ozet)}],`,
    '  body,',
    ')',
    convert(body),
  ].join("\n");

  try {
    fs.writeFileSync(input, typst);
    execFileSync(process.env.TYPST_PATH || "typst", [
      "compile", "--root", ROOT, input, OUTPUT,
    ], { stdio: "inherit" });
  } finally {
    fs.rmSync(input, { force: true });
  }
  console.log(`Wrote ${path.relative(ROOT, OUTPUT)}`);
}

main();
