import { expect, test } from "@playwright/test";

const LABEL = "OFFLINE SYNTHETIC DEMO — NOT A LIVE RESULT";

test("offline synthetic walkthrough covers default osmosis/en contract without production APIs", async ({
  page,
}) => {
  const requests: string[] = [];
  page.on("request", (request) => {
    const url = new URL(request.url());
    if (url.pathname.startsWith("/api/"))
      requests.push(`${request.method()} ${url.pathname}${url.search}`);
  });

  await page.goto("/offline-demo");
  await expect(page.getByRole("note", { name: LABEL })).toBeVisible();
  await expect(page.getByText(/separate fixed synthetic learner/i)).toBeVisible();
  await expect(page.getByRole("heading", { name: "BridgeCheck" })).toBeVisible();
  await expect(page.locator(".offline-candidate-badge")).toHaveCount(0);
  await expect(
    page.getByRole("button", { name: /BridgeCheck/ }),
  ).toHaveAttribute("aria-current", "step");
  await expect(page.getByText("Possible mixed gap")).toBeVisible();
  await expect(page.locator("main")).not.toContainText("POSSIBLE_MIXED_GAP");
  await expect(page.locator(".offline-score").nth(0)).toContainText("0 / 2");
  await expect(page.locator(".offline-score").nth(1)).toContainText("0 / 2");
  await expect(page.getByRole("textbox")).toHaveCount(0);

  await page.getByRole("button", { name: "Continue to intervention" }).click();
  await expect(
    page.getByRole("heading", {
      name: "Two jars, one water-permeable membrane",
    }),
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
  await worked.click();
  await expect(worked).toHaveAttribute("aria-expanded", "false");
  await worked.click();
  await expect(worked).toHaveAttribute("aria-expanded", "true");

  await page.getByRole("button", { name: "Continue to BridgeBack" }).click();
  await expect(
    page.getByLabel("Synthetic diagnostic outcome").getByText("Understanding demonstrated"),
  ).toBeVisible();
  await expect(page.locator(".offline-score").nth(0)).toContainText("2 / 2");
  await expect(page.locator(".offline-score").nth(1)).toContainText("2 / 2");

  await page.getByRole("button", { name: "View Learning Insights" }).click();
  await expect(
    page.getByRole("heading", { name: "Synthetic learning comparison" }),
  ).toBeVisible();
  await expect(page.locator(".insights-page")).toContainText(
    "Story Mode is part of the fixed demo fixture",
  );
  await expect(page.locator(".insight-summary-card .bpath-lead")).toContainText(
    "net-flow rule with a different pair of concentrations",
  );
  await expect(page.locator(".insights-page")).not.toContainText(/\b(you|your)\b/i);

  await page.getByRole("button", { name: "Reset walkthrough" }).click();
  await expect(page.getByRole("heading", { name: "BridgeCheck" })).toBeVisible();
  expect(requests).toEqual(["GET /api/offline-demo"]);
});

test("subject-specific recommendations and formats render accurately across Physics and Chemistry", async ({
  page,
}) => {
  await page.goto("/offline-demo");

  // Physics / HI -> Labelled Visual, Ohm's law recommendation (NOT osmosis!)
  await page.getByRole("group", { name: "Select language" }).getByRole("button", { name: "हिन्दी", exact: true }).click();
  await page.getByRole("group", { name: "Select subject" }).getByRole("button", { name: /ओम का नियम/ }).click();
  await expect(page.locator(".offline-candidate-badge")).toBeVisible();
  await page.getByRole("navigation", { name: "Offline demo stage navigation" }).locator("button").nth(3).click();
  await expect(page.locator(".insight-summary-card .bpath-lead")).toContainText("ओम के नियम");
  await expect(page.locator(".insights-page")).not.toContainText(/concentrations|net-flow/i);
  await expect(page.locator(".insights-page")).not.toContainText("Story Mode");

  // Chemistry / EN -> TermBridge-only, limiting reactant recommendation (NOT osmosis!)
  await page.getByRole("group", { name: "Select language" }).getByRole("button", { name: "English", exact: true }).click();
  await page.getByRole("group", { name: "Select subject" }).getByRole("button", { name: /Limiting reactant/ }).click();
  await expect(page.locator(".offline-candidate-badge")).toBeVisible();
  await page.getByRole("navigation", { name: "Offline demo stage navigation" }).locator("button").nth(3).click();
  await expect(page.locator(".insight-summary-card .bpath-lead")).toContainText("stoichiometric coefficient");
  await expect(page.locator(".insights-page")).not.toContainText(/concentrations|net-flow/i);
  await expect(page.locator(".insights-page")).toContainText("TermBridge");
  await expect(page.locator(".insights-page")).toContainText("Step-by-Step Mode is part of the fixed demo fixture");
  await expect(page.locator(".insights-page")).not.toContainText("Story Mode");
});

test("offline demo stays contained with 44-48px touch targets on mobile 390px", async ({
  page,
}) => {
  await page.setViewportSize({ width: 390, height: 900 });
  await page.goto("/offline-demo");
  await expect(page.getByRole("note", { name: LABEL })).toBeVisible();
  const firstChipHeight = await page.locator(".offline-chip").first().evaluate((el) => el.getBoundingClientRect().height);
  expect(firstChipHeight).toBeGreaterThanOrEqual(44);
  const stageBtnHeight = await page.locator(".offline-stage-button").first().evaluate((el) => el.getBoundingClientRect().height);
  expect(stageBtnHeight).toBeGreaterThanOrEqual(44);

  for (const idx of [0, 1, 3]) {
    await page.getByRole("navigation", { name: "Offline demo stage navigation" }).locator("button").nth(idx).click();
    await expect(page.locator(".offline-stage-content")).toBeVisible();
    const scrollW = await page.evaluate(() => document.documentElement.scrollWidth);
    expect(scrollW).toBeLessThanOrEqual(390);
  }
});

test("offline demo service failure offers localized error and no live fallback", async ({
  page,
}) => {
  const requests: string[] = [];
  page.on("request", (request) => {
    const url = new URL(request.url());
    if (url.pathname.startsWith("/api/"))
      requests.push(`${request.method()} ${url.pathname}`);
  });
  let fail = true;
  await page.route("**/api/offline-demo**", async (route) => {
    if (fail) {
      await route.fulfill({ status: 503, json: { code: "offline_demo_unavailable" } });
    } else {
      await route.continue();
    }
  });
  await page.goto("/offline-demo");
  await expect(page.getByRole("note", { name: LABEL })).toBeVisible();
  await expect(page.getByText(/No live evaluation was attempted/)).toBeVisible();
  const retryBtn = page.getByRole("button", { name: /Retry synthetic fixture/ });
  await expect(retryBtn).toBeVisible();

  // Verify Hindi localized error/retry when switching language while offline
  await page.getByRole("group", { name: "Select language" }).getByRole("button", { name: "हिन्दी", exact: true }).click();
  await expect(page.getByText(/कोई लाइव मूल्यांकन नहीं किया गया/)).toBeVisible();
  await expect(page.getByRole("button", { name: /सिंथेटिक उदाहरण फिर से लोड करें/ })).toBeVisible();

  // Recovery
  fail = false;
  await page.getByRole("button", { name: /सिंथेटिक उदाहरण फिर से लोड करें/ }).click();
  await expect(page.getByRole("heading", { name: "BridgeCheck" })).toBeVisible();
  expect(requests.every((r) => r === "GET /api/offline-demo")).toBe(true);
});

test("Physics and Chemistry visual lessons render meaningful distinct SVG diagrams", async ({
  page,
}) => {
  // Physics / HI -> closed-circuit SVG (15 V, 3 Ω, I = 5 A)
  await page.goto("/offline-demo");
  await page.getByRole("group", { name: "Select language" }).getByRole("button", { name: "हिन्दी", exact: true }).click();
  await page.getByRole("group", { name: "Select subject" }).getByRole("button", { name: /ओम का नियम/ }).click();
  await page.getByRole("navigation", { name: "Offline demo stage navigation" }).locator("button").nth(1).click();
  const physicsSvg = page.locator('[data-testid="visual-ohms-law"]');
  await expect(physicsSvg).toBeVisible();
  await expect(physicsSvg).toContainText("15 V");
  await expect(physicsSvg).toContainText("3 Ω");
  await expect(physicsSvg).toContainText("5 A");

  // Chemistry / HI -> stoichiometry ratio comparison SVG (CH4 + 2O2, limiting + tie)
  await page.getByRole("group", { name: "Select subject" }).getByRole("button", { name: /सीमांत अभिकारक/ }).click();
  await page.getByRole("navigation", { name: "Offline demo stage navigation" }).locator("button").nth(1).click();
  const chemSvg = page.locator('[data-testid="visual-limiting-reactant"]');
  await expect(chemSvg).toBeVisible();
  await expect(chemSvg).toContainText("CH4 + 2O2");
  await expect(chemSvg).toContainText("1.5");
  await expect(chemSvg).toContainText("2.0");
});

test("all four term_only fixtures conceal target vocabulary everywhere until reveal", async ({
  page,
}) => {
  const cases = [
    { lang: "हिन्दी", topic: /परासरण/, term: "osmosis", reveal: "शब्द देखें", hide: "शब्द छिपाएँ" },
    { lang: "हिन्दी", topic: /अवकलज/, term: "derivative", reveal: "शब्द देखें", hide: "शब्द छिपाएँ" },
    { lang: "English", topic: /Ohm's law/, term: "Ohm's law", reveal: "Reveal term", hide: "Hide term" },
    { lang: "English", topic: /Limiting reactant/, term: "limiting reactant", reveal: "Reveal term", hide: "Hide term" },
  ] as const;

  for (const item of cases) {
    await page.goto("/offline-demo");
    await page.getByRole("group", { name: "Select language" }).getByRole("button", { name: item.lang, exact: true }).click();
    await page.getByRole("group", { name: "Select subject" }).getByRole("button", { name: item.topic }).click();
    await page.getByRole("navigation", { name: "Offline demo stage navigation" }).locator("button").nth(1).click();

    const lesson = page.locator(".offline-lesson");
    await expect(lesson).toHaveAttribute("data-intervention-choice", "term_only");
    const escaped = item.term.replace(/[.*+?^${}()|[\]\\]/g, "\\$&");
    const termRe = new RegExp(escaped, "i");
    const body = page.locator("body");
    const subjectSelector = page.getByRole("group", { name: "Select subject" });
    const selectedSubject = subjectSelector.locator('button[aria-pressed="true"]');

    // Must be completely concealed before reveal
    expect(await body.innerText()).not.toMatch(termRe);
    expect(await body.ariaSnapshot()).not.toMatch(termRe);
    await expect(selectedSubject).toBeVisible();
    await expect(selectedSubject).toHaveAttribute("aria-pressed", "true");
    await expect(lesson.locator(".offline-step-deck")).toHaveCount(0);
    await expect(lesson.locator('[data-testid^="sim-"]')).toHaveCount(0);

    // Reveal shows target term
    await lesson.getByRole("button", { name: item.reveal }).click();
    await expect(lesson.locator("#offline-story-title")).toContainText(termRe);
    await expect.poll(async () => body.innerText()).toMatch(termRe);
    await expect.poll(async () => body.ariaSnapshot()).toMatch(termRe);

    // Hide conceals target term everywhere again
    await lesson.getByRole("button", { name: item.hide }).click();
    await expect.poll(async () => body.innerText()).not.toMatch(termRe);
    await expect.poll(async () => body.ariaSnapshot()).not.toMatch(termRe);
  }
});

test("loading reserves space for the offline stage without moving a visible footer", async ({ page }) => {
  await page.setViewportSize({ width: 1440, height: 940 });
  let release!: () => void;
  const pending = new Promise<void>((resolve) => { release = resolve; });
  await page.route("**/api/offline-demo", async (route) => {
    await pending;
    await route.continue();
  });
  await page.goto("/offline-demo");
  try {
    await expect(page.locator(".offline-demo .loading")).toBeVisible();
    await expect(page.locator("body > footer")).not.toBeInViewport();
  } finally {
    release();
  }
  await expect(page.locator(".offline-stage-content")).toBeVisible();
  await expect(page.locator(".offline-demo .loading")).toHaveCount(0);
});
