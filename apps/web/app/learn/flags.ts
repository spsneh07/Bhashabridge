// Fail-closed candidate feature flags for deployed environments.
// Preserves legitimate local `next build` + `next start` QA without relying solely on NODE_ENV.
function isDeployedEnv(): boolean {
  const bridgeEnv = (process.env.BRIDGE_ENV || "").trim().toLowerCase();
  if (bridgeEnv === "staging" || bridgeEnv === "production") return true;
  if (process.env.RENDER || process.env.VERCEL || process.env.FLY_APP_NAME) {
    return true;
  }
  for (const key of ["APP_ENV", "ENVIRONMENT"]) {
    const val = (process.env[key] || "").trim().toLowerCase();
    if (val === "production" || val === "prod" || val === "staging") {
      return true;
    }
  }
  return false;
}

export const PHYSICS_ENABLED =
  !isDeployedEnv() && process.env.NEXT_PUBLIC_BRIDGE_ENABLE_OHMS_LAW === "1";

export const CHEMISTRY_ENABLED =
  !isDeployedEnv() &&
  process.env.NEXT_PUBLIC_BRIDGE_ENABLE_LIMITING_REACTANT === "1";
