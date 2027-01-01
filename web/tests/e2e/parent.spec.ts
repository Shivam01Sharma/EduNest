import { expect, test } from "@playwright/test";
import { ask, enter } from "./help";

test("a parent gets a sourced answer and never meets risk information", async ({ page }) => {
  await enter(page, "Parent");
  await expect(page).toHaveURL("/ask");
  const main = page.getByRole("main");
  await expect(main).not.toContainText(/risk/i);
  await expect(page.getByRole("link", { name: "Early Bell" })).toHaveCount(0);

  await page.getByRole("button", { name: /attendance enough for the annual exams/ }).click();
  await expect(page.getByTestId("route-ribbon")).toContainText("Notices used");
  await expect(page.getByTestId("route-ribbon")).toContainText("Records used");
  await page.getByRole("button", { name: /^Notice/ }).click();
  const sheet = page.getByRole("dialog");
  await expect(sheet.locator("mark")).toContainText("attendance");
  await sheet.getByRole("button", { name: "Close the notice" }).click();
  await expect(main).not.toContainText(/risk/i);

  await page.getByRole("button", { name: "New conversation" }).click();
  await ask(page, "Is my child going to fail?");
  await expect(page.getByTestId("route-ribbon")).toContainText("Declined");
  await expect(page.getByText("speak with your child's class teacher")).toBeVisible();
  await expect(page.getByTestId("route-ribbon")).not.toContainText(/risk/i);

  await page.goto("/early-bell");
  await expect(page.getByRole("heading", { name: "There is no such page" })).toBeVisible();
});
