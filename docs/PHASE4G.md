# Phase 4G.1–4G.4 · durable anonymous workspaces

22 December 2026 IST · base 79fafe3 · local verification only

## Data and authority

[Migration 003](../db/migrations/003_workspaces.sql) adds one private workspace per material. The browser keeps a random 256-bit HttpOnly, SameSite Strict handle with Secure outside loopback. The display language and setup ID never authorize reads. Next.js resolves the handle through the private FastAPI gateway on every request. A missing gateway secret disables workspace routes. The API derives a domain-separated session key from the handle. Its digest serves as both workspace primary key and attached session resource hash. The browser never receives that key in JSON. PostgreSQL stores hashes, display metadata, attachment state, revision, absolute expiry and temporary lease fields. The existing session JSON remains the only assessment snapshot.

The gateway authenticates service calls with X-Bridge-Gateway. Keep the API private, disable access logs and header/body capture, and require TLS across network boundaries. Browser mutations require same origin. Commands check the setup ID. The offline demo uses its separate fixture endpoint and never resolves a workspace. Pilot Biology and Mathematics packs still use normal assessment sessions.

## Persistence and recovery

- Registration binds an existing private material and inherits its fixed one-hour expiry. Upload and registration are separate. Interrupted setup can leave unreachable resources until cleanup. Replacement registration supplies the prior handle in X-Workspace-Key and previous_revision in the body. Both are required together. The service checks expiry, revision and lease and swaps mappings under one lock or transaction. Failure before commit leaves the old workspace intact. Historical resources expire on the original schedule. A lost response after commit can leave the new capability undelivered. Deploy the API before the updated gateway. Explicit same-origin DELETE /api/material requires X-Setup-Id, revokes the mapping, removes its material and session together and clears cookies. No deletion UI was added.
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

## Hosted lifecycle acceptance · 23 December 2026

The owner-reported hosted acceptance checks passed using synthetic test
records. Migration 003 was applied. Restricted `bridge_app` login, verified
TLS mode (`verify-full`), and API startup passed. An application-schema backup
and an isolated restore passed. Cron job 1 was scheduled every minute; the
owner confirmed Cron corroboration for the observed expiry and purge.

Hosted delete acceptance passed at `62ef1c8`. All three restart scenarios
(Next.js only, API only, and both services) passed. Concurrent submissions
returned 200/409 as expected; a write using a stale lease returned 409.
Isolation, deletion and replay protection passed. The natural-expiry test
passed with the original one-hour TTL preserved:

- Created: `2026-12-23 15:25:45.660137 UTC`.
- Expired: `2026-12-23 16:25:45.660137 UTC`.
- Replay returned 404 at `2026-12-23 16:25:47.610269 UTC`, while the workspace
  and resources still existed (workspace count 1, resource count 2).
- Subsequent physical purge left workspace count 0 and resource count 0.

**Scoped hosted lifecycle acceptance is complete** for the checks documented
here. The following additional owner-reported hosted UI checks accept the
specific synthetic registration and recovery paths exercised; they do not
establish general registration, all-stage browser recovery, or production
deployment acceptance.

### Hosted UI integration acceptance · 23 December 2026

The owner reported hosted API and web startup passed. Two synthetic UI paths
were exercised:

- Normal synthetic PDF registration and UI recovery restored revision 0
  unchanged.
- UI recovery of a predefined locked assessment restored revision 4
  unchanged.
- Authenticated deletion succeeded for each scenario, and storage was empty
  after each deletion.
- Provider attempts: 0.

**Scoped hosted Phase 4 integration acceptance is complete** for these two
synthetic UI scenarios and the lifecycle checks above. This is not full
registration or recovery acceptance. Live PDF question generation was not
tested.

### Evidence boundaries and remaining limitations

- The acceptance used synthetic fixtures, not real learner data or
  educator- or learner-reviewed content. No educational efficacy validation
  was performed.
- Browser validation covered Chrome contexts only; it does not establish
  behavior in other browsers or full recovery across all workflow stages.
- Deployed HTTPS cookie security remains pending.
- The CA's trust chain/fingerprint was not independently verified outside
  the configured environment. `verify-full` passed, but independent CA
  verification remains a limitation.
- Cron monitoring and alerting remain pending; owner-confirmed corroboration
  for this purge does not establish ongoing scheduler health.
- BUG-004 provider availability remains unresolved. These persistence and
  deletion checks do not qualify Gemini reliability or provider recovery.
- An earlier intermittent hosted startup failure remains unexplained.

No secrets, private connection details, learner records, or payloads are
included in this report.
