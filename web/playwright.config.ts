import { defineConfig } from "@playwright/test";

// WEB_PORT moves the site to another port when 3010 is in use.
const SITE = `http://localhost:${process.env.WEB_PORT ?? 3010}`;

// Needs a production build (npm run build) and the project's PostgreSQL. The API uses its own test
// database and a fake model. Edge is already on Windows, so no browser is downloaded.
export default defineConfig({
  testDir: "tests/e2e",
  workers: 2,
  forbidOnly: true,
  retries: 0,
  reporter: "list",
  use: {
    baseURL: SITE,
    channel: process.env.BROWSER_CHANNEL ?? "msedge",
    trace: "retain-on-failure",
    actionTimeout: 15_000,
  },
  webServer: [
    {
      command: "uv run python -m scripts.web_testapi",
      cwd: "../backend",
      url: "http://127.0.0.1:8010/health",
      timeout: 120_000,
      reuseExistingServer: true,
    },
    {
      command: `npx next start -p ${new URL(SITE).port}`,
      url: SITE,
      env: { API_URL: "http://127.0.0.1:8010", DEMO_PASSWORD: "demo-password-for-tests" },
      reuseExistingServer: false,
    },
    {
      // The same site before anything has been measured, and with no API behind it.
      command: "npx next start -p 3011",
      url: "http://localhost:3011",
      env: { API_URL: "http://127.0.0.1:9", RESULTS_DIR: "tests/no-results" },
      reuseExistingServer: false,
    },
  ],
});
