import { expect, test } from "@playwright/test";
import saved from "../../content/samples.json" with { type: "json" };
import { PASSWORD, enter } from "./help";

test("the sample shows saved answers and opens the notice at the sentence", async ({ page }) => {
  await page.goto("/");
  await expect(page.getByText("test run of 31 Dec 2026")).toBeVisible();
  for (const sample of saved.samples) {
    await page.getByText(sample.question).click();
    await expect(page.getByText(sample.answer)).toBeVisible();
  }
  const sample = saved.samples[0]!;
  await page.getByText(sample.question).click();
  await page.getByRole("button", { name: /^Notice/ }).press("Enter");
  await expect(page.getByRole("dialog").locator("mark")).toHaveText(sample.sources[0]!.quote);
  await page.keyboard.press("Escape");
  await expect(page.getByRole("dialog")).toBeHidden();
  await expect(page.getByRole("button", { name: /^Notice/ })).toBeFocused();
});

test("the demo password never reaches the browser", async ({ page, context }) => {
  const bodies: Promise<string>[] = [];
  page.on("response", (response) => bodies.push(response.text().catch(() => "")));
  const sent: string[] = [];
  page.on("request", (request) => sent.push(request.postData() ?? ""));
  await enter(page, "Teacher");
  const seen = [...(await Promise.all(bodies)), ...sent, await page.content()];
  expect(seen.length).toBeGreaterThan(5);
  expect(seen.filter((text) => text.includes(PASSWORD))).toEqual([]);
  const cookie = (await context.cookies()).find((one) => one.name === "edunest_session");
  expect(cookie).toMatchObject({ httpOnly: true, sameSite: "Lax" });
});

test("pages of the school need a login, and the browser can reach only what it needs", async ({ page }) => {
  for (const path of ["/ask", "/early-bell"]) {
    await page.goto(path);
    await expect(page.getByText("Your session has ended")).toBeVisible();
  }
  await enter(page, "School admin");
  expect((await page.request.get("/api/users")).status()).toBe(404);
  expect((await page.request.get("/api/notices/1")).status()).toBe(200);
  const other = { headers: { origin: "https://example.com" }, data: { question: "Hi" } };
  expect((await page.request.post("/api/assistant", other)).status()).toBe(403);
});

test("the theme can be changed and is remembered", async ({ page }) => {
  await page.emulateMedia({ colorScheme: "light" });
  await page.goto("/");
  await page.getByRole("button", { name: /light and dark/ }).click();
  await page.reload();
  await expect(page.locator("html")).toHaveAttribute("data-theme", "dark");
});

const PAGES = {
  Teacher: ["/early-bell", "/ask"],
  "School admin": ["/overview", "/people", "/people?show=teachers", "/people?show=parents", "/classes", "/notices"],
  Parent: ["/children", "/notices", "/ask"],
} as const;

for (const role of ["Teacher", "School admin", "Parent"] as const) {
  test(`no page of a ${role.toLowerCase()} is wider than a phone`, async ({ page }) => {
    await page.setViewportSize({ width: 375, height: 800 });
    const fits = () => page.evaluate(() => document.documentElement.scrollWidth <= innerWidth);
    await page.goto("/");
    expect(await fits()).toBe(true);
    await enter(page, role);
    await expect(page.getByRole("main").getByRole("heading", { level: 1 })).toBeVisible();
    expect(await page.evaluate(() => scrollY)).toBe(0);
    for (const path of PAGES[role]) {
      await page.goto(path);
      expect(await fits(), path).toBe(true);
    }
  });
}
