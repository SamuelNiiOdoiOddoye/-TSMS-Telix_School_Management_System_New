import { resolve } from "node:path";

import { defineConfig } from "@playwright/test";

const backendDirectory = resolve(process.cwd(), "../backend");
const testEnvironment = {
  ...process.env,
  DJANGO_DEBUG: "1",
  DJANGO_SECRET_KEY: "playwright-only-not-a-secret",
  DJANGO_CSRF_TRUSTED_ORIGINS: "http://127.0.0.1:4174",
  SQLITE_PATH: resolve(backendDirectory, ".e2e.sqlite3"),
};

export default defineConfig({
  testDir: "./e2e",
  fullyParallel: false,
  workers: 1,
  reporter: "list",
  use: {
    baseURL: "http://127.0.0.1:4174",
    trace: "retain-on-failure",
  },
  globalSetup: "./e2e/global-setup.ts",
  webServer: [
    {
      command: `${process.env.PYTHON ?? "python"} manage.py runserver 127.0.0.1:8765 --noreload`,
      cwd: backendDirectory,
      url: "http://127.0.0.1:8765/api/v1/health/",
      env: testEnvironment,
      reuseExistingServer: !process.env.CI,
      timeout: 60_000,
    },
    {
      command: "npm run dev -- --host 127.0.0.1 --port 4174 --strictPort",
      cwd: process.cwd(),
      url: "http://127.0.0.1:4174",
      env: { ...process.env, VITE_API_PROXY_TARGET: "http://127.0.0.1:8765" },
      reuseExistingServer: !process.env.CI,
      timeout: 60_000,
    },
  ],
});
