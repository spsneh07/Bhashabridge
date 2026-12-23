import { mkdirSync } from "node:fs";
import { resolve } from "node:path";
import { expect, test, type Page } from "@playwright/test";
import examples from "../../../docs/insights-examples.json";
import type { CompleteInsights } from "../app/learn/insights/contracts";

const QA_DIR = resolve(process.cwd(), "../../.runtime/qa");
mkdirSync(QA_DIR, { recursive: true });

function fixture(name: keyof typeof examples): CompleteInsights {
  return JSON.parse(JSON.stringify(examples[name])) as CompleteInsights;
}

async function mockInsights(page: Page, payload: unknown) {
  await page.route("**/api/insights", (route) =>
    route.fulfill({
      status: 200,
      contentType: "application/json",
      body: JSON.stringify(payload),
    }),
  );
}

test("BridgeProfile is hidden on incomplete states", async ({ page }) => {
  for (const state of ["baseline", "support", "bridgeback", "unavailable"] as const) {
    await mockInsights(page, { state, language: "en" });
    await page.goto("/learn/insights");
    await expect(page.getByRole("heading", { level: 1 })).toBeVisible();
    await expect(page.locator(".bridge-profile")).toHaveCount(0);
  }
});

test("English complete BridgeProfile shows separate meters, outcome transition, verified strengths and desktop layout", async ({
  page,
}) => {
  const data = fixture("complete");
  const apiCalls: string[] = [];
  page.on("request", (req) => {
    if (req.url().includes("/api/")) {
      apiCalls.push(`${req.method()} ${new URL(req.url()).pathname}`);
    }
  });
  await page.setViewportSize({ width: 1440, height: 1000 });
  await mockInsights(page, data);
  await page.goto("/learn/insights");

  const profile = page.locator(".bridge-profile");
  await expect(profile).toBeVisible();
  await expect(profile.locator("[data-bp-outcome-baseline='POSSIBLE_MIXED_GAP']")).toHaveText(
    "Possible mixed gap",
  );
  await expect(profile.locator("[data-bp-outcome-baseline='POSSIBLE_MIXED_GAP']")).toHaveClass(
    /bp-outcome-gap/,
  );
  await expect(
    profile.locator("[data-bp-outcome-reassessment='UNDERSTANDING_DEMONSTRATED']"),
  ).toHaveText("Understanding demonstrated");
  await expect(
    profile.locator("[data-bp-outcome-reassessment='UNDERSTANDING_DEMONSTRATED']"),
  ).toHaveClass(/bp-outcome-understanding/);
  await expect(profile.locator(".bp-stage-tag").nth(0)).toHaveText("Before");
  await expect(profile.locator(".bp-stage-tag").nth(1)).toHaveText("New example");
  await expect(profile.locator("[data-bp-score='0']")).toHaveCount(2);
  await expect(profile.locator("[data-bp-score='2']")).toHaveCount(2);
  await expect(profile.locator("[data-bp-bucket='strengths'] li")).toHaveCount(3);
  await expect(profile.locator("[data-bp-bucket='practice'] h3")).toContainText(
    "Practice and evidence needs",
  );
  await expect(profile.locator("[data-bp-bucket='practice']")).toContainText(
    "No explicit practice gap was flagged",
  );
  await expect(profile).not.toContainText(data.sourceId);
  await expect(profile).not.toContainText("POSSIBLE_MIXED_GAP");
  expect(apiCalls).toEqual(["GET /api/insights"]);

  await page.screenshot({
    path: resolve(QA_DIR, "bridge-profile-desktop-1440.png"),
    fullPage: false,
  });
});

test("Inconclusive outcome and skipped clarification preserve independently verified 2/2 strength", async ({
  page,
}) => {
  const data = fixture("inconclusive");
  await mockInsights(page, data);
  await page.goto("/learn/insights");

  const profile = page.locator(".bridge-profile");
  await expect(profile.locator("[data-bp-score='null']")).toHaveText("Not assessed");
  await expect(profile.locator("[data-bp-score='0']")).toHaveCount(0);
  await expect(profile.locator("[data-bp-bucket='strengths']")).toContainText(
    "Accurate English technical term on the new example (2/2, verified correct).",
  );
  await expect(profile.locator("[data-bp-bucket='practice']")).toContainText(
    "Not assessed — not enough clear evidence (never counted as 0).",
  );
  await expect(profile.locator(".bp-caveats")).toContainText(
    "independently verified dimensions above are not invalidated",
  );
  await expect(profile.locator(".bp-caveats")).toContainText("Clarification was skipped");
});

test("Score 2 with missing or contradictory evidence never enters strengths", async ({ page }) => {
  const data = fixture("complete");
  data.reassessment.applicationEvidence = null;
  data.reassessment.terminologyEvidence = {
    status: "contradictory",
    response: "osmosis and evaporation",
    clarification: null,
    excerpt: "osmosis and evaporation",
    reasoning: null,
    source: data.baseline.terminologyEvidence?.source ?? null,
  };
  await mockInsights(page, data);
  await page.goto("/learn/insights");

  const profile = page.locator(".bridge-profile");
  await expect(profile.locator("[data-bp-bucket='strengths'] li")).toHaveCount(0);
  await expect(profile.locator("[data-bp-bucket='strengths']")).toContainText(
    "No dimension met the bar for strong evidence",
  );
  await expect(profile.locator("[data-bp-bucket='practice']")).toContainText(
    "evidence record is unavailable",
  );
  await expect(profile.locator("[data-bp-bucket='practice']")).toContainText(
    "conflicting evidence recorded",
  );
});

test("Partial evidence (1/2) stays out of strengths and renders in Hinglish", async ({ page }) => {
  const data = fixture("partial");
  data.language = "hinglish";
  await mockInsights(page, data);
  await page.goto("/learn/insights");

  const profile = page.locator(".bridge-profile");
  await expect(profile.locator("[data-bp-score='1']")).toHaveCount(1);
  await expect(profile.locator("[data-bp-bucket='strengths'] li")).toHaveCount(0);
  await expect(profile.locator("[data-bp-bucket='practice']")).toContainText("partial evidence (1/2)");
  await expect(profile).toContainText("Sirf is session ke liye");
});

test("Hindi BridgeProfile renders Devanagari cleanly on desktop and mobile without overflow", async ({
  page,
}) => {
  const data = fixture("inconclusive");
  data.language = "hi";
  await page.setViewportSize({ width: 1440, height: 1000 });
  await mockInsights(page, data);
  await page.goto("/learn/insights");

  const profile = page.locator(".bridge-profile");
  await expect(profile).toContainText("सत्र प्रोफ़ाइल");
  await expect(profile.locator("[data-bp-score='null']")).toHaveText("आकलन नहीं हुआ");
  await expect(profile.locator("[data-bp-outcome-reassessment='INCONCLUSIVE']")).toHaveText(
    "अनिर्णायक",
  );
  await expect(profile.locator("[data-bp-outcome-reassessment='INCONCLUSIVE']")).toHaveClass(
    /bp-outcome-inconclusive/,
  );
  await expect(profile.locator("[data-bp-bucket='practice'] h3")).toContainText(
    "अभ्यास और प्रमाण की ज़रूरत",
  );
  await expect(profile.locator("[data-bp-item-tone='unknown']")).toHaveCount(1);
  await page.screenshot({
    path: resolve(QA_DIR, "bridge-profile-hi-1440.png"),
    fullPage: false,
  });

  await page.setViewportSize({ width: 390, height: 844 });
  const overflow = await page.evaluate(
    () => document.documentElement.scrollWidth - document.documentElement.clientWidth,
  );
  expect(overflow).toBeLessThanOrEqual(1);
  await profile.scrollIntoViewIfNeeded();
  await page.screenshot({
    path: resolve(QA_DIR, "bridge-profile-mobile-390.png"),
    fullPage: false,
  });
});

test("Offline demo BridgeProfile is explicitly synthetic with localized human-readable outcomes and zero live calls", async ({
  page,
}) => {
  const demo = fixture("complete");
  const payload = {
    label: "OFFLINE SYNTHETIC DEMO — NOT A LIVE RESULT",
    topic: "osmosis",
    source: {
      id: demo.sourceId,
      title: demo.sourceTitle,
      page: demo.sourcePage,
      quote: demo.baseline.applicationEvidence?.source ?? "",
    },
    bridgecheck: {
      prompt: "Jar A has 1% sugar and Jar B has 5% sugar. Predict net water flow.",
      responses: {
        application: demo.baseline.applicationEvidence?.response ?? "",
        terminology: demo.baseline.terminologyEvidence?.response ?? "",
      },
      finding: {
        concept: { score: demo.baseline.concept, misconception: demo.baseline.misconception },
        terminology: { score: demo.baseline.terminology },
        outcome: demo.baseline.outcome,
        intervention: "both",
        provider: "synthetic-lookup",
      },
    },
    bridgeback: {
      prompt: "Jar X has 5% sugar and Jar Y has 1% sugar. Predict net water flow.",
      responses: {
        application: demo.reassessment.applicationEvidence?.response ?? "",
        terminology: demo.reassessment.terminologyEvidence?.response ?? "",
      },
      finding: {
        concept: { score: demo.reassessment.concept, misconception: demo.reassessment.misconception },
        terminology: { score: demo.reassessment.terminology },
        outcome: demo.reassessment.outcome,
        intervention: "extension",
        provider: "synthetic-lookup",
      },
    },
    intervention: {
      choice: "both",
      format: "story",
      completed: ["concept", "term_only"],
    },
  };

  const apiCalls: string[] = [];
  page.on("request", (req) => {
    if (req.url().includes("/api/")) {
      apiCalls.push(`${req.method()} ${new URL(req.url()).pathname}`);
    }
  });
  await page.route("**/api/offline-demo", (route) =>
    route.fulfill({
      status: 200,
      contentType: "application/json",
      body: JSON.stringify(payload),
    }),
  );

  await page.setViewportSize({ width: 1440, height: 1000 });
  await page.goto("/offline-demo");
  await page.getByRole("button", { name: /Learning Insights/ }).click();

  const profile = page.locator(".bridge-profile");
  await expect(profile).toBeVisible();
  await expect(profile).toContainText("Synthetic demo profile");
  await expect(profile).toContainText("OFFLINE SYNTHETIC DEMO — NOT A LIVE PROFILE");
  await expect(profile.locator("[data-bp-outcome-baseline='POSSIBLE_MIXED_GAP']")).toHaveText(
    "Possible mixed gap",
  );
  await expect(
    profile.locator("[data-bp-outcome-reassessment='UNDERSTANDING_DEMONSTRATED']"),
  ).toHaveText("Understanding demonstrated");
  await expect(page.locator(".insights-page")).not.toContainText("POSSIBLE_MIXED_GAP");
  await expect(page.locator(".insights-page")).not.toContainText("UNDERSTANDING_DEMONSTRATED");
  await expect(profile.locator("[data-bp-bucket='practice'] h3")).toContainText(
    "Practice and evidence needs (synthetic example)",
  );
  expect(apiCalls).toEqual(["GET /api/offline-demo"]);

  await profile.scrollIntoViewIfNeeded();
  await page.screenshot({
    path: resolve(QA_DIR, "bridge-profile-offline-1440.png"),
    fullPage: false,
  });
});
