import { expect, type Page } from "@playwright/test";

export const SITE = `http://localhost:${process.env.WEB_PORT ?? 3010}`;
export const PASSWORD = "demo-password-for-tests";

export async function enter(page: Page, role: "Teacher" | "Parent" | "School admin") {
  await page.goto("/login");
  await page.getByRole("button", { name: new RegExp(`^${role}`) }).click();
  await expect(page.getByRole("button", { name: "Sign out" })).toBeVisible();
}

export async function ask(page: Page, question: string) {
  await page.getByLabel("Your question").fill(question);
  await page.keyboard.press("Enter");
}

/** The Wall counts requests by address, so each test comes from its own. */
export async function visitFrom(page: Page, address: string) {
  await page.setExtraHTTPHeaders({ "x-forwarded-for": address });
}
