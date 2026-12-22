import { NextResponse } from "next/server";

export async function GET() {
  try {
    const token = process.env.BRIDGE_GATEWAY_TOKEN;
    const response = await fetch(
      (process.env.API_BASE_URL || "http://127.0.0.1:8001") + "/offline-demo",
      {
        headers: token ? { "X-Bridge-Gateway": token } : undefined,
        cache: "no-store",
        redirect: "error",
        signal: AbortSignal.timeout(8000),
      },
    );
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
