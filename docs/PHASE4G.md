# Phase 4G.1–4G.4 · durable anonymous workspaces

22 December 2026 IST · base 79fafe3 · local verification only

## Data and authority

[Migration 003](../db/migrations/003_workspaces.sql) adds one private workspace per material. The browser keeps a random 256-bit HttpOnly, SameSite Strict handle with Secure outside loopback. The display language and setup ID never authorize reads. Next.js resolves the handle through the private FastAPI gateway on every request. A missing gateway secret disables workspace routes. The API derives a domain-separated session key from the handle. Its digest serves as both workspace primary key and attached session resource hash. The browser never receives that key in JSON. PostgreSQL stores hashes, display metadata, attachment state, revision, absolute expiry and temporary lease fields. The existing session JSON remains the only assessment snapshot.

The gateway authenticates service calls with X-Bridge-Gateway. Keep the API private, disable access logs and header/body capture, and require TLS across network boundaries. Browser mutations require same origin. Commands check the setup ID. The offline demo uses its separate fixture endpoint and never resolves a workspace. Pilot Biology and Mathematics packs still use normal assessment sessions.

## Persistence and recovery

- Registration binds an existing private material and inherits its fixed one-hour expiry. Upload and registration are separate. Interrupted setup can leave unreachable resources until cleanup. Replacing setup revokes the prior mapping only after checking its revision and lease. Historical resources expire on the original schedule. Explicit same-origin DELETE /api/material requires X-Setup-Id, revokes the mapping, removes its material and session together and clears cookies. No deletion UI was added.
- Attachment generates and localizes the pair in memory, starts the application and atomically commits the session at revision 1 with its mapping. No intermediate pair resource is required. These steps now share the provider object's existing generation budget. Long custom uploads require separate live qualification. Legacy material, question and session commands remain available.
- Each managed write conditionally reserves a random 90-second lease capped by expiry. Generation holds no database connection. A short transaction locks the workspace, checks ownership, compares the resource revision, then rechecks the fence and expiry after the resource write. Any failure rolls back. Only registration can insert a new mapping, always with fresh randomness. Deletion preempts an in-flight lease. Abandoned leases expire. The database prevents duplicate commits but cannot guarantee exactly-once external billing after a crash.
- GET /api/resume routes setup to /learn, checks and results to BridgeCheck, and support, BridgeBack and completion to the lesson workspace. Insights remains a separate read-only view. Restore never submits an answer, evaluates, generates a lesson or extends expiry. A saved diagnosis awaiting continue can advance explicitly without re-evaluation. Locked answers require explicit evaluation. Invalid handles return 404. Storage and transport outages return 503 and preserve the cookie. A competing write returns 409.
- Recovery requires the same valid cookie, database and private gateway. Lost cookies and old process-only mappings cannot be reconstructed. Memory-only development remains volatile. The browser cookie may briefly outlive the material. Database expiry wins.

## Apply and roll back

After separate hosted approval, verify backups and migrations 001 and 002, then apply 003 once as migration owner before enabling the matched API and web builds. Verify RLS, denial for PUBLIC, anon and authenticated, and bridge_runtime membership for the restricted server login. Runtime may read, insert and delete mappings and update only metadata, attachment, revision and lease fields. Keep the schema outside public APIs. Confirm scheduled owner cleanup calls bridge_private.purge_expired(). The migration updates the function but installs no scheduler.

For rollback drain writers, revert both services together and preferably leave the additive table until active handles expire. Older web builds cannot resolve these cookies. To remove the schema change after expiry, run the following as owner. Dropping the mapping invalidates any remaining handles. Session snapshots and resource grants are retained.

```sql
BEGIN;
CREATE OR REPLACE FUNCTION bridge_private.purge_expired() RETURNS void
LANGUAGE sql SECURITY INVOKER SET search_path = '' AS $$
    DELETE FROM bridge_private.resources WHERE expires_at <= now();
$$;
REVOKE ALL ON FUNCTION bridge_private.purge_expired() FROM PUBLIC, anon, authenticated;
DROP TABLE bridge_private.workspaces;
COMMIT;
```

## Local evidence

From apps/api, the repository interpreter ran python -m pytest -q -W error with a workspace --basetemp. 426 passed. The first run had two temp-directory permission errors. The first browser run exposed an incorrect 409 classification. The gateway now sends the observed revision and duplicate locked submissions report concurrent_request. The final isolated Playwright Chrome run passed 72 tests with four opt-in live cases skipped. The test API used memory storage with generation blocked. Isolated Next.js production build, typecheck and lint passed after including the demo JSON fixture in the build copy.

For the opt-in SQL checks run python -m evaluation.workspace_smoke from apps/api with BRIDGE_TEST_DB_URL targeting a fresh disposable loopback TLS cluster with a database name, administrative privileges and no application roles. It creates roles and applies migrations. Destroy the cluster afterward. Never target shared infrastructure. Local PostgreSQL 18 passed restricted access, independent pools, setup, clarification, results, lessons, BridgeBack, immutable baseline and snapshots, duplicate attachment, stale revision, lease takeover, expiry, purge and deletion during attachment and edit.

A temporary local harness also restarted Next.js alone, FastAPI alone and both with the same HTTP client and a synthetic Hindi Biology revision-4 workspace. The authorized GETs restored identical locked snapshots, metadata, revision and expiry. API downtime returned 503. Actual process restarts were exercised at revision 4. Other stages used independent PostgreSQL pools and deterministic fixtures.

## Hosted acceptance procedure · pending approval

1. Use an isolated staging project, synthetic materials and a private API. Verify restricted role and gateway denial, TLS, fixed expiry and scheduled cleanup. Use an approved deterministic test profile for later stages or separately authorize provider calls.
2. Record redacted stage, revision, expiry and snapshot equality before and after frontend, API and combined restarts. Cover setup, locked answers, clarification, diagnosis, support selection, cached lessons, transfer and complete insights. Require zero generation and zero state changes on every restore.
3. Race two workers, interrupt an owner, wait for lease expiry and verify that stale commits fail. Revoke during generation and replay the old cookie. Require no resurrection. Verify an unrelated browser cannot read results.
4. Simulate storage unavailability, recover with the same cookie, then test natural expiry and physical purge. Verify the offline demo never reads the pilot workspace. Record evidence without secrets, identifiers or answers.
