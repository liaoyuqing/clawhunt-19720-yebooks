import fs from "node:fs";
import path from "node:path";
import { fileURLToPath } from "node:url";

import { expect, type Page } from "@playwright/test";

const here = path.dirname(fileURLToPath(import.meta.url));

export interface UiState {
  appUrl: string;
  apiUrl: string;
  dataset: string;
}

export const DEMO_LOGIN = "yebooks-demo";

export function uiState(): UiState {
  const raw = fs.readFileSync(path.join(here, "..", ".ui-state.json"), "utf8");
  return JSON.parse(raw) as UiState;
}

export function appUrl(pathname: string): string {
  return uiState().appUrl + pathname;
}

export async function login(page: Page, username: string, password: string = DEMO_LOGIN): Promise<void> {
  await page.goto(appUrl("/login"));
  await page.getByTestId("login-username").fill(username);
  await page.getByTestId("login-password").fill(password);
  await page.getByTestId("login-submit").click();
  await expect(page).toHaveURL(/\/books$/);
  await expect(page.getByTestId("books-table")).toBeVisible();
}

export async function logout(page: Page): Promise<void> {
  await page.getByTestId("nav-logout").click();
  await expect(page).toHaveURL(/\/login$/);
}

