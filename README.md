# BhashaBridge

## Local teammate setup

Requires Python 3.12+, Node.js and npm. Copy the ignored example environment files and use private local credentials. Keep hosted database, migration-owner and production gateway credentials out of the web project.

1. Create the API environment from `apps/api/.env.example`. For local offline development set `BRIDGE_ENV=development` and leave `BRIDGE_RUNTIME_DB_URL` unset. The API uses volatile memory and returns safely to an empty state after restart.
2. Copy the frontend settings template to `apps/web/.env.local`. Set only a random local `BRIDGE_GATEWAY_TOKEN` shared with the API and the required public Supabase URL/publishable key. Public values must never contain database credentials.
3. Run `scripts/start-check.ps1 -MemoryOnly` for local development. This requires the model key used by the launcher, so use local synthetic fixtures and leave live generation disabled for offline work. For the provider-free synthetic demo, run the API with only the gateway token and open `/offline-demo`. It uses fixed mock evidence and makes no database or Gemini calls.
4. In another terminal run `cd apps/web`, `npm ci`, `npm run dev`. Open `http://127.0.0.1:3000`.
5. Run backend checks from `apps/api` with `../../.venv/Scripts/python.exe -m pytest -q`. Run `npm run lint`, `npm run typecheck` and `npm test` from `apps/web`.

Hosted persistence requires separate approval and the [Phase 4H.1 owner setup](docs/PHASE4H1.md). Never use migration-owner credentials in the API or local teammate setup.

## Known release blockers

BUG-004 remains open after one controlled evaluation returned 504, 503 and 503. The answers remained locked and no finding was saved. See [correction evidence](docs/BUG004_RELIABILITY_CORRECTIONS.md).

Hosted Phase 4G requires migration 003. Phase 4H.1 security prerequisites remain pending, including a dedicated restricted runtime role, verified TLS, backup and restore evidence, and an approved expiry cleanup schedule. Do not enable hosted deployment until the [hosted acceptance procedure](docs/PHASE4G.md) and [owner security runbook](docs/PHASE4H1.md) pass.
