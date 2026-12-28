import { defineConfig } from "@playwright/test";

export default defineConfig({
  testDir: "./ui",
  testMatch: "**/*.spec.ts",
  workers: 1,
  fullyParallel: false,
  timeout: 90000,
  expect: { timeout: 12000 },
  reporter: [["list"]],
  globalSetup: "./ui/global-setup.mjs",
  globalTeardown: "./ui/global-teardown.mjs",
  use: {
    headless: true,
    viewport: { width: 1360, height: 900 },
    actionTimeout: 15000,
    navigationTimeout: 30000,
    trace: "off",
    screenshot: "off",
    video: "off",
  },
});

