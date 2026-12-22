# Hosted learning persistence · December 18, 2026

This update supersedes the memory-only FastAPI notes in PHASE4C.md. Anonymous capabilities, assessment ordering and one-hour retention are unchanged. The frontend and API still run locally. Only PostgreSQL is hosted.

## Configuration and startup

Follow the [Phase 4H.1 owner runbook](PHASE4H1.md) for current startup requirements. The API rejects the former owner URL and requires a dedicated runtime credential and verified CA for PostgreSQL. Earlier hosted evidence below is historical. Migration 003 and hosted security acceptance remain pending.

## Database contract and security

At the 4G.5 preflight, only migrations 001 and 002 had been applied. For a new Supabase project check that bridge_private and bridge_runtime are unused first. Apply db/migrations/001_learning.sql and db/migrations/002_hosted_access.sql once with a private migration login. They were applied inside one outer transaction with the inner BEGIN/COMMIT wrappers removed, bounded lock and statement timeouts, and catalog checks before commit. The second migration deliberately refuses an existing role. Do not run evaluation.storage_smoke against hosted storage.

The original table is bridge_private.resources. Its six non-null fields are kind, key_hash, revision, payload, created_at and expires_at. The primary key is (kind, key_hash), backed by resources_pkey. resources_expiry indexes expires_at. The checks allow only material, pair or session and require a JSONB object. The session snapshot includes pinned questions, responses, evidence, findings, lessons, clarification, transfer and outcomes. Only SHA-256 capability digests serve as database keys. Changes use revision-checked updates. Ownership is bearer-based, so anyone with a valid handle has access until expiry.

RLS is enabled. The server uses SET LOCAL ROLE bridge_runtime, a NOLOGIN role without RLS bypass. Its policy allows application CRUD. The API enforces capability isolation. The configured connection login itself has broader privileges. Provision a dedicated restricted login with membership in bridge_runtime before production. Neither anon nor authenticated has schema usage, table CRUD, cleanup execution or runtime-role membership. A publishable-key read returned 404 for public.resources and 406 for the unexposed private schema. The temporary frontend example route was removed.

Expiry denies reads and updates immediately after one hour. New inserts clean up expired rows. Schedule the existing bridge_private.purge_expired() with a private maintenance identity for cleanup during idle periods. No recurring job or backup policy was changed. Explicit deletion must remove session, pair and material separately. Provider backups are outside application deletion.

## Restart verification

From apps/api with the server-side database setting exported, run `../../.venv/Scripts/python.exe -m evaluation.hosted_smoke`. The check uses synthetic Hindi responses and explicit mock scoring with actual hosted storage. It creates three successive loopback Uvicorn processes, uses unlogged random capabilities and deletes only its own test fixtures explicitly. Normal insertion cleanup still applies.

The first run and the optimized pool run both passed. A wrong key and a key from another resource type were denied. A stale writer lost to the committed writer. Simultaneous application submissions yielded one success and one conflict. After the first process restart the exact answers, material, pair, evidence, diagnosis, TermBridge content, visual PersonaClass lesson and locked BridgeBack application were recovered. Following reassessment, a second restart returned identical learning outcomes. Expired reads and physical deletion were checked. These results verify persistence, not learning efficacy.

The historical run used a process-local Next.js handle map. [Phase 4G](PHASE4G.md) replaces it with a private PostgreSQL mapping. Apply migration 003 before enabling the new gateway. Hosted restart acceptance remains pending. No student sign-in was added.


## Regression record

From apps/api, ../../.venv/Scripts/python.exe -m pytest -q -W error passed 193 tests. From apps/web, npm.cmd run typecheck, npm.cmd run lint and npm.cmd run build passed. The first hosted Playwright run recorded four passes, three timeouts and three opt-in skips. After batching the transaction controls with the query, BRIDGE_LIVE=1 npm.cmd test passed all ten in 1.8 minutes with unchanged timeout thresholds. The synthetic Hindi, Hinglish and English runs returned 2/0, 2/2 and null/2 respectively. The Hinglish result differed from the earlier Phase 4C run. Keep the diagnostic review open. Browser fixtures use ordinary one-hour expiry. Git ignores both environment files. A scan found no matching database URL or password in tracked files or the static frontend build.
