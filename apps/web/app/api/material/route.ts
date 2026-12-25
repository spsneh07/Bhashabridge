import {
  reply,
  headers,
  current,
  register,
  revoke,
  failure,
  snapshot,
  Failure,
} from "../gateway";
import type { Language } from "../../learn/api";
import { NextRequest, NextResponse } from "next/server";
import type { BackendReceipt } from "../../learn/api";

function fail(error: string, status = 422) {
  return NextResponse.json({ error }, { status });
}
export async function DELETE(req: NextRequest) {
  if (req.headers.get("origin") !== req.nextUrl.protocol + "//" + req.headers.get("host"))
    return reply({}, 403);
  try {
    const entry = await current(req);
    if (!entry) return reply({}, 404);
    if (req.headers.get("X-Setup-Id") !== entry.id) return reply({}, 409);
    await revoke(entry);
    const res = reply({ deleted: true });
    res.cookies.delete("bb_material");
    res.cookies.delete("bb_language");
    return res;
  } catch (error) {
    return failure(req, error);
  }
}

export async function GET(req: NextRequest) {
  const entry = await current(req).catch(() => null);
  if (entry === null) return fail("Learning service unavailable.", 503);
  if (!entry || entry.session) return reply({}, 404);
  const { id, title, language, pages, demo } = entry;
  return reply({ id, title, language, page_count: pages, upload: !demo });
}

export async function POST(req: NextRequest) {
  const origin = req.headers.get("origin");
  if (origin !== req.nextUrl.protocol + "//" + req.headers.get("host"))
    return fail("Reopen this page and try again.", 403);
  const previous = await current(req).catch(() => null);
  if (previous === null) return fail("Learning service unavailable.", 503);
  if (previous?.busy) return fail("A check is in progress.", 409);
  if (previous?.session) {
    try {
      if ((await snapshot(previous)).state !== "INTERVENTION_READY")
        return fail("Resume your active BridgeCheck first.", 409);
    } catch (error) {
      if (!(error instanceof Failure && error.status === 404))
        return fail(
          "Cannot replace an active session. Resume or try again.",
          409,
        );
    }
  }
  const length = Number(req.headers.get("content-length"));
  if (!length || length > 6 * 1024 * 1024)
    return fail("Choose a PDF up to 5 MiB.", 413);
  const form = await req.formData().catch(() => null);
  const language = form?.get("language"),
    kind = form?.get("kind");
  if (
    !form ||
    !["en", "hi", "hinglish"].includes(String(language)) ||
    typeof language !== "string"
  )
    return fail("Choose a language.");
  let path: string;
  const init: RequestInit = {
    method: "POST",
    cache: "no-store",
    signal: AbortSignal.timeout(22000),
    redirect: "error",
  };
  if (kind === "pdf") {
    const file = form.get("file");
    if (
      !(file instanceof File) ||
      file.size > 5242880 ||
      !file.name.toLowerCase().endsWith(".pdf")
    )
      return fail("Choose a PDF up to 5 MiB.");
    path = "pdf";
    const body = new FormData();
    body.set("file", file);
    init.body = body;
  } else if (kind === "text") {
    path = "text";
    init.headers = { "Content-Type": "application/json" };
    init.body = JSON.stringify({
      title: form.get("title"),
      text: form.get("text"),
    });
  } else if (kind === "biology" || kind === "math")
    path = kind === "biology" ? "demo/osmosis" : "demo/derivative";
  else if (
    kind === "physics" &&
    process.env.NEXT_PUBLIC_BRIDGE_ENABLE_OHMS_LAW === "1"
  )
    path = "demo/ohms_law";
  else if (
    kind === "chemistry" &&
    process.env.NEXT_PUBLIC_BRIDGE_ENABLE_LIMITING_REACTANT === "1"
  )
    path = "demo/limiting_reactant";
  else return fail("Choose a lesson.");
  try {
    init.headers = { ...init.headers, ...headers() };
    const response = await fetch(
      (process.env.API_BASE_URL || "http://127.0.0.1:8001") +
        "/v2/materials/" +
        path,
      init,
    );
    if ([413, 415, 422].includes(response.status)) {
      const { detail } = await response.json();
      return fail(
        typeof detail === "string" ? detail : "Check your title and passage.",
        response.status,
      );
    }
    if (!response.ok) throw Error();
    const data: BackendReceipt = await response.json();
    if (
      !data.material_key ||
      typeof data.title !== "string" ||
      !Number.isInteger(data.page_count)
    )
      throw Error();
    const demo = path.startsWith("demo/") ? path.slice(5) : undefined;
    const title = demo
      ? kind === "biology"
        ? "Biology"
        : kind === "physics"
          ? "Physics"
          : kind === "chemistry"
            ? "Chemistry"
            : "Mathematics"
      : data.title;
    const result = NextResponse.json(
      { title, page_count: data.page_count, language },
      { headers: { "Cache-Control": "no-store" } },
    );
    await register(req, result, {
      key: data.material_key,
      language: language as Language,
      demo,
    }, previous);
    return result;
  } catch (error) {
    if (error instanceof Failure && error.status === 409) return fail("Workspace changed. Restore first.", 409);
    return fail("The learning service is unavailable. Please try again.", 503);
  }
}
