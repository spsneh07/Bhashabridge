import type { NextRequest } from "next/server";
import { api, current, failure, missing, reply } from "../gateway";

export async function GET(req: NextRequest) {
  try {
    const entry = await current(req);
    if (!entry) return missing(req);
    if (!entry.session) return reply({ destination: "setup" });
    const { stage } = await api<{ stage: string }>("sessions/stage", {
      "X-Session-Key": entry.session,
    });
    switch (stage) {
      case "check":
      case "results":
        return reply({ destination: "check" });
      case "selected":
      case "lesson":
      case "ready":
      case "bridgeback":
      case "complete":
        return reply({ destination: "lesson" });
      default:
        return failure(req, null);
    }
  } catch (error) {
    return failure(req, error);
  }
}
