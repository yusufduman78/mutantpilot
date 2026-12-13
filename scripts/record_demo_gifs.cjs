// Record the presentation GIFs and their poster images from the offline demo (#37).
//
// Usage, from the repository root, after `npm ci --prefix tests/browser`:
//   node scripts/record_demo_gifs.cjs
// Needs ffmpeg on PATH. Set CHROMIUM_PATH to use a specific Chromium binary.
// Frames come from the Chromium screencast, so Playwright's own video ffmpeg is not needed.
// Writes docs/images/demo/<name>.gif and <name>.png (the final state of each flow).
"use strict";

const { createRequire } = require("node:module");
const { execFileSync } = require("node:child_process");
const fs = require("node:fs");
const os = require("node:os");
const path = require("node:path");
const { pathToFileURL } = require("node:url");

const root = path.resolve(__dirname, "..");
const { chromium } = createRequire(path.join(root, "tests", "browser", "package.json"))("@playwright/test");
const demo = path.join(root, "demo");
const output = path.join(root, "docs", "images", "demo");
const size = { width: 1280, height: 720 };
const GIF_WIDTH = 960;
const GIF_FPS = 10;
const MAX_GIF_BYTES = 2.5 * 1024 * 1024;

const pause = (page, ms) => page.waitForTimeout(ms);
const page = name => pathToFileURL(path.join(demo, name)).href;

async function scrollTo(target, block = "start") {
    await target.evaluate((node, where) => node.scrollIntoView({ behavior: "smooth", block: where }), block);
    await target.page().waitForTimeout(900);
}

const pages = {
    "history-reveal": "history.html",
    "disagreement-fold2": "disagreement.html",
    "benchmark-metrics": "benchmark.html",
    "explorer-sources": "explorer.html",
};

// Each flow starts on its loaded page, so the first GIF frame is never blank.
const flows = {
    // G1: the prepared Fold 2 history study, from sealed to revealed.
    async "history-reveal"(tab) {
        await tab.locator("#scenario").selectOption({ label: "Fold 2 · 25 selections" });
        await pause(tab, 1200);
        await tab.getByRole("button", { name: "Load scenario" }).click();
        await tab.getByText("3 of 25", { exact: false }).first().waitFor();
        await pause(tab, 1500);
        const reveal = tab.getByRole("button", { name: "Reveal measurements" });
        await scrollTo(reveal, "center");
        await pause(tab, 1200);
        await reveal.click();
        await pause(tab, 1200);
        await scrollTo(tab.locator(".history-reveal"), "start");
        await pause(tab, 3000);
    },
    // G2: the Fold 2 case where rank agreement and the shortlist disagree.
    async "disagreement-fold2"(tab) {
        await pause(tab, 800);
        await tab.getByRole("button", { name: "Compare fold 2 shortlists" }).click();
        await pause(tab, 1200);
        await scrollTo(tab.locator("#summary"), "start");
        await pause(tab, 2500);
        await scrollTo(tab.locator("#plot"), "center");
        await pause(tab, 2500);
        await scrollTo(tab.locator("#summary"), "center");
        await pause(tab, 2500);
    },
    // G3: the two metrics on both assays, then the conflict panel.
    async "benchmark-metrics"(tab) {
        await pause(tab, 1500);
        const metric = tab.locator("#metric");
        const options = await metric.locator("option").evaluateAll(nodes => nodes.map(node => node.value));
        await metric.selectOption(options[1]);
        await pause(tab, 2000);
        await tab.locator("#assay").selectOption("cgreGFP");
        await pause(tab, 2000);
        await metric.selectOption(options[0]);
        await pause(tab, 1500);
        const conflicts = tab.locator("#conflict-details");
        await scrollTo(conflicts, "start");
        await conflicts.locator(":scope > summary").click();
        await pause(tab, 3500);
    },
    // G4: filters, the assay switch and the source evidence in the dataset explorer.
    async "explorer-sources"(tab) {
        await pause(tab, 1200);
        const evidence = tab.locator("#source-evidence");
        await evidence.locator(":scope > summary").click();
        await pause(tab, 2500);
        await evidence.locator(":scope > summary").click();
        await tab.locator("#fold-filter").selectOption("2");
        await pause(tab, 1000);
        await tab.locator("#variant-search").pressSequentially("Y66", { delay: 180 });
        await pause(tab, 2000);
        await tab.getByRole("button", { name: "Clear filters" }).click();
        await tab.locator("#assay").selectOption("cgreGFP");
        await pause(tab, 1500);
        await evidence.locator(":scope > summary").click();
        await scrollTo(evidence, "start");
        await pause(tab, 3000);
    },
};

// Collect screencast frames with their timestamps while a flow runs.
async function recordFrames(tab, dir) {
    const session = await tab.context().newCDPSession(tab);
    const frames = [];
    session.on("Page.screencastFrame", async ({ data, metadata, sessionId }) => {
        const file = path.join(dir, `frame-${String(frames.length).padStart(5, "0")}.png`);
        fs.writeFileSync(file, Buffer.from(data, "base64"));
        frames.push({ file, time: metadata.timestamp });
        await session.send("Page.screencastFrameAck", { sessionId }).catch(() => {});
    });
    await session.send("Page.startScreencast", { format: "png", maxWidth: size.width, maxHeight: size.height, everyNthFrame: 1 });
    return async () => {
        await session.send("Page.stopScreencast");
        await session.detach();
        return frames;
    };
}

// Hold each frame until the next one arrived, so the GIF keeps real time.
function toGif(frames, end, dir, gif) {
    const list = frames.map((frame, index) => {
        const next = index + 1 < frames.length ? frames[index + 1].time : end;
        return `file '${frame.file}'\nduration ${Math.max(0.02, next - frame.time).toFixed(3)}`;
    });
    list.push(`file '${frames[frames.length - 1].file}'`);
    const concat = path.join(dir, "frames.txt");
    fs.writeFileSync(concat, list.join("\n") + "\n");
    const filter = `fps=${GIF_FPS},scale=${GIF_WIDTH}:-1:flags=lanczos,split[a][b];` +
        "[a]palettegen=max_colors=128:stats_mode=full[p];[b][p]paletteuse=dither=none:diff_mode=rectangle";
    execFileSync("ffmpeg", ["-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", concat,
        "-filter_complex", filter, "-loop", "0", gif]);
}

async function main() {
    const only = process.argv.slice(2);
    fs.mkdirSync(output, { recursive: true });
    const browser = await chromium.launch(process.env.CHROMIUM_PATH ? { executablePath: process.env.CHROMIUM_PATH } : {});
    try {
        for (const [name, flow] of Object.entries(flows)) {
            if (only.length && !only.includes(name)) continue;
            const scratch = fs.mkdtempSync(path.join(os.tmpdir(), "mutantpilot-gifs-"));
            const context = await browser.newContext({ viewport: size });
            const tab = await context.newPage();
            const external = [];
            tab.on("request", request => {
                if (!request.url().startsWith("file:")) external.push(request.url());
            });
            await tab.goto(page(pages[name]));
            await tab.getByRole("heading", { level: 1 }).waitFor();
            const stop = await recordFrames(tab, scratch);
            await flow(tab);
            await tab.screenshot({ path: path.join(output, `${name}.png`) });
            const frames = await stop();
            const end = frames.length ? frames[frames.length - 1].time + 0.5 : 0;
            await context.close();
            if (external.length) throw new Error(`${name} made network requests: ${external.join(", ")}`);
            if (frames.length < 2) throw new Error(`${name} recorded ${frames.length} frames.`);
            const gif = path.join(output, `${name}.gif`);
            toGif(frames, end, scratch, gif);
            fs.rmSync(scratch, { recursive: true, force: true });
            const bytes = fs.statSync(gif).size;
            if (bytes > MAX_GIF_BYTES) throw new Error(`${name}.gif is ${bytes} bytes, over ${MAX_GIF_BYTES}.`);
            console.log(`${name}.gif ${(bytes / 1024 / 1024).toFixed(2)} MB, ${(end - frames[0].time).toFixed(1)} s`);
        }
    } finally {
        await browser.close();
    }
}

main().catch(error => {
    console.error(error);
    process.exitCode = 1;
});
