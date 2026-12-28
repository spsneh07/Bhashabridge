import { NextRequest, NextResponse } from "next/server";
import { restrictedDemo } from "../../../demo-mode";

const TOPICS = new Set([
  "osmosis",
  "derivative",
  "ohms_law",
  "limiting_reactant",
]);
const LANGUAGES = new Set(["en", "hi", "hinglish"]);

export async function GET(req: NextRequest) {
  const rawTopic = req.nextUrl.searchParams.get("topic");
  const rawLang = req.nextUrl.searchParams.get("lang");
  const params = new URLSearchParams();

  if (rawTopic !== null) {
    const topic = rawTopic.trim().toLowerCase();
    if (!TOPICS.has(topic)) {
      return NextResponse.json(
        { code: "invalid_offline_demo_query" },
        { status: 422, headers: { "Cache-Control": "no-store" } },
      );
    }
    params.set("topic", topic);
  }
  if (rawLang !== null) {
    const lang = rawLang.trim().toLowerCase();
    if (!LANGUAGES.has(lang)) {
      return NextResponse.json(
        { code: "invalid_offline_demo_query" },
        { status: 422, headers: { "Cache-Control": "no-store" } },
      );
    }
    params.set("lang", lang);
  }

  try {
    const token = process.env.BRIDGE_GATEWAY_TOKEN;
    const query = params.toString();
    const url =
      (process.env.API_BASE_URL || "http://127.0.0.1:8001") +
      "/offline-demo" +
      (query ? `?${query}` : "");
    const response = await fetch(url, {
      headers: token ? { "X-Bridge-Gateway": token } : undefined,
      cache: "no-store",
      redirect: "error",
      signal: AbortSignal.timeout(8000),
    });
    // A different replica can serve the data after the proxy verifies readiness.
    if (response.headers.get("x-bridge-mode") !== String(Number(restrictedDemo())))
      throw new Error("Inconsistent demo mode");
    if (response.status === 422) {
      return NextResponse.json(
        { code: "invalid_offline_demo_query" },
        { status: 422, headers: { "Cache-Control": "no-store" } },
      );
    }
    if (!response.ok)
      return NextResponse.json(
        { code: "offline_demo_unavailable" },
        { status: 503, headers: { "Cache-Control": "no-store" } },
      );
    return NextResponse.json(await response.json(), {
      headers: { "Cache-Control": "no-store" },
    });
  } catch {
    return NextResponse.json(
      { code: "offline_demo_unavailable" },
      { status: 503, headers: { "Cache-Control": "no-store" } },
    );
  }
}
