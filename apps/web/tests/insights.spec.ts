import { expect, test } from "@playwright/test";
import { insightMessages } from "../app/learn/insights/messages";
import type { CompleteInsights } from "../app/learn/insights/contracts";
import examples from "../../../docs/insights-examples.json";

type ExampleName = keyof typeof examples;

function example(name: ExampleName): Record<string, unknown> {
  return JSON.parse(JSON.stringify(examples[name])) as Record<string, unknown>;
}

function fixture(name: ExampleName): CompleteInsights {
  return example(name) as CompleteInsights;
}

async function mockInsights(
  page: import("@playwright/test").Page,
  payload: unknown,
  status = 200,
) {
  await page.route("**/api/insights", (route) =>
    route.fulfill({
      status,
      contentType: "application/json",
      body: JSON.stringify(payload),
    }),
  );
}

async function openInsights(
  page: import("@playwright/test").Page,
  payload: unknown,
  status = 200,
) {
  await mockInsights(page, payload, status);
  await page.goto("/learn/insights");
  await expect(page.getByRole("heading", { level: 1 })).toBeVisible();
}

test("insights uses only the current workspace and hides unfinished answers", async ({
  page, request,
}) => {
  const url = "/api/insights";
  const missing = await request.get(url);
  expect(missing.status()).toBe(404);
  expect(missing.headers()["cache-control"]).toContain("no-store");
  await page.goto("/pilot");
  await page.getByText("Biology", { exact: true }).click();
  await page.getByText("हिन्दी", { exact: true }).click();
  await page.getByText("Check material").click();
  await expect(page.locator(".success")).toContainText("हिन्दी");
  await page.getByText("Generate BridgeCheck").click();
  await expect(page.locator("textarea")).toBeVisible();
  const current = await page.request.get(url, { headers: { "X-Session-Key": "untrusted" } });
  expect(current.status()).toBe(200);
  expect(current.headers()["cache-control"]).toContain("no-store");
  expect(await current.json()).toEqual({ state: "baseline", language: "hi" });
  const { id } = await (await page.request.get("/api/check")).json();
  expect((await request.get(url, { params: { id } })).status()).toBe(404);
  expect((await page.request.post(url)).status()).toBe(405);
});

test("localized insights use the API's comparison and recommendation", () => {
  const attempt = {
    concept: 2, terminology: 2, outcome: "UNDERSTANDING_DEMONSTRATED",
    applicationEvidence: null, terminologyEvidence: null,
    misconception: null, clarificationSkipped: false,
  } as const;
  const result: CompleteInsights = {
    state: "complete", language: "en", topic: "osmosis", sourceId: "fixture",
    sourceTitle: "Osmosis", sourcePage: 1,
    baseline: { ...attempt, terminology: 0, outcome: "LIKELY_LANGUAGE_GAP" },
    reassessment: attempt,
    journey: { recommended: "term_only", selected: "term_only", override: false,
      format: null, completed: ["term_only"], combinedCompleted: false, bridgeBackCompleted: true },
    comparison: { concept: "unchanged", terminology: "improved",
      pattern: "terminology_improved", misconception: "insufficient" },
    nextStep: "independent_application",
  };
  const messages = (["en", "hi", "hinglish"] as const).map(language =>
    insightMessages({ ...result, language }));
  expect(new Set(messages.map(m => m.summary)).size).toBe(3);
  expect(messages[1].suggestion).toMatch(/[\u0900-\u097F]/);
  expect(messages.every(m => m.completed[0] === "TermBridge")).toBeTruthy();
});

test("complete dashboard compares both independent checks and captures synthetic evidence", async ({
  page,
}) => {
  const data = fixture("complete");
  const apiCalls: string[] = [];
  page.on("request", (request) => {
    if (request.url().includes("/api/"))
      apiCalls.push(`${request.method()} ${new URL(request.url()).pathname}`);
  });
  await page.setViewportSize({ width: 1440, height: 1000 });
  await openInsights(page, data);
  await expect(page.getByRole("heading", { name: "Learning Insights" })).toBeFocused();
  await expect(page.getByText("Both scores were higher on the new example.")).toBeVisible();
  await expect(page.getByText("cannot tell us what caused a change")).toBeVisible();
  await expect(page.getByText("BridgeBack · new example").first()).toBeVisible();
  const conceptRow = page.locator(".insight-compact-row").nth(0);
  const termRow = page.locator(".insight-compact-row").nth(1);
  await expect(conceptRow).toContainText("Conceptual reasoning");
  await expect(conceptRow).toContainText("0/2→2/2");
  await expect(conceptRow).toContainText("Higher score");
  await expect(termRow).toContainText("English technical term");
  await expect(termRow).toContainText("0/2→2/2");
  await expect(termRow).toContainText("Higher score");
  await page.locator(".insights-page > details").nth(2).locator("summary").click();
  await expect(page.getByRole("link", { name: /Start a new independent check/ })).toHaveAttribute(
    "href",
    "/learn",
  );
  await expect(page.locator("body")).not.toContainText(data.sourceId);
  expect(apiCalls).toEqual(["GET /api/insights"]);
  expect(page.url()).not.toContain(data.sourceId);
  await page.screenshot({
    path: "../../.runtime/qa/insights-complete-1440.png",
    fullPage: true,
  });

  const evidence = page.getByText("Review answer evidence and source passages");
  await evidence.click();
  await expect(page.locator("#insight-evidence > summary")).toHaveAttribute(
    "aria-expanded",
    "true",
  );
  await expect(page.locator(".trace")).toHaveCount(1);
  await page.locator(".trace summary").click();
  await expect(page.locator(".trace")).toContainText(
    "BhashaBridge-authored demonstration material · educator review pending",
  );
  await expect(page.locator(".trace mark")).toBeVisible();
  await expect(page.locator(".trace blockquote")).toContainText("osmosis");
  await page.getByRole("button", { name: "Read full passage" }).click();
  await expect(page.locator(".trace blockquote")).toContainText("Filtration separates");
  await expect(page.locator(".trace summary")).toHaveAttribute("aria-expanded", "true");
});

test("partial fixture keeps dimensions separate and does not imply a completed improvement", async ({
  page,
}) => {
  const data = fixture("partial");
  await openInsights(page, data);
  await expect(page.getByText("Your explanation scored higher. The English term score stayed the same.")).toBeVisible();
  await expect(page.locator(".insight-outcomes article").nth(1)).toContainText(
    "There isn’t enough clear evidence yet. Choose what you’d like to explore.",
  );
  const conceptRow = page.locator(".insight-compact-row").nth(0);
  const termRow = page.locator(".insight-compact-row").nth(1);
  await expect(conceptRow).toContainText("Conceptual reasoning");
  await expect(termRow).toContainText("English technical term");
  await expect(conceptRow).toContainText("0/2→1/2");
  await expect(termRow).toContainText("0/2→0/2");
  await expect(conceptRow).toContainText("Higher score");
  await expect(termRow).toContainText("Same score");
});

test("persistent misconception is described as evidence from these examples", async ({ page }) => {
  const data = fixture("persistent");
  await openInsights(page, data);
  await page.locator(".insights-page > details").nth(1).locator("summary").click();
  await expect(page.getByText("Both checks point to the same area for practice.")).toBeVisible();
  await expect(page.getByText("The same reasoning error appears again.")).toBeVisible();
  const errors = page.getByText(/predicted net water movement toward the more dilute solution/i);
  await expect(errors).toHaveCount(2);
  await expect(errors.nth(0)).toBeVisible();
  await expect(errors.nth(1)).toBeVisible();
  await expect(page.getByText("This describes only the recorded examples; it is not a permanent label.")).toBeVisible();
});

test("inconclusive assessment preserves null instead of rendering it as zero", async ({ page }) => {
  const data = fixture("inconclusive");
  await openInsights(page, data);
  await page.locator(".insights-page > details").nth(1).locator("summary").click();
  await expect(page.getByText("There is too little evidence to compare specific errors.")).toBeVisible();
  await expect(page.getByText("A clarification was skipped for this check.")).toBeVisible();
  const conceptRow = page.locator(".insight-compact-row").nth(0);
  const termRow = page.locator(".insight-compact-row").nth(1);
  await expect(conceptRow).toContainText("Conceptual reasoning");
  await expect(termRow).toContainText("English technical term");
  await expect(conceptRow).toContainText("2/2→N/A");
  await expect(conceptRow).toContainText("Cannot compare");
  await expect(termRow).toContainText("2/2→2/2");
  await expect(page.getByText("0 · Reinforcement recommended")).toHaveCount(0);
});

test("unknown baseline stays insufficient on the original attempt", async ({ page }) => {
  const data = fixture("inconclusive");
  [data.baseline, data.reassessment] = [data.reassessment, data.baseline];
  await openInsights(page, data);
  const row = page.locator(".insight-compact-row").first();
  await expect(row).toContainText("N/A");
  await expect(row).toContainText("2/2");
  await expect(row).toContainText("Cannot compare");
  await expect(page.locator(".insight-outcomes article").first()).toContainText("A clarification was skipped");
});

for (const state of ["baseline", "support", "bridgeback", "unavailable"] as const) {
  test(`incomplete ${state} response hides all earlier evidence`, async ({ page }) => {
    const leak = {
      ...(state === "bridgeback"
        ? example("incomplete")
        : { state, language: "en" }),
      baseline: { concept: 0, terminology: 0 },
      response: "PRIVATE BASELINE ANSWER MUST NOT APPEAR",
      sourceId: "private-internal-source-id",
      source: "PRIVATE SOURCE MUST NOT APPEAR",
    };
    await page.setViewportSize({ width: 390, height: 844 });
    await openInsights(page, leak);
    await expect(page.getByText("PRIVATE BASELINE ANSWER MUST NOT APPEAR")).toHaveCount(0);
    await expect(page.getByText("private-internal-source-id")).toHaveCount(0);
    await expect(page.getByText("PRIVATE SOURCE MUST NOT APPEAR")).toHaveCount(0);
    await expect(page.getByRole("link", { name: /Return to your session/ })).toHaveAttribute(
      "href",
      "/learn/resume",
    );
    if (state === "bridgeback")
      await expect(page.getByText("this view does not show earlier answers or scores")).toBeVisible();
    await page.screenshot({
      path: `../../.runtime/qa/insights-${state}-390.png`,
      fullPage: true,
    });
  });
}

test("learner-directed override and explicit guided activity markers are shown accurately", async ({
  page,
}) => {
  const data = fixture("complete");
  data.journey.recommended = "both";
  data.journey.selected = "term_only";
  data.journey.override = true;
  data.journey.completed = ["term_only"];
  data.journey.combinedCompleted = false;
  data.journey.format = "visual";
  await openInsights(page, data);
  await page.locator(".insights-page > details").nth(1).locator("summary").click();
  await expect(page.getByText("Recommended support").locator("..")).toContainText(
    "PersonaClass + TermBridge",
  );
  await expect(page.getByText("Selected support").locator("..")).toContainText("TermBridge");
  await expect(page.getByText("You chose a different support path from the recommendation.")).toBeVisible();
  await expect(page.getByText("No combined-activity completion is recorded.")).toBeVisible();
  await expect(page.getByText("A saved format records a choice, not proof that the lesson was completed.")).toBeVisible();
});

test("crossed score changes remain separately visible", async ({ page }) => {
  const data = fixture("complete");
  data.baseline.concept = 0;
  data.baseline.terminology = 2;
  data.reassessment.concept = 2;
  data.reassessment.terminology = 0;
  data.comparison.concept = "improved";
  data.comparison.terminology = "lower";
  data.comparison.pattern = "mixed";
  await openInsights(page, data);
  await expect(page.getByText("One score rose and the other fell. Review each answer separately.")).toBeVisible();
  await expect(page.locator(".insight-compact-row").nth(0)).toContainText("Higher score");
  await expect(page.locator(".insight-compact-row").nth(1)).toContainText("Lower score");
});

test("a lower score on the new example is not described as learning loss", async ({ page }) => {
  const data = fixture("complete");
  data.baseline.concept = 2;
  data.baseline.terminology = 2;
  data.reassessment.concept = 0;
  data.reassessment.terminology = 2;
  data.comparison.concept = "lower";
  data.comparison.terminology = "unchanged";
  data.comparison.pattern = "lower";
  await openInsights(page, data);
  await expect(page.getByText(/This example showed a lower score\. That alone cannot tell us whether you lost understanding\./)).toBeVisible();
  await expect(page.getByText(/learning loss/i)).toHaveCount(0);
});

test("missing evidence keeps recorded scores and shows no invented learner quotation", async ({ page }) => {
  const data = fixture("complete");
  for (const attempt of [data.baseline, data.reassessment]) {
    attempt.applicationEvidence = null;
    attempt.terminologyEvidence = null;
  }
  await openInsights(page, data);
  await expect(page.locator(".insight-compact-scores")).toContainText("2/2");
  await page.getByText("Review answer evidence and source passages").click();
  const conceptRow = page.locator(".insight-compact-row").nth(0);
  const termRow = page.locator(".insight-compact-row").nth(1);
  await expect(conceptRow).toContainText("Conceptual reasoning");
  await expect(conceptRow).toContainText("0/2→2/2");
  await expect(termRow).toContainText("English technical term");
  await expect(termRow).toContainText("0/2→2/2");
  await expect(page.getByText("No verified evidence record is available for this dimension.")).toHaveCount(4);
  await expect(page.getByText("No verified original source passage is available in this record.")).toBeVisible();
});

test("source without title or page keeps its quotation without fabricated provenance", async ({
  page,
}) => {
  const data = fixture("complete");
  data.sourceTitle = null;
  data.sourcePage = null;
  data.baseline.applicationEvidence!.source = "A verified original source quotation without page metadata.";
  data.baseline.terminologyEvidence!.source = null;
  data.reassessment.applicationEvidence!.source = null;
  data.reassessment.terminologyEvidence!.source = null;
  await openInsights(page, data);
  await page.getByText("Review answer evidence and source passages").click();
  await page.locator(".trace summary").click();
  await expect(page.locator(".trace")).toContainText("BhashaBridge-authored demonstration material · educator review pending");
  await expect(page.locator(".trace blockquote")).toContainText("verified original source quotation");
  await expect(page.locator(".trace summary")).not.toContainText("Page");
  await expect(page.locator(".trace")).not.toContainText(data.sourceId);
});

test("empty activity history and missing selection remain explicitly empty", async ({ page }) => {
  const data = fixture("inconclusive");
  data.journey.selected = null;
  data.journey.format = null;
  data.journey.completed = [];
  data.journey.combinedCompleted = false;
  await openInsights(page, data);
  await page.locator(".insights-page > details").nth(1).locator("summary").click();
  await expect(page.getByText("No selection recorded")).toBeVisible();
  await expect(page.getByText("No format recorded")).toBeVisible();
  await expect(page.getByText("No guided activity completion was recorded.")).toBeVisible();
  await expect(page.getByText("Independent BridgeBack check completed")).toBeVisible();
});

test("Hindi complete journey localizes headings and keeps original evidence untouched", async ({
  page,
}) => {
  const data = fixture("complete");
  data.language = "hi";
  await page.setViewportSize({ width: 390, height: 844 });
  await openInsights(page, data);
  await expect(page.locator("section.insights-page")).toHaveAttribute("lang", "hi");
  await expect(page.getByRole("heading", { level: 1 })).toHaveText("सीखने की जानकारी");
  await expect(page.locator(".insight-compact-scores")).toHaveAttribute("aria-label", "स्वतंत्र अंक");
  await page.getByText("उत्तर के प्रमाण और स्रोत अंश देखें").click();
  await expect(page.locator(".insight-quote blockquote").first()).toContainText("B to A because water goes to less sugar.");
  await page.screenshot({
    path: "../../.runtime/qa/insights-complete-hi-390.png",
    fullPage: true,
  });
});

test("Hinglish complete journey uses Hinglish labels and keeps English technical terms", async ({
  page,
}) => {
  const data = fixture("complete");
  data.language = "hinglish";
  await openInsights(page, data);
  await expect(page.locator("section.insights-page")).toHaveAttribute("lang", "en");
  await expect(page.getByText("Aapki learning journey")).toBeVisible();
  await expect(page.getByText("English technical term", { exact: true }).first()).toBeVisible();
  await expect(page.getByText("Naye example mein dono scores badhe.")).toBeVisible();
});

for (const [code, status, expected] of [
  ["missing_session", 404, "There is no active learning session"],
  ["expired_session", 404, "This learning session is no longer available"],
] as const) {
  test(`${code} response clears prior data and offers setup`, async ({ page }) => {
    await openInsights(page, { code, language: "en" }, status);
    await expect(page.locator(".insights-page").getByRole("alert")).toContainText(expected);
    await expect(page.getByRole("link", { name: /Start a new check/ })).toHaveAttribute(
      "href",
      "/learn",
    );
    await expect(page.getByText("B to A because water goes to less sugar.")).toHaveCount(0);
  });
}

test("503 recovery is a user-triggered read-only retry", async ({ page }) => {
  let calls = 0;
  const data = fixture("complete");
  await page.route("**/api/insights", async (route) => {
    calls += 1;
    if (calls === 1) {
      await route.fulfill({
        status: 503,
        contentType: "application/json",
        body: JSON.stringify({ code: "unavailable", language: "hi" }),
      });
    } else {
      await route.fulfill({ json: data });
    }
  });
  const methods: string[] = [];
  page.on("request", (request) => {
    if (request.url().includes("/api/")) methods.push(`${request.method()} ${new URL(request.url()).pathname}`);
  });
  await page.goto("/learn/insights");
  await expect(page.locator(".insights-page").getByRole("alert")).toContainText("अभी Learning Insights लोड नहीं हो सकीं");
  await expect.poll(() => calls).toBe(1);
  await expect(page.getByRole("button", { name: "फिर से लोड करें" })).toBeVisible();
  await expect(page.getByText("B to A because water goes to less sugar.")).toHaveCount(0);
  await page.getByRole("button", { name: "फिर से लोड करें" }).click();
  await expect(page.getByText("Both scores were higher on the new example.")).toBeVisible();
  expect(calls).toBe(2);
  expect(methods.every((entry) => entry === "GET /api/insights")).toBeTruthy();
});

test("network failure and malformed success return explainable recovery states", async ({ page }) => {
  await page.route("**/api/insights", (route) => route.abort());
  await page.goto("/learn/insights");
  await expect(page.locator(".insights-page").getByRole("alert")).toContainText("A connection problem prevented");
  await page.unroute("**/api/insights");
  await mockInsights(page, { state: "complete", language: "en" });
  await page.getByRole("button", { name: "Retry loading" }).click();
  await expect(page.locator(".insights-page").getByRole("alert")).toContainText("unexpected response");
  await expect(page.getByText("B to A because water goes to less sugar.")).toHaveCount(0);
});

test("aborted page load cannot leave stale evidence when the route is revisited", async ({ page }) => {
  let startedResolve = () => {};
  let releaseFirst = () => {};
  const started = new Promise<void>((resolve) => {
    startedResolve = resolve;
  });
  const pending = new Promise<void>((resolve) => {
    releaseFirst = resolve;
  });
  let calls = 0;
  const fresh = fixture("persistent");
  await page.route("**/api/insights", async (route) => {
    calls += 1;
    if (calls === 1) {
      startedResolve();
      await pending;
      try {
        await route.fulfill({ json: fixture("complete") });
      } catch {
        // The browser cancels this request when the page unmounts.
      }
      return;
    }
    await route.fulfill({ json: fresh });
  });
  await page.goto("/learn/insights");
  await started;
  await page.goto("/learn");
  releaseFirst();
  await page.goto("/learn/insights");
  await expect(page.getByText("Both checks point to the same area for practice.")).toBeVisible();
  await expect(page.getByText("Both scores were higher on the new example.")).toHaveCount(0);
  expect(calls).toBe(2);
});

test("separate tabs do not share insight payloads", async ({ page }) => {
  const first = fixture("complete");
  const second = fixture("persistent");
  const otherTab = await page.context().newPage();
  await mockInsights(page, first);
  await mockInsights(otherTab, second);
  await page.goto("/learn/insights");
  await otherTab.goto("/learn/insights");
  await expect(page.getByText("Both scores were higher on the new example.")).toBeVisible();
  await expect(otherTab.getByText("Both checks point to the same area for practice.")).toBeVisible();
  await expect(page.getByText("Both checks point to the same area for practice.")).toHaveCount(0);
  await expect(otherTab.getByText("Both scores were higher on the new example.")).toHaveCount(0);
  await otherTab.close();
});

test("responsive dashboard has no horizontal overflow at target widths or 200 percent zoom", async ({
  page,
}) => {
  const data = fixture("complete");
  await mockInsights(page, data);
  for (const width of [360, 390, 768, 950, 1024, 1920, 1440]) {
    await page.setViewportSize({ width, height: 900 });
    await page.goto("/learn/insights");
    await expect(page.getByText("Both scores were higher on the new example.")).toBeVisible();
    expect(await page.evaluate(() => document.documentElement.scrollWidth)).toBe(width);
    if (width === 768) {
      const brand = await page.locator("header .brand").boundingBox();
      const firstLink = await page.locator("header nav > div a").first().boundingBox();
      expect(firstLink!.x - brand!.x - brand!.width).toBeGreaterThanOrEqual(12);
    }
    if (width <= 390) {
      const target = page.locator(".insight-summary-actions .btn").first();
      await expect(target).toBeVisible();
      expect((await target.boundingBox())!.height).toBeGreaterThanOrEqual(44);
    }
    if (width === 390)
      await page.screenshot({
        path: "../../.runtime/qa/insights-complete-390.png",
        fullPage: true,
      });
  }
  await page.evaluate(() => {
    document.documentElement.style.zoom = "2";
  });
  expect(await page.evaluate(() => document.documentElement.scrollWidth)).toBe(1440);
});

test("keyboard users can expand evidence and follow the named actions", async ({ page }) => {
  await openInsights(page, fixture("complete"));
  await expect(page.getByRole("heading", { level: 1 })).toBeFocused();
  await page.locator(".insight-summary-actions").getByRole("button", { name: "Review evidence" }).click();
  await expect(page.locator("#insight-evidence > summary")).toBeFocused();
  await expect(page.locator("#insight-evidence > summary")).toHaveAttribute(
    "aria-expanded",
    "true",
  );
  await expect(page.locator(".trace")).toHaveCount(1);
  await page.locator(".insights-page > details").nth(2).locator("summary").click();
  await expect(page.getByRole("link", { name: /Start a new independent check/ })).toHaveAttribute(
    "href",
    "/learn",
  );
});

test("completed BridgeBack offers a voluntary Insights read without any mutation", async ({
  page,
}) => {
  const calls: string[] = [];
  const insights = fixture("complete");
  await page.route("**/api/lesson", async (route) => {
    calls.push(`${route.request().method()} /api/lesson`);
    await route.fulfill({
      json: {
        id: "synthetic-session",
        title: "Demonstration",
        page: 1,
        stage: "complete",
        language: "hi",
      },
    });
  });
  await page.route("**/api/insights", async (route) => {
    calls.push(`${route.request().method()} /api/insights`);
    await route.fulfill({ json: { ...insights, language: "hi" } });
  });
  await page.goto("/learn/lesson");
  await expect(page.getByRole("link", { name: "सीखने की जानकारी देखें" })).toBeVisible();
  await page.getByRole("link", { name: "सीखने की जानकारी देखें" }).click();
  await expect(page.getByRole("heading", { name: "सीखने की जानकारी" })).toBeVisible();
  expect(calls).toEqual(["GET /api/lesson", "GET /api/insights"]);
});
