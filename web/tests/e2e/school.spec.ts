import { expect, type Page, test } from "@playwright/test";
import { PASSWORD, SITE } from "./help";

// Another school than the other tests use, because this one changes its people and classes.
const SCHOOL = "lotus-lake.example";

async function logIn(page: Page, name: string, password = PASSWORD) {
  await page.goto("/login");
  await page.getByLabel("Login name or email").fill(name);
  await page.getByRole("textbox", { name: "Password" }).fill(password);
  await page.getByRole("button", { name: "Log in" }).click();
}

const people = (page: Page) => page.getByRole("link", { name: "People", exact: true }).click();
const dialog = (page: Page) => page.getByRole("dialog");

/** Fills the three steps. The caller looks at what comes out. */
async function addTeacher(page: Page, name: string) {
  await page.getByRole("button", { name: "Add a person" }).click();
  await dialog(page).getByText("Teacher", { exact: true }).click();
  await dialog(page).getByLabel("Full name").fill(name);
  await dialog(page).getByRole("button", { name: "Next" }).click();
  await expect(dialog(page).getByRole("heading", { name: "Level" })).toBeFocused();
  await dialog(page).getByRole("button", { name: "Next" }).click();
  await dialog(page).getByRole("button", { name: "Make the ID" }).click();
}

test("an admin builds a class, and the new teacher opens it", async ({ page, browser }) => {
  test.setTimeout(150_000);
  await logIn(page, `admin@${SCHOOL}`);
  await expect(page).toHaveURL("/overview");

  // Two staff IDs are left, and the third is refused.
  await people(page);
  await page.getByRole("link", { name: /staff IDs used/ }).click();
  await expect(page.getByText("18 of 20 staff IDs used")).toBeVisible();
  await addTeacher(page, "Asha Testwala");
  const slip = dialog(page).getByRole("article", { name: "ID of Asha Testwala" });
  await expect(slip).toContainText("Shown only once.");
  const login = await slip.locator("dd").first().innerText();
  const password = await slip.locator("dd").nth(1).innerText();
  expect(login).toMatch(/^[a-z]+-\d{4,}$/);
  await page.keyboard.press("Escape");
  const row = page.getByRole("row", { name: /^Asha Testwala/ });
  await expect(row).toContainText("Starting password");
  await expect(row).toHaveClass(/row-new/);
  await expect(page.getByText(password)).toHaveCount(0);
  await addTeacher(page, "Binod Testwala");
  await expect(dialog(page).getByText("The ID is ready")).toBeVisible();
  await page.keyboard.press("Escape");
  await expect(page.getByText("20 of 20 staff IDs used")).toBeVisible();
  await addTeacher(page, "Chitra Testwala");
  await expect(dialog(page).getByRole("alert")).toContainText("All staff IDs of this school are used");
  await page.keyboard.press("Escape");

  // Two classes, and the same teacher in both.
  await page.getByRole("link", { name: "Classes", exact: true }).click();
  for (const section of ["A", "B"]) {
    await page.getByRole("button", { name: "Add a class" }).click();
    await dialog(page).getByLabel("Grade").selectOption("11");
    await dialog(page).getByLabel("Section").fill(section);
    await dialog(page).getByRole("button", { name: "Add the class" }).click();
    await expect(page.getByRole("link", { name: new RegExp(`^Class register 11-${section}`) })).toBeVisible();
  }
  for (const name of ["11-A", "11-B"]) {
    await page.goto(`/classes?class=${name}&view=subjects`);
    await page.getByLabel("Teacher of English").selectOption({ label: "Asha Testwala" });
    await expect(page.getByText(`Asha Testwala teaches English in ${name} now.`)).toBeVisible();
  }

  // A lesson in 11-A stands in the way of the same hour in 11-B. Only the keyboard is used here.
  await page.getByRole("navigation", { name: "School" }).getByRole("link", { name: "Timetable", exact: true }).click();
  await page.getByRole("navigation", { name: "Class", exact: true }).getByRole("link", { name: "11-A" }).click();
  await expect(page.getByRole("heading", { name: "Press a period of 11-A" })).toBeVisible();
  await page.getByRole("radio", { name: /^English/ }).press("Space");
  await page.getByRole("button", { name: "Monday, period 1: free" }).press("Enter");
  await expect(page.getByRole("button", { name: "Monday, period 1: English Asha Testwala" })).toBeVisible();
  await page.getByRole("navigation", { name: "Class", exact: true }).getByRole("link", { name: "11-B" }).click();
  await expect(page.getByRole("heading", { name: "Press a period of 11-B" })).toBeVisible();
  await page.getByRole("radio", { name: /^English/ }).check();
  await expect(page.getByRole("button", { name: "Monday, period 2: free" })).toBeVisible();
  await page.getByRole("button", { name: "Monday, period 1: in 11-A" }).click();
  await expect(page.getByRole("main").getByRole("alert")).toContainText(/Asha Testwala teaches 11-A at \d+:\d\d on Monday\./);
  await expect(page.getByRole("button", { name: "Monday, period 1: in 11-A" })).toHaveClass(/shakes/);
  await page.getByRole("listitem").filter({ hasText: "English" }).dragTo(page.getByRole("button", { name: "Tuesday, period 1: free" }));
  await expect(page.getByRole("button", { name: "Tuesday, period 1: English Asha Testwala" })).toBeVisible();

  // Students come from a file: first with a mistake, then all at once.
  await people(page);
  await page.getByRole("link", { name: "Add many from a file" }).click();
  const head = "name,class,roll number,admission number\n";
  const file = page.getByLabel("CSV file");
  await file.setInputFiles({ name: "new.csv", mimeType: "text/csv", buffer: Buffer.from(`${head}Dev Testwala,11-A,,\nEsha Testwala,99-Z,,\n`) });
  await expect(page.getByRole("row", { name: /Esha Testwala/ })).toContainText("99-Z");
  await expect(page.getByText("1 good line, 1 line with an error")).toBeVisible();
  await expect(page.getByRole("button", { name: "Add 2 people" })).toBeDisabled();
  await file.setInputFiles({ name: "new.csv", mimeType: "text/csv", buffer: Buffer.from(`${head}Dev Testwala,11-A,,\nEsha Testwala,11-A,,\n`) });
  await page.getByRole("button", { name: "Add 2 people" }).click();
  await expect(page.getByRole("heading", { name: "2 people added" })).toBeVisible();

  await page.getByRole("link", { name: "History", exact: true }).click();
  await expect(page.getByText(/11-A, Monday, period 1: English, Asha Testwala/)).toBeVisible();
  await expect(page.getByText(password)).toHaveCount(0);

  // The new teacher, in another browser.
  const own = await (await browser.newContext({ baseURL: SITE })).newPage();
  await logIn(own, login, password);
  await expect(own).toHaveURL("/new-password");
  await own.goto("/classes");
  await expect(own).toHaveURL("/new-password"); // nothing opens before the own password
  await own.getByLabel("Starting password").fill(password);
  await own.getByLabel("New password", { exact: true }).fill("a tall green tree");
  await own.getByLabel("New password again").fill("a tall green bush");
  await own.getByRole("button", { name: "Save and go in" }).click();
  await expect(own.getByText("The two new passwords are not the same.")).toBeVisible();
  await own.getByLabel("Starting password").fill(password);
  await own.getByLabel("New password", { exact: true }).fill("a tall green tree");
  await own.getByLabel("New password again").fill("a tall green tree");
  await own.getByRole("button", { name: "Save and go in" }).click();
  await expect(own).toHaveURL("/early-bell");
  await own.getByRole("link", { name: "Classes", exact: true }).click();
  await expect(own.getByRole("link", { name: /^Class register/ })).toHaveCount(2);
  await own.getByRole("link", { name: /^Class register 11-A/ }).click();
  await expect(own.getByRole("cell", { name: "Dev Testwala" })).toBeVisible();
  await expect(own.getByRole("button", { name: "Change name or class teacher" })).toHaveCount(0);
  await own.goto("/people"); // a page that only an admin has
  await expect(own.getByRole("button", { name: "Add a person" })).toHaveCount(0);
  await expect(own.getByText("Binod Testwala")).toHaveCount(0);
  expect((await own.request.get("/api/people/students")).status()).toBe(404);

  // Switched off: the open page of the teacher ends with the next step.
  await page.goto("/people?show=staff");
  await page.getByRole("button", { name: "Asha Testwala" }).click();
  await dialog(page).getByRole("button", { name: "Switch off" }).click();
  await dialog(page).getByRole("button", { name: "Switch off" }).click();
  await expect(page.getByText("Asha Testwala is switched off.")).toBeVisible();
  await own.goto("/classes");
  await expect(own).toHaveURL(/\/login/);
});

test("an admin changes the logo and finds a substitute", async ({ page }) => {
  await logIn(page, "admin@banyan-hill.example");
  await expect(page).toHaveURL("/overview");
  await page.getByRole("link", { name: "Settings", exact: true }).click();
  const file = page.getByLabel("Logo file");
  await file.setInputFiles({ name: "logo.svg", mimeType: "image/svg+xml", buffer: Buffer.from("<svg/>") });
  await expect(page.getByText("SVG files are not accepted")).toBeVisible();
  await file.setInputFiles({ name: "logo.png", mimeType: "image/png", buffer: Buffer.from("<svg onload='alert(1)'/>") });
  await expect(page.getByRole("main").getByRole("alert")).toBeVisible();
  const picture = await page.screenshot({ clip: { x: 0, y: 0, width: 60, height: 40 } });
  await file.setInputFiles({ name: "logo.png", mimeType: "image/png", buffer: picture });
  await expect(page.getByText("The logo is saved.")).toBeVisible();
  const logo = page.getByRole("img", { name: /^Logo of/ });
  await expect.poll(() => logo.evaluate((one: HTMLImageElement) => one.naturalWidth)).toBeGreaterThan(0);
  const answer = await page.request.get("/api/school/logo");
  expect(answer.headers()["content-type"]).toBe("image/png");
  expect(answer.headers()["x-content-type-options"]).toBe("nosniff");

  // The next Monday, when there are lessons.
  const day = new Date(Date.now() + 86_400_000);
  while (day.getUTCDay() !== 1) day.setUTCDate(day.getUTCDate() + 1);
  await page.goto(`/timetable?view=substitutes&day=${day.toISOString().slice(0, 10)}`);
  await page.getByLabel("Who is away").selectOption({ index: 1 });
  await page.getByLabel(/^Substitute for/).first().selectOption({ index: 1 });
  await expect(page.getByText(/takes it$/)).toBeVisible();
  await page.getByRole("button", { name: /^Take back/ }).click();
  await expect(page.getByText(/has no substitute now/)).toBeVisible();

  await page.goto("/setup");
  await expect(page.getByText("All five steps are done")).toBeVisible();
});
