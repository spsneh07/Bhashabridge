import { mkdirSync } from "node:fs";
import { resolve } from "node:path";
import { randomUUID } from "node:crypto";

export const BASE = process.env.PLAYWRIGHT_BASE_URL || "http://127.0.0.1:13000";
export const API = process.env.API_BASE_URL || "http://127.0.0.1:18001";
export const GW = process.env.BRIDGE_GATEWAY_TOKEN;
export const live = process.argv[3] === "--authorize-live";
if (![BASE, API].every(url => /^http:\/\/127\.0\.0\.1:\d+$/.test(url)) ||
    !GW || (process.argv[3] && !live)) throw Error("Use private loopback QA services only");

async function api(path, body) {
  const res = await fetch(API + "/_qa/" + path, {
    method: body ? "POST" : "GET", body, headers: { "x-bridge-gateway": GW, "content-type": "application/json" }, redirect: "error", signal: AbortSignal.timeout(5000),
  });
  if (!res.ok) throw Error("QA gate rejected request");
  return res.json();
}

export const latestScenario = () => api("latest-scenario");
export const httpCount = () => api("http-count");
const start = await httpCount();
if (live ? start.source !== "live" || start.mode !== process.argv[2] ||
    start.run_id !== process.argv[4] || !/^[a-f0-9]{32}$/.test(start.run_id) ||
    start.closed || start.count !== 0 || start.events.length : start.source !== "mock") {
  throw Error("Wrong QA service, case or run");
}

if (live) {
  if (!Number.isSafeInteger(start.remaining_ms) || start.remaining_ms <= 0) throw Error("Expired QA run");
  setTimeout(() => process.exit(1), start.remaining_ms).unref();
}

export const QA_DIR = resolve(".runtime/qa", live ? start.run_id : randomUUID(), "browser");
mkdirSync(resolve(QA_DIR, ".."), { recursive: true });
mkdirSync(QA_DIR);

export const CLARIFICATION_RE = /Clarify your reasoning|Clarify.*term|अपना तर्क स्पष्ट करें|अंग्रेज़ी शब्द स्पष्ट करें|Apna reason samjhayen|Apna English term batayein/i;

export async function clickAndWaitEval(page, clickFn, urlPart, target, timeout = 105000, abortLocator = null) {
  let resolveFail;
  const failPromise = new Promise((_, reject) => { resolveFail = reject; });
  // Prevent unhandled rejection if clickFn() throws after a >=400 response before Promise.race.
  failPromise.catch(() => {});
  const onResponse = (res) => {
    const req = res.request();
    if (req.method() === "POST" && res.url().includes(urlPart) && res.status() >= 400) {
      resolveFail(new Error(`Evaluate failed: HTTP ${res.status()}`));
    }
  };
  page.on("response", onResponse);
  try {
    await clickFn();
    const waitTarget = typeof target === "function" ? target() : page.locator(target);
    const races = [waitTarget.waitFor({ timeout }), failPromise];
    if (abortLocator) {
      const abortTarget = typeof abortLocator === "function" ? abortLocator() : page.locator(abortLocator);
      races.push(abortTarget.waitFor({ timeout }).then(() => {
        throw new Error("Unexpected clarification state");
      }));
    }
    await Promise.race(races);
  } finally {
    page.off("response", onResponse);
  }
}

export async function complete(summary, diagnosis, insights) {
  if (!live) {
    summary.source = "mock";
    summary.status = "MOCK_PASS";
    return;
  }
  const end = await httpCount();
  if (end.run_id !== start.run_id || end.closed || end.model !== start.model ||
      end.count !== end.events.length || !end.count || end.count > start.cap ||
      end.events.some((e, i) => e.attempt !== i + 1 || e.run_id !== start.run_id || e.model !== start.model)) {
    throw Error("Unmatched provider events");
  }
  const score = a => [a.concept, a.terminology, a.outcome];
  const scores = [score(diagnosis)];
  if (start.case !== "A1") {
    if (insights?.state !== "complete" ||
        JSON.stringify(score(insights.baseline)) !== JSON.stringify(scores[0])) throw Error("Incomplete Insights");
    scores.push(score(insights.reassessment));
  }
  const result = await api(`accept?run_id=${start.run_id}&count=${end.count}`, JSON.stringify(scores));
  if (result.source !== "live" || result.status !== "PASS" || result.run_id !== start.run_id ||
      result.count !== end.count || result.model !== start.model || result.case !== start.case ||
      JSON.stringify(result.scores) !== JSON.stringify(scores)) throw Error("Unmatched assessment");
  Object.assign(summary, result);
}
