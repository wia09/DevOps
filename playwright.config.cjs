const { defineConfig } = require("@playwright/test");
module.exports = defineConfig({
  testDir: "./tests-ui",
  timeout: 45000,
  expect: { timeout: 15000 },
  workers: 1,
  retries: 0,
  reporter: [
    ["list"],
    [
      "json",
      {
        outputFile:
          process.env.BROWSER_REPORT ||
          "evidence/generated/browser/results.json",
      },
    ],
  ],
  outputDir: "evidence/generated/browser/artifacts",
  use: {
    browserName: "chromium",
    baseURL: process.env.MAISON_BASE_URL,
    viewport: { width: 1280, height: 900 },
    trace: "off",
    screenshot: "only-on-failure",
  },
});
