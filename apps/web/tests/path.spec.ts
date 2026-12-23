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

test("BridgePath renders all 5 authoritative outcomes with 3 steps and no /learn/lesson deep links", async ({
  page,
}) => {
  const cases: {
    outcome: CompleteInsights["reassessment"]["outcome"];
    nextStep: CompleteInsights["nextStep"];
    expectedTitle: string;
  }[] = [
    {
      outcome: "UNDERSTANDING_DEMONSTRATED",
      nextStep: "independent_application",
      expectedTitle: "Extension focus (new context)",
    },
    {
      outcome: "LIKELY_LANGUAGE_GAP",
      nextStep: "term_practice",
      expectedTitle: "TermBridge focus (English term)",
    },
    {
      outcome: "POSSIBLE_CONCEPT_GAP",
      nextStep: "concept_practice",
      expectedTitle: "PersonaClass focus (core rule)",
    },
    {
      outcome: "POSSIBLE_MIXED_GAP",
      nextStep: "combined_practice",
      expectedTitle: "PersonaClass focus (reasoning first)",
    },
    {
      outcome: "INCONCLUSIVE",
      nextStep: "more_evidence",
      expectedTitle: "Clarify missing or conflicting evidence",
    },
  ];

  for (const item of cases) {
    const data = fixture("complete");
    data.reassessment.outcome = item.outcome;
    data.nextStep = item.nextStep;
    await mockInsights(page, data);
    await page.goto("/learn/insights");

    const path = page.locator(".bridge-path");
    await expect(path).toHaveAttribute("data-bp-path-outcome", item.outcome);
    await expect(path).toHaveAttribute("data-bp-next-step", item.nextStep);
    await expect(path.locator(".bpath-step")).toHaveCount(3);
    await expect(path.locator(".bpath-step h3").first()).toHaveText(item.expectedTitle);
    await expect(path.locator("a[href*='/learn/lesson']")).toHaveCount(0);
    await expect(path).not.toContainText(data.sourceId);
  }
});

test("English desktop BridgePath: workspace warning, evidence disclosure focus, and screenshot", async ({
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

  const path = page.locator(".bridge-path");
  await path.scrollIntoViewIfNeeded();
  await expect(path).toBeVisible();
  await expect(path.locator("#next-step-heading")).toHaveText("BridgePath learning roadmap");
  await expect(path.locator(".bpath-warning")).toContainText(
    "creating a new check there will replace this active session",
  );
  await expect(path.getByRole("link", { name: /Start a new independent check/ })).toHaveAttribute(
    "href",
    "/learn",
  );
  await expect(path.getByRole("button", { name: "Export PDF" })).toBeVisible();
  await expect(path.getByRole("link", { name: "Return to this session" })).toHaveAttribute(
    "href",
    "/learn/resume",
  );
  expect(apiCalls).toEqual(["GET /api/insights"]);

  await page.screenshot({
    path: resolve(QA_DIR, "bridge-path-en-desktop-1440.png"),
    fullPage: false,
  });

  // Clicking "Review recorded evidence" opens #insight-evidence and moves focus to summary
  await expect(page.locator("#insight-evidence")).not.toHaveAttribute("open", "");
  await path.getByRole("button", { name: "Review recorded evidence" }).click();
  await expect(page.locator("#insight-evidence")).toHaveAttribute("open", "");
  await expect(page.locator("#insight-evidence > summary")).toBeFocused();
});

test("Inconclusive BridgePath handles conflicting/null evidence cautiously and preserves verified strengths", async ({
  page,
}) => {
  const data = fixture("inconclusive");
  data.reassessment.applicationEvidence = {
    status: "contradictory",
    response: "A to B and B to A",
    clarification: null,
    excerpt: "A to B and B to A",
    reasoning: null,
    source: data.baseline.applicationEvidence?.source ?? null,
  };
  await page.setViewportSize({ width: 1440, height: 1000 });
  await mockInsights(page, data);
  await page.goto("/learn/insights");

  const path = page.locator(".bridge-path");
  await path.scrollIntoViewIfNeeded();
  await expect(path).toContainText("conflicting evidence");
  await expect(path).not.toContainText("recorded evidence below");
  await expect(path).not.toContainText("reopen those lessons");
  await expect(path).toContainText("Verified strength preserved: English technical term (2/2, correct).");
  await expect(path).toContainText("Clarification was skipped on BridgeBack");

  await page.screenshot({
    path: resolve(QA_DIR, "bridge-path-inconclusive-1440.png"),
    fullPage: false,
  });
});

test("Hindi mobile BridgePath renders cleanly without horizontal overflow", async ({ page }) => {
  const data = fixture("partial");
  data.language = "hi";
  await page.setViewportSize({ width: 390, height: 844 });
  await mockInsights(page, data);
  await page.goto("/learn/insights");

  const path = page.locator(".bridge-path");
  await path.scrollIntoViewIfNeeded();
  await expect(path).toContainText("वैकल्पिक · आपकी पसंद");
  await expect(path).toContainText("आंशिक प्रमाण (1/2)");
  const overflow = await page.evaluate(
    () => document.documentElement.scrollWidth - document.documentElement.clientWidth,
  );
  expect(overflow).toBeLessThanOrEqual(1);

  await page.screenshot({
    path: resolve(QA_DIR, "bridge-path-hi-mobile-390.png"),
    fullPage: false,
  });
});

test("Offline demo BridgePath isolates synthetic walkthrough with zero live links or calls", async ({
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

  const path = page.locator(".bridge-path");
  await path.scrollIntoViewIfNeeded();
  await expect(path).toContainText("BridgePath synthetic demo roadmap");
  await expect(path).toContainText("OFFLINE SYNTHETIC DEMO — FIXED EXAMPLE");
  await expect(path.locator("a[href='/learn']")).toHaveCount(0);
  await expect(path.locator("a[href='/learn/resume']")).toHaveCount(0);
  await expect(path.locator("a[href*='/learn/lesson']")).toHaveCount(0);
  await expect(path.getByRole("button", { name: "Export PDF" })).toBeVisible();
  await expect(page.locator(".insights-page")).not.toContainText(/\b(you|your)\b/i);
  expect(apiCalls).toEqual(["GET /api/offline-demo"]);

  await page.screenshot({
    path: resolve(QA_DIR, "bridge-path-offline-1440.png"),
    fullPage: false,
  });
});
