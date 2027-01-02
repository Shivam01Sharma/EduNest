import { expect, test } from "@playwright/test";
import { ask, enter } from "./help";

// A word that is in no other notice, so the assistant must find this one.
const TITLE = `Quokka club ${Date.now()}`;
const SENTENCE = "Quokka club meets on Tuesday in room 12.";

test("an admin looks around, uploads a notice, asks about it and deletes it", async ({ page }) => {
  await enter(page, "School admin");
  await expect(page).toHaveURL("/overview");
  await expect(page.getByRole("heading", { name: "Neem Valley Demo School" })).toBeVisible();
  await expect(page.getByRole("row", { name: /^9-A 31/ })).toBeVisible();

  await page.getByRole("link", { name: "People", exact: true }).click();
  const find = page.getByLabel(/Find by name/);
  await page.getByLabel("Class", { exact: true }).selectOption("10-B");
  await expect(page.getByText("30 of 120")).toBeVisible();
  await expect(page.getByRole("button", { name: "Naina Chauhan" })).toHaveCount(0);
  await page.getByLabel("Class", { exact: true }).selectOption("");
  await find.fill("Naina Chauhan");
  await expect(page.getByRole("cell", { name: "D10001" })).toBeVisible();
  await page.getByRole("button", { name: "Naina Chauhan" }).press("Enter");
  await expect(page.getByRole("dialog")).toContainText("parent1@neem-valley.example");
  await page.keyboard.press("Escape");
  await expect(page.getByRole("button", { name: "Naina Chauhan" })).toBeFocused();
  await find.fill("Nobody At All");
  await expect(page.getByText("Nobody here matches")).toBeVisible();
  await page.getByRole("navigation", { name: "Kind of people" }).getByRole("link", { name: /^Staff/ }).click();
  await expect(page.getByRole("cell", { name: "English 9-A, English 9-B" })).toBeVisible();

  await page.getByRole("link", { name: "Classes", exact: true }).click();
  await page.getByRole("link", { name: /^Class register 10-B/ }).click();
  await expect(page.getByRole("cell", { name: "Nikita Chauhan" })).toBeVisible();
  await page.getByRole("navigation", { name: "Pages of 10-B" }).getByRole("link", { name: "Timetable" }).click();
  await expect(page.getByRole("heading", { name: "Week of 10-B" })).toBeVisible();

  await page.getByRole("link", { name: "Notices", exact: true }).click();
  await page.getByText("Add a notice").click();
  await page.getByLabel("Title").fill(TITLE);
  const file = page.getByLabel(/^File/);
  await file.setInputFiles({ name: "club.docx", mimeType: "text/plain", buffer: Buffer.from("x") });
  await page.getByRole("button", { name: "Publish notice" }).click();
  await expect(page.getByText("Choose a .txt or .pdf file")).toBeVisible();
  await file.setInputFiles({ name: "club.pdf", mimeType: "application/pdf", buffer: Buffer.from("not a pdf") });
  await page.getByRole("button", { name: "Publish notice" }).click();
  await expect(page.getByText("This is not a PDF file")).toBeVisible();
  await file.setInputFiles({ name: "club.txt", mimeType: "text/plain", buffer: Buffer.from(`${SENTENCE} Bring a hat.`) });
  await page.getByRole("button", { name: "Publish notice" }).click();
  await expect(page.getByText("is published and indexed")).toBeVisible();
  const line = page.getByRole("listitem").filter({ hasText: TITLE });
  await expect(line).toContainText("Indexed, 1 part");

  await page.getByRole("link", { name: "Ask", exact: true }).click();
  await ask(page, "Where does the quokka club meet on Tuesday?");
  await page.getByRole("button", { name: new RegExp(TITLE) }).click();
  await expect(page.getByRole("dialog").locator("mark")).toHaveText(SENTENCE);
  await page.keyboard.press("Escape");

  await page.getByRole("link", { name: "Notices", exact: true }).click();
  await page.getByLabel("Find a notice by any word").fill("quokka");
  await line.getByRole("button").click();
  await page.getByRole("button", { name: "Delete this notice" }).click();
  await page.getByRole("button", { name: "Keep it" }).click();
  await expect(page.getByRole("dialog").getByText(SENTENCE)).toBeVisible();
  await page.getByRole("button", { name: "Delete this notice" }).click();
  await page.getByRole("button", { name: "Delete", exact: true }).click();
  await expect(page.getByText(`“${TITLE}” is deleted.`)).toBeVisible();
  await expect(page.getByRole("dialog")).toHaveCount(0);
  await expect(line).toHaveCount(0);
});
