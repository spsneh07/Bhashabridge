# Restricted synthetic staging

Phase 5G.2A provides application controls only. Keep ingress closed until an operator verifies every platform control below. No public or live release is approved.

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

Only literal `1` selects restricted mode. Explicit `0` selects normal mode and is forbidden for this rollout. Unset retains normal behavior outside staging. Missing mode in staging, malformed modes and restricted configuration conflicts stop API import or return web 503. The two services cannot verify each other's deployment settings. Check both independently before admitting traffic.

The API still requires hosted storage at startup. Follow [Phase 4H.1](PHASE4H1.md) for TLS, role, RLS, grants, migration 001–003 state, purge monitoring and isolated restore evidence. No new migration. Never reapply existing migrations blindly. Demo requests use fixed synthetic fixtures without workspace access.

## Ingress checklist

1. Require reviewer identity or a private network at the edge. Pin the canonical host, enforce HTTPS and replace untrusted forwarded and internal routing headers. Deny direct origin access. Permit only the web service to reach FastAPI over verified TLS, plus private health probes. Deny provider egress.
2. Share `/offline-demo` directly. Allow web GET/HEAD only for that page, `/api/offline-demo`, `/icon.svg` and required `/_next/static/` JS, CSS and fonts. Reserve `/health` for probes. Reject other paths, ambiguous encodings, traversal, method overrides and request bodies before forwarding. Disable shared caching of HTML/API and purge old cached pages. API permits GET only on `/health` and gateway-authenticated `/offline-demo`. Health is liveness only.
3. Suggested initial edge limits pending capacity testing are 30 demo data requests/minute per reviewer and IP, 2 concurrent data requests per reviewer and 16 total, zero request body bytes, 2 KiB request target and 8 KiB headers. Rate-limit assets separately. Reject excess with 429 or 413 as appropriate. Set the data proxy deadline above the 8 s upstream budget and below the 10 s browser budget. Verify timeouts under load.
4. Log route templates, status, duration and aggregate counts only. Disable body, query string, cookie, authentication header, token, DSN and raw exception capture at CDN, proxy, servers and monitoring sinks. Restrict log access and retention. Check redaction with synthetic markers.
5. Before opening ingress, verify both service configurations, blocked direct routes and methods, rejected unauthorized clients, browser assets, all 12 fixtures, no session cookies, no provider traffic and zero workspace/resource writes. Check limits, Cron health, backup recovery and rollback. Record evidence separately. Local tests do not prove platform enforcement.

## Local regression and rollback

Run pytest for test_restricted_demo.py, test_offline_demo.py and test_storage_configuration.py from apps/api. For local browser checks only, use BRIDGE_ENV=test, no DB URL, a temporary matching token, loopback API origin and restricted mode on both servers. Build the web app, then run Playwright offline-demo.spec.ts and restricted-demo.spec.ts with the same mode and loopback PLAYWRIGHT_BASE_URL. Never point mutation tests at hosted services.

On failure close ingress first, drain both services and restore a previously verified restricted pair. If the previous version lacks these guards, leave ingress closed. Never roll back by switching to normal mode. Preserve schema, original expiries and purge jobs. Recheck both allowlists and clear stale caches before reopening. Follow [Phase 4G](PHASE4G.md) for storage recovery.
