// Local Chromium QA. Defaults to mock. See docs/BOUNDED_LIVE_QA.md.
// Usage: node scripts/chemistry_browser_journey.mjs en-first | hi-second | hinglish-tie
import { createCheck, safeFailure } from "./create_check.mjs";
import { writeFileSync } from "node:fs";
import { resolve } from "node:path";
import { createRequire } from "node:module";

const require = createRequire(resolve(process.cwd(), "apps/web/package.json"));
const { chromium } = require("@playwright/test");

const MODE = process.argv[2];
if (!["en-first", "hi-second", "hinglish-tie"].includes(MODE)) {
  console.error("Usage: node scripts/chemistry_browser_journey.mjs en-first|hi-second|hinglish-tie");
  process.exit(2);
}

import { QA_DIR, BASE, latestScenario, live, complete, clickAndWaitEval, CLARIFICATION_RE } from "./qa_browser.mjs";

function fmtRatio(n) {
  return Number.isInteger(n) ? String(n) : String(Number(n.toFixed(4)));
}

function answerForReaction(scen, lang, correct = true) {
  const { reactant_a: a, reactant_b: b, coeff_a: ca, coeff_b: cb, moles_a: ma, moles_b: mb } = scen;
  const ra = ma / ca;
  const rb = mb / cb;
  const raStr = fmtRatio(ra);
  const rbStr = fmtRatio(rb);
  const isTie = Math.abs(ra - rb) < 1e-9;
  const winner = isTie ? "exact tie" : ra < rb ? a : b;
  const loser = isTie ? a : ra < rb ? b : a;
  if (lang === "hi") {
    return correct
      ? isTie
        ? `मोल / गुणांक: ${a} = ${ma}/${ca} = ${raStr} और ${b} = ${mb}/${cb} = ${rbStr}; दोनों अनुपात बराबर हैं, इसलिए यह exact tie है।`
        : `मोल / गुणांक: ${a} = ${ma}/${ca} = ${raStr} और ${b} = ${mb}/${cb} = ${rbStr}; ${winner} का अनुपात छोटा है इसलिए ${winner} सीमांत है।`
      : `${loser} के कम मोल देखकर ${loser} सीमांत है।`;
  }
  if (lang === "hinglish") {
    return correct
      ? isTie
        ? `Moles/coeff: ${a} = ${ma}/${ca} = ${raStr} aur ${b} = ${mb}/${cb} = ${rbStr}; dono ratio barabar hain isliye exact tie hai.`
        : `Moles/coeff: ${a} = ${ma}/${ca} = ${raStr} aur ${b} = ${mb}/${cb} = ${rbStr}; ${winner} ka ratio chhota hai isliye ${winner} limiting hai.`
      : `Sirf moles dekhne se ${loser} limiting hai.`;
  }
  return correct
    ? isTie
      ? `Dividing moles by coefficient gives ${a} = ${ma}/${ca} = ${raStr} and ${b} = ${mb}/${cb} = ${rbStr}; equal ratios mean an exact tie.`
      : `Dividing moles by coefficient gives ${a} = ${ma}/${ca} = ${raStr} and ${b} = ${mb}/${cb} = ${rbStr}; ${winner} has the smaller ratio so ${winner} is limiting.`
    : `Choosing fewer raw moles gives ${loser} as limiting.`;
}

async function lockAnswer(page, text) {
  await page.getByRole("textbox").fill(text);
  await page.getByRole("button", { name: /Review answer|उत्तर जाँचें|Answer check karein/ }).click();
  await page.getByRole("button", { name: /Confirm and lock|पुष्टि करके जमा करें|Confirm karke lock karein/ }).click();
}

const CONFIG = {
  "en-first": {
    langLabel: "English",
    lang: "en",
    baseConceptCorrect: true,
    baseTerm: "catalyst",
    expOutcome: "LIKELY_LANGUAGE_GAP",
    support: "term_only",
    bbTerm: "limiting reactant",
  },
  "hi-second": {
    langLabel: "हिन्दी",
    lang: "hi",
    baseConceptCorrect: false,
    baseTerm: "limiting reactant",
    expOutcome: "POSSIBLE_CONCEPT_GAP",
    support: "concept",
    bbTerm: "limiting reactant",
  },
  "hinglish-tie": {
    langLabel: "Hinglish",
    lang: "hinglish",
    baseConceptCorrect: false,
    baseTerm: "catalyst",
    expOutcome: "POSSIBLE_MIXED_GAP",
    support: "both",
    bbTerm: "limiting reactant",
  },
}[MODE];

async function run() {
  const browser = await chromium.launch({ channel: "chrome", headless: true });
  const context = await browser.newContext({ viewport: { width: 1440, height: 900 } });
  const page = await context.newPage();
  page.setDefaultTimeout(105000);
  const summary = { mode: MODE, steps: {} };
  try {
    await page.goto(`${BASE}/learn`, { waitUntil: "networkidle" });
    await page.getByRole("radio", { name: /^Chemistry/ }).locator("..").click();
    await page.getByText(CONFIG.langLabel, { exact: true }).click();
    await page.getByRole("button", { name: "Check material" }).click();
    await page.locator(".success").waitFor({ timeout: 10000 });
    await createCheck(page);

    const baseInfo = await latestScenario();
    if (live) {
      const s = baseInfo.scenario;
      const diff = s.moles_a / s.coeff_a - s.moles_b / s.coeff_b;
      if (Math.sign(diff) !== { "en-first": -1, "hi-second": 1, "hinglish-tie": 0 }[MODE])
        throw Error("Unexpected reaction scenario");
    }

    await lockAnswer(page, answerForReaction(baseInfo.scenario, CONFIG.lang, CONFIG.baseConceptCorrect));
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
    await page.screenshot({ path: resolve(QA_DIR, `chem-${MODE}-diagnosis.png`), fullPage: true });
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
      await page.screenshot({ path: resolve(QA_DIR, `chem-${MODE}-lesson.png`), fullPage: true });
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
      await page.screenshot({ path: resolve(QA_DIR, `chem-${MODE}-lesson.png`), fullPage: true });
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
      await page.screenshot({ path: resolve(QA_DIR, `chem-${MODE}-lesson.png`), fullPage: true });
      await page.getByRole("button", { name: finishBtnRe }).click();
      await page.getByRole("button", { name: /TermBridge/i }).first().click();
      await page.waitForTimeout(500);
      await page.getByRole("button", { name: finishBtnRe }).click();
    }

    await page.getByRole("button", { name: /Ready for BridgeBack|BridgeBack के लिए तैयार|BridgeBack ke liye ready/i }).click();
    await page.getByRole("button", { name: /Start BridgeBack|BridgeBack शुरू करें|BridgeBack shuru karein/i }).click();
    await page.locator("#question").waitFor({ timeout: 105000 });
    const bbInfo = await latestScenario();
    await lockAnswer(page, answerForReaction(bbInfo.scenario, CONFIG.lang, true));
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
      path: resolve(QA_DIR, `chem-${MODE}-report.pdf`),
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
    await page.screenshot({ path: resolve(QA_DIR, `chem-${MODE}-error.png`), fullPage: true }).catch(() => {});
  } finally {
    writeFileSync(resolve(QA_DIR, `chem-${MODE}-summary.json`), JSON.stringify(summary, null, 2), { encoding: "utf8", flag: "wx" });
    console.log(summary.status, QA_DIR);
    await browser.close();
  }
  process.exit(["PASS", "MOCK_PASS"].includes(summary.status) ? 0 : 1);
}

run();
