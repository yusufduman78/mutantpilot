"use strict";

(() => {
    const html = document.getElementById("check-html");
    const json = document.getElementById("check-manifest");
    const status = document.getElementById("check-status");
    let revision = 0;

    async function check() {
        const current = ++revision;
        const report = html.files[0];
        const manifest = json.files[0];
        status.textContent = "";
        status.removeAttribute("data-result");
        if (!report || !manifest) {
            status.textContent = report ? "Not verified. Without a manifest the integrity check is unavailable."
                : "Choose the matching workspace HTML report.";
            return;
        }
        status.textContent = "Checking the report on this device…";
        try {
            if (report.size > 1024 * 1024 || manifest.size > 4096) {
                throw new Error("Choose an HTML report up to 1 MiB and a manifest up to 4 KiB.");
            }
            const digest = await window.reportIntegrity.verify(await report.arrayBuffer(), await manifest.text());
            if (current !== revision) return;
            status.dataset.result = "match";
            status.textContent = "Match. The report bytes match this manifest. SHA-256 " + digest;
        } catch (error) {
            if (current !== revision) return;
            status.dataset.result = "error";
            status.textContent = error.message;
        }
    }

    html.addEventListener("change", check);
    json.addEventListener("change", check);
})();
