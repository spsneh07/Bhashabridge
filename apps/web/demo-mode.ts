import "server-only";
import { createHmac, randomBytes, timingSafeEqual } from "node:crypto";

export function restrictedDemo() {
  const mode = process.env.BRIDGE_RESTRICTED_DEMO;
  const staging = process.env.BRIDGE_ENV?.trim().toLowerCase() === "staging";
  if (!staging && (mode === "0" || mode === undefined)) return false;
  const token = process.env.BRIDGE_GATEWAY_TOKEN ?? "";
  const base = process.env.API_BASE_URL ?? "";
  const invalid = new Error("Invalid restricted demo configuration");
  // Next inlines public flags at build time. Check the runtime environment too.
  const env = process.env;
  if (
    mode !== "1" || !/^[!-~]{32,}$/.test(token) ||
    process.env.GEMINI_API_KEY || process.env.GOOGLE_API_KEY ||
    process.env.BRIDGE_ENABLE_OHMS_LAW || process.env.BRIDGE_ENABLE_LIMITING_REACTANT ||
    process.env.NEXT_PUBLIC_BRIDGE_ENABLE_OHMS_LAW ||
    process.env.NEXT_PUBLIC_BRIDGE_ENABLE_LIMITING_REACTANT ||
    env.NEXT_PUBLIC_BRIDGE_ENABLE_OHMS_LAW || env.NEXT_PUBLIC_BRIDGE_ENABLE_LIMITING_REACTANT ||
    !URL.canParse(base)
  ) throw invalid;
  const url = new URL(base);
  if (base !== url.origin || !(url.protocol === "https:" ||
    (url.protocol === "http:" && ["127.0.0.1", "localhost", "[::1]"].includes(url.hostname))))
    throw invalid;
  return true;
}

export async function verifyMode(restricted: boolean) {
  const token = process.env.BRIDGE_GATEWAY_TOKEN;
  if (!token) throw new Error("Missing gateway token");
  const base = process.env.API_BASE_URL || "http://127.0.0.1:8001";
  const nonce = randomBytes(16).toString("hex");
  const challenge = `bridge-mode:v1:${nonce}`;
  const response = await fetch(base + "/internal/mode", {
    headers: {
      "X-Bridge-Nonce": nonce,
      "X-Bridge-Challenge": createHmac("sha256", token).update(challenge).digest("hex"),
    },
    redirect: "error",
    cache: "no-store",
    signal: AbortSignal.timeout(1500),
  });
  const proof = response.headers.get("x-bridge-proof") ?? "";
  const expected = createHmac("sha256", token)
    .update(`${challenge}:${Number(restricted)}`).digest();
  if (response.status !== 204 || !/^[a-f0-9]{64}$/.test(proof) ||
      !timingSafeEqual(Buffer.from(proof, "hex"), expected))
    throw new Error("API mode verification failed");
}
