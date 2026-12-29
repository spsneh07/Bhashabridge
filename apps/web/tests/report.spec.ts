import { existsSync, mkdirSync } from "node:fs";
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

async function stubPrint(page: Page) {
  await page.addInitScript(() => {
    const state = { printCalls: 0, fontsReadyAwaited: false };
    (window as unknown as { __bbPrintState: typeof state }).__bbPrintState = state;
    const origReady = document.fonts?.ready;
    if (origReady) {
      origReady.then(() => {
        state.fontsReadyAwaited = true;
      });
    } else {
      state.fontsReadyAwaited = true;
    }
    window.print = () => {
      state.printCalls += 1;
    };
  });
}

test("Export PDF button is hidden for incomplete insights states", async ({ page }) => {
  for (const state of ["baseline", "support", "bridgeback", "unavailable"] as const) {
    await mockInsights(page, { state, language: "en" });
    await page.goto("/learn/insights");
    await expect(page.getByRole("heading", { level: 1 })).toBeVisible();
    await expect(page.getByRole("button", { name: /Export PDF/i })).toHaveCount(0);
  }
});

test("English complete BridgeReport: privacy gate, font wait, deduplicated SourceTrace, no sourceId, 3-page A4 PDF", async ({
  page,
}) => {
  const data = fixture("complete");
  const apiCalls: string[] = [];
  page.on("request", (req) => {
    if (req.url().includes("/api/")) {
      apiCalls.push(`${req.method()} ${new URL(req.url()).pathname}`);
    }
  });
  await stubPrint(page);
  await mockInsights(page, data);
  await page.goto("/learn/insights");
  await expect(page.getByRole("heading", { name: "Learning Insights" })).toBeVisible();

  await page.getByRole("button", { name: "Export PDF" }).click();
  const dialog = page.getByRole("dialog");
  await expect(dialog).toBeVisible();
  await expect(dialog).toContainText("outside BhashaBridge session expiry and deletion controls");
  await expect(dialog).toContainText("Save as PDF");

  await dialog.getByRole("button", { name: "Continue to Save as PDF" }).click();
  await expect
    .poll(() =>
      page.evaluate(() => (window as unknown as { __bbPrintState: { printCalls: number } }).__bbPrintState.printCalls),
    )
    .toBe(1);

  const printState = await page.evaluate(() => {
    const s = (window as unknown as { __bbPrintState: { printCalls: number; fontsReadyAwaited: boolean } }).__bbPrintState;
    return {
      ...s,
      bodyClass: document.body.classList.contains("bridge-report-printing"),
      sections: document.querySelectorAll(".bridge-report [data-report-section]").length,
      sourceCards: document.querySelectorAll(".bridge-report .br-source-card").length,
      text: document.querySelector(".bridge-report")?.textContent ?? "",
    };
  });

  expect(printState.fontsReadyAwaited).toBe(true);
  expect(printState.bodyClass).toBe(true);
  expect(printState.sections).toBe(3);
  expect(printState.sourceCards).toBe(1);
  expect(printState.text).not.toContain(data.sourceId);
  expect(printState.text).not.toContain("OFFLINE SYNTHETIC DEMO");
  expect(printState.text).not.toContain("Designed for 3 A4 pages");
  expect(printState.text).toContain("Possible mixed gap");
  expect(printState.text).toContain("Understanding demonstrated");
  expect(await page.locator(".bridge-report [data-evidence-status='incorrect']").count()).toBe(2);
  expect(await page.locator(".bridge-report [data-evidence-status='correct']").count()).toBe(2);
  expect(apiCalls).toEqual(["GET /api/insights"]);

  await page.emulateMedia({ media: "print" });
  const pdfPath = resolve(QA_DIR, "bridge-report-en.pdf");
  await page.pdf({
    path: pdfPath,
    format: "A4",
    printBackground: true,
    preferCSSPageSize: true,
  });
  expect(existsSync(pdfPath)).toBe(true);
  await page.screenshot({ path: resolve(QA_DIR, "bridge-report-en-print.png"), fullPage: true });
});

test("Hindi BridgeReport: Devanagari shaping, null = आकलन नहीं हुआ, and A4 PDF export", async ({
  page,
}) => {
  const data = fixture("inconclusive");
  data.language = "hi";
  data.baseline.applicationEvidence = {
    status: "correct",
    response: "पानी A से B की ओर जाएगा क्योंकि B में शक्कर की सांद्रता अधिक है।",
    clarification: "स्पष्टीकरण: अर्धपारगम्य झिल्ली केवल पानी को गुजरने देती है।",
    excerpt: "पानी A से B की ओर जाएगा",
    reasoning: "B में शक्कर की सांद्रता अधिक है।",
    source: data.baseline.applicationEvidence?.source ?? null,
  };
  data.reassessment.applicationEvidence = {
    status: "ambiguous",
    response: "अस्पष्ट उत्तर — मुझे पूरा सिद्धांत स्पष्ट नहीं है।",
    clarification: null,
    excerpt: "अस्पष्ट उत्तर",
    reasoning: null,
    source: data.reassessment.applicationEvidence?.source ?? null,
  };

  await stubPrint(page);
  await mockInsights(page, data);
  await page.goto("/learn/insights");

  await page.getByRole("button", { name: "PDF निर्यात करें" }).click();
  const dialog = page.getByRole("dialog");
  await expect(dialog).toBeVisible();
  await expect(dialog).toContainText("सत्र-समाप्ति और हटाने के नियंत्रण से बाहर");
  await expect(dialog).toContainText("Save as PDF");

  await dialog.getByRole("button", { name: "PDF सहेजने के लिए आगे बढ़ें" }).click();
  await expect
    .poll(() =>
      page.evaluate(() => (window as unknown as { __bbPrintState: { printCalls: number } }).__bbPrintState.printCalls),
    )
    .toBe(1);

  const nullBadgeText = await page.locator(".bridge-report [data-testid='br-score-null']").first().textContent();
  expect(nullBadgeText).toBe("आकलन नहीं हुआ");
  const hiReportText = (await page.locator(".bridge-report").textContent()) ?? "";
  expect(hiReportText).not.toContain(data.sourceId);
  expect(hiReportText).not.toContain("3 A4 पृष्ठों के लिए डिज़ाइन किया गया");
  expect(hiReportText).toContain("अनिर्णायक");
  expect(await page.locator(".bridge-report [data-evidence-status='ambiguous']").count()).toBe(1);

  await page.emulateMedia({ media: "print" });
  const pdfPath = resolve(QA_DIR, "bridge-report-hi.pdf");
  await page.pdf({
    path: pdfPath,
    format: "A4",
    printBackground: true,
    preferCSSPageSize: true,
  });
  expect(existsSync(pdfPath)).toBe(true);
  await page.screenshot({ path: resolve(QA_DIR, "bridge-report-hi-print.png"), fullPage: true });
});

test("Hinglish BridgeReport: localized UI, privacy dialog, and A4 PDF export", async ({ page }) => {
  const data = fixture("partial");
  data.language = "hinglish";
  await stubPrint(page);
  await mockInsights(page, data);
  await page.goto("/learn/insights");

  await page.getByRole("button", { name: "PDF export karein" }).click();
  const dialog = page.getByRole("dialog");
  await expect(dialog).toBeVisible();
  await expect(dialog).toContainText("session expiry aur delete controls se bahar");
  await expect(dialog).toContainText("Save as PDF");

  await dialog.getByRole("button", { name: "PDF save karne ke liye aage badhein" }).click();
  await expect
    .poll(() =>
      page.evaluate(() => (window as unknown as { __bbPrintState: { printCalls: number } }).__bbPrintState.printCalls),
    )
    .toBe(1);

  expect(await page.locator(".bridge-report [data-evidence-status='partial']").count()).toBe(1);
  expect((await page.locator(".bridge-report").textContent()) ?? "").not.toContain(
    "3 A4 pages ke liye designed",
  );

  await page.emulateMedia({ media: "print" });
  const pdfPath = resolve(QA_DIR, "bridge-report-hinglish.pdf");
  await page.pdf({
    path: pdfPath,
    format: "A4",
    printBackground: true,
    preferCSSPageSize: true,
  });
  expect(existsSync(pdfPath)).toBe(true);
  await page.screenshot({
    path: resolve(QA_DIR, "bridge-report-hinglish-print.png"),
    fullPage: true,
  });
});

test("Offline demo BridgeReport preserves synthetic banner and zero live calls", async ({ page }) => {
  const apiCalls: string[] = [];
  page.on("request", (req) => {
    if (req.url().includes("/api/")) {
      apiCalls.push(`${req.method()} ${new URL(req.url()).pathname}`);
    }
  });

  await stubPrint(page);
  await page.goto("/offline-demo");
  await page.getByRole("button", { name: /Learning Insights/ }).click();
  await expect(page.locator("h1:not(.sr-only)", { hasText: "Learning Insights" })).toBeVisible();

  await page.getByRole("button", { name: "Export PDF" }).click();
  const dialog = page.getByRole("dialog");
  await expect(dialog).toContainText("OFFLINE SYNTHETIC DEMO — NOT A LIVE RESULT");
  await dialog.getByRole("button", { name: "Continue to Save as PDF" }).click();

  await expect
    .poll(() =>
      page.evaluate(() => (window as unknown as { __bbPrintState: { printCalls: number } }).__bbPrintState.printCalls),
    )
    .toBe(1);

  expect(await page.locator(".bridge-report .br-synthetic-banner").textContent()).toContain(
    "OFFLINE SYNTHETIC DEMO — NOT A LIVE RESULT",
  );
  expect(apiCalls).toEqual(["GET /api/offline-demo"]);

  await page.emulateMedia({ media: "print" });
  const pdfPath = resolve(QA_DIR, "bridge-report-offline-demo.pdf");
  await page.pdf({
    path: pdfPath,
    format: "A4",
    printBackground: true,
    preferCSSPageSize: true,
  });
  expect(existsSync(pdfPath)).toBe(true);
});

test("Historical Chemistry report keeps the entire SourceTrace on page two", async ({ page }) => {
  const { insights: data } = await (await page.request.get("/api/offline-demo?topic=limiting_reactant&lang=en")).json();
  // Preserve the original line breaks that pushed the final two lines onto another sheet.
  const source = `Limiting reactant and stoichiometry
In a balanced chemical equation, stoichiometric coefficients show the mole ratio
in which reactants combine. To find the limiting reactant when two reactants
are given in moles (mol), divide each reactant's available moles by its
stoichiometric coefficient: moles / coefficient. The reactant with the smaller
ratio runs out first and is called the limiting reactant; it determines the
maximum amount of product formed. The other reactant is the excess reactant.
If both ratios are exactly equal, neither reactant is in excess and both are
consumed completely (an exact stoichiometric tie).
For example, in 2H2 + O2 → 2H2O, with 3 mol H2 and 2 mol O2, H2 gives
3 / 2 = 1.5 and O2 gives 2 / 1 = 2, so H2 is the limiting reactant even though
more moles of H2 are present. Comparing raw mole counts without dividing by
coefficients gives an incorrect answer. Mass in grams cannot be compared
directly as moles without molar mass.`;
  for (const [attempt, ratios, winner, term] of [
    [data.baseline, "3/2 = 1.5 and O2 = 2/1 = 2", "H2", "catalyst"],
    [data.reassessment, "5/2 = 2.5 and O2 = 2/1 = 2", "O2", "limiting reactant"],
  ]) {
    const reasoning = "Dividing moles by coefficient gives H2 = " + ratios + "; " + winner + " has the smaller ratio";
    const excerpt = winner + " is limiting";
    Object.assign(attempt.applicationEvidence, { source, reasoning, excerpt, response: reasoning + " so " + excerpt + "." });
    Object.assign(attempt.terminologyEvidence, { source, response: term, excerpt: term, reasoning: null });
  }
  await stubPrint(page);
  await mockInsights(page, data);
  await page.goto("/learn/insights");
  await page.getByRole("button", { name: "Export PDF" }).click();
  await page.getByRole("button", { name: "Continue to Save as PDF" }).click();
  await page.waitForSelector("body.bridge-report-printing");
  await page.emulateMedia({ media: "print" });
  await expect(page.locator(".br-source-card blockquote")).toHaveText(source);
  const pdf = await page.pdf({ path: resolve(QA_DIR, "historical-chemistry.pdf"), preferCSSPageSize: true, printBackground: true });
  expect(pdf.toString("latin1").match(/\/Type\s*\/Page\b/g)).toHaveLength(3);
});
