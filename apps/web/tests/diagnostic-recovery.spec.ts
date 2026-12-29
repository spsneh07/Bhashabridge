import { expect, test } from "@playwright/test";
import {
  canRetryEvaluation,
  explanation,
  WorkflowFailure,
} from "../app/learn/check/request";

for (const [language, evaluate, retry, saved, waiting] of [
  ["en", "Evaluate responses", "Retry evaluation", "Both answers are saved", "Checking your reasoning"],
  ["hi", "उत्तर जाँचें और परिणाम देखें", "फिर से मूल्यांकन करें", "आपके दोनों उत्तर सुरक्षित हैं", "आपके तर्क"],
  ["hinglish", "Answers evaluate karein", "Evaluation retry karein", "Dono answers saved hain", "Logic aur English term"],
] as const) {
  for (const transfer of [false, true]) {
    const name = transfer ? "BridgeBack" : "BridgeCheck";
    test(`${name} ${language} restores locked answers before explicit retry`, async ({ page }) => {
      const path = transfer ? "lesson" : "check";
      const assessment = {
        id: "synthetic", language, title: "Biology", page: 1,
        state: "TERMINOLOGY_SUBMITTED", applicationLocked: true, termLocked: true,
        clarification: "none",
      };
      let release!: () => void;
      const pending = new Promise<void>((resolve) => { release = resolve; });
      const commands: string[] = [];
      let reads = 0;
      await page.route("**/api/" + path, async (route) => {
        if (route.request().method() === "POST") {
          const body = route.request().postDataJSON();
          const command = transfer ? body.command : body;
          expect(command.text).toBeUndefined();
          commands.push(command.action);
          if (commands.length === 1) {
            await pending;
            return route.fulfill({ status: 503, json: { code: "provider_timeout", language } });
          }
          assessment.state = "DIAGNOSIS_READY";
        } else reads++;
        return route.fulfill({ json: transfer ? { stage: "bridgeback", assessment } : assessment });
      });
      await page.goto("/learn/" + path);
      const button = page.getByRole("button", { name: evaluate });
      await button.evaluate((el) => { (el as HTMLElement).click(); (el as HTMLElement).click(); });
      await expect(button).toBeDisabled();
      await expect(page.getByText(waiting)).toBeVisible();
      await expect.poll(() => commands.length).toBe(1);
      release();
      const alert = page.locator("main").getByRole("alert");
      await expect(alert).toContainText(name);
      await expect(alert).toContainText(saved);
      await expect(alert).not.toContainText(/lesson|पाठ/i);
      await expect(page.locator("textarea")).toHaveCount(0);
      expect(commands).toEqual(["evaluate"]);
      const beforeRetry = reads;
      await page.getByRole("button", { name: retry }).click();
      await expect(alert).toHaveCount(0);
      await expect(page.getByRole("button", { name: /Continue|आगे बढ़ें|Aage badhein/ })).toBeVisible();
      expect(reads).toBe(beforeRetry + 1);
      await page.reload();
      await expect(page.getByRole("button", { name: /Continue|आगे बढ़ें|Aage badhein/ })).toBeVisible();
      expect(commands).toEqual(["evaluate", "evaluate"]);
      if (language === "en") {
        await page.getByRole("button", { name: "Continue" }).click();
        await expect.poll(() => commands).toEqual(["evaluate", "evaluate", "continue"]);
      }
    });
  }

  test(`generation context and unconfirmed recovery in ${language}`, () => {
    const quota = new WorkflowFailure(429, "provider_failure", language);
    for (const op of ["BridgeCheck", "BridgeBack"] as const) {
      const message = explanation(quota, language, true, op);
      expect(message).toContain(saved);
      expect(message).toContain({ en: "evaluation limit", hi: "मूल्यांकन सीमा", hinglish: "evaluation limit aa gayi" }[language]);
      expect(explanation(quota, language, false, op)).not.toContain(saved);
    }
    for (const code of ["provider_timeout", "service_unavailable"]) {
      const error = new WorkflowFailure(503, code, language);
      expect(explanation(error, language, false, "lesson")).toMatch(/lesson|पाठ/i);
      expect(explanation(error, language, false, "setup")).toContain("BridgeCheck");
      for (const op of ["BridgeCheck", "BridgeBack"] as const) {
        const message = explanation(error, language, false, op);
        expect(message).toContain(op);
        expect(message).not.toContain(saved);
        expect(message).not.toMatch(/lesson|पाठ/i);
      }
    }
  });
}

for (const outcome of ["completed", "unavailable", "replaced", "unlocked"] as const) {
  test(`retry only reads saved progress when ${outcome}`, async ({ page }) => {
    const locked = {
      id: "synthetic", language: "en", title: "Biology", page: 1,
      state: "TERMINOLOGY_SUBMITTED", applicationLocked: true, termLocked: true,
      clarification: "none",
    };
    const answers = { application: "Synthetic response", terminology: "osmosis" };
    let retrying = false;
    const calls: string[] = [];
    await page.route("**/api/**", (route) => {
      const req = route.request();
      const path = new URL(req.url()).pathname;
      calls.push(req.method() + " " + path);
      if (path !== "/api/check") return route.abort();
      if (req.method() === "POST")
        return route.fulfill({ status: 429, json: { code: "provider_failure" } });
      if (!retrying) return route.fulfill({ json: locked });
      if (outcome === "unavailable") return route.abort();
      if (outcome === "replaced") return route.fulfill({ json: { ...locked, id: "other" } });
      if (outcome === "unlocked") return route.fulfill({ json: { ...locked, termLocked: false } });
      return route.fulfill({ json: {
        ...locked, state: "INTERVENTION_READY",
        diagnosis: {
          concept: 2, terminology: 2, outcome: "UNDERSTANDING_DEMONSTRATED",
          uncertain: false, evidence: answers, responses: { ...answers, axis: null, clarification: null },
          reasoning: null, misconception: null, selected: null, format: null, readOnly: false,
          recommendation: { recommended: "extension", choices: ["extension"], formats: [],
            available: true, enforced: false, provisional: true },
        },
      } });
    });
    await page.goto("/learn/check");
    await page.getByRole("button", { name: "Evaluate responses" }).click();
    await expect(page.locator("main").getByRole("alert")).toContainText("evaluation limit");
    expect(calls.filter((call) => call.startsWith("POST"))).toEqual(["POST /api/check"]);
    calls.length = 0;
    retrying = true;
    await page.getByRole("button", { name: "Retry evaluation" }).click();
    if (outcome === "completed") {
      await expect(page.locator("h1")).toContainText("both fit");
      await expect(page.locator("blockquote").first()).toHaveText(answers.application);
    } else if (outcome === "replaced") {
      await expect(page.getByRole("button", { name: "Evaluate responses" })).toBeVisible();
    } else {
      await expect(page.getByRole("link", { name: "Resume", exact: true })).toBeVisible();
      await expect(page.getByRole("button", { name: "Retry evaluation" })).toHaveCount(0);
    }
    await expect(page).toHaveURL(/\/learn\/check$/);
    expect(calls).toEqual(["GET /api/check"]);
  });
}

test("provider_configuration hides Retry evaluation and preserves locked responses", async ({ page }) => {
  const locked = {
    id: "synthetic-cfg", language: "en", title: "Biology", page: 1,
    state: "TERMINOLOGY_SUBMITTED", applicationLocked: true, termLocked: true,
    clarification: "none",
  };
  await page.route("**/api/check", (route) => {
    if (route.request().method() === "POST") {
      return route.fulfill({
        status: 503,
        json: { code: "provider_configuration", language: "en", retryable: false },
      });
    }
    return route.fulfill({ json: locked });
  });
  await page.goto("/learn/check");
  await page.getByRole("button", { name: "Evaluate responses" }).click();
  const alert = page.locator("main").getByRole("alert");
  await expect(alert).toContainText("Generation is unavailable");
  await expect(page.getByText("Explanation saved")).toBeVisible();
  await expect(page.getByText("English response saved")).toBeVisible();
  await expect(page.getByRole("button", { name: "Retry evaluation" })).toHaveCount(0);
  await expect(page.getByRole("button", { name: "Evaluate responses" })).toHaveCount(0);
});

test("canRetryEvaluation honors backend retryable metadata", () => {
  expect(canRetryEvaluation(new WorkflowFailure(503, "provider_configuration", "en", false))).toBe(false);
  expect(canRetryEvaluation(new WorkflowFailure(503, "provider_configuration", "en"))).toBe(false);
  expect(canRetryEvaluation(new WorkflowFailure(503, "service_unavailable", "en", false))).toBe(false);
  expect(canRetryEvaluation(new WorkflowFailure(503, "provider_timeout", "en", true))).toBe(true);
  expect(canRetryEvaluation(new WorkflowFailure(429, "provider_failure", "en"))).toBe(true);
});
