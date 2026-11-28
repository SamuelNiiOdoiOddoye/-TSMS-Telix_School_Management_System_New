import { execFileSync } from "node:child_process";
import { rmSync } from "node:fs";
import { resolve } from "node:path";

import { defineConfig } from "@playwright/test";

const backendDirectory = resolve(process.cwd(), "../backend");
const sqlitePath = resolve(backendDirectory, ".e2e.sqlite3");
const testEnvironment = {
  ...process.env,
  DJANGO_DEBUG: "1",
  DJANGO_SECRET_KEY: "playwright-only-not-a-secret",
  DJANGO_CSRF_TRUSTED_ORIGINS: "http://127.0.0.1:4173",
  SQLITE_PATH: sqlitePath,
  TELIX_BOOTSTRAP_ADMIN_PASSWORD: "Redwood-Q7!Asynchronous",
};

export default defineConfig({
  testDir: "./e2e",
  fullyParallel: false,
  reporter: "list",
  use: {
    baseURL: "http://127.0.0.1:4173",
    trace: "retain-on-failure",
  },
  globalSetup: async () => {
    rmSync(sqlitePath, { force: true });
    const python = process.env.PYTHON ?? "python";
    execFileSync(python, ["manage.py", "migrate", "--noinput"], {
      cwd: backendDirectory,
      env: testEnvironment,
      stdio: "inherit",
    });
    execFileSync(
      python,
      [
        "manage.py",
        "bootstrap_school_admin",
        "--school-id",
        "46fbd0d5-fd9c-4457-aee0-955191aa4a1f",
        "--school-name",
        "Milestone Test School",
        "--school-slug",
        "milestone-test-school",
        "--email",
        "admin@milestone.test",
        "--first-name",
        "Test",
        "--last-name",
        "Administrator",
      ],
      {
        cwd: backendDirectory,
        env: testEnvironment,
        stdio: "inherit",
      },
    );
  },
  webServer: [
    {
      command: `${process.env.PYTHON ?? "python"} manage.py runserver 127.0.0.1:8000 --noreload`,
      cwd: backendDirectory,
      url: "http://127.0.0.1:8000/api/v1/health/",
      env: testEnvironment,
      reuseExistingServer: !process.env.CI,
      timeout: 60_000,
    },
    {
      command: "npm run dev -- --host 127.0.0.1 --port 4173 --strictPort",
      cwd: process.cwd(),
      url: "http://127.0.0.1:4173",
      reuseExistingServer: !process.env.CI,
      timeout: 60_000,
    },
  ],
});
