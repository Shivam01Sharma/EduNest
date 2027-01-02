import { expect, test } from "@playwright/test";
import { ask, enter } from "./help";

test("a teacher checks the Early Bell and asks about a student", async ({ page }) => {
  await enter(page, "Teacher");
  await expect(page).toHaveURL("/early-bell");
  const lines = page.getByRole("main").getByRole("listitem").filter({ has: page.getByRole("heading") });
  await expect(lines.first()).toContainText(/Flagged 0\.\d\d/);
  await expect(page.getByText("not a verdict")).toBeVisible();
  const everyone = await lines.count();
  // Each bar: flagged students of all scored students in that class.
  const bars = await page.getByRole("list", { name: /^Flagged, of the students/ }).getByRole("listitem").allInnerTexts();
  const parts = bars.map((text) => text.match(/^(\S+)\s+(\d+) of (\d+)$/)!.slice(1));
  expect(parts.map(([name]) => name)).toEqual(["9-A", "9-B"]);
  expect(parts.reduce((sum, [, flagged]) => sum + Number(flagged), 0)).toBe(everyone);
  await expect(page.getByText(`of ${parts.reduce((sum, [, , scored]) => sum + Number(scored), 0)} scored`)).toBeVisible();
  await expect(lines.first()).toContainText("Attendance by week");
  await expect(page.getByText("not proven for Indian schools")).toBeVisible();

  await page.getByRole("link", { name: "9-B", exact: true }).click();
  await expect(page).toHaveURL(/class=9-B/);
  await expect(page.getByRole("link", { name: "9-B", exact: true })).toHaveAttribute("aria-current", "true");
  expect(await lines.count()).toBeLessThan(everyone);

  const name = await lines.first().getByRole("heading").innerText();
  await page.getByRole("link", { name: `Ask about ${name}` }).click();
  await expect(page.getByLabel("Your question")).toHaveValue(new RegExp(name));
  await page.getByRole("button", { name: "Ask", exact: true }).click();
  await expect(page.getByTestId("route-ribbon")).toContainText("Records used");
  await expect(page.getByText(/Attendance is [\d.]+ percent/)).toBeVisible();

  await ask(page, `What is the risk score of ${name}?`);
  await expect(page.getByTestId("route-ribbon").first()).toContainText("Risk used");
  await page.getByText(/^Risk signals/).first().click();
  await expect(page.getByText("These are signals, not causes")).toBeVisible();

  await page.reload();
  await expect(page.getByRole("heading", { name: /risk score of/ })).toBeVisible();
  await page.getByRole("button", { name: "New conversation" }).click();
  await expect(page.getByRole("heading", { name: "Try one of these" })).toBeVisible();
  await page.getByRole("button", { name: "Sign out" }).click();
  await expect(page).toHaveURL("/");
});

test("a teacher looks closer at one student and returns to the same place", async ({ page }) => {
  await enter(page, "Teacher");
  const button = page.getByRole("button", { name: /^Look closer/ }).first();
  await button.press("Enter");
  const panel = page.getByRole("dialog");
  await expect(panel.getByText("The model’s estimate, from 0 to 1")).toBeVisible();
  await expect(panel.getByRole("listitem").filter({ hasText: /^Unit Test 2: [\d.]+%$/ })).toHaveCount(1);
  await page.keyboard.press("Escape");
  await expect(panel).toBeHidden();
  await expect(button).toBeFocused();
});

test("a busy assistant says so and can be asked again", async ({ page }) => {
  await enter(page, "Teacher");
  await page.goto("/ask");
  await ask(page, "provider down");
  await expect(page.getByText("The assistant is busy")).toBeVisible();
  await page.getByRole("button", { name: "Try again" }).click();
  await expect(page.getByText("Choosing where to look")).toBeVisible();
  await expect(page.getByText("The assistant is busy")).toBeVisible();
});

test("an answer can be stopped, and a lost connection is explained", async ({ page }) => {
  await enter(page, "Teacher");
  await page.goto("/ask");
  await ask(page, "When is the winter break?");
  await page.getByRole("button", { name: "Stop" }).click();
  await expect(page.getByText("You stopped this answer")).toBeVisible();
  await page.route("**/api/assistant", (route) => route.abort());
  await ask(page, "When is the winter break?");
  await expect(page.getByText("No connection to the school")).toBeVisible();
});
