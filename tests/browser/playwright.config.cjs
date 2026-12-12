const { defineConfig } = require("@playwright/test");

module.exports = defineConfig({
    testDir: __dirname,
    testMatch: "classroom.spec.cjs",
    use: {
        browserName: "chromium",
        offline: true,
        trace: "retain-on-failure",
    },
});
