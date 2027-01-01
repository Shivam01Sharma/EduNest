import { expect, test } from "@playwright/test";
import { ask, enter } from "./help";

const RISK = /risk|flagged|early.bell/i;

test("a parent follows both children, reads notices and never receives risk information", async ({ page }) => {
  // Everything the server sends to this parent, apart from the site's own scripts, styles and fonts.
  const received: Promise<[string, string]>[] = [];
  await enter(page, "Parent");
  page.on("response", (response) => {
    const url = response.url();
    if (!url.includes("/_next/static/")) {
      received.push(response.text().then((text) => [url, text] as [string, string], () => [url, ""]));
    }
  });
  const main = page.getByRole("main");
  await page.goto("/children");
  await expect(page.getByRole("heading", { name: "Naina Chauhan" })).toBeVisible();
  await expect(main).toContainText(/Present on \d+ days/);
  await expect(page.getByRole("heading", { name: "December 2026" })).toBeVisible();

  await page.getByRole("link", { name: "Nikita Chauhan, 10-B" }).click();
  await expect(page.getByRole("heading", { name: "Nikita Chauhan" })).toBeVisible();
  await expect(page.getByRole("row", { name: /^Mathematics [\d.]+\/40 [\d.]+\/80 [\d.]+\/40/ })).toBeVisible();
  await expect(page.getByRole("table", { name: "Timetable of 10-B" })).toBeVisible();

  await page.getByRole("link", { name: "Notices", exact: true }).click();
  await page.getByText("Attendance needed for exams").click();
  await expect(page.getByText("Students need at least 75 percent attendance")).toBeVisible();
  await expect(main).not.toContainText(/Indexed|Delete|For teachers|Add a notice/);

  await page.getByRole("link", { name: "Ask", exact: true }).click();
  await page.getByRole("button", { name: /attendance enough for the annual exams/ }).click();
  await expect(page.getByTestId("route-ribbon")).toContainText("Notices used");
  await expect(page.getByTestId("route-ribbon")).toContainText("Records used");
  await page.getByRole("button", { name: /^Notice/ }).click();
  const sheet = page.getByRole("dialog");
  await expect(sheet.locator("mark")).toContainText("attendance");
  await sheet.getByRole("button", { name: "Close the notice" }).click();

  await page.getByRole("button", { name: "New conversation" }).click();
  await ask(page, "Is my child going to fail?");
  await expect(page.getByTestId("route-ribbon")).toContainText("Declined");
  await expect(page.getByText("speak with your child's class teacher")).toBeVisible();
  await expect(main).not.toContainText(RISK);

  const answers = await Promise.all(received);
  expect(answers.filter(([, text]) => text.length > 0).length).toBeGreaterThan(5);
  expect(answers.filter(([, text]) => RISK.test(text)).map(([url]) => url)).toEqual([]);
});

test("a parent cannot open staff pages or another family's child", async ({ page }) => {
  await enter(page, "Parent");
  for (const path of ["/early-bell", "/overview", "/people", "/classes"]) {
    await page.goto(path);
    await expect(page.getByRole("heading", { name: "There is no such page" })).toBeVisible();
  }
  await page.goto("/children?child=2");
  await expect(page.getByRole("heading", { name: "Naina Chauhan" })).toBeVisible();
  const headers = { origin: "http://localhost:3010" };
  expect((await page.request.delete("/api/notices/1", { headers })).status()).toBe(403);
});
