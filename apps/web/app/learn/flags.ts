import "server-only";

function localCandidatesAllowed(): boolean {
  const bridgeEnv = (process.env.BRIDGE_ENV || "").trim().toLowerCase();
  if (bridgeEnv !== "test" && bridgeEnv !== "development") return false;
  if (process.env.RENDER || process.env.VERCEL || process.env.FLY_APP_NAME) {
    return false;
  }
  for (const key of ["APP_ENV", "ENVIRONMENT"]) {
    const val = (process.env[key] || "").trim().toLowerCase();
    if (val === "production" || val === "prod" || val === "staging") {
      return false;
    }
  }
  return true;
}

const local = localCandidatesAllowed();
export const providerFreeLocal =
  local && process.env.BRIDGE_LOCAL_PROVIDER_FREE === "1";
export const candidates = {
  physics: local && process.env.NEXT_PUBLIC_BRIDGE_ENABLE_OHMS_LAW === "1",
  chemistry:
    local && process.env.NEXT_PUBLIC_BRIDGE_ENABLE_LIMITING_REACTANT === "1",
};
