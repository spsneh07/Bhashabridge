import { test, expect } from "@playwright/test";
import type { Choice, Diagnosis, Snapshot } from "../app/learn/check/contracts";

const choices: Choice[] = [
  "term_only",
  "concept",
  "both",
  "extension",
  "learner_choice",
];
const cases: [
  Diagnosis["outcome"],
  Diagnosis["concept"],
  Diagnosis["terminology"],
  Choice,
  Snapshot["language"],
  string,
][] = [
  ["UNDERSTANDING_DEMONSTRATED", 2, 2, "extension", "en", "both fit"],
  ["LIKELY_LANGUAGE_GAP", 2, 0, "term_only", "hi", "à¤…à¤‚à¤—à¥à¤°à¥‡à¤œà¤¼à¥€ à¤¶à¤¬à¥à¤¦"],
  ["POSSIBLE_CONCEPT_GAP", 0, 2, "concept", "hinglish", "term pehchana"],
  ["POSSIBLE_MIXED_GAP", 0, 0, "both", "en", "together"],
  ["INCONCLUSIVE", null, 1, "learner_choice", "en", "enough clear evidence"],
  ["INCONCLUSIVE", 1, null, "learner_choice", "hi", "à¤ªà¤°à¥à¤¯à¤¾à¤ªà¥à¤¤ à¤œà¤¾à¤¨à¤•à¤¾à¤°à¥€"],
];
for (const [
  outcome,
  concept,
  terminology,
  recommended,
  language,
  heading,
] of cases) {
  test(outcome + " " + language, async ({ page }) => {
    const width = language === "en" ? 1440 : 390;
    await page.setViewportSize({ width, height: 850 });
    const application =
      concept === 2
        ? "A se B kyunki B mein sugar zyada hai."
        : concept === 0
          ? "B to A because water goes to less sugar."
          : concept === 1
            ? "A to B"
            : "?";
    const term =
      terminology === 2
        ? "osmosis"
        : terminology === 0
          ? "evaporation"
          : "unsure";
    const d: Diagnosis = {
      outcome,
      concept,
      terminology,
      uncertain: outcome === "INCONCLUSIVE",
      responses: {
        application,
        terminology: term,
        axis: null,
        clarification: null,
      },
      evidence: { application, terminology: term },
      reasoning: concept === 2 ? "B mein sugar zyada hai" : null,
      misconception: concept === 0 ? "Water moves to lower sugar" : null,
      selected: null,
      format: null,
      readOnly: false,
      source: {
        title: "Water movement",
        quote: "Only water crosses the membrane.",
        term: "osmosis",
        id: "p1",
        provenance:
          language === "en" ? "bhashabridge_demo" : "learner_document",
      },
      recommendation: {
        recommended,
        choices,
        available: true,
        formats: ["story", "visual", "steps"],
        enforced: false,
        provisional: true,
      },
    };
    const state: Snapshot = {
      id: "test",
      state: "INTERVENTION_READY",
      title: "Biology",
      page: 1,
      language,
      applicationLocked: true,
      termLocked: true,
      clarification: "none",
      diagnosis: d,
    };
    await page.route("**/api/check", (route) => route.fulfill({ json: state }));
    await page.goto("/learn/check");
    await expect(page.locator("h1")).toContainText(heading);
    for (const [index, value] of [concept, terminology].entries()) {
      const card = page.locator("article").nth(index);
      await expect(card.locator(".level")).toHaveClass("level level-" + value);
      await expect(card.locator("blockquote").first()).toHaveText(
        index ? term : application,
      );
    }
    if (concept === null)
      await expect(page.locator(".level")).toHaveText([
        "Insufficient evidence",
        "Partial evidence",
      ]);
    await expect(page.locator(".rationale")).toHaveText(/\S+/);
    await page.locator("summary").press("Enter");
    await expect(page.locator(".trace mark")).toHaveText(d.source!.quote);
    await expect(page.locator(".trace")).not.toContainText(d.source!.id);
    await expect(page.locator(".trace blockquote")).toHaveText(d.source!.quote);
    await expect(page.locator("summary")).toContainText("Water movement");
    if (language === "en") {
      await expect(page.locator(".trace")).toContainText(
        "BhashaBridge-authored demonstration material Â· educator review pending",
      );
      await expect(page.locator(".trace")).not.toContainText(
        /educator[- ]reviewed/i,
      );
      if (outcome === "UNDERSTANDING_DEMONSTRATED")
        await page.screenshot({
          path: "../../.runtime/qa/source-trace-demo.png",
          fullPage: true,
        });
    } else {
      await expect(page.locator(".trace")).toContainText(
        language === "hi" ? "à¤¸à¥à¤°à¥‹à¤¤ à¤¸à¤¾à¤®à¤—à¥à¤°à¥€ à¤¶à¤¿à¤•à¥à¤·à¤¾à¤°à¥à¤¥à¥€ à¤¨à¥‡ à¤¦à¥€ à¤¹à¥ˆ" : "Source material learner ne diya hai",
      );
      if (outcome === "LIKELY_LANGUAGE_GAP")
        await page.screenshot({ path: "../../.runtime/qa/source-trace-learner.png", fullPage: true });
    }
    const radios = page.locator(".paths").first().getByRole("radio");
    await expect(radios.first()).toBeChecked();
    await radios.first().press("ArrowDown");
    await expect(radios.nth(1)).toBeChecked();
    await page.evaluate(() => document.fonts.ready);
    expect(
      await page.evaluate(() => document.documentElement.scrollWidth),
    ).toBe(width);
    if (concept === null) {
      d.recommendation.available = false;
      delete d.source;
      await page.reload();
      await expect(page.getByText(/No source excerpt/)).toBeVisible();
      await expect(page.getByText(/Guided lessons/)).toBeVisible();
      await expect(page.getByRole("radio")).toHaveCount(0);
    }
  });
}
test("selection requires owner and same origin", async ({
  request,
  baseURL,
}) => {
  for (const [origin, status] of [
    [baseURL!, 404],
    ["https://example.org", 403],
  ] as const) {
    const res = await request.post("/api/check", {
      headers: { Origin: origin },
      data: {
        action: "select",
        id: "wrong",
        selection: { choice: "concept", format: "visual" },
      },
    });
    expect(res.status()).toBe(status);
    expect(res.headers()["cache-control"]).toContain("no-store");
  }
});
