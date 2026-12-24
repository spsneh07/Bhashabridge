import { NextRequest } from "next/server";
import {
  api,
  failure,
  missing,
  Failure,
  reply,
  current,
  mutationHeaders,
  snapshot,
  type Setup,
} from "../gateway";
import type { Command } from "../../learn/check/contracts";
export async function GET(req: NextRequest) {
  try {
    const entry = await current(req);
    if (!entry?.session) return missing(req);
    return reply(await snapshot(entry));
  } catch (e) {
    return failure(req, e);
  }
}
async function generate(entry: Setup, data: Command) {
  const concept =
    entry.demo || (typeof data.concept === "string" && data.concept.trim());
  const page = data.page ?? 1;
  if (
    !concept ||
    concept.length > 100 ||
    !Number.isInteger(page) ||
    page < 1 ||
    page > entry.pages
  )
    throw new Failure(422, "invalid_transition");
  const result = await api<{sessionKey: string}>(
    "workspaces/attach",
    { "X-Workspace-Key": entry.key },
    { concept, page, fresh: "auto" },
  );
  entry.session = result.sessionKey;
  entry.page = page;
}
export async function POST(req: NextRequest) {
  if (
    req.headers.get("origin") !==
    req.nextUrl.protocol + "//" + req.headers.get("host")
  )
    return reply({}, 403);
  const n = Number(req.headers.get("content-length"));
  if (!n || n > 16000) return reply({}, 413);
  try {
    const entry = await current(req);
    if (!entry) return missing(req);
    const data: Command = await req.json().catch(() => null);
    if (!data || typeof data.action !== "string")
      throw new Failure(422, "invalid_transition");
    const action = data.action;
    if (action === "create") {
      if (entry.session || data.id !== entry.id)
        throw new Failure(409, "invalid_transition");
      await generate(entry, data);
      return reply(await snapshot(entry));
    } else {
      if (!entry.session) return missing(req);
      if (entry.id !== data.id) throw new Failure(409, "invalid_transition");
    }
    if (action === "select") {
      const pick = data.selection;
      if (
        !pick ||
        typeof pick.choice !== "string" ||
        (["concept", "both"].includes(pick.choice) && !pick.format)
      )
        throw new Failure(422, "invalid_transition");
      await api(
        "learning/select",
        mutationHeaders(entry),
        { choice: pick.choice, format: pick.format },
      );
      return reply(await snapshot(entry));
    }
    const step = action;
    if (
      ![
        "start",
        "application",
        "reveal",
        "terminology",
        "evaluate",
        "continue",
        "clarification",
        "skip",
      ].includes(step)
    )
      throw new Failure(422, "invalid_transition");
    const answer = ["application", "terminology", "clarification"].includes(
      step,
    );
    if (
      answer &&
      (typeof data.text !== "string" ||
        !data.text.trim() ||
        data.text.length > 2000)
    )
      throw new Failure(422, "invalid_transition");
    const auth = mutationHeaders(entry);
    await api("sessions/" + step, auth, answer ? { text: data.text } : null);
    if (step === "evaluate") await api("sessions/continue", mutationHeaders(entry, 1), null);
    return reply(await snapshot(entry));
  } catch (e) {
    return failure(req, e);
  }
}
