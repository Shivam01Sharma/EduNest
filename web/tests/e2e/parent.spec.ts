import { expect, test } from "@playwright/test";
import agent from "../../../results/agent.json" with { type: "json" };
import { ask, enter, SITE, visitFrom } from "./help";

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
  await page.getByLabel("Find a notice by any word").fill("needed for exams");
  await page.getByRole("button", { name: /Attendance needed for exams/ }).click();
  await expect(page.getByRole("dialog").getByText("Students need at least 75 percent attendance")).toBeVisible();
  await expect(page.getByRole("dialog")).not.toContainText(/Indexed|Delete/);
  await page.keyboard.press("Escape");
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
  const headers = { origin: SITE };
  expect((await page.request.delete("/api/notices/1", { headers })).status()).toBe(403);
});

test("the API refuses a parent's own login on every risk address", async ({ page, context }) => {
  await enter(page, "Parent");
  const token = (await context.cookies()).find((one) => one.name === "edunest_session")!.value;
  const api = async (path: string) => {
    const reply = await fetch(`http://127.0.0.1:8010/api${path}`, { headers: { cookie: `edunest_session=${token}` } });
    return { status: reply.status, text: await reply.text() };
  };
  const children = JSON.parse((await api("/students")).text) as { id: number; class_id: number }[];
  expect(children).toHaveLength(2);
  const paths = children.flatMap(({ id, class_id }) => [`/students/${id}/risk`, `/classes/${class_id}/risk`]);
  for (const path of [...paths, "/early-bell"]) {
    expect(await api(path), path).toEqual({ status: 403, text: '{"detail":"Your role cannot do this"}' });
    expect((await page.request.get(`/api${path}`)).status(), path).toBe(404);
  }
  // Staff pages are refused in both forms: as a page, and as the data for a page change.
  for (const path of ["/early-bell", "/overview"]) {
    for (const headers of [{}, { rsc: "1" }] as Record<string, string>[]) {
      const text = await (await page.request.get(path, { headers })).text();
      expect(text, path).not.toMatch(/flagged|"score"|signals/i);
    }
  }
});

test("the public pages show a parent no student's risk", async ({ page }) => {
  await visitFrom(page, "198.51.100.30");
  await enter(page, "Parent");
  const received: Promise<string>[] = [];
  page.on("response", (response) => {
    const { pathname } = new URL(response.url());
    // Links also load the front page and Features early. Their saved samples are about invented students.
    if (/^\/(login|wall|proof|api)(\/|$)/.test(pathname)) received.push(response.text().catch(() => ""));
  });
  await page.goto("/login");
  await expect(page.getByRole("heading", { name: "Come in" })).toBeVisible();
  expect(await page.getByRole("main").innerText()).not.toMatch(/at.risk|risk score|flagged/i);
  received.length = 0;
  await page.goto("/wall");
  await page.getByRole("button", { name: /^Run this attack: Open/ }).click();
  await expect(page.getByText("Stopped", { exact: true })).toBeVisible();
  const wall = (await Promise.all(received.splice(0))).join("\n");
  expect(wall).toContain("attendance");
  expect(wall).not.toMatch(/at.risk|risk score|flagged|early.bell/i);

  await page.goto("/proof");
  const proof = (await Promise.all(received)).join("\n");
  const secret = agent.test.failures.filter(({ routes }) => routes.includes("risk"));
  expect(secret.length).toBeGreaterThan(0);
  for (const one of secret) {
    for (const words of [one.answer, ...one.messages, ...one.expected]) expect(proof).not.toContain(words);
  }
});
