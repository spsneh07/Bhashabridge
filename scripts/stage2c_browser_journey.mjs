// Local Chromium QA. Defaults to mock. See docs/BOUNDED_LIVE_QA.md.
// Usage: node scripts/stage2c_browser_journey.mjs bio-hi | math-hinglish
import { createCheck, safeFailure } from "./create_check.mjs";
import { writeFileSync } from "node:fs";
import { resolve } from "node:path";
import { createRequire } from "node:module";

const require = createRequire(resolve(process.cwd(), "apps/web/package.json"));
const { chromium } = require("@playwright/test");

const MODE = process.argv[2];
if (!["bio-hi", "math-hinglish"].includes(MODE)) {
  console.error("Usage: node scripts/stage2c_browser_journey.mjs bio-hi|math-hinglish");
  process.exit(2);
}

import { QA_DIR, BASE, latestScenario, httpCount, live, complete, clickAndWaitEval, CLARIFICATION_RE } from "./qa_browser.mjs";

function deriveBioHiFromScenario(scenario) {
  const entries = Object.entries(scenario.concentrations).sort((a, b) => a[1] - b[1]);
  const [lowLabel, lowPct] = entries[0];
  const [highLabel, highPct] = entries[1];
  const dLow = lowLabel.replace(/_/g, " ");
  const dHigh = highLabel.replace(/_/g, " ");
  return `पानी ${dLow} (${lowPct}%) से ${dHigh} (${highPct}%) की ओर जाएगा क्योंकि समान दबाव पर केवल पानी अधिक चीनी की सांद्रता की ओर जाता है।`;
}

function deriveMotionFromScenario(scenario) {
  const { a, b, c, seconds: t } = scenario;
  const pos = a * t * t + b * t + c;
  const vel = 2 * a * t + b;
  const deriv = `${2 * a}t${b === 0 ? "" : b > 0 ? ` + ${b}` : ` - ${Math.abs(b)}`}`;
  return { a, b, c, t, pos, vel, deriv };
}

async function lockAnswer(page, text) {
  const box = page.getByRole("textbox");
  await box.fill(text);
  await page.getByRole("button", { name: /Review answer|उत्तर जाँचें|Answer check karein/ }).click();
  await page.getByRole("button", { name: /Confirm and lock|पुष्टि करके जमा करें|Confirm karke lock karein/ }).click();
}

async function run() {
  const browser = await chromium.launch({ channel: "chrome", headless: true });
  const context = await browser.newContext({ viewport: { width: 1440, height: 900 } });
  const page = await context.newPage();
  page.setDefaultTimeout(105000);
  const summary = { mode: MODE, steps: {} };
  const isBio = MODE === "bio-hi";

  try {
    // 1. Setup
    await page.goto(`${BASE}/learn`, { waitUntil: "networkidle" });
    await page.getByText(isBio ? "Biology" : "Mathematics", { exact: true }).click();
    await page.getByText(isBio ? "हिन्दी" : "Hinglish", { exact: true }).click();
    await page.getByRole("button", { name: "Check material" }).click();
    await page.locator(".success").waitFor({ timeout: 10000 });
    await createCheck(page);

    const baselinePrompt = (await page.locator("#question").innerText()).trim();
    summary.steps.httpAfterBaselineGen = (await httpCount()).count;

    // 2. Baseline answers (derived from authoritative typed scenario, never fragile prose regex)
    const baseInfo = await latestScenario();
    if (!baseInfo.available || !baseInfo.scenario) {
      throw new Error("Authoritative baseline scenario unavailable from /_qa/latest-scenario");
    }
    const baseAppAnswer = isBio
      ? deriveBioHiFromScenario(baseInfo.scenario)
      : (() => {
          const m = deriveMotionFromScenario(baseInfo.scenario);
          return `Position hi velocity hai isliye ${m.t} s par speed ${m.pos} m/s hai.`;
        })();
    const baseTermAnswer = isBio ? "evaporation" : "integral";

    await lockAnswer(page, baseAppAnswer);
    await page.getByRole("button", { name: /Show English question|अंग्रेज़ी प्रश्न देखें|English sawaal dekhein/ }).click();
    await page.locator("#question").waitFor({ timeout: 10000 });

    await lockAnswer(page, baseTermAnswer);
    await clickAndWaitEval(
      page,
      () => page.getByRole("button", { name: /Evaluate responses|उत्तर जाँचें और परिणाम देखें|Answers evaluate karein/ }).click(),
      "/api/check",
      ".finding",
      105000,
      () => page.getByRole("heading", { name: CLARIFICATION_RE }),
    );

    const baseCheck = await (await page.request.get(`${BASE}/api/check`)).json();
    summary.steps.baselineDiagnosis = {
      concept: baseCheck.diagnosis?.concept,
      terminology: baseCheck.diagnosis?.terminology,
      outcome: baseCheck.diagnosis?.outcome,
      recommended: baseCheck.diagnosis?.recommendation?.recommended,
      available: baseCheck.diagnosis?.recommendation?.available,
    };
    summary.steps.httpAfterBaselineEval = (await httpCount()).count;
    await page.screenshot({ path: resolve(QA_DIR, `stage2c-${MODE}-diagnosis.png`), fullPage: true });

    // Verify expected baseline scores/outcome before continuing!
    const expBase = isBio ? { c: 2, t: 0, o: "LIKELY_LANGUAGE_GAP" } : { c: 0, t: 0, o: "POSSIBLE_MIXED_GAP" };
    if (
      baseCheck.diagnosis?.concept !== expBase.c ||
      baseCheck.diagnosis?.terminology !== expBase.t ||
      baseCheck.diagnosis?.outcome !== expBase.o
    ) {
      throw new Error(`EARLY STOP: Unexpected baseline diagnosis: ${JSON.stringify(summary.steps.baselineDiagnosis)} expected ${JSON.stringify(expBase)}`);
    }

    if (live && isBio) {
      await complete(summary, baseCheck.diagnosis);
      return;
    }

    // 3. Support (unique selector for TermBridge vs PersonaClass + TermBridge)
    const finishBtnRe = /Mark activity complete|Activity complete karein|गतिविधि पूरी|अभ्यास पूरा/i;
    const startLessonRe = /^(?:Begin|Start|शुरू करें|Shuru karein)\s*·/i;
    const startBbRe = /Start BridgeBack|BridgeBack शुरू करें|BridgeBack shuru karein/i;
    if (isBio) {
      await page.getByRole("radio", { name: /^(?:Suggested|सुझाव|Suggestion)?\s*TermBridge\b/i }).check();
      await page.getByRole("button", { name: /Save my choice|विकल्प सहेजें|Choice save karein/ }).click();
      await page.getByRole("link", { name: /Open workspace|पाठ खोलें|Lesson kholein/ }).click();
      await page.waitForURL(/\/learn\/lesson/, { timeout: 15000 });
      await page.getByRole("button", { name: startLessonRe }).first().click();
      await page.waitForTimeout(800);
      await page.screenshot({ path: resolve(QA_DIR, `stage2c-${MODE}-intervention.png`), fullPage: true });
      await page.getByRole("button", { name: finishBtnRe }).click();
    } else {
      await page.getByRole("radio", { name: /PersonaClass \+ TermBridge/i }).check();
      await page.getByRole("radio", { name: /Steps|चरण|Step-by-step/i }).first().check();
      await page.getByRole("button", { name: /Save my choice|विकल्प सहेजें|Choice save karein/ }).click();
      await page.getByRole("link", { name: /Open workspace|पाठ खोलें|Lesson kholein/ }).click();
      await page.waitForURL(/\/learn\/lesson/, { timeout: 15000 });
      await clickAndWaitEval(
        page,
        () => page.getByRole("button", { name: startLessonRe }).first().click(),
        "/api/lesson",
        () => page.getByRole("button", { name: finishBtnRe }),
      );
      await page.waitForTimeout(800);
      await page.screenshot({ path: resolve(QA_DIR, `stage2c-${MODE}-intervention.png`), fullPage: true });
      await page.getByRole("button", { name: finishBtnRe }).click();
      await page.getByRole("button", { name: /TermBridge/i }).first().click();
      await page.waitForTimeout(800);
      await page.getByRole("button", { name: finishBtnRe }).click();
    }
    summary.steps.httpAfterSupport = (await httpCount()).count;

    // 4. BridgeBack (click "Ready for BridgeBack", then confirm "Start BridgeBack")
    const readyBbRe = /Ready for BridgeBack|BridgeBack के लिए तैयार|BridgeBack ke liye ready/i;
    await page.getByRole("button", { name: readyBbRe }).click();
    await page.getByRole("button", { name: startBbRe }).click();
    await page.locator("#question").waitFor({ timeout: 105000 });
    const bbPrompt = (await page.locator("#question").innerText()).trim();
    summary.steps.httpAfterBridgeBackGen = (await httpCount()).count;
    if (bbPrompt === baselinePrompt) {
      throw new Error("EARLY STOP: BridgeBack prompt duplicated baseline prompt");
    }

    const bbInfo = await latestScenario();
    if (!bbInfo.available || !bbInfo.scenario) {
      throw new Error("Authoritative BridgeBack scenario unavailable from /_qa/latest-scenario");
    }
    const bbAppAnswer = isBio
      ? deriveBioHiFromScenario(bbInfo.scenario)
      : (() => {
          const m = deriveMotionFromScenario(bbInfo.scenario);
          return `Derivative dx/dt = ${m.deriv} hai, ${m.t} s par velocity ${m.vel > 0 ? "+" : ""}${m.vel} m/s hogi.`;
        })();
    const bbTermAnswer = isBio ? "osmosis" : "derivative";

    await page.screenshot({ path: resolve(QA_DIR, `stage2c-${MODE}-bridgeback.png`), fullPage: true });
    await lockAnswer(page, bbAppAnswer);
    await page.getByRole("button", { name: /Show English question|अंग्रेज़ी प्रश्न देखें|English sawaal dekhein/ }).click();
    await page.locator("#question").waitFor({ timeout: 10000 });
    await lockAnswer(page, bbTermAnswer);
    await clickAndWaitEval(
      page,
      () => page.getByRole("button", { name: /Evaluate responses|उत्तर जाँचें और परिणाम देखें|Answers evaluate karein/ }).click(),
      "/api/lesson",
      "a[href='/learn/insights']",
      105000,
      () => page.getByRole("heading", { name: CLARIFICATION_RE }),
    );
    summary.steps.httpAfterBridgeBackEval = (await httpCount()).count;

    // 5. Insights + PDF
    await page.locator("a[href='/learn/insights']").click();
    await page.waitForURL(/\/learn\/insights/, { timeout: 15000 });
    await page.locator(".insights-page").waitFor({ timeout: 15000 });
    const insData = await (await page.request.get(`${BASE}/api/insights`)).json();
    const allowAttempt = (a) =>
      a
        ? {
            concept: a.concept,
            terminology: a.terminology,
            outcome: a.outcome,
          }
        : null;
    summary.steps.insights = {
      state: insData.state,
      baseline: allowAttempt(insData.baseline),
      reassessment: allowAttempt(insData.reassessment),
      comparison: insData.comparison
        ? {
            concept: insData.comparison.concept,
            terminology: insData.comparison.terminology,
            pattern: insData.comparison.pattern,
            misconception: insData.comparison.misconception,
          }
        : null,
      sourcePage: insData.sourcePage,
    };
    await page.screenshot({ path: resolve(QA_DIR, `stage2c-${MODE}-insights.png`), fullPage: true });

    // Trigger dedicated BridgeReport print-to-PDF export (not Insights page.pdf())
    await page.evaluate(() => {
      window.__qaPrintCalls = 0;
      window.__qaOrigPrint = window.print;
      window.print = () => {
        window.__qaPrintCalls += 1;
      };
    });
    await page.getByRole("button", { name: /Export PDF|PDF निर्यात करें|PDF export karein/i }).click();
    await page.getByRole("button", { name: /Continue to Save as PDF|PDF सहेजने के लिए आगे बढ़ें|PDF save karne ke liye aage badhein/i }).click();
    await page.locator(".bridge-report-root .br-print-shell").waitFor({ state: "attached", timeout: 15000 });
    await page.waitForFunction(() => window.__qaPrintCalls === 1, { timeout: 10000 });
    await page.evaluate(() => document.fonts.ready);
    await page.emulateMedia({ media: "print" });
    const reportChecks = await page.evaluate(() => {
      const root = document.querySelector(".bridge-report-root");
      const text = root ? root.innerText : "";
      return {
        hasReportRoot: Boolean(root),
        hasPrintingClass: document.body.classList.contains("bridge-report-printing"),
        printCalls: window.__qaPrintCalls,
        textLength: text.length,
      };
    });
    await page.pdf({
      path: resolve(QA_DIR, `stage2c-${MODE}-report.pdf`),
      format: "A4",
      printBackground: true,
      preferCSSPageSize: true,
    });
    await page.emulateMedia({ media: "screen" });
    const cleanedUp = await page.evaluate(() => {
      window.dispatchEvent(new Event("afterprint"));
      if (window.__qaOrigPrint) window.print = window.__qaOrigPrint;
      return !document.body.classList.contains("bridge-report-printing");
    });
    summary.steps.bridgeReport = { ...reportChecks, cleanedUp };
    if (!reportChecks.hasReportRoot || !reportChecks.hasPrintingClass || reportChecks.printCalls !== 1) {
      throw new Error(`Dedicated BridgeReport export failed: ${JSON.stringify(summary.steps.bridgeReport)}`);
    }
    await complete(summary, baseCheck.diagnosis, insData);
  } catch (err) {
    summary.status = "FAIL";
    summary.error = safeFailure(err);
    await page.screenshot({ path: resolve(QA_DIR, `stage2c-${MODE}-error.png`), fullPage: true }).catch(() => {});
  } finally {
    summary.http = await httpCount().catch(() => null);
    writeFileSync(resolve(QA_DIR, `stage2c-${MODE}-summary.json`), JSON.stringify(summary, null, 2), { encoding: "utf8", flag: "wx" });
    console.log(summary.status, QA_DIR);
    await browser.close();
  }
  process.exit(["PASS", "MOCK_PASS"].includes(summary.status) ? 0 : 1);
}

run();
