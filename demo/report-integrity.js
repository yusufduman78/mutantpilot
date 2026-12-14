"use strict";

// Hash the bytes delivered to the browser. Never parse or render the selected HTML.
const reportIntegrity = (() => {
    const format = "mutantpilot-report-manifest";
    const marker = '<meta name="mutantpilot-workspace-report" content="1">';

    async function manifest(bytes) {
        if (!globalThis.crypto?.subtle) {
            throw new Error("SHA-256 is unavailable. Try a modern browser on localhost.");
        }
        const digest = await crypto.subtle.digest("SHA-256", bytes);
        const sha256 = Array.from(new Uint8Array(digest), b => b.toString(16).padStart(2, "0")).join("");
        return { format, version: 1, bytes: bytes.byteLength, sha256 };
    }

    async function verify(bytes, text) {
        let supplied;
        try {
            supplied = JSON.parse(text);
        } catch {
            throw new Error("Cannot read the manifest. Choose the companion JSON file.");
        }
        if (supplied?.format !== format || supplied.version !== 1 ||
            !Number.isSafeInteger(supplied.bytes) || supplied.bytes < 1 ||
            typeof supplied.sha256 !== "string" || !/^[a-f0-9]{64}$/.test(supplied.sha256) ||
            Object.keys(supplied).length !== 4) {
            throw new Error("Unsupported manifest. Choose the version 1 manifest downloaded with this HTML.");
        }
        const actual = await manifest(bytes);
        if (actual.bytes !== supplied.bytes || actual.sha256 !== supplied.sha256) {
            throw new Error("Mismatch. The report changed or the manifest belongs to a different export.");
        }
        if (!new TextDecoder().decode(bytes.slice(0, 512)).includes(marker)) {
            throw new Error("Report metadata unavailable. Choose a current workspace report and its manifest.");
        }
        return actual.sha256;
    }

    return { manifest, verify, marker };
})();

if (typeof module !== "undefined") module.exports = reportIntegrity;
if (typeof window !== "undefined") window.reportIntegrity = reportIntegrity;
