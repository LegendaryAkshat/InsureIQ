import { expect, test } from "@playwright/test";
import answers from "../lib/answers.json";

test("assistant submits only the selected ID and rejects invented output", async ({
  page,
}) => {
  const calls: unknown[] = [];
  await page.route("http://127.0.0.1:8118/ask", async (route) => {
    calls.push(route.request().postDataJSON());
    await route.fulfill({
      headers: { "Access-Control-Allow-Origin": "http://127.0.0.1:3105" },
      json:
        calls.length === 1
          ? answers[1]
          : { ...answers[1], answer: "Invented estimate" },
    });
  });
  await page.goto("/assistant");
  const verify = page.getByRole("button", { name: "Verify with Gemini" });
  await verify.click();
  await expect(page.getByText(/Verified tool call/)).toBeVisible();
  await verify.click();
  await expect(page.getByText(/No verified Gemini response/)).toBeVisible();
  await expect(page.getByText("Invented estimate")).toHaveCount(0);
  expect(calls).toEqual([{ index: 1 }, { index: 1 }]);
  await page.getByRole("combobox", { name: "Topic" }).selectOption("get_drift");
  await expect(page.getByText(/PSI 1.5316/)).toBeVisible();
});
