import tangent from "./tangent.json";
import { expect, test } from "@playwright/test";

test("lesson API enforces ownership, origin and cache policy", async ({
  request,
  baseURL,
}) => {
  const missing = await request.get("/api/lesson");
  expect(missing.status()).toBe(404);
  expect(missing.headers()["cache-control"]).toContain("no-store");
  for (const [origin, status] of [
    [baseURL!, 404],
    ["https://other.invalid", 403],
  ] as const) {
    const res = await request.post("/api/lesson", {
      headers: { Origin: origin },
      data: { id: "other", action: "open", mode: "story" },
    });
    expect(res.status()).toBe(status);
    expect(res.headers()["cache-control"]).toContain("no-store");
  }
});

test("TermBridge handles provider loss, retry, keyboard and duplicate clicks", async ({
  page,
}) => {
  const original = "Paani B ki taraf jaata hai.";
  const state = {
    stage: "support",
    selected: "term_only",
    term: "osmosis",
    language: "en",
    id: "fixture",
    title: "Water",
    page: 1,
    original,
    terminology: "evaporation",
    cached: [],
    completed: [],
    canStart: false,
  };
  let count = 0;
  await page.route("**/api/lesson", async (route) => {
    if (route.request().method() === "GET")
      return route.fulfill({ json: state });
    count++;
    if (count === 1) return route.fulfill({ status: 503, json: {} });
    await new Promise((resolve) => setTimeout(resolve, 250));
    return route.fulfill({
      json: {
        ...state,
        lesson: {
          mode: "term_only",
          source_id: "test",
          sources: { rule: "Water crosses the membrane." },
          blocks: [
            { kind: "fact", text: "The term is osmosis.", refs: ["rule"] },
          ],
          exercise: "Name this process.",
          refs: ["rule"],
        },
      },
    });
  });
  await page.goto("/learn/lesson");
  const button = page.locator(".studio article .btn");
  await button.press("Enter");
  await expect(page.locator("main [role=alert]")).toBeVisible();
  await expect(page.locator(".fact")).toHaveCount(0);
  await button.evaluate((el) => {
    (el as HTMLElement).click();
    (el as HTMLElement).click();
  });
  await expect(page.locator(".original blockquote")).toHaveText(original);
  expect(count).toBe(2);
  await page.locator(".practice button").first().press("Enter");
  await expect(page.locator(".studio h1")).toHaveCount(0);
  await expect(page.locator(".studio")).not.toContainText(
    /osmosis|evaporation/i,
  );
  await expect(page.locator(".original, .refs, .trace, .fact")).toHaveCount(0);
  await expect(page.locator(".practice button")).toBeDisabled();
  await page.locator(".practice input").fill("osmosis");
  await page.locator(".practice button").first().press("Enter");
  await expect(page.locator(".practice [role=status]")).toContainText(
    "osmosis",
  );
  expect(count).toBe(2);
  await page.locator(".refs button").first().press("Enter");
  await expect(page.locator(".trace blockquote")).toHaveText(
    "Water crosses the membrane.",
  );
});

test("an expired workspace or unsupported source exposes no lesson", async ({
  page,
}) => {
  for (const status of [404, 422]) {
    await page.route(
      "**/api/lesson",
      (route) => route.fulfill({ status, json: {} }),
      { times: 1 },
    );
    await page.goto("/learn/lesson");
    await expect(page.locator("main [role=alert]")).toContainText(
      status === 404 ? "expired" : "verified demo",
    );
    await expect(page.locator(".studio")).toHaveCount(0);
  }
});

test("TermBridge recall withholds the term until local submission", async ({
  page,
}) => {
  let writes = 0;
  await page.route("**/api/lesson", (route) => {
    if (route.request().method() !== "GET") writes++;
    return route.fulfill({
      json: {
        id: "fixture",
        title: "Derivative",
        term: "derivative",
        page: 1,
        selected: "term_only",
        language: "en",
        stage: "support",
        original: "I used the derivative.",
        terminology: "integral",
        cached: ["term_only"],
        completed: [],
        canStart: false,
        lesson: {
          mode: "term_only",
          source_id: "derivative",
          sources: {
            rule: "The derivative is the instantaneous rate of change.",
          },
          blocks: [
            {
              kind: "fact",
              text: "The English term for instantaneous rate of change is derivative.",
              refs: ["rule"],
            },
          ],
          contrasts: { mean: "A mean averages values." },
          exercise: "Recall the derivative.",
          refs: ["rule"],
        },
      },
    });
  });
  await page.goto("/learn/lesson");
  await expect(page.locator(".fact")).toContainText("derivative");
  await page.getByRole("button", { name: "Start recall" }).click();
  await expect(page.locator("body")).not.toContainText(/derivative|integral/i);
  const submit = page.getByRole("button", { name: "Submit and compare" });
  await expect(submit).toBeDisabled();
  await page.locator(".practice input").fill("mean");
  await submit.press("Enter");
  await expect(page.locator(".practice [role=status]")).toContainText(
    /different term.*A mean averages values.*derivative/,
  );
  await expect(page.locator(".practice [role=status]")).not.toContainText(
    /slope|position graph/,
  );
  await page.getByRole("button", { name: "Start recall" }).click();
  await expect(page.locator(".practice input")).toHaveValue("");
  await expect(page.locator("body")).not.toContainText(/derivative|mean/i);
  expect(writes).toBe(0);
});

test("TermBridge localizes its single-line recall label and gives term-specific feedback", async ({
  page,
}) => {
  const state = {
    id: "fixture",
    title: "Derivative",
    term: "derivative",
    page: 1,
    selected: "term_only",
    language: "en",
    stage: "support",
    original: "The slope at this instant is 6 m/s.",
    terminology: "integral",
    cached: ["term_only"],
    completed: [],
    canStart: false,
    lesson: {
      mode: "term_only",
      source_id: "derivative",
      sources: {
        rule: "The derivative of position is instantaneous velocity.",
        terms: "An integral accumulates changes. A mean averages values.",
      },
      blocks: [
        {
          kind: "fact",
          text:
            "The English term for instantaneous rate of change is derivative.",
          refs: ["rule"],
        },
      ],
      contrasts: {
        integral: "Integral changes ko jodta hai.",
      },
      exercise: "Recall the English term.",
      refs: ["rule", "terms"],
    },
  };
  let language = "en";
  let writes = 0;
  await page.route("**/api/lesson", (route) => {
    if (route.request().method() !== "GET") writes++;
    const integral = language === "hi" ? "Integral à¤¬à¤¦à¤²à¤¾à¤µà¥‹à¤‚ à¤•à¥‹ à¤œà¥‹à¤¡à¤¼à¤¤à¤¾ à¤¹à¥ˆà¥¤" :
      language === "en" ? "An integral accumulates changes." : state.lesson.contrasts.integral;
    return route.fulfill({ json: { ...state, language,
      lesson: { ...state.lesson, contrasts: { integral } },
    } });
  });
  const cases = [
    {
      language: "en",
      label: "Enter the English technical term",
      answer: "derivative",
      feedback: "Correct â€” derivative is the English technical term.",
    },
    {
      language: "hi",
      label: "à¤…à¤‚à¤—à¥à¤°à¥‡à¤œà¤¼à¥€ à¤¤à¤•à¤¨à¥€à¤•à¥€ à¤¶à¤¬à¥à¤¦ à¤²à¤¿à¤–à¥‡à¤‚",
      answer: "integral",
      feedback: "à¤¯à¤¹ à¤…à¤²à¤— à¤¶à¤¬à¥à¤¦ à¤¹à¥ˆ: Integral à¤¬à¤¦à¤²à¤¾à¤µà¥‹à¤‚ à¤•à¥‹ à¤œà¥‹à¤¡à¤¼à¤¤à¤¾ à¤¹à¥ˆà¥¤ à¤¯à¤¹à¤¾à¤ à¤•à¤¾ à¤¶à¤¬à¥à¤¦ derivative à¤¹à¥ˆà¥¤",
    },
    {
      language: "hinglish",
      label: "English technical term likhein",
      answer: "first derivative",
      feedback: "Sahi â€” derivative English technical term hai.",
    },
  ] as const;
  for (const [index, item] of cases.entries()) {
    language = item.language;
    await page.setViewportSize({ width: 390, height: 844 });
    await page.goto("/learn/lesson");
    if (index === 0) {
      await expect(page.getByText(state.lesson.blocks[0].text)).toBeVisible();
      await page.screenshot({ path: "../../.runtime/qa/termbridge-instruction.png", fullPage: true });
    }
    await page.getByRole("button", { name: /Start recall|à¤¶à¤¬à¥à¤¦ à¤…à¤­à¥à¤¯à¤¾à¤¸ à¤¶à¥à¤°à¥‚ à¤•à¤°à¥‡à¤‚|Recall shuru karein/ }).click();
    await expect(page.locator("body")).not.toContainText(/derivative|integral/i);
    const input = page.getByRole("textbox", { name: item.label });
    await expect(input).toHaveAttribute("type", "text");
    await expect(input).toHaveCount(1);
    if (index === 0)
      await page.screenshot({
        path: "../../.runtime/qa/termbridge-recall-label.png",
        fullPage: true,
      });
    await input.fill(item.answer);
    await page.getByRole("button", { name: /Submit and compare|à¤‰à¤¤à¥à¤¤à¤° à¤¦à¥‡à¤•à¤° à¤¤à¥à¤²à¤¨à¤¾ à¤•à¤°à¥‡à¤‚|Submit aur compare karein/ }).click();
    const status = page.locator(".practice [role=status]");
    await expect(status).toContainText(item.feedback);
    await expect(status).not.toContainText(/slope|position graph|membrane|water crossing/i);
    const kind = ["correct", "incorrect-feedback-hi", "equivalent"][index];
    await page.screenshot({
        path: `../../.runtime/qa/termbridge-${kind}.png`,
        fullPage: true,
      });
  }
  expect(writes).toBe(0);
});

test("provider timeout keeps the selected path and retries only on explicit action", async ({
  page,
}) => {
  const state = {
    id: "timeout-fixture",
    title: "Mathematics",
    term: "derivative",
    page: 1,
    selected: "concept",
    format: "story",
    language: "hi",
    stage: "support",
    original: "à¤¢à¤¾à¤² 2t à¤¹à¥ˆà¥¤",
    terminology: "derivative",
    cached: [],
    completed: [],
    canStart: false,
    demonstration: true,
    lesson: null,
  };
  let posts = 0;
  let gets = 0;
  let failureCode = "provider_timeout";
  let checkRequests = 0;
  page.on("request", (request) => {
    if (request.url().includes("/api/check")) checkRequests++;
  });
  await page.route("**/api/lesson", async (route) => {
    if (route.request().method() === "GET") {
      gets++;
      return route.fulfill({ json: state });
    }
    posts++;
    if (posts === 1)
      return route.fulfill({
        status: 503,
        json: { code: failureCode, language: "hi" },
      });
    await new Promise((resolve) => setTimeout(resolve, 200));
    return route.fulfill({
      json: {
        ...state,
        lesson: {
          mode: "story",
          source_id: "derivative",
          sources: { rule: "The derivative is instantaneous rate of change." },
          blocks: [
            {
              kind: "fact",
              text: "The derivative is an English technical term.",
              refs: ["rule"],
            },
          ],
          refs: ["rule"],
        },
      },
    });
  });
  for (const [code, message] of [
    ["provider_timeout", "à¤¸à¤®à¤¯ à¤¸à¥€à¤®à¤¾ à¤•à¥‡ à¤­à¥€à¤¤à¤° à¤ªà¤¾à¤  à¤¤à¥ˆà¤¯à¤¾à¤° à¤¨à¤¹à¥€à¤‚ à¤¹à¥‹ à¤¸à¤•à¤¾"],
    ["service_unavailable", "à¤ªà¤¾à¤  à¤¬à¤¨à¤¾à¤¨à¥‡ à¤•à¥€ à¤¸à¥‡à¤µà¤¾ à¤…à¤­à¥€ à¤‰à¤ªà¤²à¤¬à¥à¤§ à¤¨à¤¹à¥€à¤‚ à¤¹à¥ˆ"],
  ] as const) {
    failureCode = code;
    posts = 0;
    gets = 0;
    await page.goto("/learn/lesson");
    await page.locator(".studio article .btn").click();
    await expect(page.locator("main [role=alert]")).toContainText(message);
    await expect(page.locator("main [role=alert]")).toContainText(
      "à¤†à¤ªà¤•à¥‡ à¤‰à¤¤à¥à¤¤à¤° à¤”à¤° à¤šà¥à¤¨à¤¾ à¤¹à¥à¤† à¤¸à¤¹à¤¾à¤¯à¤¤à¤¾-à¤ªà¤¥ à¤¸à¥à¤°à¤•à¥à¤·à¤¿à¤¤ à¤¹à¥ˆà¤‚",
    );
    await expect(page.locator("aside")).toContainText("PersonaClass");
    expect(posts).toBe(1);
    expect(gets).toBe(2);
    const retry = page.getByRole("button", {
      name: "à¤ªà¤¾à¤  à¤«à¤¿à¤° à¤¸à¥‡ à¤¬à¤¨à¤¾à¤¨à¥‡ à¤•à¥€ à¤•à¥‹à¤¶à¤¿à¤¶ à¤•à¤°à¥‡à¤‚",
    });
    await expect(retry).toBeVisible();
    if (code === "provider_timeout")
      await page.screenshot({
        path: "../../.runtime/qa/provider-timeout-recovery-hi.png",
        fullPage: true,
      });
    await retry.evaluate((element) => {
      (element as HTMLButtonElement).click();
      (element as HTMLButtonElement).click();
    });
    await expect(page.locator(".fact")).toContainText("English technical term");
    expect(posts).toBe(2);
    expect(checkRequests).toBe(0);
  }
});

test("mathematics diagram labels remain readable in a contained mobile scroller", async ({
  page,
}) => {
  const state = {
    id: "diagram-fixture",
    title: "Mathematics",
    term: "derivative",
    page: 1,
    selected: "concept",
    format: "visual",
    language: "en",
    stage: "support",
    original: "The slope at 3 seconds is 6 m/s.",
    terminology: "derivative",
    cached: ["visual"],
    completed: [],
    canStart: false,
    lesson: {
      mode: "visual",
      source_id: "derivative",
      sources: { rule: "The derivative is the instantaneous rate of change." },
      blocks: [
        { kind: "fact", text: "Position is measured in metres.", refs: ["rule"] },
        { kind: "fact", text: "The tangent slope is 6 m/s.", refs: ["rule"] },
      ],
      labels: ["Position", "Tangent"],
      visual: {
        ...tangent,
        refs: ["rule"],
      },
      refs: ["rule"],
    },
  };
  await page.route("**/api/lesson", (route) =>
    route.fulfill({ json: state }),
  );
  for (const width of [360, 390]) {
    await page.setViewportSize({ width, height: 844 });
    await page.goto("/learn/lesson");
    const diagram = page.locator(".diagram--math");
    await expect(diagram).toBeVisible();
    await expect(diagram).toHaveAttribute("role", "region");
    await expect(diagram).toHaveAttribute("tabindex", "0");
    await expect(diagram).toHaveAccessibleName("Scrollable mathematics graph");
    await expect
      .poll(() =>
        page.evaluate(() => document.documentElement.scrollWidth),
      )
      .toBe(width);
    const dimensions = await diagram.evaluate((element) => ({
      clientWidth: element.clientWidth,
      scrollWidth: element.scrollWidth,
      imageWidth: element.querySelector("img")!.getBoundingClientRect().width,
    }));
    expect(dimensions.scrollWidth).toBeGreaterThan(dimensions.clientWidth);
    expect(dimensions.imageWidth).toBeGreaterThanOrEqual(520);
    await diagram.press("ArrowRight");
    await expect.poll(() => diagram.evaluate(el => el.scrollLeft)).toBeGreaterThan(0);
    await diagram.evaluate(el => el.scrollLeft = (el.scrollWidth - el.clientWidth) / 2);
    await page.screenshot({
      path: `../../.runtime/qa/math-diagram-${width}.png`,
      fullPage: true,
    });
  }
});
