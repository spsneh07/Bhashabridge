// Local Chromium QA. Defaults to mock. See docs/BOUNDED_LIVE_QA.md.
// Usage: node scripts/physics_browser_journey.mjs en-voltage | hi-current | hinglish-resistance
import { createCheck, safeFailure } from "./create_check.mjs";
import { writeFileSync } from "node:fs";
import { resolve } from "node:path";
import { createRequire } from "node:module";

const require = createRequire(resolve(process.cwd(), "apps/web/package.json"));
const { chromium } = require("@playwright/test");

const MODE = process.argv[2];
if (!["en-voltage", "hi-current", "hinglish-resistance"].includes(MODE)) {
  console.error("Usage: node scripts/physics_browser_journey.mjs en-voltage|hi-current|hinglish-resistance");
  process.exit(2);
}

import { API, GW, QA_DIR, BASE, latestScenario, live, complete, clickAndWaitEval, CLARIFICATION_RE } from "./qa_browser.mjs";

function formatNum(n) {
  return Number.isInteger(n) ? String(n) : String(Number(n.toFixed(4)));
}

function answerForCircuit(scen, lang, correct = true) {
  const { voltage_v: v, resistance_ohm: r, current_a: i, unknown } = scen;
  const iVal = i ?? v / r;
  const unit = unknown === "current" ? "A" : unknown === "voltage" ? "V" : "Ω";
  const rightVal = unknown === "current" ? v / r : unknown === "voltage" ? v : r;
  const wrongVal = v * r;
  if (!correct) {
    const bad = formatNum(wrongVal);
    if (lang === "hi") return `गलती से गुणा करने पर ${v} × ${r} = ${bad} ${unit} आता है।`;
    if (lang === "hinglish") return `Multiply karne se galat value ${v} × ${r} = ${bad} ${unit} aati hai.`;
    return `Multiplying gives ${v} × ${r} = ${bad} ${unit}.`;
  }
  const res = formatNum(rightVal);
  const signed = unknown === "resistance" || rightVal <= 0 ? res : `+${res}`;
  const eq =
    unknown === "current"
      ? `I = V / R = ${formatNum(v)} V / ${formatNum(r)} Ω = ${signed} A`
      : unknown === "voltage"
        ? `V = I × R = ${formatNum(iVal)} A × ${formatNum(r)} Ω = ${signed} V`
        : `R = V / I = ${formatNum(v)} V / ${formatNum(iVal)} A = ${res} Ω`;
  if (lang === "hi") {
    const why =
      unknown === "resistance"
        ? "ओमीय प्रतिरोधक का प्रतिरोध हमेशा धनात्मक होता है"
        : "समानुपाती संबंध और दी गई दिशा/ध्रुवता को धनात्मक मानकर";
    return `स्थिर तापमान पर वोल्टता और धारा समानुपाती होती हैं; ${why}, ओम के नियम से ${eq} है।`;
  }
  if (lang === "hinglish") {
    const why =
      unknown === "resistance"
        ? "ohmic resistor ka resistance hamesha positive hota hai"
        : "di gayi direction/polarity reference ko positive maan kar";
    return `Constant temperature par voltage aur current directly proportional hote hain; ${why}, Ohm's law se ${eq} hai.`;
  }
  const why =
    unknown === "resistance"
      ? "resistance of an ohmic resistor is always positive"
      : "using the stated reference polarity/direction as positive";
  return `At constant temperature, voltage and current are directly proportional; ${why}, Ohm's law gives ${eq}.`;
}

async function lockAnswer(page, text) {
  await page.getByRole("textbox").fill(text);
  await page.getByRole("button", { name: /Review answer|उत्तर जाँचें|Answer check karein/ }).click();
  await page.getByRole("button", { name: /Confirm and lock|पुष्टि करके जमा करें|Confirm karke lock karein/ }).click();
}

const CONFIG = {
  "en-voltage": {
    langLabel: "English",
    lang: "en",
    circuitIndex: 8, // Circuit J (unknown="voltage")
    expectedUnknown: "voltage",
    baseConceptCorrect: true,
    baseTerm: "Hooke's law",
    expOutcome: "LIKELY_LANGUAGE_GAP",
    support: "term_only",
    bbTerm: "Ohm's law",
  },
  "hi-current": {
    langLabel: "हिन्दी",
    lang: "hi",
    circuitIndex: 0, // Circuit A (unknown="current")
    expectedUnknown: "current",
    baseConceptCorrect: false,
    baseTerm: "Ohm's law",
    expOutcome: "POSSIBLE_CONCEPT_GAP",
    support: "concept",
    bbTerm: "Ohm's law",
  },
  "hinglish-resistance": {
    langLabel: "Hinglish",
    lang: "hinglish",
    circuitIndex: 12, // Circuit N (unknown="resistance")
    expectedUnknown: "resistance",
    baseConceptCorrect: false,
    baseTerm: "Hooke's law",
    expOutcome: "POSSIBLE_MIXED_GAP",
    support: "both",
    bbTerm: "Ohm's law",
  },
}[MODE];

async function run() {
  const browser = await chromium.launch({ channel: "chrome", headless: true });
  const context = await browser.newContext({ viewport: { width: 1440, height: 900 } });
  const page = await context.newPage();
  page.setDefaultTimeout(105000);
  const summary = { mode: MODE, steps: {} };
  try {
    // Select exact circuit pool index for deterministic voltage/current/resistance unknown coverage
    if (!live) await fetch(`${API}/_qa/set-circuit-index?index=${CONFIG.circuitIndex}`, {
      method: "POST",
      headers: { "x-bridge-gateway": GW },
    });
    await page.goto(`${BASE}/learn`, { waitUntil: "networkidle" });
    await page.getByRole("radio", { name: /^Physics/ }).locator("..").click();
    await page.getByText(CONFIG.langLabel, { exact: true }).click();
    await page.getByRole("button", { name: "Check material" }).click();
    await page.locator(".success").waitFor({ timeout: 10000 });
    await createCheck(page);

    const baseInfo = await latestScenario();
    if (baseInfo.scenario.unknown !== CONFIG.expectedUnknown) {
      throw new Error(`Expected unknown=${CONFIG.expectedUnknown}, got ${baseInfo.scenario.unknown}`);
    }

    await lockAnswer(page, answerForCircuit(baseInfo.scenario, CONFIG.lang, CONFIG.baseConceptCorrect));
    await page.getByRole("button", { name: /Show English question|अंग्रेज़ी प्रश्न देखें|English sawaal dekhein/ }).click();
    await page.locator("#question").waitFor({ timeout: 10000 });
    await lockAnswer(page, CONFIG.baseTerm);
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
    };
    await page.screenshot({ path: resolve(QA_DIR, `physics-${MODE}-diagnosis.png`), fullPage: true });
    if (baseCheck.diagnosis?.outcome !== CONFIG.expOutcome) {
      throw new Error(`Expected ${CONFIG.expOutcome}, got ${JSON.stringify(summary.steps.baselineDiagnosis)}`);
    }

    const finishBtnRe = /Mark activity complete|Activity complete karein|गतिविधि पूरी|अभ्यास पूरा/i;
    const startLessonRe = /^(?:Begin|Start|शुरू करें|Shuru karein)\s*·/i;
    if (CONFIG.support === "term_only") {
      await page.getByRole("radio", { name: /^(?:Suggested|सुझाव|Suggestion)?\s*TermBridge\b/i }).check();
      await page.getByRole("button", { name: /Save my choice|विकल्प सहेजें|Choice save karein/ }).click();
      await page.getByRole("link", { name: /Open workspace|पाठ खोलें|Lesson kholein/ }).click();
      await page.waitForURL(/\/learn\/lesson/, { timeout: 15000 });
      await page.getByRole("button", { name: startLessonRe }).first().click();
      await page.waitForTimeout(500);
      await page.screenshot({ path: resolve(QA_DIR, `physics-${MODE}-lesson.png`), fullPage: true });
      await page.getByRole("button", { name: finishBtnRe }).click();
    } else if (CONFIG.support === "concept") {
      await page.getByRole("radio", { name: /^(?:Suggested|सुझाव|Suggestion)?\s*PersonaClass\b/i }).first().check();
      await page.getByRole("radio", { name: /Labelled diagram|नामांकित चित्र|लेबल वाला|Diagram/i }).first().check();
      await page.getByRole("button", { name: /Save my choice|विकल्प सहेजें|Choice save karein/ }).click();
      await page.getByRole("link", { name: /Open workspace|पाठ खोलें|Lesson kholein/ }).click();
      await page.waitForURL(/\/learn\/lesson/, { timeout: 15000 });
      await clickAndWaitEval(
        page,
        () => page.getByRole("button", { name: startLessonRe }).first().click(),
        "/api/lesson",
        () => page.getByRole("button", { name: finishBtnRe }),
      );
      await page.waitForTimeout(500);
      await page.screenshot({ path: resolve(QA_DIR, `physics-${MODE}-lesson.png`), fullPage: true });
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
      await page.waitForTimeout(500);
      await page.screenshot({ path: resolve(QA_DIR, `physics-${MODE}-lesson.png`), fullPage: true });
      await page.getByRole("button", { name: finishBtnRe }).click();
      await page.getByRole("button", { name: /TermBridge/i }).first().click();
      await page.waitForTimeout(500);
      await page.getByRole("button", { name: finishBtnRe }).click();
    }

    // BridgeBack
    await page.getByRole("button", { name: /Ready for BridgeBack|BridgeBack के लिए तैयार|BridgeBack ke liye ready/i }).click();
    await page.getByRole("button", { name: /Start BridgeBack|BridgeBack शुरू करें|BridgeBack shuru karein/i }).click();
    await page.locator("#question").waitFor({ timeout: 105000 });
    const bbInfo = await latestScenario();
    await lockAnswer(page, answerForCircuit(bbInfo.scenario, CONFIG.lang, true));
    await page.getByRole("button", { name: /Show English question|अंग्रेज़ी प्रश्न देखें|English sawaal dekhein/ }).click();
    await page.locator("#question").waitFor({ timeout: 10000 });
    await lockAnswer(page, CONFIG.bbTerm);
    await clickAndWaitEval(
      page,
      () => page.getByRole("button", { name: /Evaluate responses|उत्तर जाँचें और परिणाम देखें|Answers evaluate karein/ }).click(),
      "/api/lesson",
      "a[href='/learn/insights']",
      105000,
      () => page.getByRole("heading", { name: CLARIFICATION_RE }),
    );

    // Insights + dedicated 3-page BridgeReport PDF
    await page.locator("a[href='/learn/insights']").click();
    await page.waitForURL(/\/learn\/insights/, { timeout: 15000 });
    await page.locator(".insights-page").waitFor({ timeout: 15000 });
    const insData = await (await page.request.get(`${BASE}/api/insights`)).json();
    summary.steps.insightsState = insData.state;
    summary.steps.comparison = insData.comparison
      ? {
          concept: insData.comparison.concept,
          terminology: insData.comparison.terminology,
          pattern: insData.comparison.pattern,
          misconception: insData.comparison.misconception,
        }
      : null;
    await page.screenshot({ path: resolve(QA_DIR, `physics-${MODE}-insights.png`), fullPage: true });

    await page.evaluate(() => {
      window.__qaPrintCalls = 0;
      window.__qaOrigPrint = window.print;
      window.print = () => { window.__qaPrintCalls += 1; };
    });
    await page.getByRole("button", { name: /Export PDF|PDF निर्यात करें|PDF export karein/i }).click();
    await page.getByRole("button", { name: /Continue to Save as PDF|PDF सहेजने के लिए आगे बढ़ें|PDF save karne ke liye aage badhein/i }).click();
    await page.locator(".bridge-report-root .br-print-shell").waitFor({ state: "attached", timeout: 15000 });
    await page.waitForFunction(() => window.__qaPrintCalls === 1, { timeout: 10000 });
    await page.evaluate(() => document.fonts.ready);
    await page.emulateMedia({ media: "print" });
    await page.pdf({
      path: resolve(QA_DIR, `physics-${MODE}-report.pdf`),
      format: "A4",
      printBackground: true,
      preferCSSPageSize: true,
    });
    await page.emulateMedia({ media: "screen" });
    await page.evaluate(() => {
      window.dispatchEvent(new Event("afterprint"));
      if (window.__qaOrigPrint) window.print = window.__qaOrigPrint;
    });

    await complete(summary, baseCheck.diagnosis, insData);
  } catch (err) {
    summary.status = "FAIL";
    summary.error = safeFailure(err);
    await page.screenshot({ path: resolve(QA_DIR, `physics-${MODE}-error.png`), fullPage: true }).catch(() => {});
  } finally {
    writeFileSync(resolve(QA_DIR, `physics-${MODE}-summary.json`), JSON.stringify(summary, null, 2), { encoding: "utf8", flag: "wx" });
    console.log(summary.status, QA_DIR);
    await browser.close();
  }
  process.exit(["PASS", "MOCK_PASS"].includes(summary.status) ? 0 : 1);
}

run();
