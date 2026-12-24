const { spawn } = require("node:child_process");
const { once } = require("node:events");
const path = require("node:path");
const { createInterface } = require("node:readline");
const { pathToFileURL } = require("node:url");
const { test, expect } = require("@playwright/test");

const demo = name => pathToFileURL(path.resolve(__dirname, "../../demo", name)).href;
const titles = [
    "The research question",
    "Two archived GFP scans",
    "An individual example: one held-out fold",
    "The aggregate: every fold, every split",
    "Two measures can disagree",
    "What this evidence cannot show",
];

// A saved study and an active draft that the introduction must leave exactly as they were.
const library = JSON.stringify([{ id: "kept", title: "Kept study", updatedAt: "2026-12-01T00:00:00.000Z" }]);
const draft = JSON.stringify({ fold: "1", budget: "10", revealed: false });

function watch(page) {
    const problems = [];
    page.on("pageerror", error => problems.push(error.message));
    page.on("console", message => {
        if (message.type() === "error") problems.push(message.text());
    });
    page.on("request", request => {
        if (/^https?:/.test(request.url()) && !request.url().startsWith("http://127.0.0.1:")) problems.push(request.url());
    });
    return problems;
}

async function seedStorage(page) {
    await page.goto(demo("workspace.html"));
    await page.evaluate(([saved, active]) => {
        localStorage.setItem("mutantpilot.study-library.v1", saved);
        sessionStorage.setItem("mutantpilot.active.v1.history", active);
    }, [library, draft]);
}

const storage = page => page.evaluate(() => ({
    local: Object.fromEntries(Object.entries(localStorage)),
    session: Object.fromEntries(Object.entries(sessionStorage)),
}));

async function expectStep(page, index) {
    await expect(page.locator("#tour-counter")).toHaveText(`Step ${index + 1} of ${titles.length}`);
    await expect(page.locator("#tour-step-title")).toHaveText(titles[index]);
    await expect(page.locator("#tour-progress")).toHaveJSProperty("value", index + 1);
}

test("a first-time reader completes the introduction from the workspace without changing saved work", async ({ page }) => {
    const problems = watch(page);
    await seedStorage(page);
    const before = await storage(page);
    await page.getByRole("link", { name: "Start the guided introduction" }).click();
    await expectStep(page, 0);
    await expect(page.getByRole("button", { name: "Back" })).toBeDisabled();
    await expect(page.getByRole("button", { name: "Restart" })).toBeHidden();
    for (let index = 1; index < titles.length; index++) {
        await page.getByRole("button", { name: "Next" }).click();
        await expectStep(page, index);
        await expect(page.locator("#tour-step-title")).toBeFocused();
        await expect(page).toHaveURL(demo("tour.html") + `#step-${index + 1}`);
    }
    await expect(page.locator("#tour-step-caution")).toBeHidden();
    await page.getByRole("button", { name: "Finish" }).click();
    await expect(page.locator("#tour-counter")).toHaveText("Introduction complete");
    await expect(page.getByRole("heading", { name: "You are ready to start" })).toBeFocused();
    await expect(page.getByRole("button", { name: "Next" })).toBeHidden();
    // The tour loads no archived measurements, so it cannot show a sealed outcome.
    const scripts = await page.locator("script[src]").evaluateAll(items => items.map(item => item.getAttribute("src")));
    expect(scripts).toEqual(["tour-logic.js", "tour-ui.js"]);
    await page.getByRole("link", { name: "Go to the workspace" }).click();
    await expect(page).toHaveURL(demo("workspace.html"));
    expect(await storage(page)).toEqual(before);
    expect(problems).toEqual([]);
});

test("Exit leaves early, Back and Restart return to the start, and the hash survives a reload", async ({ page }) => {
    const problems = watch(page);
    await seedStorage(page);
    const before = await storage(page);
    await page.goto(demo("tour.html") + "#step-3");
    await expectStep(page, 2);
    await page.reload();
    await expectStep(page, 2);
    await page.getByRole("button", { name: "Back" }).click();
    await expectStep(page, 1);
    await expect(page.locator("#tour-step-caution")).toContainText("Keep it off screen");
    await page.goBack();
    await expectStep(page, 2);
    await page.getByRole("button", { name: "Restart" }).click();
    await expectStep(page, 0);
    await page.goto(demo("tour.html") + "#step-99");
    await expectStep(page, 0);
    await page.goto(demo("tour.html") + "#step-4");
    await page.getByRole("link", { name: "Exit" }).click();
    await expect(page).toHaveURL(demo("workspace.html"));
    await expect(page.getByRole("heading", { level: 1 })).toHaveText("GFP study workspace");
    expect(await storage(page)).toEqual(before);
    expect(problems).toEqual([]);
});

test("the introduction works with the keyboard alone", async ({ page }) => {
    await page.goto(demo("tour.html"));
    await page.locator(".skip-link").focus();
    await page.keyboard.press("Enter");
    await expect(page.locator("#main-content")).toBeFocused();
    // The skip link changes the hash too; it must not move the tour.
    await page.goto(demo("tour.html") + "#step-2");
    await page.locator(".skip-link").focus();
    await page.keyboard.press("Enter");
    await expectStep(page, 1);
    await page.goto(demo("tour.html"));
    await page.locator("#main-content").focus();
    await page.keyboard.press("ArrowRight");
    await expectStep(page, 1);
    await page.keyboard.press("ArrowRight");
    await page.keyboard.press("ArrowLeft");
    await expectStep(page, 1);
    const next = page.getByRole("button", { name: "Next" });
    await next.focus();
    await page.keyboard.press("Enter");
    await expectStep(page, 2);
    // Arrow keys on a focused control keep their normal meaning.
    await next.focus();
    await page.keyboard.press("ArrowRight");
    await expectStep(page, 2);
    await expect(next).toBeFocused();
    const outline = await next.evaluate(node => getComputedStyle(node).outlineStyle);
    expect(outline).not.toBe("none");
});

test("narrow screens and reduced motion keep every step readable without horizontal scrolling", async ({ browser }) => {
    const context = await browser.newContext({ viewport: { width: 390, height: 844 }, reducedMotion: "reduce" });
    const page = await context.newPage();
    const problems = watch(page);
    await page.goto(demo("tour.html"));
    for (let index = 0; index <= titles.length; index++) {
        expect(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth), `step ${index + 1}`).toBe(true);
        if (index < titles.length) {
            await expect(page.locator("#tour-step")).toHaveCSS("animation-name", "none");
            await page.locator("#tour-next").click();
        }
    }
    await expect(page.locator("#tour-done")).toBeVisible();
    expect(problems).toEqual([]);
    await context.close();
});

test("the loopback launcher serves the introduction", async ({ browser }) => {
    const python = process.env.PYTHON || (process.platform === "win32" ? "python" : "python3");
    const server = spawn(python, [path.resolve(__dirname, "../../scripts/launch_workspace.py"), "--port", "0"], { windowsHide: true });
    const lines = createInterface({ input: server.stdout });
    try {
        await once(server, "spawn");
        let origin;
        for await (const line of lines) {
            origin = line.match(/^Open (http:\/\/127\.0\.0\.1:\d+)\//)?.[1];
            if (origin) break;
        }
        expect(origin).toBeTruthy();
        const context = await browser.newContext();
        await context.setOffline(false);
        const page = await context.newPage();
        const problems = watch(page);
        page.on("response", response => {
            if (response.status() >= 400) problems.push(`${response.status()} ${response.url()}`);
        });
        await page.goto(origin + "/demo/workspace.html");
        await page.getByRole("link", { name: "Start the guided introduction" }).click();
        await expectStep(page, 0);
        await page.getByRole("button", { name: "Next" }).click();
        await expectStep(page, 1);
        await page.getByRole("link", { name: "Open the dataset explorer" }).click();
        await expect(page).toHaveURL(origin + "/demo/explorer.html");
        expect(problems).toEqual([]);
        await context.close();
    } finally {
        lines.close();
        server.kill();
    }
});
