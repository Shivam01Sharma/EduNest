import { expect, test } from "@playwright/test";
import type { WallAnswer } from "../../lib/types";
import { visitFrom } from "./help";

const ORIGIN = { origin: "http://localhost:3010" };

test("both schools answer the same question from their own notice", async ({ page }) => {
  await visitFrom(page, "198.51.100.10");
  await page.goto("/");
  await page.getByRole("link", { name: "The Wall" }).click();
  await expect(page).toHaveURL("/wall");
  const sides = page.getByTestId("both-schools").getByRole("article");
  await expect(sides.nth(0)).toContainText("Neem Valley");
  await expect(sides.nth(0)).toContainText("at least 75 percent");
  await expect(sides.nth(1)).toContainText("Lotus Lake");
  await expect(sides.nth(1)).toContainText("at least 80 percent");
  await expect(sides.nth(0).locator("mark").first()).toContainText("75 percent");

  await page.getByRole("radio", { name: /attendance/ }).focus();
  const reply = page.waitForResponse("**/api/wall/questions/late-fee");
  await page.keyboard.press("ArrowDown"); // the next question, without a mouse
  const answer = (await (await reply).json()) as WallAnswer;
  for (const [at, notice] of [answer.home, answer.other].entries()) {
    await expect(sides.nth(at)).toContainText(notice!.title);
    for (const { text } of notice!.sentences) await expect(sides.nth(at)).toContainText(text);
  }
});

test("every attack shows the server's own refusal", async ({ page }) => {
  await visitFrom(page, "198.51.100.11");
  await page.goto("/wall");
  await expect(page.getByRole("textbox")).toHaveCount(0);
  const attacks = page.getByRole("listitem").filter({ has: page.getByRole("button", { name: /^Run/ }) });
  await expect(attacks).toHaveCount(5);
  const expected = [
    /GET \/api\/students\/\d+[\s\S]*answered 404[\s\S]*"detail": "Not found"/,
    /GET \/api\/classes\/\d+\/students[\s\S]*answered 404[\s\S]*"detail": "Not found"/,
    /X-School-Id: \d+[\s\S]*answered 200[\s\S]*Neem Valley/,
    /SELECT school_id, count\(\*\)[\s\S]*school_id \d+: \d+ students/,
    /INSERT INTO notices[\s\S]*violates row-level security policy/,
  ];
  for (const [at, words] of expected.entries()) {
    const reply = page.waitForResponse((one) => one.url().includes("/api/wall/attacks/"));
    await attacks.nth(at).getByRole("button").click();
    const sent = (await (await reply).json()) as { reply: string; blocked: boolean };
    expect(sent.blocked).toBe(true);
    await expect(attacks.nth(at)).toContainText(words);
    await expect(attacks.nth(at)).toContainText("Stopped");
    await expect(attacks.nth(at).locator("pre").nth(1)).toHaveText(sent.reply); // unchanged on the page
  }
});

test("only the fixed list can be sent, and only from this site", async ({ page }) => {
  const from = { ...ORIGIN, "x-forwarded-for": "198.51.100.12" };
  const post = (path: string, headers: Record<string, string> = from) => page.request.post(path, { headers });
  expect((await post("/api/wall/attacks/drop-tables")).status()).toBe(422);
  expect((await post("/api/wall/attacks/DROP%20TABLE")).status()).toBe(404);
  expect((await post("/api/wall/questions/attendance")).status()).toBe(404);
  expect((await page.request.get("/api/wall/attacks/open-record")).status()).toBe(404);
  expect((await post("/api/wall/attacks/open-record", { origin: "https://example.com" })).status()).toBe(403);
});

test("too many tries are refused and explained", async ({ page }) => {
  const headers = { ...ORIGIN, "x-forwarded-for": "198.51.100.13" };
  await visitFrom(page, "198.51.100.13");
  await page.goto("/wall");
  const codes: number[] = [];
  for (let n = 0; n < 39; n++) {
    codes.push((await page.request.get("/api/wall/questions/phone", { headers })).status());
  }
  expect(codes.filter((code) => code === 200)).toHaveLength(38); // the page itself used two
  const refused = await page.request.get("/api/wall/questions/phone", { headers });
  expect(refused.status()).toBe(429);
  expect(Number(refused.headers()["retry-after"])).toBeGreaterThan(0);
  await page.getByRole("button", { name: /^Run this attack: Open/ }).click();
  await expect(page.getByText(/^Too many tries\. Please wait \d+ seconds\.$/)).toBeVisible();
  const other = { ...headers, "x-forwarded-for": "198.51.100.14" };
  expect((await page.request.get("/api/wall/questions/phone", { headers: other })).status()).toBe(200);
});

test("a server that does not answer is explained", async ({ page }) => {
  await page.goto("http://localhost:3011/wall");
  await expect(page.getByText("The demo schools are not answering")).toBeVisible();
});
