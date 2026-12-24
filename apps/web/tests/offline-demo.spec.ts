import { expect, test } from "@playwright/test";

const label = "OFFLINE SYNTHETIC DEMO — NOT A LIVE RESULT";
const quote =
  "Osmosis is net water movement through a water-permeable membrane toward higher impermeant solute concentration at equal pressure.";
const attempt = (
  prompt: string,
  application: string,
  terminology: string,
  concept: 0 | 2,
  term: 0 | 2,
  outcome: string,
  intervention: string,
) => ({
  prompt,
  responses: { application, terminology },
  finding: {
    concept: {
      score: concept,
      misconception: concept === 0 ? "reversed_gradient" : null,
    },
    terminology: { score: term },
    outcome,
    intervention,
    provider: "synthetic-lookup",
  },
});
const demo = {
  label,
  topic: "osmosis",
  source: {
    id: "synthetic:water",
    title: "Synthetic osmosis fixture",
    page: 1,
    quote,
  },
  bridgecheck: attempt(
    "At equal pressure a membrane passes water only. A has 1% sugar and B 5%. Which way is net water flow and why?",
    "B to A because water goes to less sugar.",
    "evaporation",
    0,
    0,
    "POSSIBLE_MIXED_GAP",
    "both",
  ),
  bridgeback: attempt(
    "At equal pressure and temperature, jar X has 4% sugar and jar Y 2%. Only water crosses. Predict net flow and explain.",
    "Y to X because X has more sugar.",
    "osmosis",
    2,
    2,
    "UNDERSTANDING_DEMONSTRATED",
    "extension",
  ),
  intervention: {
    choice: "both",
    format: "story",
    completed: ["concept", "term_only"],
  },
};

test("offline synthetic walkthrough covers all stages without production APIs", async ({
  page,
}) => {
  const requests: string[] = [];
  page.on("request", (request) => {
    const url = new URL(request.url());
    if (url.pathname.startsWith("/api/"))
      requests.push(`${request.method()} ${url.pathname}`);
  });
  await page.route("**/api/offline-demo", (route) =>
    route.fulfill({ json: demo }),
  );
  await page.goto("/offline-demo");
  await expect(page.getByRole("note", { name: label })).toBeVisible();
  await expect(page.getByRole("heading", { name: /BridgeCheck/ })).toBeVisible();
  await expect(
    page.getByRole("button", { name: /BridgeCheck/ }),
  ).toHaveAttribute("aria-current", "step");
  await expect(
    page.getByText("Let’s explore the idea and its English term together."),
  ).toBeVisible();
  await expect(page.getByText("Possible mixed gap")).toBeVisible();
  await expect(page.locator("main")).not.toContainText("POSSIBLE_MIXED_GAP");
  await expect(page.locator(".offline-score").nth(0)).toContainText("0 / 2");
  await expect(page.locator(".offline-score").nth(1)).toContainText("0 / 2");
  await expect(
    page.getByRole("link", { name: "Leave demo · open live learning" }),
  ).toHaveAttribute("href", "/learn");
  await expect(page.getByRole("textbox")).toHaveCount(0);

  await page.getByRole("button", { name: "Continue to intervention" }).click();
  await expect(page.getByRole("note", { name: label })).toBeVisible();
  await expect(
    page.getByRole("button", { name: /Intervention/ }),
  ).toHaveAttribute("aria-current", "step");
  await expect(
    page.getByRole("heading", {
      name: "Two jars, one water-permeable membrane",
    }),
  ).toBeVisible();
  await expect(
    page.getByText(/scientifically supported direction is A to B/),
  ).toBeVisible();
  const sourceTrace = page.locator("details.trace");
  await expect(sourceTrace).toHaveCount(1);
  await expect(sourceTrace).not.toHaveAttribute("open", "");

  const definition = page.getByRole("button", { name: "Definition" });
  const worked = page.getByRole("button", { name: "Worked example" });
  const relatedTerms = page.getByRole("button", { name: "Related terms" });
  await definition.click();
  await expect(definition).toHaveAttribute("aria-expanded", "true");
  await expect(page.getByRole("region", { name: "Definition" })).toContainText(
    "higher water potential",
  );
  await expect(sourceTrace).not.toHaveAttribute("open", "");
  await relatedTerms.click();
  await expect(relatedTerms).toHaveAttribute("aria-expanded", "true");
  await expect(page.getByRole("region", { name: "Related terms" })).toContainText(
    "osmosis specifically describes water",
  );
  await expect(definition).toHaveAttribute("aria-expanded", "true");
  await worked.click();
  await expect(worked).toHaveAttribute("aria-expanded", "false");
  await expect(page.getByRole("region", { name: "Worked example" })).toHaveCount(0);
  await worked.click();
  await expect(worked).toHaveAttribute("aria-expanded", "true");
  await expect(
    page.getByText("Reflection: what if both jars had the same sugar concentration?"),
  ).toBeVisible();
  const reflection = page.locator("details.offline-reflection");
  await reflection.locator("summary").click();
  await expect(reflection).toHaveAttribute("open", "");
  await expect(reflection).toContainText("no preferred net direction");
  await expect(sourceTrace).not.toHaveAttribute("open", "");
  await sourceTrace.locator("summary").click();
  await expect(sourceTrace).toHaveAttribute("open", "");
  await relatedTerms.click();
  await expect(sourceTrace).toHaveAttribute("open", "");
  await expect(page.getByRole("note", { name: label })).toBeVisible();

  await page.getByRole("button", { name: "Continue to BridgeBack" }).click();
  await expect(page.getByRole("note", { name: label })).toBeVisible();
  await expect(
    page.getByRole("button", { name: /BridgeBack/ }),
  ).toHaveAttribute("aria-current", "step");
  await expect(
    page.getByText("The synthetic response fits the idea and its English term."),
  ).toBeVisible();
  await expect(
    page.getByLabel("Synthetic diagnostic outcome").getByText("Understanding demonstrated"),
  ).toBeVisible();
  await expect(page.locator("main")).not.toContainText("UNDERSTANDING_DEMONSTRATED");
  await expect(page.locator(".offline-score").nth(0)).toContainText("2 / 2");
  await expect(page.locator(".offline-score").nth(1)).toContainText("2 / 2");

  await page.getByRole("button", { name: "View Learning Insights" }).click();
  await expect(page.getByRole("note", { name: label })).toBeVisible();
  await expect(
    page.getByRole("button", { name: /Learning Insights/ }),
  ).toHaveAttribute("aria-current", "step");
  await expect(
    page.getByRole("heading", { name: "Learning Insights" }),
  ).toBeVisible();
  await expect(
    page.getByRole("heading", { name: "Synthetic learning comparison" }),
  ).toBeVisible();
  await expect(
    page.locator("#insight-summary").locator(".."),
  ).toContainText("Synthetic diagnostic outcome: Possible mixed gap");
  await expect(
    page.locator("#insight-summary").locator(".."),
  ).toContainText("Synthetic diagnostic outcome: Understanding demonstrated");
  await expect(page.locator(".insights-page")).not.toContainText("POSSIBLE_MIXED_GAP");
  await expect(page.locator(".insights-page")).not.toContainText("UNDERSTANDING_DEMONSTRATED");
  await expect(page.getByText("Both scores were higher on the new example.")).toBeVisible();
  await expect(page.getByText("Your learning journey")).toHaveCount(0);
  await expect(page.locator(".insights-page")).not.toContainText(
    /\b(you|your)\b/i,
  );
  await expect(page.locator(".insights-page")).not.toContainText(
    /Saved format|Independent BridgeBack check completed/i,
  );
  await expect(page.locator(".insights-page")).toContainText(
    "not a learner completion record",
  );
  await expect(
    page.getByRole("heading", { name: "Fixed intervention in this demo" }),
  ).toBeVisible();
  await page.getByRole("button", { name: "Back to BridgeBack" }).click();
  await expect(page.getByRole("note", { name: label })).toBeVisible();
  await page.getByRole("button", { name: "View Learning Insights" }).click();
  await expect(
    page.getByRole("heading", { name: "Synthetic learning comparison" }),
  ).toBeVisible();
  await expect(page.getByRole("textbox")).toHaveCount(0);
  expect(requests).toEqual(["GET /api/offline-demo"]);
});

test("offline demo stays contained and readable on desktop and mobile", async ({
  page,
}) => {
  await page.route("**/api/offline-demo", (route) =>
    route.fulfill({ json: demo }),
  );
  for (const width of [1280, 390]) {
    await page.setViewportSize({ width, height: 900 });
    await page.goto("/offline-demo");
    const banner = page.getByRole("note", { name: label });
    await expect(banner).toBeVisible();
    await page
      .getByRole("navigation", { name: "Offline demo stage navigation" })
      .getByRole("button", { name: /Intervention/ })
      .click();
    await expect(page.getByRole("heading", { name: "Intervention" })).toBeVisible();
    const pageWidth = await page.evaluate(
      () => document.documentElement.scrollWidth,
    );
    expect(pageWidth).toBe(width);
    await expect(banner).toHaveCSS("position", "static");
    const headingSize = Number.parseFloat(
      await page
        .locator(".offline-stage-heading h1")
        .evaluate((element) => getComputedStyle(element).fontSize),
    );
    expect(headingSize).toBeLessThanOrEqual(38);

    await page
      .getByRole("navigation", { name: "Offline demo stage navigation" })
      .getByRole("button", { name: /Learning Insights/ })
      .click();
    await expect(banner).toBeVisible();
    const bannerBox = await banner.boundingBox();
    const insightsHeadingBox = await page
      .locator(".insights-page > h1")
      .boundingBox();
    expect(bannerBox).not.toBeNull();
    expect(insightsHeadingBox).not.toBeNull();
    expect(bannerBox!.y + bannerBox!.height).toBeLessThanOrEqual(
      insightsHeadingBox!.y,
    );
    const insightsFontSize = Number.parseFloat(
      await page
        .locator(".insights-page > h1")
        .evaluate((element) => getComputedStyle(element).fontSize),
    );
    expect(insightsFontSize).toBeLessThanOrEqual(34);
    await expect(
      page.getByRole("button", { name: /Learning Insights/ }),
    ).toHaveAttribute("aria-current", "step");
  }
});

test("offline demo service failure offers no live workflow fallback", async ({
  page,
}) => {
  const requests: string[] = [];
  page.on("request", (request) => {
    const url = new URL(request.url());
    if (url.pathname.startsWith("/api/"))
      requests.push(`${request.method()} ${url.pathname}`);
  });
  await page.route("**/api/offline-demo", (route) =>
    route.fulfill({ status: 503, json: { code: "offline_demo_unavailable" } }),
  );
  await page.goto("/offline-demo");
  await expect(page.getByRole("note", { name: label })).toBeVisible();
  await expect(
    page.getByText(/No live evaluation was attempted/),
  ).toBeVisible();
  await expect(page.getByRole("button", { name: /Retry synthetic fixture/ })).toBeVisible();
  expect(requests).toEqual(["GET /api/offline-demo"]);
});
