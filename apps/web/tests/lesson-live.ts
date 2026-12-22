import { expect, type Page, type Locator } from "@playwright/test";
import type { Lesson } from "../app/learn/lesson/contracts";

export async function liveLesson(
  page: Page,
  subject: string,
  language: string,
  original: string,
) {
  const bio = subject === "Biology";
  const en = language === "English";
  if (!en) {
    await page
      .getByRole("radio", { name: /PersonaClass \+ TermBridge/ })
      .check();
    await page.getByRole("radio", { name: /Story Mode|à¤•à¤¹à¤¾à¤¨à¥€|Kahani/ }).check();
  } else await page.getByRole("radio", { name: /Choose as you go/ }).check();
  await page.locator(".support button").click();
  await page.locator('a[href="/learn/lesson"]').click();
  await expect(page.locator(".studio h1")).toHaveText(
    bio ? "osmosis" : "derivative",
  );
  const entry = await page.request.get("/api/lesson");
  expect(entry.headers()["cache-control"]).toContain("no-store");
  const initial = await entry.json();
  expect(initial.selected).toBe(en ? "learner_choice" : "both");
  const post = (action: string) =>
    page.request.post("/api/lesson", {
      headers: { Origin: new URL(page.url()).origin },
      data: { action, id: initial.id },
    });
  expect((await post("start")).status()).toBe(409);
  async function run(button: Locator, mode: string) {
    const response = page.waitForResponse(
      (r) => r.url().endsWith("/api/lesson") && r.request().method() === "POST",
      { timeout: 110000 },
    );
    const now = Date.now();
    await button.press("Enter");
    const res = await response;
    console.log(subject, mode, res.status(), Date.now() - now, "ms");
    expect(res.status()).toBe(200);
    const state = await res.json();
    if (state.lesson && mode === state.lesson.mode) {
      const lesson: Lesson = state.lesson;
      console.log("Gemini", mode, JSON.stringify(lesson.usage));
      expect(lesson.usage.length).toBeGreaterThan(0);
    }
    await expect(
      page.locator(".studio article[aria-busy=false]"),
    ).toBeVisible();
    return state;
  }
  const nav = (name: string) =>
    page.locator(".studio nav button").filter({ hasText: name });
  const finish = page.locator(".handoff .btn").first();
  async function capture(mode: string) {
    for (const width of [1440, 390]) {
      await page.setViewportSize({ width, height: 900 });
      await page.evaluate(() => document.fonts.ready);
      expect(
        await page.evaluate(() => document.documentElement.scrollWidth),
      ).toBe(width);
      await page.screenshot({
        path:
          "../../.runtime/qa/lesson-" +
          subject +
          "-" +
          mode +
          "-" +
          width +
          ".png",
        fullPage: true,
      });
    }
  }
  if (en) {
    await run(nav("Extension exercise"), "extension");
    await expect(page.locator(".practice textarea")).toBeVisible();
    await run(finish, "finish");
    return;
  }
  const story = await run(
    nav(language === "à¤¹à¤¿à¤¨à¥à¤¦à¥€" ? "à¤•à¤¹à¤¾à¤¨à¥€" : "Kahani"),
    "story",
  );
  await expect(page.locator(".illustration")).toBeVisible();
  await capture("story");
  await run(
    nav(language === "à¤¹à¤¿à¤¨à¥à¤¦à¥€" ? "à¤¨à¤¾à¤®à¤¾à¤‚à¤•à¤¿à¤¤ à¤šà¤¿à¤¤à¥à¤°" : "Labelled diagram"),
    "visual",
  );
  await expect(page.locator("figure img")).toBeVisible();
  expect(
    await page
      .locator("figure img")
      .evaluate((e) => (e as HTMLImageElement).naturalWidth),
  ).toBeGreaterThan(0);
  await page.locator("figure .explore button").nth(1).press("Enter");
  await capture("visual");
  const zoom = page.locator("figcaption button");
  await zoom.press("Enter");
  await expect(zoom).toHaveAttribute("aria-pressed", "true");
  expect(
    await page
      .locator(".diagram")
      .evaluate((e) => e.scrollWidth > e.clientWidth),
  ).toBe(true);
  await zoom.press("Enter");
  await page.reload();
  await expect(page.locator("figure img")).toBeVisible();
  await run(
    nav(language === "à¤¹à¤¿à¤¨à¥à¤¦à¥€" ? "à¤šà¤°à¤£à¥‹à¤‚ à¤®à¥‡à¤‚ à¤¹à¤²" : "Step-by-step solution"),
    "steps",
  );
  if (!bio) await expect(page.locator(".katex")).toHaveCount(2);
  await capture("steps");
  const cached = await run(
    nav(language === "à¤¹à¤¿à¤¨à¥à¤¦à¥€" ? "à¤•à¤¹à¤¾à¤¨à¥€" : "Kahani"),
    "cached",
  );
  expect(cached.lesson).toEqual(story.lesson);
  expect(cached.completed).toEqual([]);
  await run(finish, "finish");
  const term = await run(nav("TermBridge"), "term_only");
  await expect(page.locator(".original blockquote").first()).toHaveText(
    original,
  );
  await capture("term");
  await page.locator(".practice button").first().press("Enter");
  await expect(page.locator(".fact")).toHaveCount(0);
  await expect(page.locator(".studio")).not.toContainText(
    /osmosis|derivative/i,
  );
  await page.locator(".practice input").fill(bio ? "osmosis" : "derivative");
  await page.locator(".practice button").first().press("Enter");
  await page.locator(".refs button").first().press("Enter");
  await expect(page.locator(".trace blockquote")).toHaveText(
    term.lesson.sources.rule,
  );
  await run(finish, "finish");
  await page.reload();
  await expect(page.locator(".completed")).toHaveCount(2);
  await page.locator(".handoff .btn").first().click();
  await page.locator(".handoff .btn").first().click();
  await expect(page.locator(".prompt")).toContainText(bio ? "4%" : "6");
  await page.reload();
  await expect(page.locator(".prompt")).toBeVisible();
  expect((await page.request.get("/api/check")).status()).toBe(409);
  const active = await (await page.request.get("/api/lesson")).json();
  expect(active.stage).toBe("bridgeback");
  const blocked = await page.request.post("/api/lesson", {
    headers: { Origin: new URL(page.url()).origin },
    data: { id: initial.id, action: "open", mode: "story" },
  });
  expect(blocked.status()).toBe(409);
  expect(JSON.stringify(active)).not.toMatch(
    /lesson|diagnosis|sources|osmosis|derivative|rubric|selected/i,
  );
}
