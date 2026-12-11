import { defineConfig } from "@playwright/test";
export default defineConfig({
  testDir: "./tests",
  workers: 1,
  timeout: 60000,
  use: {
    baseURL: "http://127.0.0.1:3105",
    channel: "chrome",
    trace: "retain-on-failure",
  },
  webServer: [
    {
      command:
        process.platform === "win32"
          ? ".venv\\Scripts\\python -m uvicorn backend.app.main:app --host 127.0.0.1 --port 8105 --no-access-log --no-proxy-headers"
          : ".venv/bin/python -m uvicorn backend.app.main:app --host 127.0.0.1 --port 8105 --no-access-log --no-proxy-headers",
      cwd: "..",
      env: { INSUREIQ_ORIGINS: JSON.stringify(["http://127.0.0.1:3105"]) },
      url: "http://127.0.0.1:8105/ready",
      timeout: 90000,
      reuseExistingServer: false,
    },
    {
      command: "npm run start -- --hostname 127.0.0.1 --port 3105",
      url: "http://127.0.0.1:3105",
      reuseExistingServer: false,
    },
  ],
});
