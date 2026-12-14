"use strict";

window.downloadStudyReport = async function (getRecord, status) {
    try {
        const { html, filename } = window.MUTANTPILOT_REPORT.createReport(getRecord(), {
            data: window.AVGFP_DEMO, study: window.AVGFP_STUDY, history: window.AVGFP_HISTORY,
            historyVersion: window.MUTANTPILOT_LIBRARY?.HISTORY_VERSION,
        }, new Date());
        const link = document.createElement("a");
        const file = new Blob([html], { type: "text/html;charset=utf-8" });
        const url = URL.createObjectURL(file);
        try {
            link.href = url;
            link.download = filename;
            link.click();
        } finally {
            setTimeout(() => URL.revokeObjectURL(url), 1000);
        }
        status.textContent = "Report download started: " + filename + " ";
        const pending = document.createElement("span");
        pending.textContent = "Preparing manifest…";
        status.append(pending);
        // Only replace this export's placeholder. A newer export may have cleared it.
        try {
            const manifest = await window.reportIntegrity.manifest(await file.arrayBuffer());
            const companion = document.createElement("a");
            companion.download = filename.replace(/\.html$/, ".manifest.json");
            companion.href = "data:application/json;charset=utf-8," +
                encodeURIComponent(JSON.stringify(manifest, null, 2) + "\n");
            companion.textContent = "Download verification manifest";
            pending.replaceWith(companion);
        } catch (error) {
            pending.textContent = "Manifest unavailable. " + error.message;
        }
    } catch (error) {
        status.textContent = "Could not export HTML report. " + error.message;
    }
};
