import { existsSync, readFileSync } from "node:fs";
import { expect, test } from "@playwright/test";

const FILES = [
  "agent", "agent_weak_points", "rag", "judge_check", "risk_model",
  "risk_validation", "risk_shift", "embeddings", "search_validation", "search_export",
];
// eslint-disable-next-line @typescript-eslint/no-explicit-any
const read = (name: string): any => JSON.parse(readFileSync(`../results/${name}.json`, "utf8"));
const day = (date: string) =>
  new Intl.DateTimeFormat("en-GB", { day: "numeric", month: "short", year: "numeric", timeZone: "Asia/Kolkata" }).format(new Date(date));

test("the main score and all its failures come from the result file", async ({ page }) => {
  const { test: result } = read("agent");
  await page.goto("/proof");
  const part = page.locator("section").filter({ has: page.getByRole("heading", { name: "The assistant", exact: true }) });
  await expect(part.getByText("55 of 60", { exact: true })).toBeVisible();
  expect(result.task_success).toMatchObject({ right: 55, of: 60 });
  await expect(part).toContainText(result.source.commit.slice(0, 7));
  await expect(part).toContainText(day(result.source.date));
  await expect(part).toContainText("What this does not show");
  const failures = part.getByRole("listitem").filter({ hasText: "Marked wrong" });
  await expect(failures).toHaveCount(result.failures.length);
  for (const [at, one] of result.failures.entries()) {
    await expect(failures.nth(at)).toContainText(one.id);
    if (!one.routes.includes("risk")) {
      await expect(failures.nth(at)).toContainText(one.messages[0]);
      await expect(failures.nth(at)).toContainText(one.answer);
    }
  }
  await expect(part.getByRole("img", { name: /^55 of 60 cases right\. Failed: t19, t20, t29, t33, t34\.$/ })).toBeVisible();
});

test("later checks stand apart with their own size", async ({ page }) => {
  const later = read("agent_weak_points");
  await page.goto("/proof");
  const table = page.getByRole("table", { name: "After the fixes" });
  const row = (name: string) => table.getByRole("row", { name: new RegExp(`^${name}`) });
  const score = (one?: { right: number; of: number }) => (one ? `${one.right} of ${one.of}` : "Not measured yet");
  await expect(row("New cases")).toContainText(score(later.check?.task_success));
  await expect(row("Practice cases")).toContainText(score(later.practice.task_success));
  await expect(row("Development cases")).toContainText(score(later.development.task_success));
  await expect(row("Look-alike notices")).toContainText(score(later.similar_notices));
});

test("the other scores match their files", async ({ page }) => {
  const [rag, risk, search] = [read("rag"), read("risk_model"), read("embeddings")];
  const main = page.getByRole("main");
  await page.goto("/proof");
  for (const number of [
    `${rag.test.answers.correct.passed} of ${rag.test.answers.correct.of}`,
    `${rag.test.answers.ragas.faithfulness.mean}`,
    `${risk.roc_auc}`,
    risk.rows.used.toLocaleString("en-GB"),
    `${search.scores.all.mrr.original}`,
    `${search.scores.all.mrr.fine_tuned}`,
  ]) {
    await expect(main.getByText(number, { exact: true }).filter({ visible: true }).first()).toBeVisible();
  }
  const table = page.getByRole("table", { name: "Every result file" });
  for (const name of FILES) {
    const row = table.getByRole("row").filter({ has: page.getByText(`${name}.json`, { exact: true }) });
    await expect(row).toContainText(read(name).source.commit.slice(0, 7));
    await expect(row).toContainText(day(read(name).source.date));
  }
});

test("without result files the page says so and shows no number", async ({ page }) => {
  expect(existsSync("tests/no-results")).toBe(false);
  await page.goto("http://localhost:3011/proof");
  const main = page.getByRole("main");
  await expect(main.getByText("Not measured yet.")).toHaveCount(4);
  await expect(page.getByRole("table", { name: "Every result file" }).getByText("Not measured yet").filter({ visible: true })).toHaveCount(FILES.length);
  await expect(main).not.toContainText(/\d of \d|0\.\d/);
});
