import { expect, test } from "@playwright/test";
import AxeBuilder from "@axe-core/playwright";

async function assertNoSeriousA11yViolations(page: import("@playwright/test").Page) {
  const results = await new AxeBuilder({ page }).analyze();
  const severe = results.violations.filter(
    (v) => v.impact === "serious" || v.impact === "critical",
  );
  expect(severe).toEqual([]);
}

test("officer flow, bilingual toggle, theme toggle, and zero serious/critical axe violations", async ({
  page,
}) => {
  await page.goto("/login");
  await assertNoSeriousA11yViolations(page);

  await page.getByLabel("Username").fill("phe_officer");
  await page.getByLabel("Password").fill("mool-officer-demo!");
  await page.getByRole("button", { name: "Sign in" }).click();

  await expect(page).toHaveURL("/");
  await expect(page.getByText("SYNTHETIC DATA")).toBeVisible();
  await expect(page.getByRole("link", { name: "Admin" })).toHaveCount(0);

  // Light + English axe check
  await assertNoSeriousA11yViolations(page);

  // Toggle to Hindi + Dark
  await page.getByRole("button", { name: "हिन्दी" }).click();
  await expect(page.locator("html")).toHaveAttribute("lang", "hi");
  await page.getByRole("button", { name: /डार्क|लाइट|Dark|Light/i }).click();
  await expect(page.locator("html")).toHaveClass(/dark/);
  await assertNoSeriousA11yViolations(page);

  // Switch back to English + Light
  await page.getByRole("button", { name: "English" }).click();
  await page.getByRole("button", { name: /Dark|Light/i }).click();

  // Open issue -> Accept -> Start action -> View impact
  await page.getByRole("link", { name: /HP-1042/i }).click();
  await expect(page).toHaveURL(/\/issues\/CLU-PUB-HP1042/);
  await assertNoSeriousA11yViolations(page);

  await page.getByRole("button", { name: "Accept" }).click();
  await page.getByRole("button", { name: "Start action" }).click();

  await expect(page).toHaveURL("/interventions");
  await expect(page.getByText(/Weekly complaint counts/i)).toBeVisible();
  await assertNoSeriousA11yViolations(page);

  await page.getByRole("link", { name: "Help" }).click();
  await expect(page).toHaveURL("/help");
  await assertNoSeriousA11yViolations(page);
});
