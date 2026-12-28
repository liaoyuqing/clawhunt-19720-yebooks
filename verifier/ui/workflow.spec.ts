import { expect, test } from "@playwright/test";

import { appUrl, login, logout } from "./helpers";

test.describe("reprint workflow across roles (default seed)", () => {
  test("chief creates and locks a reprint, editor applies errata, history keeps rejections", async ({ page, browser }) => {
    await login(page, "chief");
    await page.goto(appUrl("/books/3"));
    await page.getByTestId("link-reprints").click();
    await expect(page).toHaveURL(/\/books\/3\/reprints$/);
    await expect(page.getByTestId("reprint-create")).toBeVisible();
    await page.getByTestId("reprint-create").click();
    await expect(page).toHaveURL(/\/reprints\/\d+$/);
    const printingId = new URL(page.url()).pathname.split("/").pop() as string;
    await expect(page.getByTestId("reprint-title")).toContainText("风筝与算术");
    await expect(page.getByTestId("reprint-version")).toHaveText("版本 1");
    await expect(page.getByTestId("reprint-stat-applied-previous")).toHaveText("0");
    await expect(page.getByTestId("reprint-stat-applied-draft")).toHaveText("0");
    await expect(page.getByTestId("reprint-stat-pending")).toHaveText("2");
    await expect(page.getByTestId("reprint-stat-rejected")).toHaveText("1");
    await expect(page.locator('[data-testid^="reprint-candidate-"]')).toHaveCount(2);
    await expect(page.getByTestId("reprint-lock")).toBeVisible();
    await expect(page.getByTestId("reprint-apply-selected")).toHaveCount(0);
    await expect(page.locator('[data-testid^="reprint-apply-"]:not([data-testid="reprint-apply-selected"])')).toHaveCount(0);

    const editorContext = await browser.newContext({ viewport: { width: 1360, height: 900 } });
    const editorPage = await editorContext.newPage();
    await login(editorPage, "editor2");
    await editorPage.goto(appUrl("/books/3"));
    await expect(editorPage.getByTestId("link-reprints")).toHaveCount(0);
    await editorPage.getByTestId("link-errata").click();
    await expect(editorPage).toHaveURL(/\/books\/3\/errata$/);
    await editorPage.goto(appUrl("/reprints/" + printingId));
    await expect(editorPage.getByTestId("reprint-version")).toHaveText("版本 1");
    await expect(editorPage.getByTestId("reprint-lock")).toHaveCount(0);
    await expect(editorPage.locator('[data-testid^="reprint-candidate-"]')).toHaveCount(2);
    const firstCandidate = editorPage.locator('[data-testid^="reprint-candidate-"]').first();
    const firstId = ((await firstCandidate.getAttribute("data-testid")) ?? "").replace("reprint-candidate-", "");
    expect(firstId).not.toBe("");
    await editorPage.getByTestId("reprint-apply-" + firstId).click();
    await expect(editorPage.getByTestId("reprint-version")).toHaveText("版本 2");
    await expect(editorPage.getByTestId("reprint-message")).toContainText("已并入 1 条");
    await expect(editorPage.getByTestId("reprint-stat-applied-draft")).toHaveText("1");
    await expect(editorPage.getByTestId("reprint-stat-pending")).toHaveText("1");
    await expect(editorPage.getByTestId("reprint-applied-" + firstId)).toBeVisible();
    await expect(editorPage.locator('[data-testid^="reprint-candidate-"]')).toHaveCount(1);

    const remaining = editorPage.locator('[data-testid^="reprint-candidate-"]').first();
    const remainingId = ((await remaining.getAttribute("data-testid")) ?? "").replace("reprint-candidate-", "");
    await editorPage.getByTestId("reprint-select-" + remainingId).check();
    await editorPage.getByTestId("reprint-apply-selected").click();
    await expect(editorPage.getByTestId("reprint-version")).toHaveText("版本 3");
    await expect(editorPage.getByTestId("reprint-stat-applied-draft")).toHaveText("2");
    await expect(editorPage.getByTestId("reprint-stat-pending")).toHaveText("0");
    await expect(editorPage.locator('[data-testid^="reprint-apply-"]:not([data-testid="reprint-apply-selected"])')).toHaveCount(0);
    await expect(editorPage.getByTestId("reprint-applied-" + remainingId)).toBeVisible();

    await editorPage.goto(appUrl("/books/3/reprints"));
    await expect(editorPage.getByTestId("forbidden")).toBeVisible();

    await page.reload();
    await expect(page.getByTestId("reprint-version")).toHaveText("版本 3");
    await expect(page.getByTestId("reprint-stat-applied-draft")).toHaveText("2");
    await page.getByTestId("reprint-lock").click();
    await expect(page.getByTestId("reprint-locked")).toBeVisible();
    await expect(page.getByTestId("reprint-version")).toHaveText("版本 4");
    await expect(page.getByTestId("reprint-lock")).toHaveCount(0);
    await expect(page.locator('[data-testid^="reprint-apply-"]:not([data-testid="reprint-apply-selected"])')).toHaveCount(0);

    await editorPage.goto(appUrl("/reprints/" + printingId));
    await expect(editorPage.getByTestId("reprint-locked")).toBeVisible();
    await expect(editorPage.locator('[data-testid^="reprint-apply-"]:not([data-testid="reprint-apply-selected"])')).toHaveCount(0);
    await expect(editorPage.getByTestId("reprint-apply-selected")).toHaveCount(0);
    await editorPage.getByTestId("link-history").click();
    await expect(editorPage).toHaveURL(/\/books\/3\/history$/);
    await expect(editorPage.getByTestId("history-title")).toContainText("风筝与算术");
    await expect(editorPage.getByTestId("history-printing-6")).toBeVisible();
    await expect(editorPage.locator('[data-testid^="history-errata-"]')).toHaveCount(2);
    await expect(editorPage.getByTestId("history-rejected-17")).toContainText("属作者风格表述，不改");

    await logout(editorPage);
    await login(editorPage, "printops");
    await editorPage.goto(appUrl("/reprints/" + printingId));
    await expect(editorPage.getByTestId("forbidden")).toBeVisible();
    await editorPage.goto(appUrl("/books/3/reprints"));
    await expect(editorPage.getByTestId("forbidden")).toBeVisible();
    await editorPage.goto(appUrl("/books/3/history"));
    await expect(editorPage.getByTestId("history-title")).toContainText("风筝与算术");
    await editorPage.goto(appUrl("/books"));
    await expect(editorPage.getByTestId("books-total")).toHaveText("共 3 本");
    await editorContext.close();
  });
});

