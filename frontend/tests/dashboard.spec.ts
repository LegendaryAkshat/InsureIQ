import { estimate } from "./expected";
import { test, expect } from "@playwright/test";
test("interactive analytics and feature comparison", async ({ page }) => {
  await page.goto("/analytics");
  await page.getByLabel("Group charges by").selectOption("region");
  await page.getByText("View chart data").click();
  await expect(
    page.getByText("southwest", { exact: true }).first(),
  ).toBeVisible();
  await page.getByLabel("Exclude recorded sex from model").check();
  await expect(page.getByText("$2,630.30")).toBeVisible();
  await page.getByRole("link", { name: "Model Lab", exact: true }).click();
  await expect(page.getByText("$2,535.15")).toBeVisible();
  await page.getByLabel("Feature set").selectOption("Original");
  await expect(page.getByText("$2,544.82")).toBeVisible();
  const download = page.waitForEvent("download");
  await page.getByText("Download full model card").click();
  expect((await download).suggestedFilename()).toContain("model-card");
});
test("monitoring and refreshed activity", async ({ page }) => {
  await page.goto("/monitoring");
  await expect(page.getByText("Request history")).toBeVisible();
  await page.getByRole("button", { name: "Refresh", exact: true }).click();
  await expect(page.getByText("Input drift")).toBeVisible();
  await expect(page.getByText("Current API worker")).toBeVisible();
  await page.getByLabel("Distribution feature").selectOption("smoker");
  await expect(page.getByText("0.0571", { exact: true })).toBeVisible();
  await page.getByText("How to read the scores").click();
  await expect(page.getByText(/Population stability index/)).toBeVisible();
});
test("keyboard navigation and persistent theme", async ({ page }) => {
  await page.goto("/");
  await expect(page.getByText("API online")).toBeVisible();
  await page.keyboard.press("Tab");
  await expect(page.getByText("Skip to content")).toBeFocused();
  await page.keyboard.press("Enter");
  await page.getByRole("button", { name: "Dark mode" }).click();
  await page.reload();
  await expect(page.getByRole("button", { name: "Light mode" })).toBeVisible();
  await expect(page.locator("html")).toHaveAttribute("data-theme", "dark");
});
for (const width of [1440, 390])
  test("responsive pages " + width, async ({ page }) => {
    await page.setViewportSize({ width, height: width > 500 ? 1000 : 844 });
    const errors: string[] = [];
    page.on("pageerror", (e) => errors.push(e.message));
    for (const route of [
      "/",
      "/predict",
      "/simulator",
      "/compare",
      "/analytics",
      "/model-lab",
      "/monitoring",
      "/assistant",
    ]) {
      await page.goto(route);
      await expect(page.locator("h1")).toBeVisible();
      await expect(page.getByText("API online")).toBeVisible();
      await page.evaluate(() => document.fonts.ready);
      await page.waitForTimeout(300);
      expect(
        await page.evaluate(() => document.documentElement.scrollWidth),
        route,
      ).toBeLessThanOrEqual(width);
      if (route === "/" || route === "/predict") {
        if (route === "/predict") {
          await page.getByText("Calculate estimate").click();
          await expect(page.locator(".price")).toHaveText(estimate);
          await expect(
            page.getByText("Final estimate " + estimate, { exact: true }),
          ).toBeVisible();
        }
        await page.screenshot({
          path:
            "test-results/" +
            (route === "/" ? "overview" : "predict") +
            width +
            ".png",
          fullPage: true,
        });
      }
    }
    if (width === 390) {
      await page.getByRole("button", { name: "Open navigation" }).click();
      await page
        .getByRole("dialog")
        .getByText("Predict", { exact: true })
        .click();
      await expect(page).toHaveURL(/predict$/);
    }
    expect(errors).toEqual([]);
  });
