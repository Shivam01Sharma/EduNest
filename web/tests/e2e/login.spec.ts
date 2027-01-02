import { expect, test } from "@playwright/test";
import { PASSWORD } from "./help";

test("a teacher logs in with an email and a password, after some mistakes", async ({ page, context }) => {
  await page.goto("/");
  await page.getByRole("link", { name: "School login" }).click();
  await expect(page).toHaveURL("/login");
  const [email, password] = [page.getByLabel("Login name or email"), page.getByRole("textbox", { name: "Password" })];
  await page.getByRole("button", { name: "Log in" }).click();
  await expect(page.getByText("Write your login name or email.")).toBeVisible();
  await expect(page.getByText("Write your password.")).toBeVisible();
  await expect(email).toBeFocused();

  await email.fill("teacher1@neem-valley.example");
  await password.fill("not-the-password");
  await password.press("Enter");
  await expect(page.getByText("Wrong login name or password")).toBeVisible();
  await expect(email).toHaveValue("teacher1@neem-valley.example"); // no need to write it again
  await expect(password).toHaveValue("");
  expect((await context.cookies()).filter((one) => one.name === "edunest_session")).toEqual([]);

  await password.fill(PASSWORD);
  await expect(password).toHaveAttribute("type", "password");
  await page.getByRole("button", { name: "Show password" }).click();
  await expect(password).toHaveAttribute("type", "text");
  await page.getByRole("button", { name: "Log in" }).click();
  await expect(page).toHaveURL("/early-bell");
  expect((await context.cookies()).find((one) => one.name === "edunest_session")).toMatchObject({ httpOnly: true, sameSite: "Lax" });
});

test("an unknown email gets the same answer as a wrong password", async ({ page }) => {
  await page.goto("/login");
  await page.getByLabel("Login name or email").fill("nobody@neem-valley.example");
  await page.getByRole("textbox", { name: "Password" }).fill("whatever");
  await page.getByRole("button", { name: "Log in" }).click();
  await expect(page.getByText("Wrong login name or password. Check both")).toBeVisible();
});

test("a school that does not answer is explained", async ({ page }) => {
  await page.goto("http://localhost:3011/login");
  await page.getByLabel("Login name or email").fill("teacher1@neem-valley.example");
  await page.getByRole("textbox", { name: "Password" }).fill("whatever");
  await page.getByRole("button", { name: "Log in" }).click();
  await expect(page.getByText("The school is not answering")).toBeVisible();
});
