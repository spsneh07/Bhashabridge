import { NextRequest, NextResponse } from "next/server";
import type { Language } from "../learn/api";
import type { Snapshot } from "../learn/check/contracts";
export type Setup = {
  key: string;
  language: Language;
  title: string;
  documentTitle: string;
  pages: number;
  demo?: string;
  revision: number;
  busy?: boolean;
  session?: string;
  id: string;
  page: number;
};
export async function current(req: NextRequest): Promise<Setup | undefined> {
  const key = req.cookies.get("bb_material")?.value;
  if (!key || !/^[0-9a-f]{64}$/.test(key)) return;
  try {
    const setup = await api<Omit<Setup, "key" | "session"> & { attached: boolean, sessionKey: string }>(
      "workspaces", { "X-Workspace-Key": key },
    );
    return { ...setup, key, session: setup.attached ? setup.sessionKey : undefined };
  } catch (error) {
    if (error instanceof Failure && error.status === 404) return;
    throw error;
  }
}

export function mutationHeaders(entry: Setup, offset = 0) {
  return {
    "X-Session-Key": entry.session!,
    "X-Workspace-Revision": String(entry.revision + offset),
  };
}

export async function revoke(entry: Setup) {
  await api("workspaces", { "X-Workspace-Key": entry.key }, undefined, "DELETE");
}

export async function register(
  req: NextRequest,
  res: NextResponse,
  setup: Pick<Setup, "key" | "language" | "demo">,
  previous?: Setup,
) {
  const auth: Record<string, string> = { "X-Material-Key": setup.key };
  if (previous) auth["X-Workspace-Key"] = previous.key;
  const { handle, id } = await api<{handle: string, id: string}>(
    "workspaces", auth,
    { language: setup.language, demo: setup.demo, previous_revision: previous?.revision },
  );
  res.headers.set("X-Setup-Id", id);
  const local = ["localhost", "127.0.0.1"].includes(req.nextUrl.hostname);
  // Display preference only. Never authorize a request with a language value.
  res.cookies.set("bb_language", setup.language, {
    httpOnly: true,
    sameSite: "strict",
    secure: !local || req.nextUrl.protocol === "https:",
    path: "/",
    maxAge: 3600,
  });
  res.cookies.set("bb_material", handle, {
    httpOnly: true,
    sameSite: "strict",
    secure: !local || req.nextUrl.protocol === "https:",
    path: "/",
    maxAge: 3600,
  });
}
export function headers() {
  const token = process.env.BRIDGE_GATEWAY_TOKEN;
  if (!token) throw new Failure(503);
  return { "X-Bridge-Gateway": token };
}
export function reply(data: unknown, status = 200) {
  return NextResponse.json(data, {
    status,
    headers: { "Cache-Control": "private, no-store", Vary: "Cookie" },
  });
}
export class Failure extends Error {
  constructor(
    public status: number,
    public code = "unavailable",
    public retryable?: boolean,
  ) {
    super();
  }
}
export function failure(req: NextRequest, error: unknown) {
  const language = req.cookies.get("bb_language")?.value;
  const { status, code, retryable } =
    error instanceof Failure ? error : new Failure(503);
  return reply(
    {
      code,
      language: language === "hi" || language === "hinglish" ? language : "en",
      ...(retryable !== undefined ? { retryable } : {}),
    },
    status,
  );
}

export function missing(req: NextRequest) {
  const expired = req.cookies.has("bb_material");
  const language = req.cookies.get("bb_language")?.value;
  return reply(
    {
      code: expired ? "expired_session" : "missing_session",
      language:
        (language === "hi" || language === "hinglish" ? language : "en"),
    },
    404,
  );
}

export async function api<T>(
  path: string,
  auth: Record<string, string>,
  body?: object | null,
  method = body === undefined ? "GET" : "POST",
): Promise<T> {
  const r = await fetch(
    (process.env.API_BASE_URL || "http://127.0.0.1:8001") + "/v2/" + path,
    {
      method,
      headers: { ...headers(), ...auth, "Content-Type": "application/json" },
      body: body ? JSON.stringify(body) : undefined,
      redirect: "error",
      cache: "no-store",
      signal: AbortSignal.timeout(95000),
    },
  );
  if (!r.ok) {
    // Forward only known classifications, never backend detail or echoed inputs.
    const problem = await r.json().catch(() => null);
    if (r.status === 409) {
      if (problem?.code === "active_bridgeback" && path === "sessions/check")
        throw new Failure(409, "active_bridgeback");
      throw new Failure(
        409,
        problem?.code === "concurrent_request"
          ? "concurrent_request"
          : "invalid_transition",
      );
    }
    if (r.status === 404) throw new Failure(404, "expired_session");
    const retryable =
      typeof problem?.retryable === "boolean" ? problem.retryable : undefined;
    if (r.status === 503 && problem?.code === "provider_configuration")
      throw new Failure(503, "provider_configuration", false);
    if (r.status === 422) throw new Failure(422, "invalid_transition", false);
    if (
      [429, 502, 503].includes(r.status) &&
      problem?.code === "provider_failure"
    ) {
      if (problem?.category === "provider_timeout")
        throw new Failure(r.status, "provider_timeout", retryable);
      if (problem?.category === "service_unavailable")
        throw new Failure(r.status, "service_unavailable", retryable);
      throw new Failure(r.status, "provider_failure", retryable);
    }
    throw new Failure(503);
  }
  return r.json();
}
export async function snapshot(entry: Setup) {
  if (!entry.session) throw new Failure(404);
  const state = await api<Snapshot>("sessions/check", {
    "X-Session-Key": entry.session,
  });
  if (state.diagnosis?.source) {
    state.diagnosis.source.title = entry.documentTitle;
    state.diagnosis.source.provenance = entry.demo
      ? "bhashabridge_demo"
      : "learner_document";
  }
  return { ...state, id: entry.id, title: entry.title, page: entry.page };
}
