// Phase 5D.1B isolated Chromium mock journeys for Physics (Ohm's law).
// Usage: node scripts/physics_browser_journey.mjs en-voltage | hi-current | hinglish-resistance
import { mkdirSync, writeFileSync } from "node:fs";
import { resolve } from "node:path";
import { createRequire } from "node:module";

const require = createRequire(resolve(process.cwd(), "apps/web/package.json"));
const { chromium } = require("@playwright/test");

const MODE = process.argv[2];
if (!["en-voltage", "hi-current", "hinglish-resistance"].includes(MODE)) {
  console.error("Usage: node scripts/physics_browser_journey.mjs en-voltage|hi-current|hinglish-resistance");
  process.exit(2);
}

const BASE = process.env.PLAYWRIGHT_BASE_URL || "http://127.0.0.1:13000";
const API = process.env.API_BASE_URL || "http://127.0.0.1:18001";
const GW = process.env.BRIDGE_GATEWAY_TOKEN || "qa-ephemeral-token-0123456789abcdef";
const QA_DIR = resolve(process.cwd(), ".runtime/qa");
mkdirSync(QA_DIR, { recursive: true });

async function latestScenario() {
  const res = await fetch(`${API}/_qa/latest-scenario`, { headers: { "x-bridge-gateway": GW } });
  return res.json();
}

function answerForCircuit(scen, lang, correct = true) {
  const { voltage_v: v, resistance_ohm: r, current_a: i, unknown } = scen;
  const unit = unknown === "current" ? "A" : unknown === "voltage" ? "V" : "Ω";
  const rightVal = unknown === "current" ? v / r : unknown === "voltage" ? v : r;
  const wrongVal = v * r;
  const val = correct ? rightVal : wrongVal;
  if (lang === "hi") {
    return correct
      ? `स्थिर तापमान पर सूत्र से सही मान ${val} ${unit} है।`
      : `गलती से गुणा करने पर ${val} ${unit} आता है।`;
  }
  if (lang === "hinglish") {
    return correct
      ? `Constant temperature par formula se value ${val} ${unit} hai.`
      : `Multiply karne se galat value ${val} ${unit} aati hai.`;
  }
  return correct
    ? `At constant temperature, Ohm's law gives ${val} ${unit}.`
    : `Multiplying gives ${val} ${unit}.`;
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
  const summary = { mode: MODE, steps: {} };
  try {
    // Select exact circuit pool index for deterministic voltage/current/resistance unknown coverage
    await fetch(`${API}/_qa/set-circuit-index?index=${CONFIG.circuitIndex}`, {
      method: "POST",
      headers: { "x-bridge-gateway": GW },
    });
    await page.goto(`${BASE}/learn`, { waitUntil: "networkidle" });
    await page.getByText("Physics", { exact: true }).click();
    await page.getByText(CONFIG.langLabel, { exact: true }).click();
    await page.getByRole("button", { name: "Check material" }).click();
    await page.locator(".success").waitFor({ timeout: 10000 });
    await page.getByRole("button", { name: "Generate BridgeCheck" }).click();
    await page.locator("#question").waitFor({ timeout: 30000 });

    const baseInfo = await latestScenario();
    summary.steps.baselineScenario = baseInfo.scenario;
    summary.steps.baselinePrompt = (await page.locator("#question").innerText()).trim();
    if (baseInfo.scenario.unknown !== CONFIG.expectedUnknown) {
      throw new Error(`Expected unknown=${CONFIG.expectedUnknown}, got ${baseInfo.scenario.unknown}`);
    }

    await lockAnswer(page, answerForCircuit(baseInfo.scenario, CONFIG.lang, CONFIG.baseConceptCorrect));
    await page.getByRole("button", { name: /Show English question|अंग्रेज़ी प्रश्न देखें|English sawaal dekhein/ }).click();
    await page.locator("#question").waitFor({ timeout: 10000 });
    await lockAnswer(page, CONFIG.baseTerm);
    await page.getByRole("button", { name: /Evaluate responses|उत्तर जाँचें और परिणाम देखें|Answers evaluate karein/ }).click();
    await page.locator(".finding").waitFor({ timeout: 30000 });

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
      await page.getByRole("button", { name: startLessonRe }).first().click();
      await page.waitForTimeout(500);
      await page.screenshot({ path: resolve(QA_DIR, `physics-${MODE}-lesson.png`), fullPage: true });
      await page.getByRole("button", { name: finishBtnRe }).click();
    } else {
      await page.getByRole("radio", { name: /PersonaClass \+ TermBridge/i }).check();
      await page.getByRole("radio", { name: /Steps|चरण|Step-by-step/i }).first().check();
      await page.getByRole("button", { name: /Save my choice|विकल्प सहेजें|Choice save karein/ }).click();
      await page.getByRole("link", { name: /Open workspace|पाठ खोलें|Lesson kholein/ }).click();
      await page.waitForURL(/\/learn\/lesson/, { timeout: 15000 });
      await page.getByRole("button", { name: startLessonRe }).first().click();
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
    await page.locator("#question").waitFor({ timeout: 30000 });
    const bbInfo = await latestScenario();
    summary.steps.bridgebackScenario = bbInfo.scenario;
    await lockAnswer(page, answerForCircuit(bbInfo.scenario, CONFIG.lang, true));
    await page.getByRole("button", { name: /Show English question|अंग्रेज़ी प्रश्न देखें|English sawaal dekhein/ }).click();
    await page.locator("#question").waitFor({ timeout: 10000 });
    await lockAnswer(page, CONFIG.bbTerm);
    await page.getByRole("button", { name: /Evaluate responses|उत्तर जाँचें और परिणाम देखें|Answers evaluate karein/ }).click();
    await page.locator("a[href='/learn/insights']").waitFor({ timeout: 30000 });

    // Insights + dedicated 3-page BridgeReport PDF
    await page.locator("a[href='/learn/insights']").click();
    await page.waitForURL(/\/learn\/insights/, { timeout: 15000 });
    await page.locator(".insights-page").waitFor({ timeout: 15000 });
    const insData = await (await page.request.get(`${BASE}/api/insights`)).json();
    summary.steps.insightsState = insData.state;
    summary.steps.comparison = insData.comparison;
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

    summary.status = "PASS";
  } catch (err) {
    summary.status = "FAIL";
    summary.error = err.message;
    await page.screenshot({ path: resolve(QA_DIR, `physics-${MODE}-error.png`), fullPage: true }).catch(() => {});
  } finally {
    writeFileSync(resolve(QA_DIR, `physics-${MODE}-summary.json`), JSON.stringify(summary, null, 2), "utf8");
    console.log(JSON.stringify(summary, null, 2));
    await browser.close();
  }
  process.exit(summary.status === "PASS" ? 0 : 1);
}

run();
