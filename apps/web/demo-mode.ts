import "server-only";

export function restrictedDemo() {
  const mode = process.env.BRIDGE_RESTRICTED_DEMO;
  const staging = process.env.BRIDGE_ENV?.trim().toLowerCase() === "staging";
  if (mode === "0" || (mode === undefined && !staging)) return false;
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
