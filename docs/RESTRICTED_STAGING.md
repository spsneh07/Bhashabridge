# Restricted synthetic staging

Phase 5G.2C provides application controls only. Keep ingress closed until an operator verifies every platform control below. No public or live release is approved.

## Service configuration

Use one reviewed build and set these server variables independently on both services.

| Setting | Required value |
|---|---|
| BRIDGE_ENV | `staging` |
| BRIDGE_RESTRICTED_DEMO | `1` |
| BRIDGE_GATEWAY_TOKEN | Same secret on both servers, generated from at least 32 random bytes and encoded as hex |
| API_BASE_URL (web only) | Canonical private HTTPS origin without trailing slash, credentials, query or path. HTTP loopback is for local tests only. |
| BRIDGE_RUNTIME_DB_URL (API only) | Existing restricted bridge_app DSN with sslmode=verify-full |
| BRIDGE_DB_CA_FILE (API only) | Absolute mounted trusted CA path |

Unset GEMINI_API_KEY, GOOGLE_API_KEY, BRIDGE_ENABLE_OHMS_LAW, BRIDGE_ENABLE_LIMITING_REACTANT and both NEXT_PUBLIC_BRIDGE_ENABLE_* equivalents at build and runtime. Even nonempty disabled strings conflict. Omit Supabase public configuration and live QA flags. Never use a public mode flag or expose the gateway token, DB access or owner credentials to a browser.

With BRIDGE_ENV=staging both services require literal `1`. Missing mode, `0`, malformed values or conflicting restricted settings stop API import or return web 503. Outside staging, `0` or unset still selects normal mode. Both modes now require a matching gateway secret and a reachable, upgraded API for dynamic web requests. A matching normal pair is ready for normal use only. Verify the staging profile and mode on every replica independently.

The API still requires hosted storage at startup. Follow [Phase 4H.1](PHASE4H1.md) for TLS, role, RLS, grants, migration 001–003 state, purge monitoring and isolated restore evidence. No new migration. Never reapply existing migrations blindly. Demo requests use fixed synthetic fixtures without workspace access.

## Startup and readiness

1. Close ingress and drain old replicas. Start the API first and verify private GET `/health` after storage startup. This checks liveness only. Never mix modes, versions or keys in one pool.
2. Start web with the same secret and mode. Require private web GET `/ready` to return 200 on every replica before routing traffic. Restricted web `/health` also checks the pair. Neither probe proves that staging was selected or that hosting controls are active.
3. For each allowed dynamic request web sends a fresh nonce and HMAC challenge to API GET `/internal/mode`. Only a 204 with the expected HMAC over that nonce and mode passes. Web ignores client evidence, refuses redirects and returns 503 on missing, malformed, stale or mismatched proof or timeout (1.5 s). No success is cached. Static assets can load during API failure. The demo data response must also confirm the same mode over the private connection.
4. On failure remove the pair from traffic. Check versions, private DNS, TLS, keys, mode, storage startup and latency. Restart both services after configuration changes and repeat readiness and denial probes. A normal API remains a normal API when mispaired. Web checks cannot block direct origin traffic.

## Ingress checklist

1. Require reviewer identity or a private network at the edge. Pin the canonical host, enforce HTTPS and replace untrusted forwarded and internal routing headers. Deny direct origin access. Permit only the web service to reach FastAPI over verified TLS, plus private health probes. Deny provider egress.
2. Share `/offline-demo` directly. Allow web GET/HEAD only for that page, `/api/offline-demo`, `/icon.svg` and required `/_next/static/` JS, CSS and fonts. Reserve web `/health` and `/ready` for private probes. Strip incoming X-Bridge-* and framework routing headers at public ingress. Reject other paths, ambiguous encodings, traversal, method overrides and request bodies before forwarding. Disable shared caching of HTML/API and purge old cached pages. Restricted API permits GET only on private `/health`, challenge-authenticated `/internal/mode` and gateway-authenticated `/offline-demo`. Preserve server-generated authentication and proof headers on the private hop only.
3. Suggested initial edge limits pending capacity testing are 30 demo data requests/minute per reviewer and IP, 2 concurrent data requests per reviewer and 16 total, zero request body bytes, 2 KiB request target and 8 KiB headers. Rate-limit assets separately. Reject excess with 429 or 413 as appropriate. Set the data proxy deadline above the combined 1.5 s mode and 8 s upstream budgets and below the 10 s browser budget. Verify timeouts under load.
4. Log route templates, status, duration and aggregate counts only. Disable body, query string, cookie, authentication header, token, DSN and raw exception capture at CDN, proxy, servers and monitoring sinks. Restrict log access and retention. Check redaction with synthetic markers.
5. Before opening ingress, verify both service configurations, blocked direct routes and methods, rejected unauthorized clients, browser assets, all 12 fixtures, no session cookies, no provider traffic and zero workspace/resource writes. Check limits, Cron health, backup recovery and rollback. Record evidence separately. Local tests do not prove platform enforcement.

## Local regression and rollback

Run pytest for test_restricted_demo.py, test_offline_demo.py and test_storage_configuration.py from apps/api. For local browser checks only, use BRIDGE_ENV=test, no DB URL, a temporary matching token, loopback API origin and restricted mode on both servers. Build the web app, then run `python scripts/check_demo_modes.py` from the repository root with API dependencies installed and Node on PATH. This starts temporary loopback services with memory storage. Run Playwright offline-demo.spec.ts and restricted-demo.spec.ts with the same mode and loopback PLAYWRIGHT_BASE_URL. Never point mutation tests at hosted services.

On failure close ingress first, drain both services and restore a previously verified restricted pair. If the previous version lacks these guards, leave ingress closed. Never roll back by switching to normal mode. Preserve schema, original expiries and purge jobs. Recheck both allowlists and clear stale caches before reopening. Follow [Phase 4G](PHASE4G.md) for storage recovery.


## Phase 5G.2D — Independent Acceptance (`d12c36c`)

Independent review accepted **`d12c36c`** (`feat/production-readiness`) for application-level restricted staging controls:

- **Closed locally:** `G1-01`, `G1-03`, and `G1-10` — **4/4** web/API mode matrix, **HMAC / freshness / route isolation** passed, and **25 distinct readiness challenges** verified.
- **Deferred (non-blocking):** `P3` challenge reuse hardening.
- **Gate status:** **Infrastructure preparation — `GO`**; **Ingress — `NO-GO`**. Hosting controls above, coordinated web/API upgrade & rollback requirements, `BUG-004`, educator sign-off, and existing live QA gates remain mandatory before opening ingress or expanding subjects.
