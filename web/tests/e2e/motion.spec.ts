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
  await expect(day.getByRole("listitem").filter({ hasText: "Break" })).toHaveText("10:15Break");
  await page.clock.fastForward("04:00:00");
  await expect(day).toContainText("The last period is over");
});

test("the logo plays once in a visit", async ({ page }) => {
  const plays = () => page.evaluate(() => document.getAnimations().filter((one) => (one as CSSAnimation).animationName === "bird-home").length);
  await page.goto("/");
  await expect(page.locator("html")).toHaveAttribute("data-visit", "first");
  expect(await plays()).toBe(1);
  await page.goto("/login");
  await expect(page.locator("html")).toHaveAttribute("data-visit", "again");
  expect(await plays()).toBe(0);
});

test("the school day changes its hour as the reader scrolls", async ({ page }) => {
  await page.goto("/");
  const picture = page.locator("[data-hour]");
  for (const [title, hour] of [["Who teaches what", "lesson"], ["One notice, and", "evening"], ["The bell, before", "morning"]] as const) {
    await page.getByRole("heading", { name: new RegExp(title) }).evaluate((one) => one.scrollIntoView({ block: "center", behavior: "instant" }));
    await expect(picture).toHaveAttribute("data-hour", hour);
  }
});

test("the birds circle the school until they are stopped", async ({ page }) => {
  const states = () => page.evaluate(() =>
    [...new Set(document.getAnimations().filter((one) => /^(fly-|drift|wave|nest-(hop|wing)|courier|story-)/.test((one as CSSAnimation).animationName)).map((one) => one.playState))]);
  for (const path of ["/", "/login"]) {
    await page.goto(path);
    expect(await states()).toEqual(["running"]);
    await page.getByRole("button", { name: "Stop the birds" }).click();
    await expect.poll(states).toEqual(["paused"]);
    await page.getByRole("button", { name: "Let the birds fly" }).click();
    await expect.poll(states).toEqual(["running"]);
  }
  await page.emulateMedia({ reducedMotion: "reduce" });
  await expect.poll(states).toEqual([]);
  await expect(page.getByRole("button", { name: /the birds/ })).toHaveCount(0);
});

test("the words above the school change with its story", async ({ page }) => {
  await page.goto("/");
  const lines = page.locator(".says li");
  const at = async (time: number) => {
    await page.evaluate((now) => {
      for (const one of document.getAnimations()) {
        if (/^(story-|courier)/.test((one as CSSAnimation).animationName)) { one.pause(); one.currentTime = now; }
      }
    }, time);
    return page.evaluate(() => {
      const seen = (name: string) => Number(getComputedStyle(document.querySelector(name)!).opacity) > 0.3;
      return {
        line: [...document.querySelectorAll(".says li")].findIndex((one) => getComputedStyle(one).opacity === "1"),
        question: seen(".carries-question"), reads: seen(".reads"), answer: seen(".carries-answer"),
      };
    });
  };
  await expect(lines).toHaveCount(4);
  expect(await at(3000)).toEqual({ line: 0, question: true, reads: false, answer: false });
  expect(await at(7000)).toEqual({ line: 1, question: false, reads: true, answer: false });
  expect(await at(11000)).toEqual({ line: 2, question: false, reads: false, answer: true });
  expect((await at(15500)).line).toBe(3);
  await page.emulateMedia({ reducedMotion: "reduce" });
  for (const line of await lines.all()) await expect(line).toHaveCSS("opacity", "1");
});

test("on a weekend the line shows the next school day", async ({ page }) => {
  await page.clock.install({ time: new Date("2027-01-02T10:00:00+05:30") });
  await enter(page, "Parent");
  await expect(page.getByRole("heading", { name: "Next school day, Monday" })).toBeVisible();
});
