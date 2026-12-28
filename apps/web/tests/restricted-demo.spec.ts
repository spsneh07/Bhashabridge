import { expect, test } from "@playwright/test";

test.skip(process.env.BRIDGE_RESTRICTED_DEMO !== "1", "Restricted server only");

test("restricted allowlist denies direct requests and suffix bypasses", async ({ request }) => {
  expect((await request.get("/health")).status()).toBe(200);
  expect((await request.get("/icon.svg")).status()).toBe(200);
  for (const path of [
    "/", "/learn", "/pilot", "/learn/resume", "/api/resume", "/api/insights",
    "/api/material", "/api/check", "/api/lesson", "/api/check.svg", "/%6cearn",
    "/_next/image?url=/learn&w=64&q=75", "/offline-demo%2f..%2flearn",
  ]) {
    expect((await request.get(path)).status(), path).toBe(404);
  }
  for (const path of ["/api/offline-demo", "/offline-demo", "/health", "/api/material",
    "/api/check", "/api/lesson"]) {
    expect((await request.post(path)).status(), path).toBe(404);
    expect((await request.delete(path)).status(), path).toBe(404);
  }
});

test("only synthetic data and localized demo navigation", async ({ page }) => {
  const failures: string[] = [];
  page.on("response", r => {
    if (r.status() >= 400 || r.headers()["set-cookie"]) failures.push(new URL(r.url()).pathname);
  });
  await page.goto("/offline-demo");
  await expect(page.locator(".offline-demo-banner")).toContainText("Live AI, uploads");
  await expect(page.getByRole("heading", { name: "BridgeCheck" })).toBeVisible();
  await expect(page.locator('a[href^="/"]')).toHaveCount(0);
  for (const [name, text] of [["हिन्दी", "लाइव एआई"], ["Hinglish", "Is demo mein"]]) {
    await page.getByRole("group", { name: "Select language" }).getByRole("button", { name }).click();
    await expect(page.locator(".offline-demo-banner")).toContainText(text);
  }
  expect(failures).toEqual([]);
  for (const topic of ["osmosis", "derivative", "ohms_law", "limiting_reactant"]) {
    for (const lang of ["en", "hi", "hinglish"]) {
      const response = await page.request.get("/api/offline-demo", { params: { topic, lang } });
      expect(response.status()).toBe(200);
      expect(response.headers()["set-cookie"]).toBeUndefined();
      expect(await response.json()).toMatchObject({ topic, language: lang });
    }
  }
});
