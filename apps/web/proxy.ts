import { NextResponse, type NextRequest } from "next/server";
import { restrictedDemo } from "./demo-mode";
import { updateSession } from "@/utils/supabase/middleware";

export function proxy(request: NextRequest) {
  const path = request.nextUrl.pathname;
  const headers = { "Cache-Control": "no-store" };
  let restricted;
  try {
    restricted = restrictedDemo();
  } catch {
    return new NextResponse(null, { status: 503, headers });
  }
  if (restricted) {
    if (request.method === "GET" || request.method === "HEAD") {
      if (path === "/health") return NextResponse.json({ status: "ok" }, { headers });
      if (path === "/offline-demo" || path === "/api/offline-demo" ||
          path === "/icon.svg" || /^\/_next\/static\/[\w./-]+\.(js|css|woff2?|ttf)$/.test(path))
        return NextResponse.next();
    }
    return new NextResponse(null, { status: 404, headers });
  }
  if (/^\/(?:_next\/(?:static|image)|favicon.ico)|\.(?:svg|png|jpg|jpeg|gif|webp|woff2)$/.test(path))
    return NextResponse.next();
  return updateSession(request);
}
