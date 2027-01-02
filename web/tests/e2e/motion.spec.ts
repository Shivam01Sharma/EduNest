import { expect, test } from "@playwright/test";
import { enter } from "./help";

test("parts below the screen arrive when they are reached, and figures end at their value", async ({ page }) => {
  await page.goto("/");
  const waiting = page.locator('[data-seen="no"]');
  await expect(waiting).not.toHaveCount(0);
  for (const name of ["How often it is right", "Who sees what", "Open the demo"]) {
    await page.getByRole("heading", { name }).scrollIntoViewIfNeeded();
  }
  await page.getByRole("button", { name: /^Parent/ }).scrollIntoViewIfNeeded();
  await expect(waiting).toHaveCount(0);
  const figure = page.locator(".count").last();
  await expect.poll(() => figure.evaluate((one) => getComputedStyle(one).getPropertyValue("--n"))).toBe("55");
});

test("with reduced motion everything is there at once", async ({ page }) => {
  await page.emulateMedia({ reducedMotion: "reduce" });
  await page.goto("/");
  await expect(page.locator("[data-glides]")).not.toHaveCount(0); // the page's own code has run
  await expect(page.locator("[data-seen]")).toHaveCount(0);
  expect(await page.evaluate(() => document.getAnimations().length)).toBe(0);
});

test("the day's line follows the clock of the school", async ({ page }) => {
  await page.clock.install({ time: new Date("2027-01-04T08:50:00+05:30") }); // a Monday
  await enter(page, "Parent");
  const day = page.getByRole("region", { name: /Monday/ });
  await expect(day).toContainText("Today, Monday");
  const current = day.locator("[aria-current=time]");
  await expect(day).toContainText(/Now: .+, until 9:30/);
  const before = await current.innerText();
  await page.clock.fastForward("45:00");
  await expect(day).toContainText(/Now: .+, until 10:15/);
  expect(await current.innerText()).not.toBe(before);
  await page.clock.fastForward("45:00"); // 10:20 is in the break
  await expect(current).toHaveCount(0);
  await expect(day).toContainText(/Next: .+ at 10:45/);
  await page.clock.fastForward("04:00:00");
  await expect(day).toContainText("The last period is over");
});

test("on a weekend the line shows the next school day", async ({ page }) => {
  await page.clock.install({ time: new Date("2027-01-02T10:00:00+05:30") });
  await enter(page, "Parent");
  await expect(page.getByRole("heading", { name: "Next school day, Monday" })).toBeVisible();
});
