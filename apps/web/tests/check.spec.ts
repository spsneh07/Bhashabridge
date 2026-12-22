import { expect, test, type Page } from "@playwright/test";
import { liveLesson } from "./lesson-live";
async function begin(
  page: Page,
  width: number,
  subject: string,
  language: string,
) {
  await page.setViewportSize({ width, height: 900 });
  await page.goto("/pilot");
  await expect(page.locator("header")).toBeHidden();
  await expect(page.locator("main")).not.toContainText(/osmosis|derivative/i);
  await page.getByText(subject, { exact: true }).click();
  await page.getByText(language, { exact: true }).click();
  await page.getByText("Check material").click();
  await expect(page.locator(".success")).toContainText(language);
  await page.getByText("Generate BridgeCheck").click();
  await expect(page.locator("textarea")).toBeVisible({ timeout: 15000 });
  await page.evaluate(() => document.fonts.ready);
  expect(await page.evaluate(() => document.documentElement.scrollWidth)).toBe(
    width,
  );
}
async function answer(page: Page, text: string) {
  await page.getByRole("textbox").fill(text);
  await page
    .getByText(/Review answer|à¤‰à¤¤à¥à¤¤à¤° à¤œà¤¾à¤à¤šà¥‡à¤‚|Answer check karein/)
    .press("Enter");
  await expect(page.getByRole("textbox")).toHaveAttribute("readonly", "");
  await page
    .getByText(/Confirm and lock|à¤ªà¥à¤·à¥à¤Ÿà¤¿ à¤•à¤°à¤•à¥‡ à¤œà¤®à¤¾ à¤•à¤°à¥‡à¤‚|Confirm karke lock karein/)
    .press("Enter");
}
for (const [width, subject, lang] of [
  [1440, "Biology", "à¤¹à¤¿à¤¨à¥à¤¦à¥€"],
  [390, "Mathematics", "Hinglish"],
] as const) {
  test(
    "Sequencing and recovery " + width,
    async ({ page, browser, baseURL }) => {
      await begin(page, width, subject, lang);
      const http = page.context().request;
      const get = async () => (await http.get("/api/check")).json();
      const { id } = await get();
      const post = (action: string, origin = baseURL) =>
        http.post("/api/check", {
          headers: { Origin: origin! },
          data: { action, id, text: "overwrite" },
        });
      expect(JSON.stringify(await get())).not.toMatch(
        /osmosis|derivative|expected|rubric|session_key|diagnosis/i,
      );
      expect((await post("reveal")).status()).toBe(409);
      expect((await post("evaluate")).status()).toBe(409);
      expect((await post("application", "https://example.org")).status()).toBe(
        403,
      );
      const other = await browser.newContext({ baseURL });
      expect((await other.request.get("/api/check")).status()).toBe(404);
      await other.close();
      await page.screenshot({
        path: "../../.runtime/qa/check-" + width + ".png",
        fullPage: true,
      });
      await page.locator("textarea").fill("draft");
      await page.reload();
      await expect(page.locator("textarea")).toHaveValue("");
      await answer(page, "I need more information.");
      await expect(
        page.getByText(
          /Show English question|à¤…à¤‚à¤—à¥à¤°à¥‡à¤œà¤¼à¥€ à¤ªà¥à¤°à¤¶à¥à¤¨ à¤¦à¥‡à¤–à¥‡à¤‚|English sawaal dekhein/,
        ),
      ).toBeVisible();
      expect((await post("application")).status()).toBe(409);
      await page.reload();
      await page
        .getByText(/Show English question|à¤…à¤‚à¤—à¥à¤°à¥‡à¤œà¤¼à¥€ à¤ªà¥à¤°à¤¶à¥à¤¨ à¤¦à¥‡à¤–à¥‡à¤‚|English sawaal dekhein/)
        .click();
      await expect(page.locator(".prompt")).toContainText(
        subject === "Biology" ? "osmosis" : "derivative",
      );
      const options = page.locator(".termChoices button");
      await expect(options).toHaveCount(3);
      await options.first().press("Enter");
      await expect(page.getByRole("textbox")).toHaveValue(
        (await options.first().innerText()).toLowerCase(),
      );
      await answer(page, "unsure");
      await expect(
        page.getByText(
          /Evaluate responses|à¤‰à¤¤à¥à¤¤à¤° à¤œà¤¾à¤à¤šà¥‡à¤‚ à¤”à¤° à¤ªà¤°à¤¿à¤£à¤¾à¤® à¤¦à¥‡à¤–à¥‡à¤‚|Answers evaluate karein/,
        ),
      ).toBeVisible();
      for (const status of [429, 502, 503]) {
        await page.route(
          "**/api/check",
          (route) => route.fulfill({ status, json: {} }),
          { times: 1 },
        );
        await page
          .getByRole("button", {
            name: status === 429
              ? /Evaluate responses|à¤‰à¤¤à¥à¤¤à¤° à¤œà¤¾à¤à¤šà¥‡à¤‚ à¤”à¤° à¤ªà¤°à¤¿à¤£à¤¾à¤® à¤¦à¥‡à¤–à¥‡à¤‚|Answers evaluate karein/
              : /Retry evaluation|à¤«à¤¿à¤° à¤¸à¥‡ à¤®à¥‚à¤²à¥à¤¯à¤¾à¤‚à¤•à¤¨ à¤•à¤°à¥‡à¤‚|Evaluation retry karein/,
          })
          .click();
        await expect(page.locator("main").getByRole("alert")).toBeVisible();
        expect((await get()).state).toBe("TERMINOLOGY_SUBMITTED");
      }
      await page.reload();
      await expect(
        page.getByText(
          /Evaluate responses|à¤‰à¤¤à¥à¤¤à¤° à¤œà¤¾à¤à¤šà¥‡à¤‚ à¤”à¤° à¤ªà¤°à¤¿à¤£à¤¾à¤® à¤¦à¥‡à¤–à¥‡à¤‚|Answers evaluate karein/,
        ),
      ).toBeVisible();
    },
  );
}
const liveCases = [
  [
    "Biology",
    "à¤¹à¤¿à¤¨à¥à¤¦à¥€",
    "à¤ªà¤¾à¤¨à¥€ A à¤¸à¥‡ B à¤œà¤¾à¤à¤—à¤¾ à¤•à¥à¤¯à¥‹à¤‚à¤•à¤¿ B à¤®à¥‡à¤‚ à¤šà¥€à¤¨à¥€ à¤…à¤§à¤¿à¤• à¤¹à¥ˆà¥¤",
    "evaporation",
  ],
  [
    "Mathematics",
    "Hinglish",
    "Position ka slope 2t hai, isliye t=3 par velocity +6 m/s hai.",
    "derivative",
  ],
  [
    "Biology",
    "English",
    "I cannot decide which way the water moves.",
    "osmosis",
  ],
];
for (const [subject, language, reason, term] of liveCases) {
  test("Live Gemini " + language, async ({ page }) => {
    test.skip(
      process.env.BRIDGE_LIVE !== "1",
      "Explicit synthetic Gemini runs only",
    );
    test.setTimeout(250000);
    await begin(page, 1100, subject, language);
    await answer(page, reason);
    await page
      .getByText(/Show English question|à¤…à¤‚à¤—à¥à¤°à¥‡à¤œà¤¼à¥€ à¤ªà¥à¤°à¤¶à¥à¤¨ à¤¦à¥‡à¤–à¥‡à¤‚|English sawaal dekhein/)
      .click();
    await answer(page, term);
    async function evaluate() {
      await expect(
        page.getByText(
          /Evaluate responses|à¤‰à¤¤à¥à¤¤à¤° à¤œà¤¾à¤à¤šà¥‡à¤‚ à¤”à¤° à¤ªà¤°à¤¿à¤£à¤¾à¤® à¤¦à¥‡à¤–à¥‡à¤‚|Answers evaluate karein/,
        ),
      ).toBeVisible();
      const pending = page.waitForResponse("**/api/check", { timeout: 125000 });
      await page
        .getByText(
          /Evaluate responses|à¤‰à¤¤à¥à¤¤à¤° à¤œà¤¾à¤à¤šà¥‡à¤‚ à¤”à¤° à¤ªà¤°à¤¿à¤£à¤¾à¤® à¤¦à¥‡à¤–à¥‡à¤‚|Answers evaluate karein/,
        )
        .click();
      const response = await pending;
      expect(response.status()).toBe(200);
      return response.json();
    }
    let state = await evaluate();
    console.log(language, state.state);
    if (language === "English")
      expect(state.state).toBe("CLARIFICATION_PENDING");
    if (state.state === "CLARIFICATION_PENDING") {
      await page.reload();
      await expect(
        page.getByText(
          /Skip clarification|à¤¸à¥à¤ªà¤·à¥à¤Ÿà¥€à¤•à¤°à¤£ à¤›à¥‹à¤¡à¤¼à¥‡à¤‚|Clarification skip karein/,
        ),
      ).toBeVisible();
      if (language === "English") {
        await answer(
          page,
          "Water goes from A to B because B contains more sugar and only water can cross.",
        );
        state = await evaluate();
      } else {
        await page
          .getByText(
            /Skip clarification|à¤¸à¥à¤ªà¤·à¥à¤Ÿà¥€à¤•à¤°à¤£ à¤›à¥‹à¤¡à¤¼à¥‡à¤‚|Clarification skip karein/,
          )
          .click();
        await expect(
          page.getByText(
            /Provisional finding|à¤ªà¥à¤°à¤¾à¤°à¤‚à¤­à¤¿à¤• à¤¨à¤¿à¤·à¥à¤•à¤°à¥à¤·|Shuruaati nateeja/,
          ),
        ).toBeVisible();
        state = await (await page.request.get("/api/check")).json();
      }
    }
    await expect(
      page.getByText(/Provisional finding|à¤ªà¥à¤°à¤¾à¤°à¤‚à¤­à¤¿à¤• à¤¨à¤¿à¤·à¥à¤•à¤°à¥à¤·|Shuruaati nateeja/),
    ).toBeVisible();
    const d = state.diagnosis;
    console.log(
      language,
      d.concept,
      d.terminology,
      d.outcome,
      state.clarification,
    );
    expect(d.recommendation.enforced).toBe(false);
    expect(d.source.quote.length).toBeGreaterThan(0);
    await page.reload();
    await expect(page.locator("article").first()).toContainText(reason);
    await expect(page.locator("article").last()).toContainText(term);
    if (language === "English") {
      expect(d.responses.axis).toBe("application");
      await expect(page.locator("article").first()).toContainText(
        "Water goes from A to B because B contains more sugar and only water can cross.",
      );
      console.log("Clarification spans", d.evidence.application, d.reasoning);
    }
    await page.locator("summary").press("Enter");
    const full = page.locator(".trace button");
    if (await full.isVisible()) await full.click();
    await expect(page.locator(".trace blockquote")).toHaveText(d.source.quote);
    await page.locator("summary").press("Enter");
    if (language === "à¤¹à¤¿à¤¨à¥à¤¦à¥€") {
      for (const width of [1440, 390]) {
        await page.setViewportSize({ width, height: 900 });
        await page.evaluate(() => document.fonts.ready);
        await page.screenshot({
          path: "../../.runtime/qa/results-" + width + ".png",
          fullPage: true,
        });
      }
      await page
        .locator(".paths label")
        .filter({ hasText: "PersonaClass" })
        .filter({ hasNotText: "TermBridge" })
        .getByRole("radio")
        .check();
      await page
        .getByRole("radio", {
          name: /Labelled Visual|à¤¨à¤¾à¤®à¤¾à¤‚à¤•à¤¿à¤¤ à¤šà¤¿à¤¤à¥à¤°|Labelled diagram/,
        })
        .check();
      const saved = page.waitForResponse("**/api/check");
      await page.locator(".support button").press("Enter");
      expect((await saved).status()).toBe(200);
      await page.reload();
      await expect(
        page.getByRole("radio", {
          name: /Labelled Visual|à¤¨à¤¾à¤®à¤¾à¤‚à¤•à¤¿à¤¤ à¤šà¤¿à¤¤à¥à¤°|Labelled diagram/,
        }),
      ).toBeChecked();
      await expect(page.locator(".support [role=status]")).toContainText(
        "PersonaClass",
      );
    }
    await liveLesson(page, subject, language, reason);
  });
}

test("English setup survives reload and only one concurrent answer wins", async ({
  page,
  baseURL,
}) => {
  await page.goto("/learn");
  await page.getByText("Biology", { exact: true }).click();
  await page.getByText("Check material").click();
  await expect(page.locator(".success")).toContainText("English");
  await page.reload();
  await page.getByText(/Continue setup/).click();
  await page.getByText("Generate BridgeCheck").click();
  await expect(page.locator(".prompt")).toBeVisible();
  const current = await page.request.get("/api/check");
  expect(current.headers()["cache-control"]).toContain("no-store");
  const { id } = await current.json();
  const post = () =>
    page.request.post("/api/check", {
      headers: { Origin: baseURL! },
      data: { id, action: "application", text: "A prediction" },
    });
  const results = await Promise.all([post(), post()]);
  expect(results.map((r) => r.status()).sort()).toEqual([200, 409]);
  expect(await results.find((r) => r.status() === 409)!.json()).toEqual({
    code: "concurrent_request",
    language: "en",
  });
  await page.reload();
  await expect(
    page.getByText(
      /Show English question|à¤…à¤‚à¤—à¥à¤°à¥‡à¤œà¤¼à¥€ à¤ªà¥à¤°à¤¶à¥à¤¨ à¤¦à¥‡à¤–à¥‡à¤‚|English sawaal dekhein/,
    ),
  ).toBeVisible();
  await page.route("**/api/check", (route) => route.abort(), { times: 1 });
  await page.reload();
  await expect(page.locator("main").getByRole("alert")).toContainText(
    "connection",
  );
  await page.getByText("Retry", { exact: true }).click();
  await expect(
    page.getByText(
      /Show English question|à¤…à¤‚à¤—à¥à¤°à¥‡à¤œà¤¼à¥€ à¤ªà¥à¤°à¤¶à¥à¤¨ à¤¦à¥‡à¤–à¥‡à¤‚|English sawaal dekhein/,
    ),
  ).toBeVisible();
});
