import { chromium, expect } from "@playwright/test";
import { resolve, sep } from "node:path";
import { PDFDocument } from "pdf-lib";
import { existsSync, readFileSync } from "node:fs";
const local = !process.env.DEMO_URL;
const root = process.env.DEMO_URL || "http://localhost/InsureIQ-Demo/";
const gallery = process.argv.includes("--screenshots");
const width = Number(process.env.CHECK_WIDTH) || (gallery ? 1440 : 390);
const browser = await chromium.launch({ channel: "chrome" });
try {
  const page = await browser.newPage({
    viewport: { width, height: gallery ? 1000 : 844 },
  });
  const errors = [];
  async function verifyReport(kind) {
    const pending = page.waitForEvent("download", { timeout: 15000 });
    await page.getByText("Download PDF").click();
    const file = await pending;
    expect(file.suggestedFilename()).toBe("insureiq-" + kind + ".pdf");
    const pdf = await PDFDocument.load(readFileSync(await file.path()));
    expect(pdf.getPageCount()).toBe(1);
    expect(pdf.getTitle()).toContain("InsureIQ");
    if (local) await file.saveAs("../artifacts/phase11-" + kind + ".pdf");
  }
  page.on("pageerror", (e) => errors.push(e.message));
  page.on("response", (r) => {
    if (r.status() >= 400) errors.push(r.url());
  });
  if (!local)
    page.on("request", (request) => {
      if (!request.url().startsWith(root) || request.url().includes("/api/"))
        errors.push(request.url());
    });
  if (local)
    await page.route("**/*", async (route) => {
      const url = route.request().url();
      if (!url.startsWith(root) || url.includes("/api/")) {
        errors.push(url);
        return route.abort();
      }

      let file = decodeURIComponent(
        new URL(url).pathname.slice(new URL(root).pathname.length),
      );
      if (!file || file.endsWith("/")) file += "index.html";
      const path = resolve("out", file);
      if (!path.startsWith(resolve("out") + sep) || !existsSync(path)) {
        errors.push(file);
        return route.abort();
      }
      return route.fulfill({ path });
    });
  for (const name of [
    "",
    "analytics/",
    "model-lab/",
    "monitoring/",
    "predict/",
    "simulator/",
    "compare/",
    "assistant/",
  ]) {
    await page.goto(root + name, { waitUntil: "load", timeout: 90000 });
    await expect(page.locator("h1")).toBeVisible();
    expect(
      await page.evaluate(() => document.documentElement.scrollWidth),
    ).toBeLessThanOrEqual(width);
    if (!name) {
      await expect(page.locator(".recharts-area-curve").first()).toBeVisible();
      const metric = page.getByRole("button", {
        name: "Explain Interval coverage",
      });
      await metric.click({ timeout: 5000 });
      await expect(page.getByText(/181 of 201 observed/)).toBeVisible();
      await page.getByRole("button", { name: "Close explanation" }).click();
      if (width > 960) {
        const toggle = page.getByRole("button", { name: "Toggle sidebar" });
        await toggle.click();
        await expect(page.locator("aside")).toHaveCSS("width", "80px");
        await expect(
          page.getByRole("link", { name: "Predict", exact: true }),
        ).toBeVisible();
        await toggle.click();
      } else {
        await page.getByRole("button", { name: "Open navigation" }).click();
        await expect(
          page
            .getByRole("dialog")
            .getByRole("link", { name: "GitHub repository" }),
        ).toBeVisible();
        await page.keyboard.press("Escape");
        await page
          .locator("header .mobile")
          .evaluate((button) => button.blur());
      }
    }
    if (!name && process.env.CHECK_WIDTH) {
      await page.getByRole("button", { name: "Dark mode" }).click();
      await expect(page.locator("html")).toHaveAttribute("data-theme", "dark");
      await page.screenshot({
        path: "../artifacts/p10-" + width + "-dark.png",
        fullPage: true,
      });
      await page.getByRole("button", { name: "Light mode" }).click();
    }
    if (name === "predict/") {
      await page
        .getByText("Calculate estimate", { exact: true })
        .click({ timeout: 5000 });
      await expect(page.getByText("$6,094.46", { exact: true })).toBeVisible();
      if (!gallery) {
        await verifyReport("prediction");
        await page.getByLabel("Age (years)").fill("51");
        await expect(page.getByText("$6,094.46", { exact: true })).toHaveCount(
          0,
        );
        await page.getByLabel("BMI").fill("29.85");
        await page.getByLabel("Smoking status").selectOption("yes");
        await page.getByText("Calculate estimate").click();
        await expect(page.locator(".price")).toHaveText("$27,008.04");
        await page.getByText("Show all contributions").click();
        await expect(page.getByText("Show top five")).toBeVisible();
        await page.getByText("Reset").click();
        await expect(page.getByLabel("Age (years)")).toHaveValue("35");
      }
    }
    if (name === "simulator/") {
      const age = page.getByRole("slider", { name: "Age (years)" });
      await expect(page.locator(".price")).toHaveText("$6,094.46");
      await age.fill("45");
      await expect(page.locator(".price")).toHaveText("$9,843.19");
      await expect(page.getByTestId("change")).toHaveText("+$3,748.73");
      if (!gallery) {
        await verifyReport("simulation");
        await expect(
          page.locator(".waterStep").count(),
        ).resolves.toBeGreaterThanOrEqual(6);
        await page.getByText("Show all contributions").click();
        await expect(page.locator(".waterStep").nth(13)).toBeVisible();
        await page.locator(".waterStep summary").first().click();
        await expect(page.locator(".waterStep p").first()).toBeVisible();
        await page.getByText("Set reference").click();
        await expect(page.getByTestId("change")).toHaveText("$0.00");
        await age.fill("35");
        await expect(page.getByTestId("change")).toHaveText("-$3,748.73");
        await page.getByText("Restore reference").click();
        await expect(age).toHaveValue("45");
        await page.getByText("Reset both").click();
        await expect(age).toHaveValue("35");
      }
    }
    if (name === "compare/") {
      if (!gallery) await page.getByLabel("Age (years)").last().fill("35");
      await page.getByRole("button", { name: "Compare scenarios" }).click();
      await expect(
        page.getByText(gallery ? /B . A / : /B . A . \$0.00/),
      ).toBeVisible();
    }
    if (name === "assistant/") {
      await page
        .getByRole("combobox", { name: "Topic" })
        .selectOption("get_validation", { timeout: 5000 });
      await expect(page.getByText(/Tuned XGBoost trial/)).toBeVisible();
      await expect(page.getByText("Verify with Gemini")).toHaveCount(0);
    }
    expect(
      await page.evaluate(() => document.documentElement.scrollWidth),
    ).toBeLessThanOrEqual(width);
    if (process.env.CHECK_WIDTH || gallery) {
      await page.evaluate(() => window.scrollTo(0, 0));
    }
    if (process.env.CHECK_WIDTH) {
      await page.evaluate(() => document.fonts.ready);
      await page.waitForTimeout(550);
      await page.screenshot({
        path:
          "../artifacts/p10-" +
          width +
          "-" +
          (name.replace("/", "") || "home") +
          ".png",
        fullPage: true,
      });
    }
    if (gallery) {
      await page.evaluate(() => document.fonts.ready);
      await page.waitForLoadState("networkidle");
      await page.screenshot({
        path:
          "../docs/screenshots/demo-" +
          (name.replace("/", "") || "overview") +
          ".png",
        fullPage: true,
        animations: "disabled",
      });
    }
  }
  expect([...new Set(errors)]).toEqual([]);
  console.log("Eight demo routes passed with no API requests");
} finally {
  await browser.close();
}
