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

test("reminder arrives in the inbox and can be marked read", async ({ page }) => {
  test.setTimeout(180_000);
  const title = `Reminder task ${Date.now()}`;
  await loginAsAdmin(page);

  const token = await page.evaluate(() => localStorage.getItem("todomust.access_token"));

  const task = await page.evaluate(
    async ({ title, token }) => {
      const response = await fetch("/api/v1/tasks", {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
          Authorization: `Bearer ${token}`,
        },
        body: JSON.stringify({ title, category: "study" }),
      });
      if (!response.ok) throw new Error("task creation failed");
      return (await response.json()) as { id: string };
    },
    { title, token },
  );

  const start = new Date(Date.now() + 31 * 60 * 1000);
  const end = new Date(start.getTime() + 30 * 60 * 1000);
  await page.evaluate(
    async ({ taskId, start, end, token }) => {
      const response = await fetch(`/api/v1/tasks/${taskId}/sessions`, {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
          Authorization: `Bearer ${token}`,
        },
        body: JSON.stringify({ start_at: start, end_at: end }),
      });
      if (!response.ok) throw new Error("session creation failed");
    },
    { taskId: task.id, start: start.toISOString(), end: end.toISOString(), token },
  );

  await page.getByRole("navigation").getByRole("link", { name: "Notifications" }).click();
  await expect(page.getByText(new RegExp(`Reminder: ${title}`))).toBeVisible({
    timeout: 120_000,
  });

  await page.getByRole("button", { name: "Mark as read" }).first().click();
  await expect(page.getByText("0 unread")).toBeVisible();
});

test("admin export of another user's tasks is audited", async ({ page }) => {
  await loginAsAdmin(page);

  const nav = page.getByRole("navigation");
  await nav.getByRole("link", { name: "Users" }).click();
  await page.getByPlaceholder("Search email or name").fill("demo@todomust.dev");
  const demoRow = page.getByRole("row", { name: /demo@todomust.dev/ });
  await expect(demoRow).toBeVisible();

  const download = page.waitForEvent("download");
  await demoRow.getByRole("button", { name: "Export tasks" }).click();
  await download;

  await nav.getByRole("link", { name: "Audit log" }).click();
  await page.getByLabel("Filter by action").fill("user.data_export");
  await expect(page.getByText("user.data_export").first()).toBeVisible();
});
