import { expect, test } from "@playwright/test";

import { appUrl, login, logout } from "./helpers";

function rowId(testId: string | null): string {
  if (!testId) throw new Error("row has no data-testid");
  return testId.replace("errata-row-", "");
}

test.describe("errata collection (default seed)", () => {
  test("editor records errata, accepts one, rejects another with a reason and filters", async ({ page }) => {
    await login(page, "editor1");
    await page.goto(appUrl("/books/1"));
    await page.getByTestId("link-errata").click();
    await expect(page).toHaveURL(/\/books\/1\/errata$/);
    await expect(page.getByTestId("errata-total")).toHaveText("共 6 条");
    await expect(page.getByTestId("errata-count-pending")).toHaveText("1");
    await expect(page.getByTestId("errata-count-accepted")).toHaveText("4");
    await expect(page.getByTestId("errata-count-rejected")).toHaveText("1");

    await page.getByTestId("errata-page-no").fill("90");
    await page.getByTestId("errata-line-no").fill("2");
    await page.getByTestId("errata-old-text").fill("潮汐表附注有误");
    await page.getByTestId("errata-new-text").fill("潮汐表附注以实测为准");
    await page.getByTestId("errata-category").selectOption("fact");
    await page.getByTestId("errata-note").fill("界面录入");
    await page.getByTestId("errata-submit").click();
    await expect(page.getByTestId("errata-message")).toContainText("待核");
    await expect(page.getByTestId("errata-total")).toHaveText("共 7 条");
    await expect(page.getByTestId("errata-count-pending")).toHaveText("2");
    const firstRow = page.locator('[data-testid^="errata-row-"]').filter({ hasText: "潮汐表附注有误" });
    await expect(firstRow).toHaveCount(1);
    const firstId = rowId(await firstRow.getAttribute("data-testid"));
    await expect(page.getByTestId("errata-row-" + firstId)).toContainText("潮汐表附注以实测为准");
    await expect(page.getByTestId("errata-row-" + firstId)).toContainText("界面录入");
    await page.getByTestId("errata-accept-" + firstId).click();
    await expect(page.getByTestId("errata-status-" + firstId)).toHaveText("已采");
    await expect(page.getByTestId("errata-count-accepted")).toHaveText("5");
    await expect(page.getByTestId("errata-count-pending")).toHaveText("1");
    await expect(page.getByTestId("errata-applied-" + firstId)).toContainText("未并入任何印次");

    await page.getByTestId("errata-page-no").fill("91");
    await page.getByTestId("errata-line-no").fill("1");
    await page.getByTestId("errata-old-text").fill("句末多了一个逗号");
    await page.getByTestId("errata-new-text").fill("删去句末逗号");
    await page.getByTestId("errata-category").selectOption("typo");
    await page.getByTestId("errata-submit").click();
    await expect(page.getByTestId("errata-total")).toHaveText("共 8 条");
    const secondRow = page.locator('[data-testid^="errata-row-"]').filter({ hasText: "句末多了一个逗号" });
    await expect(secondRow).toHaveCount(1);
    const secondId = rowId(await secondRow.getAttribute("data-testid"));
    await page.getByTestId("errata-reject-" + secondId).click();
    await page.getByTestId("errata-reject-reason-" + secondId).fill("按原稿保留");
    await page.getByTestId("errata-reject-confirm-" + secondId).click();
    await expect(page.getByTestId("errata-status-" + secondId)).toHaveText("不采");
    await expect(page.getByTestId("errata-reject-reason-text-" + secondId)).toContainText("按原稿保留");
    await expect(page.getByTestId("errata-count-rejected")).toHaveText("2");

    await page.getByTestId("errata-filter-status").selectOption("rejected");
    await expect(page.getByTestId("errata-total")).toHaveText("共 2 条");
    await expect(page.locator('[data-testid^="errata-row-"]')).toHaveCount(2);
    await expect(page.getByTestId("errata-row-" + secondId)).toContainText("不采");
    await expect(page.getByTestId("errata-row-6")).toContainText("图序核对无误");

    await page.getByTestId("errata-filter-status").selectOption("");
    await page.getByTestId("errata-filter-category").selectOption("typo");
    await expect(page.getByTestId("errata-total")).toHaveText("共 2 条");
    await expect(page.locator('[data-testid^="errata-row-"]')).toHaveCount(2);
    await expect(page.getByTestId("errata-row-" + secondId)).toBeVisible();
    await expect(page.getByTestId("errata-row-3")).toBeVisible();

    await page.getByTestId("errata-filter-status").selectOption("pending");
    await expect(page.getByTestId("errata-total")).toHaveText("共 0 条");
    await page.getByTestId("errata-filter-status").selectOption("");
    await page.getByTestId("errata-filter-category").selectOption("");
    await expect(page.getByTestId("errata-total")).toHaveText("共 8 条");
  });

  test("non-editor roles cannot open the errata editor route", async ({ page }) => {
    await login(page, "chief");
    await expect(page.getByTestId("link-errata")).toHaveCount(0);
    await page.goto(appUrl("/books/1/errata"));
    await expect(page.getByTestId("forbidden")).toBeVisible();
    await expect(page.getByTestId("errata-form")).toHaveCount(0);
    await logout(page);
    await login(page, "printops");
    await page.goto(appUrl("/books/1/errata"));
    await expect(page.getByTestId("forbidden")).toBeVisible();
    await page.goto(appUrl("/reprints/2"));
    await expect(page.getByTestId("forbidden")).toBeVisible();
    await page.goto(appUrl("/books/1/history"));
    await expect(page.getByTestId("history-title")).toContainText("潮汐观测手记");
    await expect(page.getByTestId("history-rejected-6")).toContainText("图序核对无误");
    await expect(page.getByTestId("history-printing-1")).toContainText("已锁定");
  });
});

