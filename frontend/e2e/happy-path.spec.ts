import { expect, test, type Page } from "@playwright/test";

const ADMIN_EMAIL = "admin@todomust.dev";
const ADMIN_PASSWORD = "admin12345";

async function loginAsAdmin(page: Page) {
  await page.goto("/login");
  await page.getByLabel("Email").fill(ADMIN_EMAIL);
  await page.getByLabel("Password").fill(ADMIN_PASSWORD);
  await page.getByRole("button", { name: "Sign in" }).click();
  await expect(page.getByRole("heading", { name: /Hello/ })).toBeVisible();
}

test("admin can create a task, schedule it, and see the audit trail", async ({ page }) => {
  const title = `E2E task ${Date.now()}`;

  await loginAsAdmin(page);

  // Language switching keeps the session alive and re-renders the shell.
  const languageSwitch = page.locator("header select");
  await languageSwitch.selectOption("ru");
  await expect(page.getByRole("heading", { name: /Здравствуйте/ })).toBeVisible();
  await expect(page.getByRole("link", { name: "Задачи" })).toBeVisible();
  await languageSwitch.selectOption("en");
  await expect(page.getByRole("link", { name: "Tasks" })).toBeVisible();

  // Create a task.
  const nav = page.getByRole("navigation");
  await nav.getByRole("link", { name: "Tasks" }).click();
  await page.getByRole("button", { name: "New task" }).first().click();
  const taskDialog = page.getByRole("dialog");
  await taskDialog.getByLabel("Title").fill(title);
  await taskDialog.getByLabel("Category").selectOption("work");
  await taskDialog.getByRole("button", { name: "Save" }).click();
  await expect(page.getByText(title)).toBeVisible();

  // Schedule a session for it.
  await nav.getByRole("link", { name: "Schedule" }).click();
  await page.getByRole("button", { name: "New session" }).first().click();
  await page.getByRole("button", { name: "Create session" }).click();
  await expect(page.getByText("Session scheduled.")).toBeVisible();
  await expect(page.getByRole("button", { name: new RegExp(title) })).toBeVisible();

  // Scheduling the same slot again warns about the overlap without blocking.
  await page.getByRole("button", { name: "New session" }).first().click();
  await page.getByRole("button", { name: "Create session" }).click();
  await expect(page.getByText(/overlaps 1 other session/)).toBeVisible();

  // Perform an audited administrative action on the demo user.
  await nav.getByRole("link", { name: "Users" }).click();
  await page.getByPlaceholder("Search email or name").fill("demo@todomust.dev");
  const demoRow = page.getByRole("row", { name: /demo@todomust.dev/ });
  await expect(demoRow).toBeVisible();
  await demoRow.getByRole("button", { name: "Reset password" }).click();

  const dialog = page.getByRole("dialog");
  await dialog.getByLabel("New password").fill("e2e-password-123");
  await dialog.getByRole("button", { name: "Reset password" }).click();
  await expect(page.getByText("Password reset.")).toBeVisible();

  // The audit log records it.
  await nav.getByRole("link", { name: "Audit log" }).click();
  await expect(page.getByText("user.password_reset")).toBeVisible();

  // Signing out clears the session and returns to the login screen.
  await page.getByRole("button", { name: "Sign out" }).click();
  await expect(page.getByRole("heading", { name: "Welcome back" })).toBeVisible();
});
