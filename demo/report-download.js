"use strict";

window.downloadStudyReport = function (getRecord, status) {
    try {
        const { html, filename } = window.MUTANTPILOT_REPORT.createReport(getRecord(), {
            data: window.AVGFP_DEMO, study: window.AVGFP_STUDY, history: window.AVGFP_HISTORY,
        }, new Date());
        const link = document.createElement("a");
        const url = URL.createObjectURL(new Blob([html], { type: "text/html;charset=utf-8" }));
        try {
            link.href = url;
            link.download = filename;
            link.click();
        } finally {
            setTimeout(() => URL.revokeObjectURL(url), 1000);
        }
        status.textContent = "Report download started: " + filename;
    } catch (error) {
        status.textContent = "Could not export HTML report. " + error.message;
    }
};
