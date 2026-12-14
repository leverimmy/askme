import { randomUUID } from "node:crypto";
import { fileURLToPath } from "node:url";
import { defineConfig } from "@playwright/test";

const port = Number(process.env.E2E_PORT || 18765);
const baseURL = "http://127.0.0.1:" + port;
process.env.E2E_PASSWORD ??= randomUUID();

export default defineConfig({
  testDir: "../e2e",
  outputDir: "../test-results",
  workers: 1,
  use: { baseURL, screenshot: "only-on-failure" },
  webServer: {
    cwd: fileURLToPath(new URL("../", import.meta.url)),
    command: ".venv/bin/python -m e2e.server " + new URL(baseURL).host,
    port,
    env: { E2E_PASSWORD: process.env.E2E_PASSWORD },
    gracefulShutdown: { signal: "SIGINT", timeout: 3000 },
    reuseExistingServer: false,
  },
});
