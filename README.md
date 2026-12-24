# BhashaBridge

## Local teammate setup

Requires Python 3.12+, Node.js and npm. Copy the ignored example environment files and use private local credentials. Keep hosted database, migration-owner and production gateway credentials out of the web project.

### One-command local startup (in-memory)

From the repository root in PowerShell:

**Default — provider-free (recommended for UI/offline walkthrough):**

```powershell
.\scripts\start-local.ps1
```

**Live evaluation mode (API child receives Gemini key only):**

```powershell
.\scripts\start-local.ps1 -Live
# Optional model override (defaults to gemini-3.1-flash-lite):
.\scripts\start-local.ps1 -Live -GeminiModel gemini-3.1-flash-lite
```

Both modes force `BRIDGE_ENV=development` (volatile in-memory storage), strip hosted database/DSN/CA/Supabase credentials from child processes, share one ephemeral cryptographically random `BRIDGE_GATEWAY_TOKEN` only via process environment, refuse to start if `:8001` or `:3000` is occupied, verify `/health` and authenticated Biology/Math setup & recovery, and cleanly stop only owned processes on `Ctrl+C`.

- **Default (provider-free):** Strips `GEMINI_API_KEY`, `GOOGLE_API_KEY`, and `GEMINI_MODEL`. Use `http://127.0.0.1:3000/offline-demo` for the full BridgeCheck → Intervention → BridgeBack → Insights / BridgeProfile / BridgePath / BridgeReport flow without any Gemini calls. Evaluating `/learn` returns a non-retryable configuration error (never falls back to synthetic lookup).
- **`-Live` mode:** Discovers existing `.env` files in `apps/api/.env`, `.env`, and sibling `../BhashaBridge/(apps/api/).env`, loading **only** `GEMINI_API_KEY`, `GOOGLE_API_KEY`, and `GEMINI_MODEL` (never database/DSN/CA keys). Precedence is: explicit `-GeminiModel` argument > process env > `.env` > secure masked key prompt. Passes Gemini credentials **only** to the FastAPI child (never to Next.js, logs, or disk), prints sanitized child-env diagnostics (presence, variable name, length, model, `hosted_db=False`), and enables live evaluation at `http://127.0.0.1:3000/learn`. All `.env*` files remain gitignored (except `.env.example`).

### Manual setup

1. Create the API environment from `apps/api/.env.example`. For local offline development set `BRIDGE_ENV=development` and leave `BRIDGE_RUNTIME_DB_URL` unset. The API uses volatile memory and returns safely to an empty state after restart.
2. Copy the frontend settings template to `apps/web/.env.local`. Set only a random local `BRIDGE_GATEWAY_TOKEN` shared with the API and the required public Supabase URL/publishable key. Public values must never contain database credentials.
3. Run `scripts/start-check.ps1 -MemoryOnly` for local development. This requires the model key used by the launcher, so use local synthetic fixtures and leave live generation disabled for offline work. For the provider-free synthetic demo, run the API with only the gateway token and open `/offline-demo`. It uses fixed mock evidence and makes no database or Gemini calls.
4. In another terminal run `cd apps/web`, `npm ci`, `npm run dev`. Open `http://127.0.0.1:3000`.
5. Run backend checks from `apps/api` with `../../.venv/Scripts/python.exe -m pytest -q`. Run `npm run lint`, `npm run typecheck` and `npm test` from `apps/web`.

Hosted lifecycle acceptance is scoped as described below. Production service
access and deployment remain separately gated; follow the [Phase 4H.1 owner
runbook](docs/PHASE4H1.md). Never use migration-owner credentials in the API
or local teammate setup.

## Acceptance status and release gate

The scoped hosted workspace lifecycle acceptance is complete. Migration 003,
restricted runtime login, `verify-full` TLS, API startup, application-schema
backup and isolated restore, Cron expiry/purge corroboration, natural expiry,
deletion/replay protection, service restarts, isolation, concurrency and stale
lease checks are recorded in [Phase 4G](docs/PHASE4G.md) and
[Phase 4H.1](docs/PHASE4H1.md). This does not constitute normal registration,
browser UI recovery or production deployment acceptance.

BUG-004 remains open: controlled provider failures left submitted answers
locked without a finding. Provider reliability and demonstrated provider-failure
recovery are not accepted. Ongoing Cron monitoring and independent CA
verification also remain pending. See [BUG-004 evidence](docs/BUG004_RELIABILITY_CORRECTIONS.md).

The [A1–A13 acceptance crosswalk](docs/MVP_ACCEPTANCE_CROSSWALK.md) records
verified evidence separately from missing checks. Target a **technical MVP
freeze on 31 December 2026**. Production release is conditional on completing
the remaining acceptance gates; do not treat the offline synthetic demo as a
live-provider or production acceptance result.
