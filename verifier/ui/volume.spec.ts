import { expect, test } from "@playwright/test";

import { appUrl, login } from "./helpers";

test.describe("volume dataset @volume", () => {
  test("@volume 1000 errata list paginates with one request per page", async ({ page }) => {
    await login(page, "editor1");
    const listRequests: string[] = [];
    page.on("request", (request) => {
      if (request.url().includes("/api/books/201/errata")) listRequests.push(request.url());
    });
    await page.goto(appUrl("/books/201"));
    await page.getByTestId("link-errata").click();
    await expect(page).toHaveURL(/\/books\/201\/errata$/);
    await expect(page.getByTestId("errata-total")).toHaveText("共 1000 条");
    await expect(page.getByTestId("errata-count-pending")).toHaveText("400");
    await expect(page.getByTestId("errata-count-accepted")).toHaveText("400");
    await expect(page.getByTestId("errata-count-rejected")).toHaveText("200");
    await expect(page.locator('[data-testid^="errata-row-"]')).toHaveCount(20);
    await expect(page.getByTestId("errata-page-info")).toHaveText("第 1 / 50 页");
    await expect.poll(() => listRequests.length).toBe(1);
    expect(listRequests[0]).toContain("page=1");
    expect(listRequests[0]).toContain("pageSize=20");
    const firstRow = await page.locator('[data-testid^="errata-row-"]').first().getAttribute("data-testid");

    await page.getByTestId("errata-next-page").click();
    await expect(page.getByTestId("errata-page-info")).toHaveText("第 2 / 50 页");
    await expect(page.locator('[data-testid^="errata-row-"]')).toHaveCount(20);
    await expect.poll(() => listRequests.length).toBe(2);
    expect(listRequests[1]).toContain("page=2");
    const secondRow = await page.locator('[data-testid^="errata-row-"]').first().getAttribute("data-testid");
    expect(secondRow).not.toBe(firstRow);

    await page.getByTestId("errata-next-page").click();
    await expect(page.getByTestId("errata-page-info")).toHaveText("第 3 / 50 页");
    await expect.poll(() => listRequests.length).toBe(3);
    await page.getByTestId("errata-prev-page").click();
    await expect(page.getByTestId("errata-page-info")).toHaveText("第 2 / 50 页");
    await expect.poll(() => listRequests.length).toBe(4);

    await page.getByTestId("errata-filter-status").selectOption("accepted");
    await expect(page.getByTestId("errata-total")).toHaveText("共 400 条");
    await expect(page.getByTestId("errata-page-info")).toHaveText("第 1 / 20 页");
    await expect.poll(() => listRequests.length).toBe(5);
    await expect(page.locator('[data-testid^="errata-row-"]')).toHaveCount(20);
    for (const url of listRequests) {
      expect(url).toContain("/api/books/201/errata");
    }
  });

  test("@volume 1000 errata candidates paginate with one request per page", async ({ page }) => {
    await login(page, "editor1");
    const candidateRequests: string[] = [];
    page.on("request", (request) => {
      if (request.url().includes("/api/reprints/401/candidates")) candidateRequests.push(request.url());
    });
    await page.goto(appUrl("/reprints/401"));
    await expect(page.getByTestId("reprint-title")).toContainText("千页校样");
    await expect(page.getByTestId("reprint-version")).toHaveText("版本 1");
    await expect(page.getByTestId("reprint-stat-pending")).toHaveText("400");
    await expect(page.getByTestId("reprint-stat-rejected")).toHaveText("200");
    await expect(page.getByTestId("reprint-candidates-total")).toHaveText("共 400 条");
    await expect(page.locator('[data-testid^="reprint-candidate-"]')).toHaveCount(20);
    await expect(page.getByTestId("reprint-page-info")).toHaveText("第 1 / 20 页");
    await expect.poll(() => candidateRequests.length).toBe(1);
    expect(candidateRequests[0]).toContain("page=1");

    await page.getByTestId("reprint-next-page").click();
    await expect(page.getByTestId("reprint-page-info")).toHaveText("第 2 / 20 页");
    await expect(page.locator('[data-testid^="reprint-candidate-"]')).toHaveCount(20);
    await expect.poll(() => candidateRequests.length).toBe(2);
    expect(candidateRequests[1]).toContain("page=2");

    await page.getByTestId("reprint-filter-category").selectOption("typo");
    await expect(page.getByTestId("reprint-candidates-total")).toHaveText("共 100 条");
    await expect(page.getByTestId("reprint-page-info")).toHaveText("第 1 / 5 页");
    await expect.poll(() => candidateRequests.length).toBe(3);
    await page.getByTestId("reprint-filter-page").fill("99");
    await expect(page.getByTestId("reprint-candidates-total")).toHaveText("共 0 条");
    await expect(page.locator('[data-testid^="reprint-candidate-"]')).toHaveCount(0);
  });
});

