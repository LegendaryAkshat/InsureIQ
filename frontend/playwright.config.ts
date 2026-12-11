import { defineConfig } from "@playwright/test";
const python =
  process.platform === "win32" ? ".venv\\Scripts\\python" : ".venv/bin/python";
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
        python +
        " -m alembic upgrade head && " +
        python +
        " -m uvicorn backend.app.main:app --host 127.0.0.1 --port 8105 --no-access-log --no-proxy-headers",
      cwd: "..",
      env: {
        INSUREIQ_ORIGINS: JSON.stringify(["http://127.0.0.1:3105"]),
        INSUREIQ_DATABASE_URL: "sqlite:///artifacts/browser-tests.db",
      },
      url: "http://127.0.0.1:8105/ready",
      timeout: 90000,
      reuseExistingServer: false,
    },
    {
      command:
        "npm run build && npm run start -- --hostname 127.0.0.1 --port 3105",
      env: {
        NEXT_PUBLIC_API_URL: "http://127.0.0.1:8105",
        NEXT_PUBLIC_LOCAL_ASSISTANT: "1",
      },
      timeout: 180000,
      url: "http://127.0.0.1:3105",
      reuseExistingServer: false,
    },
  ],
});
