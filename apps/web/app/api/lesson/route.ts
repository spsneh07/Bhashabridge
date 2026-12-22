import type { NextRequest } from "next/server";
import {
  current,
  mutationHeaders,
  reply,
  api,
  failure,
  missing,
  Failure,
  type Setup,
} from "../gateway";
import type { Workspace, Mutation } from "../../learn/lesson/contracts";

async function restore(entry: Setup) {
  const data = await api<Workspace>("learning/workspace", {
    "X-Session-Key": entry.session!,
  });
  const meta = {
    id: entry.id,
    title: entry.documentTitle,
    page: entry.page,
    demonstration: Boolean(entry.demo),
  };
  if (data.stage === "bridgeback")
    return reply({
      stage: data.stage,
      id: entry.id,
      assessment: {
        ...data.assessment,
        id: entry.id,
        title: entry.title,
        page: entry.page,
      },
    });
  if (data.stage === "complete")
    return reply({ stage: data.stage, id: entry.id, language: entry.language });
  return reply({ ...data, ...meta });
}
export async function GET(req: NextRequest) {
  try {
    const entry = await current(req);
    if (!entry?.session) return missing(req);
    return await restore(entry);
  } catch (e) {
    return failure(req, e);
  }
}
export async function POST(req: NextRequest) {
  if (
    req.headers.get("origin") !==
    req.nextUrl.protocol + "//" + req.headers.get("host")
  )
    return reply({}, 403);
  const length = Number(req.headers.get("content-length"));
  if (!length || length > 16000) return reply({}, 413);
  try {
    const entry = await current(req);
    if (!entry?.session) return missing(req);
    const data: Mutation & { id: string } = await req.json().catch(() => null);
    if (!data || data.id !== entry.id)
      throw new Failure(409, "invalid_transition");
    const auth = mutationHeaders(entry);
    if (data.action === "open") {
      const m = data.mode;
      if (m === "term_only" || m === "extension")
        await api(
          m === "term_only" ? "learning/termbridge" : "learning/extension",
          auth,
          null,
        );
      else if (["story", "visual", "steps"].includes(m))
        await api("learning/switch", auth, { format: m });
      else throw new Failure(422, "invalid_transition");
    } else if (data.action === "finish")
      await api("learning/finish", auth, { mode: data.mode });
    else if (data.action === "start")
      await api("learning/workspace/start", auth, null);
    else if (data.action === "answer" && data.command) {
      const { action, text } = data.command;
      const answer = ["application", "clarification", "terminology"].includes(
        action,
      );
      if (
        answer
          ? typeof text !== "string" || !text.trim() || text.length > 2000
          : !["reveal", "evaluate", "continue", "skip"].includes(action)
      )
        throw new Failure(422, "invalid_transition");
      await api(
        "learning/bridgeback/" + action,
        auth,
        answer ? { text } : null,
      );
      if (action === "evaluate")
        await api("learning/bridgeback/continue", mutationHeaders(entry, 1), null);
    } else throw new Failure(422, "invalid_transition");
    return await restore(entry);
  } catch (e) {
    return failure(req, e);
  }
}
