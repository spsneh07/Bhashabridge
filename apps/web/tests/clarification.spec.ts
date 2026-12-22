import { expect, test } from "@playwright/test";

for (const [language, scenario, question, skip, review, confirm] of [
  [
    "en",
    "A has 1% sugar and B has 5%. Only water crosses. Which way does it move and why?",
    "What English term names the water movement in this scenario?",
    "Skip clarification",
    "Review answer",
    "Confirm and lock",
  ],
  [
    "hi",
    "A में 1% और B में 5% चीनी है। केवल पानी पार होता है। पानी किस ओर जाएगा और क्यों?",
    "इस स्थिति में पानी की गति को अंग्रेज़ी में क्या कहते हैं?",
    "स्पष्टीकरण छोड़ें",
    "उत्तर जाँचें",
    "पुष्टि करके जमा करें",
  ],
  [
    "hinglish",
    "A mein 1% aur B mein 5% sugar hai. Sirf paani cross karta hai. Kis taraf aur kyun?",
    "Is situation mein paani ki movement ka English term kya hai?",
    "Clarification skip karein",
    "Answer check karein",
    "Confirm karke lock karein",
  ],
]) {
  test(
    "Term clarification restores its scenario and supports skip in " + language,
    async ({ page }) => {
      const saved: string[] = [];
      const fixture = {
        id: "local",
        language,
        title: "Osmosis",
        page: 1,
        applicationLocked: true,
        termLocked: true,
        state: "CLARIFICATION_PENDING",
        clarification: "pending",
        question,
        clarificationContext: { axis: "terminology", scenario },
      };
      await page.route("**/api/check", (route) => {
        if (route.request().method() === "POST") {
          const command = route.request().postDataJSON();
          saved.push(command.action);
          expect(command.text).toBeUndefined();
        }
        return route.fulfill({ json: fixture });
      });
      await page.setViewportSize({
        width: language === "hi" ? 390 : 1440,
        height: 900,
      });
      await page.goto("/learn/check");
      await expect(page.locator("#scenario")).toContainText(scenario);
      await page.reload();
      await expect(page.locator("#scenario")).toContainText(scenario);
      await expect(page.locator(".prompt")).toHaveText(question);
      await expect(page.locator("main")).not.toContainText(
        /osmosis|evaporation/i,
      );
      await expect(page.locator("textarea")).toHaveCount(0);
      const input = page.locator("input[name=response]");
      await expect(input).toHaveAttribute(
        "aria-describedby",
        "scenario question hint",
      );
      await expect(page.getByText(review)).toBeDisabled();
      await input.fill("draft");
      await page.getByText(review).click();
      await expect(input).toHaveAttribute("readonly", "");
      await expect(page.getByText(confirm)).toBeVisible();
      await expect(page.locator("#scenario")).toContainText(scenario);
      await page.locator("form button[type=button]").click();
      await page.getByText(skip).click();
      await expect.poll(() => saved).toEqual(["skip"]);
      expect(
        await page.evaluate(() => document.documentElement.scrollWidth),
      ).toBe(page.viewportSize()!.width);
    },
  );
}

test("Conflicting BridgeBack reasoning uses the fresh scenario and a locked textarea", async ({
  page,
}) => {
  const question =
    "Which signed velocity is your final answer? Include units and explain why.";
  const scenario =
    "A trolley has position x=t² metres. At 6 seconds find its signed velocity and explain.";
  const commands: string[] = [];
  await page.route("**/api/lesson", (route) => {
    if (route.request().method() === "POST") {
      const body = route.request().postDataJSON();
      commands.push(body.command.action);
    }
    return route.fulfill({
      json: {
        stage: "bridgeback",
        id: "local",
        assessment: {
          id: "local",
          language: "en",
          title: "Mathematics",
          page: 1,
          state: "CLARIFICATION_PENDING",
          applicationLocked: true,
          termLocked: true,
          clarification: "pending",
          question,
          clarificationContext: { axis: "application", scenario },
        },
      },
    });
  });
  await page.goto("/learn/lesson");
  await expect(page.locator("#scenario")).toContainText(scenario);
  await expect(page.locator(".prompt")).toHaveText(question);
  await expect(page.locator("main")).not.toContainText(
    /3 seconds|derivative|12 m\/s|2t|SourceTrace/,
  );
  const field = page.locator("textarea");
  await field.fill("My final explanation");
  await page.getByText("Review answer").click();
  await expect(field).toHaveAttribute("readonly", "");
  await page.getByText("Confirm and lock").click();
  await expect.poll(() => commands).toEqual(["clarification"]);
});
