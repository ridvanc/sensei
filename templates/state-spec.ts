// sensei state spec: one Playwright test per screen state, kept in the repo as proof.
// Copy next to the project's e2e tests, rename, and fill in SCREEN, PATH and STATES.
// Each state fakes the API with page.route, so the test needs no database or seed data.

import { test, expect, type Page } from "@playwright/test";

const SCREEN = "invoices";
const PATH = "/invoices";
const API = "**/api/invoices*";

type State = {
  name: string;
  status?: number;
  json?: unknown;
  hang?: boolean;
  expectText: RegExp; // what the user must see in this state
};

const many = Array.from({ length: 1000 }, (_, i) => ({ id: `INV-${i + 1}`, total: 100 + i }));

const STATES: State[] = [
  { name: "default", json: many.slice(0, 20), expectText: /INV-1\b/ },
  { name: "empty", json: [], expectText: /no invoices yet/i },
  { name: "error", status: 500, json: { title: "boom" }, expectText: /could not load|try again/i },
  { name: "loading", hang: true, expectText: /loading/i },
  { name: "many", json: many, expectText: /INV-1\b/ },
  { name: "no-permission", status: 403, expectText: /permission|access/i },
];

async function fake(page: Page, s: State) {
  await page.route(API, async (route) => {
    if (s.hang) return;
    await route.fulfill({ status: s.status ?? 200, contentType: "application/json", body: JSON.stringify(s.json ?? {}) });
  });
}

for (const s of STATES) {
  test(`${SCREEN}: ${s.name}`, async ({ page }) => {
    const errors: string[] = [];
    page.on("pageerror", (e) => errors.push(e.message));
    await fake(page, s);
    await page.goto(PATH);
    await expect(page.getByText(s.expectText).first()).toBeVisible();

    // No horizontal overflow, even with 1000 rows or long names.
    const overflow = await page.evaluate(() => document.documentElement.scrollWidth - document.documentElement.clientWidth);
    expect(overflow).toBeLessThanOrEqual(1);
    expect(errors).toEqual([]);
  });
}
