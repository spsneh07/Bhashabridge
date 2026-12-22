import { expect, test, type Page } from "@playwright/test";

const active = {
  stage: "bridgeback",
  assessment: {
    id: "fixture",
    language: "hi",
    title: "Biology",
    page: 1,
    state: "APPLICATION_PENDING",
    question: "X 4%, Y 2%",
  },
};

for (const width of [1440, 390]) {
  test("Hindi completion and confirmed handoff " + width, async ({ page }) => {
    await page.setViewportSize({ width, height: 900 });
    const actions: string[] = [];
    const support = {
      id: "fixture",
      stage: "support",
      selected: "term_only",
      term: "osmosis",
      language: "hi",
      title: "Biology",
      page: 1,
      original: "A to B",
      terminology: "evaporation",
      cached: ["term_only"],
      lesson: {
        mode: "term_only",
        source_id: "test",
        sources: { rule: "Water" },
        blocks: [{ kind: "fact", text: "osmosis", refs: ["rule"] }],
        exercise: "Recall",
        refs: ["rule"],
      },
    };
    await page.route("**/api/lesson", async (route) => {
      if (route.request().method() === "POST")
        actions.push(route.request().postDataJSON().action);
      const done = actions.includes("finish");
      return route.fulfill({
        json: actions.includes("start")
          ? active
          : {
              ...support,
              completed: done ? ["term_only"] : [],
              canStart: done,
            },
      });
    });
    await page.goto("/learn/lesson");
    await page.locator(".practice button").first().click();
    await page.locator(".practice input").fill("osmosis");
    await page.locator(".practice button").first().click();
    const primary = page.locator(".handoff .btn").first();
    await primary.dblclick();
    await expect(primary).toContainText("à¤¤à¥ˆà¤¯à¤¾à¤°");
    expect(actions).toEqual(["finish"]);
    await page.reload();
    await primary.dblclick();
    await expect(primary).toContainText("à¤¶à¥à¤°à¥‚");
    expect(actions).toEqual(["finish"]);
    await page.locator(".handoff .btn").last().click();
    await primary.click();
    await primary.click();
    await expect(page.locator(".prompt")).toContainText("4%");
    await page.reload();
    await expect(page.locator(".prompt")).toContainText("4%");
    expect(actions).toEqual(["finish", "start"]);
    await expect(page.locator(".studio")).toHaveCount(0);
  });
}

test("only the isolated assessment conflict redirects, once", async ({
  page,
}) => {
  let checks = 0;
  await page.route("**/api/check", (route) => {
    checks++;
    return route.fulfill({
      status: 409,
      json: { code: "active_bridgeback", language: "hi" },
    });
  });
  await page.route("**/api/lesson", (r) => r.fulfill({ json: active }));
  await page.goto("/learn/check");
  await expect(page.locator(".prompt")).toContainText("4%");
  await expect(page).toHaveURL(/learn\/lesson$/);
  expect(checks).toBe(1);
  await page.reload();
  await expect(page.locator(".prompt")).toContainText("4%");
  expect(checks).toBe(1);
});

test("conflicts and localized failures keep an actionable screen", async ({
  page,
}) => {
  for (const [status, code, language, message] of [
    [409, "concurrent_request", "hi", "à¤¥à¥‹à¤¡à¤¼à¥€ à¤¦à¥‡à¤°"],
    [409, "invalid_transition", "hinglish", "Saved step"],
    [503, "provider_failure", "hi", "Gemini"],
    [404, "missing_session", "hinglish", "Session nahi mila"],
    [404, "expired_session", "en", "expired"],
    [409, "unknown", "en", "saved step"],
  ] as const) {
    await page.route(
      "**/api/check",
      (r) => r.fulfill({ status, json: { code, language } }),
      { times: 1 },
    );
    await page.goto("/learn/check");
    await expect(page.locator("main [role=alert]")).toContainText(message);
    await expect(page.locator(".check .panel")).toBeHidden();
    await expect(page).toHaveURL(/learn\/check$/);
  }
});

test("Resume never trusts a missing or unrecognized capability", async ({
  page,
  baseURL,
}) => {
  const response = await page.request.get("/api/resume");
  expect(response.status()).toBe(404);
  expect((await response.json()).code).toBe("missing_session");
  expect(response.headers()["cache-control"]).toContain("no-store");
  await page
    .context()
    .addCookies([{ name: "bb_material", value: "invalid", url: baseURL! }]);
  const expired = await page.request.get("/api/resume");
  expect(expired.status()).toBe(404);
  expect((await expired.json()).code).toBe("expired_session");
  await page.goto("/learn/resume");
  await expect(page.locator("main [role=alert]")).toContainText("expired");
});

test("completing the transfer does not reload or retry evaluation", async ({
  page,
}) => {
  let evaluations = 0;
  let documents = 0;
  page.on("request", (request) => {
    if (request.resourceType() === "document") documents++;
  });
  await page.route("**/api/lesson", (route) => {
    if (route.request().method() === "POST") {
      expect(route.request().postDataJSON().command.action).toBe("evaluate");
      evaluations++;
    }
    return route.fulfill({
      json: evaluations
        ? { stage: "complete" }
        : {
            ...active,
            assessment: {
              ...active.assessment,
              question: undefined,
              state: "TERMINOLOGY_SUBMITTED",
              applicationLocked: true,
              termLocked: true,
            },
          },
    });
  });
  await page.goto("/learn/lesson");
  await page
    .getByText(
      /Evaluate responses|à¤‰à¤¤à¥à¤¤à¤° à¤œà¤¾à¤à¤šà¥‡à¤‚ à¤”à¤° à¤ªà¤°à¤¿à¤£à¤¾à¤® à¤¦à¥‡à¤–à¥‡à¤‚|Answers evaluate karein/,
    )
    .click();
  await expect(
    page.getByText(
      /BridgeBack complete|BridgeBack à¤ªà¥‚à¤°à¤¾ à¤¹à¥à¤†|BridgeBack poora hua/,
    ),
  ).toBeVisible();
  expect(evaluations).toBe(1);
  expect(documents).toBe(1);
});

async function answer(page: Page, text: string) {
  await page.getByRole("textbox").fill(text);
  await page.getByText(/Review answer|à¤‰à¤¤à¥à¤¤à¤° à¤œà¤¾à¤à¤šà¥‡à¤‚|Answer check karein/).click();
  await page
    .getByText(/Confirm and lock|à¤ªà¥à¤·à¥à¤Ÿà¤¿ à¤•à¤°à¤•à¥‡ à¤œà¤®à¤¾ à¤•à¤°à¥‡à¤‚|Confirm karke lock karein/)
    .click();
}
async function resume(page: Page, destination: string) {
  const response = await page.request.get("/api/resume");
  expect(await response.json()).toEqual({ destination });
  await page.goto("/");
  await page.getByRole("link", { name: "Resume", exact: true }).click();
  await expect(page).toHaveURL(new RegExp("/learn/" + destination + "$"), {
    timeout: 20000,
  });
}
async function evaluate(page: Page, api: string) {
  await expect(
    page.getByText(
      /Evaluate responses|à¤‰à¤¤à¥à¤¤à¤° à¤œà¤¾à¤à¤šà¥‡à¤‚ à¤”à¤° à¤ªà¤°à¤¿à¤£à¤¾à¤® à¤¦à¥‡à¤–à¥‡à¤‚|Answers evaluate karein/,
    ),
  ).toBeEnabled({
    timeout: 15000,
  });
  const result = page.waitForResponse(
    (r) => r.url().endsWith(api) && r.request().method() === "POST",
    { timeout: 115000 },
  );
  await page
    .getByText(
      /Evaluate responses|à¤‰à¤¤à¥à¤¤à¤° à¤œà¤¾à¤à¤šà¥‡à¤‚ à¤”à¤° à¤ªà¤°à¤¿à¤£à¤¾à¤® à¤¦à¥‡à¤–à¥‡à¤‚|Answers evaluate karein/,
    )
    .click();
  const response = await result;
  expect(response.status()).toBe(200);
  return response.json();
}

test("BUG-001 live Hindi osmosis through completed BridgeBack", async ({
  page,
  baseURL,
}) => {
  test.skip(
    process.env.BRIDGE_LIVE !== "1",
    "Synthetic live verification only",
  );
  test.setTimeout(300000);
  await page.setViewportSize({ width: 1440, height: 900 });
  await page.goto("/pilot");
  await page.getByText("Biology", { exact: true }).click();
  await page.getByText("à¤¹à¤¿à¤¨à¥à¤¦à¥€", { exact: true }).click();
  await page.getByText("Check material").click();
  await page.getByText("Generate BridgeCheck").click();
  await expect(page.locator(".prompt")).toBeVisible({ timeout: 25000 });
  await resume(page, "check");
  await answer(page, "à¤ªà¤¾à¤¨à¥€ A à¤¸à¥‡ B à¤œà¤¾à¤à¤—à¤¾ à¤•à¥à¤¯à¥‹à¤‚à¤•à¤¿ B à¤®à¥‡à¤‚ à¤šà¥€à¤¨à¥€ à¤…à¤§à¤¿à¤• à¤¹à¥ˆà¥¤");
  await page
    .getByText(/Show English question|à¤…à¤‚à¤—à¥à¤°à¥‡à¤œà¤¼à¥€ à¤ªà¥à¤°à¤¶à¥à¤¨ à¤¦à¥‡à¤–à¥‡à¤‚|English sawaal dekhein/)
    .click();
  await answer(page, "evaporation");
  const baseline = await evaluate(page, "/api/check");
  expect(baseline.diagnosis?.outcome).toBe("LIKELY_LANGUAGE_GAP");
  expect(baseline.diagnosis.recommendation.recommended).toBe("term_only");
  await resume(page, "check");
  await page.locator(".support button").click();
  await expect(page.locator('a[href="/learn/lesson"]')).toBeVisible({
    timeout: 15000,
  });
  await resume(page, "lesson");
  const opened = page.waitForResponse(
    (r) => r.url().endsWith("/api/lesson") && r.request().method() === "POST",
    { timeout: 110000 },
  );
  await page.locator(".studio article .btn").click();
  const lesson = await (await opened).json();
  expect(lesson.lesson.mode).toBe("term_only");
  expect(lesson.lesson.usage.length).toBeGreaterThan(0);
  await resume(page, "lesson");
  await page.locator(".practice button").first().click();
  await page.locator(".practice input").fill("osmosis");
  await page.locator(".practice button").first().click();
  const button = page.locator(".handoff .btn").first();
  await button.dblclick();
  await expect(button).toContainText("à¤¤à¥ˆà¤¯à¤¾à¤°", { timeout: 15000 });
  const state = async () => (await page.request.get("/api/lesson")).json();
  expect((await state()).completed).toEqual(["term_only"]);
  await resume(page, "lesson");
  await page.locator(".studioBar a").click();
  await page.locator('a[href="/learn/lesson"]').click();
  await button.click();
  expect((await state()).stage).toBe("support");
  await button.click();
  await expect(page.locator(".prompt")).toContainText("4%", { timeout: 15000 });
  const current = await state();
  expect(current.stage).toBe("bridgeback");
  expect(JSON.stringify(current)).not.toMatch(
    /diagnosis|sources|lesson|osmosis|evaporation/i,
  );
  const post = (data: object) =>
    page.request.post("/api/lesson", {
      headers: { Origin: baseURL! },
      data: { id: current.id, ...data },
    });
  for (const data of [
    { action: "start" },
    { action: "finish", mode: "term_only" },
    { action: "open", mode: "term_only" },
    { action: "start", id: "stale" },
  ])
    expect((await post(data)).status()).toBe(409);
  expect(await state()).toEqual(current);
  const blocked = await page.request.get("/api/check");
  expect(blocked.status()).toBe(409);
  expect(await blocked.json()).toEqual({
    code: "active_bridgeback",
    language: "hi",
  });
  expect((await page.request.get("/api/material")).status()).toBe(404);
  await page.goBack();
  await expect(page.locator(".prompt")).toContainText("4%", { timeout: 15000 });
  await expect(page.locator(".support, .trace, .studio")).toHaveCount(0);
  await page.goto("/learn/check");
  await expect(page.locator(".prompt")).toContainText("4%", { timeout: 15000 });
  await resume(page, "lesson");
  for (const width of [1440, 390]) {
    await page.setViewportSize({ width, height: 900 });
    await page.reload();
    await expect(page.locator(".prompt")).toContainText("4%", {
      timeout: 15000,
    });
    expect(
      await page.evaluate(() => document.documentElement.scrollWidth),
    ).toBe(width);
    await page.screenshot({
      path: "../../.runtime/qa/bug001-" + width + ".png",
      fullPage: true,
    });
  }
  await answer(
    page,
    "à¤ªà¤¾à¤¨à¥€ Y à¤¸à¥‡ X à¤œà¤¾à¤à¤—à¤¾ à¤•à¥à¤¯à¥‹à¤‚à¤•à¤¿ X à¤®à¥‡à¤‚ à¤šà¥€à¤¨à¥€ à¤…à¤§à¤¿à¤• à¤¹à¥ˆ à¤”à¤° à¤•à¥‡à¤µà¤² à¤ªà¤¾à¤¨à¥€ à¤à¤¿à¤²à¥à¤²à¥€ à¤ªà¤¾à¤° à¤•à¤°à¤¤à¤¾ à¤¹à¥ˆà¥¤",
  );
  await page
    .getByText(/Show English question|à¤…à¤‚à¤—à¥à¤°à¥‡à¤œà¤¼à¥€ à¤ªà¥à¤°à¤¶à¥à¤¨ à¤¦à¥‡à¤–à¥‡à¤‚|English sawaal dekhein/)
    .click();
  await answer(page, "osmosis");
  let result = await evaluate(page, "/api/lesson");
  if (result.assessment?.state === "CLARIFICATION_PENDING") {
    await answer(
      page,
      "à¤ªà¤¾à¤¨à¥€ Y à¤¸à¥‡ X à¤•à¥€ à¤“à¤° à¤œà¤¾à¤¤à¤¾ à¤¹à¥ˆà¥¤ X à¤®à¥‡à¤‚ à¤šà¥€à¤¨à¥€ à¤•à¥€ à¤¸à¤¾à¤‚à¤¦à¥à¤°à¤¤à¤¾ à¤…à¤§à¤¿à¤• à¤¹à¥ˆ à¤”à¤° à¤šà¥€à¤¨à¥€ à¤à¤¿à¤²à¥à¤²à¥€ à¤•à¥‡ à¤ªà¤¾à¤° à¤¨à¤¹à¥€à¤‚ à¤œà¤¾ à¤¸à¤•à¤¤à¥€à¥¤",
    );
    result = await evaluate(page, "/api/lesson");
  }
  expect(result.stage).toBe("complete");
  await expect(
    page.getByText(
      /BridgeBack complete|BridgeBack à¤ªà¥‚à¤°à¤¾ à¤¹à¥à¤†|BridgeBack poora hua/,
    ),
  ).toBeVisible({
    timeout: 15000,
  });
  await page.setViewportSize({ width: 1440, height: 900 });
  await resume(page, "lesson");
  await expect(
    page.getByText(
      /BridgeBack complete|BridgeBack à¤ªà¥‚à¤°à¤¾ à¤¹à¥à¤†|BridgeBack poora hua/,
    ),
  ).toBeVisible();
});
