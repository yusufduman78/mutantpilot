const { defineConfig } = require("@playwright/test");

module.exports = defineConfig({
    testDir: __dirname,
    testMatch: ["classroom.spec.cjs", "generalization.spec.cjs", "evaluate.spec.cjs", "audit.spec.cjs", "tour.spec.cjs"],
    use: {
        browserName: "chromium",
        offline: true,
        trace: "retain-on-failure",
    },
});
