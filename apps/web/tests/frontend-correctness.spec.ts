import { test, expect } from "@playwright/test";
import { resolve } from "node:path";

const qa = resolve("../../.runtime/qa");
for (const [language, reason] of [
  ["en", "Explain your reasoning"],
  ["hi", "अपना तर्क समझाएँ"],
  ["hinglish", "Apni reasoning samjhaayein"],
]) {
  test("Extension " + language, async ({ page }) => {
    await page.route("**/api/lesson", (route) =>
      route.fulfill({
        json: {
          stage: "support",
          selected: "extension",
          term: "limiting_reactant",
          language,
          id: "fixture",
          title: "Chemistry",
          page: 1,
          original: "A runs out first.",
          terminology: "limiting reactant",
          cached: ["extension"],
          completed: [],
          canStart: false,
          lesson: {
            mode: "extension",
            source_id: "test",
            sources: {
              rule: "Product formation stops when a reactant runs out.",
            },
            blocks: Array.from({ length: 9 }, (_, i) => ({
              kind: "fact",
              text:
                "Scenario " +
                (i + 1) +
                ". Compare available amounts with the balanced equation before predicting the product yield.",
              refs: ["rule"],
            })),
            exercise: "What changes if you double the excess reactant? Why?",
            refs: ["rule"],
          },
        },
      }),
    );
    for (const width of [1440, 390]) {
      await page.setViewportSize({ width, height: 800 });
      await page.goto("/learn/lesson");
      await expect(page.getByLabel(reason)).toBeVisible();
      await expect(page.locator(".studio")).not.toContainText(
        "limiting_reactant",
      );
      await page.evaluate(async () => {
        await document.fonts.ready;
        window.scrollTo(0, window.innerWidth === 390 ? 0 : 350);
      });
      await page.screenshot({
        path: resolve(qa, "extension-" + language + "-" + width + ".png"),
        fullPage: width === 390,
      });
      // Focus mode normally hides the site header. Exercise both sticky elements together.
      await page
        .locator(".studio")
        .evaluate((el) => el.classList.remove("focusMode"));
      await expect(page.locator("body > header")).toBeVisible();
      const aside = page.locator(".studio aside");
      if (width === 1440) {
        await expect(aside).toHaveCSS("position", "sticky");
        expect(await page.evaluate(() => window.scrollY)).toBeGreaterThan(0);
        expect(
          await aside.evaluate(
            (el) =>
              el.getBoundingClientRect().top -
              document.querySelector("body > header")!.getBoundingClientRect()
                .bottom,
          ),
        ).toBeGreaterThanOrEqual(0);
      } else {
        await expect(aside).toHaveCSS("position", "static");
        expect(
          await aside.evaluate(
            (el) =>
              el.getBoundingClientRect().top >=
              document.querySelector("body > header")!.getBoundingClientRect()
                .bottom,
          ),
        ).toBe(true);
        expect(
          await page.evaluate(() => document.documentElement.scrollWidth),
        ).toBeLessThanOrEqual(width);
      }
      await page.screenshot({
        path: resolve(
          qa,
          "extension-" + language + "-" + width + "-header.png",
        ),
        fullPage: width === 390,
      });
    }
  });
  for (const topic of [
    "osmosis",
    "derivative",
    "ohms_law",
    "limiting_reactant",
  ]) {
    test("A4 " + topic + " " + language, async ({ page }) => {
      const response = await page.request.get("/api/offline-demo", {
        params: { topic, lang: language },
      });
      expect(response.ok()).toBeTruthy();
      const demo = await response.json();
      await page.addInitScript(() => {
        window.print = () => {};
      });
      await page.route("**/api/offline-demo*", (route) =>
        route.fulfill({ json: demo }),
      );
      for (const long of topic === "limiting_reactant"
        ? [false, true]
        : [false]) {
        if (long)
          demo.insights.baseline.applicationEvidence.clarification =
            "START " +
            "The reactant consumed first limits the yield. ".repeat(14) +
            "END";
        await page.goto("/offline-demo");
        await page
          .getByRole("button", { name: /Learning Insights|सीखने की जानकारी/ })
          .click();
        await page.getByRole("button", { name: /PDF/ }).click();
        await page.locator(".br-dialog-actions button").first().click();
        await page.waitForSelector("body.bridge-report-printing");
        await page.emulateMedia({ media: "print" });
        const report = page.locator(".bridge-report");
        await expect(report).not.toContainText(/ohms_law|limiting_reactant/);
        for (const attempt of [
          demo.insights.baseline,
          demo.insights.reassessment,
        ]) {
          for (const evidence of [
            attempt.applicationEvidence,
            attempt.terminologyEvidence,
          ]) {
            for (const text of [
              evidence.response,
              evidence.reasoning,
              evidence.clarification,
              evidence.excerpt,
              evidence.source,
            ]) {
              if (text) await expect(report).toContainText(text);
            }
          }
        }
        const name = topic + "-" + language + (long ? "-long" : "");
        const pdf = await page.pdf({
          path: resolve(qa, name + ".pdf"),
          preferCSSPageSize: true,
          printBackground: true,
        });
        expect(pdf.toString("latin1").match(/\/Type\s*\/Page\b/g)).toHaveLength(
          3,
        );
        await page.emulateMedia({ media: "screen" });
      }
    });
  }
}
