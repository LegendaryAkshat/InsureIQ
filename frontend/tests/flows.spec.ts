import { estimate, lower } from "./expected";
import { test, expect } from "@playwright/test";
test("live estimate, drivers and reset", async ({ page }) => {
  await page.goto("/predict");
  await page.getByRole("button", { name: "Calculate estimate" }).click();
  await expect(page.getByText(estimate, { exact: true })).toBeVisible();
  await expect(page.getByText(lower)).toBeVisible();
  await page.getByText("Show all contributions").click();
  await expect(page.getByText("Show top five")).toBeVisible();
  const download = page.waitForEvent("download");
  await page.getByText("Export report").click();
  expect((await download).suggestedFilename()).toBe("insureiq-prediction.json");
  await page.getByLabel("Age (years)").fill("66");
  await expect(page.getByText(estimate, { exact: true })).toHaveCount(0);
  await page.getByText("Reset").click();
  await expect(page.getByLabel("Age (years)")).toHaveValue("35");
});
test("same profiles produce zero difference", async ({ page }) => {
  await page.goto("/compare");
  await page.getByLabel("Age (years)").last().fill("35");
  await page.getByRole("button", { name: "Compare scenarios" }).click();
  await expect(page.getByText(/B − A · \$0.00/)).toBeVisible();
});
test("API error never leaves old estimates", async ({ page }) => {
  await page.goto("/predict");
  await page.getByText("Calculate estimate").click();
  await expect(page.getByText(estimate, { exact: true })).toBeVisible();
  await page.route("**/api/v1/explain", (r) =>
    r.fulfill({
      status: 503,
      headers: { "Access-Control-Allow-Origin": "http://127.0.0.1:3105" },
    }),
  );
  await page.getByText("Calculate estimate").click();
  await expect(page.getByText(/service is unavailable/)).toBeVisible();
  await expect(page.getByText(estimate, { exact: true })).toHaveCount(0);
});
