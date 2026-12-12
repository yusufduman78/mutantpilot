"use strict";

(() => {
    const fileInput = document.querySelector("#generated-report");
    const status = document.querySelector("#generated-report-status");
    const host = document.querySelector("#generated-report-host");
    const elements = new Set("main header p h1 h2 section dl div dt dd table thead tr th tbody td details summary strong code".split(" "));

    function copyReport(node, output) {
        if (node.nodeType === Node.TEXT_NODE) {
            output.append(document.createTextNode(node.textContent));
            return;
        }
        if (!elements.has(node.localName)) return;

        const element = document.createElement(node.localName);
        for (const name of ["id", "scope", "aria-labelledby"]) {
            if (node.hasAttribute(name)) element.setAttribute(name, node.getAttribute(name));
        }
        for (const child of node.childNodes) copyReport(child, element);
        output.append(element);
    }

    function preview(source) {
        const parsed = document.createElement("template");
        parsed.innerHTML = source;
        const main = parsed.content.querySelector("main");
        const title = parsed.content.querySelector("title")?.textContent;
        if (!/^MutantPilot · avGFP study · Fold [1-5]$/.test(title ?? "") || !main ||
            !["study-setup", "shortlist-title", "metric-title", "reveal-title", "provenance-title"]
                .every(id => main.querySelector("#" + id))) {
            throw new Error("Choose an HTML report produced by the standalone avGFP study command.");
        }

        const clean = document.createElement("template");
        copyReport(main, clean.content);
        const header = `<!doctype html><html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; style-src 'unsafe-inline'; base-uri 'none'; form-action 'none'">
<title>Generated avGFP report</title>
<style>
body { margin: 1rem; font: 1rem/1.5 system-ui, sans-serif; color: #172d25; overflow-wrap: anywhere; }
h1, h2 { font-family: Georgia, serif; }
table { width: 100%; border-collapse: collapse; }
th, td { text-align: start; padding: .35rem; border-bottom: 1px solid #dce2d8; }
summary { cursor: pointer; padding-block: .75rem; font-weight: bold; }
</style></head><body>`;
        return header + clean.innerHTML + "</body></html>";
    }

    fileInput.addEventListener("change", async () => {
        const file = fileInput.files[0];
        if (!file) return;
        try {
            if (file.size > 1024 * 1024) throw new Error("Choose an HTML report smaller than 1 MiB.");
            const html = await file.text();
            if (file !== fileInput.files[0]) return;
            const report = preview(html);
            const frame = document.createElement("iframe");
            frame.className = "report-preview";
            frame.id = "generated-report-preview";
            frame.title = "Generated avGFP study report";
            frame.setAttribute("sandbox", "");
            frame.srcdoc = report;
            host.replaceChildren(frame);
            status.textContent = `Opened “${file.name}”.`;
        } catch (error) {
            if (file === fileInput.files[0]) status.textContent = error.message;
        } finally {
            if (file === fileInput.files[0]) fileInput.value = "";
        }
    });
})();
