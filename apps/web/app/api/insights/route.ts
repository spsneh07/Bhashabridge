import type { NextRequest } from "next/server";
import { api, current, failure, missing, reply } from "../gateway";
import type { Insights } from "../../learn/insights/contracts";

export async function GET(req: NextRequest) {
  try {
    const entry = await current(req);
    if (!entry?.session) return missing(req);
    const data = await api<Insights>("learning/insights", {
      "X-Session-Key": entry.session,
    });
    return reply(data);
  } catch (error) {
    return failure(req, error);
  }
}
