import { NextResponse, type NextRequest } from "next/server";
import { restrictedDemo, verifyMode } from "./demo-mode";
import { updateSession } from "@/utils/supabase/middleware";

export async function proxy(request: NextRequest) {
  const path = request.nextUrl.pathname;
  const headers = { "Cache-Control": "no-store" };
  let restricted;
  try {
    restricted = restrictedDemo();
    const read = request.method === "GET" || request.method === "HEAD";
    if (path === "/ready" && !read) return new NextResponse(null, { status: 404, headers });
    if (read && (path === "/icon.svg" || /^\/_next\/static\/[\w./-]+\.(js|css|woff2?|ttf)$/.test(path)))
      return NextResponse.next();
    if (restricted && (!read || !["/health", "/ready", "/offline-demo", "/api/offline-demo"].includes(path)))
      return new NextResponse(null, { status: 404, headers });
    await verifyMode(restricted);
    if (path === "/ready" || (restricted && path === "/health"))
      return NextResponse.json({ status: "ok" }, { headers });
  } catch {
    return new NextResponse(null, { status: 503, headers });
  }
  if (restricted) return NextResponse.next();
  if (/^\/(?:_next\/(?:static|image)|favicon.ico)|\.(?:svg|png|jpg|jpeg|gif|webp|woff2)$/.test(path))
    return NextResponse.next();
  return updateSession(request);
}
