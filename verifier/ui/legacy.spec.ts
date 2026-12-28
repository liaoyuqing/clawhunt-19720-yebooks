import { expect, test } from "@playwright/test";

import { appUrl, login, logout } from "./helpers";

test.describe("legacy pages", () => {
  test("unauthenticated visitor is sent to login", async ({ page }) => {
    await page.goto(appUrl("/printings"));
    await expect(page).toHaveURL(/\/login$/);
    await expect(page.getByTestId("login-form")).toBeVisible();
    await page.goto(appUrl("/books/1"));
    await expect(page).toHaveURL(/\/login$/);
  });

  test("editor browses, filters, exports and opens book detail", async ({ page }) => {
    await login(page, "editor1");
    await expect(page.getByTestId("books-total")).toHaveText("共 3 本");
    await expect(page.locator('[data-testid^="book-row-"]')).toHaveCount(3);
    await page.getByTestId("books-filter-category").selectOption("科普");
    await expect(page.locator('[data-testid^="book-row-"]')).toHaveCount(1);
    await expect(page.getByTestId("book-row-1")).toContainText("潮汐观测手记");
    await page.getByTestId("books-filter-category").selectOption("");
    await page.getByTestId("books-search").fill("顾清和");
    await expect(page.locator('[data-testid^="book-row-"]')).toHaveCount(1);
    await expect(page.getByTestId("book-row-2")).toContainText("纸上的微光");
    await page.getByTestId("books-search").fill("");
    await expect(page.locator('[data-testid^="book-row-"]')).toHaveCount(3);
    await expect(page.getByTestId("books-export")).toHaveAttribute("href", "/api/exports/books.csv");
    await page.getByTestId("book-row-1").getByRole("link", { name: "查看" }).click();
    await expect(page.getByTestId("book-title")).toHaveText("潮汐观测手记");
    await expect(page.getByTestId("printing-row-1")).toContainText("已锁定");
    await expect(page.getByTestId("printing-row-2")).toContainText("草稿");
    await page.getByTestId("nav-printings").click();
    await expect(page.locator('[data-testid^="printing-row-"]')).toHaveCount(6);
    await page.getByTestId("printings-filter-status").selectOption("locked");
    await expect(page.locator('[data-testid^="printing-row-"]')).toHaveCount(2);
    await page.getByTestId("printings-filter-status").selectOption("draft");
    await expect(page.locator('[data-testid^="printing-row-"]')).toHaveCount(4);
    await logout(page);
    await page.goto(appUrl("/books"));
    await expect(page).toHaveURL(/\/login$/);
  });
});

