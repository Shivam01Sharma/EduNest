import AxeBuilder from "@axe-core/playwright";
import { expect, type Page, test } from "@playwright/test";
import { ask, enter, visitFrom } from "./help";

/** Each list is one test. The admin has many pages, so they are two tests that run side by side. */
const PAGES = {
  Visitor: ["/", "/features", "/login", "/wall", "/proof", "/no-such-page"],
  Teacher: ["/early-bell", "/classes", "/classes?class=9-A&view=subjects", "/new-password", "/ask"],
  "School admin": ["/overview", "/people", "/people?show=staff", "/people?show=parents", "/people/import", "/notices", "/ask", "/early-bell"],
  "School admin who builds": ["/classes", "/classes?show=subjects", "/classes?class=9-A", "/classes?class=9-A&view=subjects", "/classes?class=9-A&view=week", "/timetable", "/timetable?view=teachers", "/timetable?view=substitutes", "/settings", "/history", "/setup"],
  Parent: ["/children", "/notices", "/ask"],
} as const;
const WIDTHS = [375, 768, 1440];
const RULES = ["wcag2a", "wcag2aa", "wcag21a", "wcag21aa", "wcag22aa", "best-practice"];

/** Every fault that axe finds, short enough to read in a failed test. */
async function faults(page: Page) {
  const { violations } = await new AxeBuilder({ page }).withTags(RULES).analyze();
  return violations.flatMap(({ id, nodes }) => nodes.map((node) => `${id}: ${node.target.join(" ")}`));
}

async function inTheme(page: Page, theme: "light" | "dark") {
  await page.evaluate((name) => { document.documentElement.dataset.theme = name; }, theme);
}

const fits = (page: Page) => page.evaluate(() => document.documentElement.scrollWidth <= innerWidth);

for (const [at, who] of (Object.keys(PAGES) as (keyof typeof PAGES)[]).entries()) {
  const role = who === "School admin who builds" ? "School admin" : who;
  test(`every page of a ${who.toLowerCase()} fits and is accessible, light and dark`, async ({ page }) => {
    test.setTimeout(240_000);
    await page.emulateMedia({ reducedMotion: "reduce" });
    await visitFrom(page, `198.51.100.${at + 1}`);
    if (role !== "Visitor") {
      await page.setViewportSize({ width: 375, height: 800 });
      await enter(page, role);
      await expect(page.getByRole("main").getByRole("heading", { level: 1 })).toBeVisible();
      expect(await page.evaluate(() => scrollY)).toBe(0); // not where the button was
    }
    for (const path of PAGES[who]) {
      await page.goto(path);
      await expect(page.getByTestId("waiting")).toHaveCount(0); // the page itself, not its loading state
      await expect(page.getByRole("heading", { level: 1 })).toBeVisible();
      for (const width of WIDTHS) {
        await page.setViewportSize({ width, height: 900 });
        expect(await fits(page), `${path} at ${width}`).toBe(true);
        if (width === 768) continue; // the same elements as at one of the other widths
        for (const theme of ["light", "dark"] as const) {
          await inTheme(page, theme);
          expect(await faults(page), `${path} at ${width}, ${theme}`).toEqual([]);
        }
      }
    }
  });
}

test("open answers, notices and forms are accessible too", async ({ page }) => {
  test.setTimeout(90_000);
  await page.emulateMedia({ reducedMotion: "reduce" });
  await visitFrom(page, "198.51.100.9");
  const check = async (what: string) => {
    for (const theme of ["light", "dark"] as const) {
      await inTheme(page, theme);
      expect(await faults(page), `${what}, ${theme}`).toEqual([]);
    }
  };
  await page.goto("/wall");
  for (const button of await page.getByRole("button", { name: /^Run/ }).all()) await button.click();
  await expect(page.getByText("Stopped", { exact: true })).toHaveCount(5);
  await check("the Wall after all attacks");

  await enter(page, "Teacher");
  await page.getByRole("button", { name: /^Look closer/ }).first().click();
  await expect(page.getByRole("dialog")).toBeVisible();
  await check("a closer look at one student");
  await page.goto("/ask");
  await ask(page, "When is the winter break?");
  await page.getByRole("button", { name: /^Notice/ }).click();
  await expect(page.getByRole("dialog").locator("mark")).toBeVisible();
  await check("an open notice");
  await page.keyboard.press("Escape");
  await check("an answer");
  await ask(page, "provider down");
  await expect(page.getByText("The assistant is busy")).toBeVisible();
  await check("a failed answer");
});

test("a person, an open notice, a deletion and a refused login are accessible too", async ({ page }) => {
  test.setTimeout(90_000);
  await page.emulateMedia({ reducedMotion: "reduce" });
  const check = async (what: string) => {
    for (const theme of ["light", "dark"] as const) {
      await inTheme(page, theme);
      expect(await faults(page), `${what}, ${theme}`).toEqual([]);
    }
  };
  await page.goto("/login");
  await page.getByRole("button", { name: "Log in" }).click();
  await expect(page.getByText("Write your password.")).toBeVisible();
  await check("a login with mistakes");
  await enter(page, "School admin");
  await page.goto("/people");
  await page.getByRole("button", { name: "Naina Chauhan" }).click();
  await expect(page.getByRole("dialog")).toBeVisible();
  await check("one person");
  await page.goto("/notices");
  await page.getByText("Add a notice").click();
  await check("the form for a notice");
  await page.getByRole("main").getByRole("listitem").first().getByRole("button").click();
  await check("a notice on the board");
  await page.getByRole("button", { name: "Delete this notice" }).click();
  await check("the question before a deletion");
  await page.getByRole("button", { name: "Keep it" }).click();
});
