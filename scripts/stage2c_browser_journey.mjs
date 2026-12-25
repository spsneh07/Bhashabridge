// Stage 2C real browser-driven live journey runner (Chromium via Playwright).
// Usage: node scripts/stage2c_browser_journey.mjs bio-hi | math-hinglish
import { mkdirSync, writeFileSync } from "node:fs";
import { resolve } from "node:path";
import { createRequire } from "node:module";

const require = createRequire(resolve(process.cwd(), "apps/web/package.json"));
const { chromium } = require("@playwright/test");

const MODE = process.argv[2];
if (!["bio-hi", "math-hinglish"].includes(MODE)) {
  console.error("Usage: node scripts/stage2c_browser_journey.mjs bio-hi|math-hinglish");
  process.exit(2);
}

const BASE = process.env.PLAYWRIGHT_BASE_URL || "http://127.0.0.1:13000";
const API = process.env.API_BASE_URL || "http://127.0.0.1:18001";
const GW = process.env.BRIDGE_GATEWAY_TOKEN || "qa-ephemeral-token-0123456789abcdef";
const QA_DIR = resolve(process.cwd(), ".runtime/qa");
mkdirSync(QA_DIR, { recursive: true });

async function httpCount() {
  const res = await fetch(`${API}/_qa/http-count`, {
    headers: { "x-bridge-gateway": GW },
  });
  return res.json();
}

function deriveBioHiCorrect(promptText) {
  // Match pairs like "Beaker P ... 2%" and "Beaker Q ... 9%" (or "2% ... Beaker P")
  const labelRe = /\b(Beaker\s+[A-Z]|Jar\s+[A-Z]|Chamber\s+[A-Z]|Flask\s+[A-Z]|Tank\s+[A-Z]|Tube\s+[A-Z]|Cup\s+[A-Z]|Vessel\s+[A-Z]|Side\s+[A-Z])\b/g;
  const labels = [...new Set([...promptText.matchAll(labelRe)].map((m) => m[1]))];
  const pcts = [...promptText.matchAll(/(\d+)\s*%/g)].map((m) => Number(m[1]));
  if (labels.length < 2 || pcts.length < 2) {
    throw new Error(`Could not parse Biology prompt dynamically: ${promptText}`);
  }
  const idx0 = promptText.indexOf(labels[0]);
  const idx1 = promptText.indexOf(labels[1]);
  const pIdx0 = promptText.indexOf(`${pcts[0]}%`);
  const pIdx1 = promptText.indexOf(`${pcts[1]}%`);
  // Pair each label with its closest percentage
  const pairs = [
    { label: labels[0], pct: Math.abs(idx0 - pIdx0) <= Math.abs(idx0 - pIdx1) ? pcts[0] : pcts[1] },
    { label: labels[1], pct: Math.abs(idx1 - pIdx0) <= Math.abs(idx1 - pIdx1) ? pcts[0] : pcts[1] },
  ];
  pairs.sort((a, b) => a.pct - b.pct);
  const low = pairs[0];
  const high = pairs[1];
  return `पानी ${low.label} (${low.pct}%) से ${high.label} (${high.pct}%) की ओर जाएगा क्योंकि समान दबाव पर केवल पानी अधिक चीनी की सांद्रता की ओर जाता है।`;
}

function parseMotion(promptText) {
  const norm = promptText.replace(/−/g, "-");
  const eqMatch = norm.match(/x(?:\(t\))?\s*=\s*([+-]?\s*\d*)\s*\*?\s*t²(?:\s*([+-])\s*(\d*)\s*\*?\s*t)?(?:\s*([+-])\s*(\d+))?/);
  const tMatch = norm.match(/(\d+)\s*(?:seconds?|s\b)/i);
  if (!eqMatch || !tMatch) {
    throw new Error(`Could not parse Motion prompt dynamically: ${promptText}`);
  }
  const rawA = eqMatch[1].replace(/\s+/g, "");
  const a = rawA === "" || rawA === "+" ? 1 : rawA === "-" ? -1 : Number(rawA);
  const b = eqMatch[2] ? (eqMatch[2] === "-" ? -1 : 1) * (eqMatch[3] === "" ? 1 : Number(eqMatch[3])) : 0;
  const c = eqMatch[4] ? (eqMatch[4] === "-" ? -1 : 1) * Number(eqMatch[5]) : 0;
  const t = Number(tMatch[1]);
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
  const consoleErrors = [];
  page.on("console", (msg) => {
    if (msg.type() === "error") consoleErrors.push(msg.text());
  });

  const summary = { mode: MODE, steps: {}, consoleErrors };
  const isBio = MODE === "bio-hi";

  try {
    // 1. Setup
    await page.goto(`${BASE}/learn`, { waitUntil: "networkidle" });
    await page.getByText(isBio ? "Biology" : "Mathematics", { exact: true }).click();
    await page.getByText(isBio ? "हिन्दी" : "Hinglish", { exact: true }).click();
    await page.getByRole("button", { name: "Check material" }).click();
    await page.locator(".success").waitFor({ timeout: 10000 });
    await page.getByRole("button", { name: "Generate BridgeCheck" }).click();
    await page.locator("#question").waitFor({ timeout: 60000 });

    const baselinePrompt = (await page.locator("#question").innerText()).trim();
    summary.steps.baselinePrompt = baselinePrompt;
    summary.steps.httpAfterBaselineGen = (await httpCount()).count;

    // 2. Baseline answers
    const baseAppAnswer = isBio
      ? deriveBioHiCorrect(baselinePrompt)
      : (() => {
          const m = parseMotion(baselinePrompt);
          return `Position hi velocity hai isliye ${m.t} s par speed ${m.pos} m/s hai.`;
        })();
    const baseTermAnswer = isBio ? "evaporation" : "integral";
    summary.steps.baselineAnswers = { application: baseAppAnswer, terminology: baseTermAnswer };

    await lockAnswer(page, baseAppAnswer);
    await page.getByRole("button", { name: /Show English question|अंग्रेज़ी प्रश्न देखें|English sawaal dekhein/ }).click();
    await page.locator("#question").waitFor({ timeout: 10000 });
    summary.steps.baselineTermPrompt = (await page.locator("#question").innerText()).trim();

    await lockAnswer(page, baseTermAnswer);
    await page.getByRole("button", { name: /Evaluate responses|उत्तर जाँचें और परिणाम देखें|Answers evaluate karein/ }).click();
    await page.locator(".finding").waitFor({ timeout: 60000 });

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

    // 3. Support
    if (isBio) {
      await page.getByRole("radio", { name: /TermBridge/ }).check();
      await page.getByRole("button", { name: /Save my choice|विकल्प सहेजें|Choice save karein/ }).click();
      await page.getByRole("link", { name: /Open workspace|पाठ खोलें|Lesson kholein/ }).click();
      await page.waitForURL(/\/learn\/lesson/, { timeout: 15000 });
      await page.getByRole("button", { name: /Open TermBridge|TermBridge खोलें|TermBridge kholein/ }).click().catch(() => {});
      await page.waitForTimeout(1000);
      await page.screenshot({ path: resolve(QA_DIR, `stage2c-${MODE}-intervention.png`), fullPage: true });
      await page.getByRole("button", { name: /I’ve reviewed this|पूरा किया|Mark complete|Complete/i }).click();
    } else {
      await page.getByRole("radio", { name: /Combined|दोनों|Dono/i }).first().check();
      await page.getByRole("radio", { name: /Steps|चरण|Step-by-step/i }).first().check();
      await page.getByRole("button", { name: /Save my choice|विकल्प सहेजें|Choice save karein/ }).click();
      await page.getByRole("link", { name: /Open workspace|पाठ खोलें|Lesson kholein/ }).click();
      await page.waitForURL(/\/learn\/lesson/, { timeout: 15000 });
      await page.waitForTimeout(1500);
      await page.screenshot({ path: resolve(QA_DIR, `stage2c-${MODE}-intervention.png`), fullPage: true });
      await page.getByRole("button", { name: /I’ve reviewed this|पूरा किया|Mark complete|Complete/i }).click();
      await page.getByRole("button", { name: /TermBridge/i }).first().click();
      await page.waitForTimeout(1000);
      await page.getByRole("button", { name: /I’ve reviewed this|पूरा किया|Mark complete|Complete/i }).click();
    }
    summary.steps.httpAfterSupport = (await httpCount()).count;

    // 4. BridgeBack
    await page.getByRole("button", { name: /Start BridgeBack|BridgeBack शुरू करें|BridgeBack shuru karein/i }).click();
    await page.locator("#question").waitFor({ timeout: 60000 });
    const bbPrompt = (await page.locator("#question").innerText()).trim();
    summary.steps.bridgebackPrompt = bbPrompt;
    summary.steps.httpAfterBridgeBackGen = (await httpCount()).count;
    if (bbPrompt === baselinePrompt) {
      throw new Error("EARLY STOP: BridgeBack prompt duplicated baseline prompt");
    }

    const bbAppAnswer = isBio
      ? deriveBioHiCorrect(bbPrompt)
      : (() => {
          const m = parseMotion(bbPrompt);
          return `Derivative dx/dt = ${m.deriv} hai, ${m.t} s par velocity ${m.vel > 0 ? "+" : ""}${m.vel} m/s hogi.`;
        })();
    const bbTermAnswer = isBio ? "osmosis" : "derivative";
    summary.steps.bridgebackAnswers = { application: bbAppAnswer, terminology: bbTermAnswer };

    await page.screenshot({ path: resolve(QA_DIR, `stage2c-${MODE}-bridgeback.png`), fullPage: true });
    await lockAnswer(page, bbAppAnswer);
    await page.getByRole("button", { name: /Show English question|अंग्रेज़ी प्रश्न देखें|English sawaal dekhein/ }).click();
    await page.locator("#question").waitFor({ timeout: 10000 });
    await lockAnswer(page, bbTermAnswer);
    await page.getByRole("button", { name: /Evaluate responses|उत्तर जाँचें और परिणाम देखें|Answers evaluate karein/ }).click();
    await page.locator("a[href='/learn/insights']").waitFor({ timeout: 60000 });
    summary.steps.httpAfterBridgeBackEval = (await httpCount()).count;

    // 5. Insights + PDF
    await page.locator("a[href='/learn/insights']").click();
    await page.waitForURL(/\/learn\/insights/, { timeout: 15000 });
    await page.locator(".insights-page").waitFor({ timeout: 15000 });
    const insData = await (await page.request.get(`${BASE}/api/insights`)).json();
    summary.steps.insights = {
      state: insData.state,
      baseline: insData.baseline,
      reassessment: insData.reassessment,
      comparison: insData.comparison,
      sourceTitle: insData.sourceTitle,
      sourcePage: insData.sourcePage,
    };
    await page.screenshot({ path: resolve(QA_DIR, `stage2c-${MODE}-insights.png`), fullPage: true });
    await page.evaluate(() => document.fonts.ready);
    await page.pdf({
      path: resolve(QA_DIR, `stage2c-${MODE}-report.pdf`),
      format: "A4",
      printBackground: true,
    });
    summary.status = "PASS";
  } catch (err) {
    summary.status = "FAIL";
    summary.error = err.message;
    await page.screenshot({ path: resolve(QA_DIR, `stage2c-${MODE}-error.png`), fullPage: true }).catch(() => {});
  } finally {
    summary.http = await httpCount().catch(() => null);
    writeFileSync(resolve(QA_DIR, `stage2c-${MODE}-summary.json`), JSON.stringify(summary, null, 2), "utf8");
    console.log(JSON.stringify(summary, null, 2));
    await browser.close();
  }
  process.exit(summary.status === "PASS" ? 0 : 1);
}

run();
