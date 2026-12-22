import { expect, test } from "@playwright/test";
import { explanation, WorkflowFailure } from "../app/learn/check/request";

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
        }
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
      await page.getByRole("button", { name: retry }).click();
      await expect(alert).toHaveCount(0);
      await expect(page.getByRole("button", { name: /Continue|आगे बढ़ें|Aage badhein/ })).toBeVisible();
      await page.reload();
      await expect(page.getByRole("button", { name: /Continue|आगे बढ़ें|Aage badhein/ })).toBeVisible();
      expect(commands).toEqual(["evaluate", "evaluate"]);
    });
  }

  test(`generation context and unconfirmed recovery in ${language}`, () => {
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
