# Phase 4H.1 | Owner database security runbook

23 December 2026 · hosted owner acceptance recorded against 15445d8, with
delete acceptance at 62ef1c8. Scoped hosted lifecycle acceptance is complete.
This supersedes the earlier statement that no hosted action had been
performed. Do not copy secrets or private connection details into this
report. Normal registration, browser UI recovery, and production deployment
acceptance are not claimed. Ongoing Cron monitoring remains pending;
BUG-004 remains unresolved.

## 1. Establish a recovery point before changes

Confirm the project and isolated staging target in the authenticated operator console. Record server version, backup timestamp in UTC, restore window, recovery time objective and operator. Check [Supabase backup coverage](https://supabase.com/docs/guides/platform/backups) for the actual plan. Require a successful backup and a rehearsal on an isolated restore before changing staging. Block application traffic, outbound provider access and scheduled jobs on the restore. Check private tables, policies, roles, function ownership, expiry indexes and aggregate counts by kind against the backup time. Verify custom login credentials separately after restore. Do not print payloads, connection strings, hashes or passwords. Keep restored expired rows inaccessible and preserve original timestamps. Backup retention is separate from the one-hour application TTL.

The earlier 4G.5 observation was six expired resources, no active rows,
migrations 001/002, no 003, no restricted login and no pg_cron. Subsequent
owner-side acceptance reports migration 003 applied, restricted login and
startup verified, and an approved backup/isolated restore completed. The
cleanup schedule is Cron job 1, every minute. The owner confirmed Cron
corroboration for the successful natural-expiry and purge results below.
Treat this as scoped acceptance, not proof of continuing scheduler health.
Do not run local smoke utilities against hosted databases.

## 2. Establish verified administration access

Use [Supabase connection instructions](https://supabase.com/docs/guides/database/psql) and the authenticated project's certificate settings to obtain the correct CA for the selected endpoint. Verify its fingerprint independently with the operator, install read-only outside the repository and use the exact DNS hostname. Prefer direct port 5432 or a verified session pooler on 5432. Stop on issuer or hostname errors. Never trust a certificate copied from an unverified connection or downgrade [verify-full](https://www.postgresql.org/docs/17/libpq-ssl.html).

In a separate owner terminal use psql 17 with password prompt. Substitute nonsecret endpoint details only. Use the project's owner account exclusively for administration. Keep that secret in the operator vault and remove the old owner DSN from application settings and local application files after secure transfer. Rotate it if it was shared with services.

```text
psql -X -W -v ON_ERROR_STOP=1 "host=<dns> port=5432 dbname=postgres user=<owner-login> sslmode=verify-full sslrootcert='<absolute-ca-path>' gssencmode=disable"
\conninfo
```

After migration approval, verify 001/002 and the absence of bridge_private.workspaces. Apply [003](../db/migrations/003_workspaces.sql) once as owner from repository root with `\i db/migrations/003_workspaces.sql`. Never rerun 001/002 on the existing project. Verify the private schema remains outside exposed API schemas. Require RLS with only the reviewed runtime policies, no grants for PUBLIC, anon or authenticated, and the original one-hour resources default.

## 3. Provision once, after separate approval

In the owner session first check that bridge_app is unused and bridge_runtime is the reviewed NOLOGIN role. Stop on any conflict. PostgreSQL 17 [membership options](https://www.postgresql.org/docs/17/sql-grant.html) allow explicit role selection without inheritance. Use a new random password from the secret manager at the interactive prompt. Never paste a password into SQL, terminal arguments, tickets or logs.

```sql
BEGIN;
CREATE ROLE bridge_app NOLOGIN NOINHERIT NOSUPERUSER NOCREATEDB NOCREATEROLE
  NOREPLICATION NOBYPASSRLS CONNECTION LIMIT 8;
GRANT CONNECT ON DATABASE postgres TO bridge_app;
GRANT bridge_runtime TO bridge_app WITH INHERIT FALSE;
GRANT bridge_runtime TO bridge_app WITH SET TRUE;
GRANT bridge_runtime TO bridge_app WITH ADMIN FALSE;
COMMIT;
```

In psql run `SET password_encryption = 'scram-sha-256';`, then `\password bridge_app`, then `ALTER ROLE bridge_app LOGIN;`. Do not grant direct schema, table, function, scheduler or owner rights. Eight connections allow two four-connection pools. Confirm capacity before increasing worker count.

## 4. Configure the private API only

Set BRIDGE_ENV=production (or staging), BRIDGE_RUNTIME_DB_URL, BRIDGE_DB_CA_FILE and BRIDGE_GATEWAY_TOKEN in the service secret manager. Use the absolute path to the mounted trusted CA file and a gateway token generated from at least 32 random bytes. Only the Next.js server receives a matching gateway token. No database secret belongs in the web project or a public variable. The runtime URI format is `postgresql://bridge_app:<encoded-password>@<dns>:5432/postgres?sslmode=verify-full`. For a session pooler use `bridge_app.<project-ref>` as the username. Encode the password once inside the secret manager. Keep owner, test and legacy SUPABASE_DB_URL values out of the API environment.

For local startup the launcher reads the runtime URL and CA path from process settings or ignored root .env. Set BRIDGE_ENV in the process environment. Explicit -MemoryOnly is for local development. Unmarked development without a DSN can use memory. Set the deployment marker explicitly on every host. Render and common production markers also disable memory fallback. The isolated loopback SQL test exception is unavailable through runtime configuration.

Before releasing traffic, connect as bridge_app using the same verified psql command. Run this read-only check. Expected rows are true/false/false followed by true/true/true/false/false.

```sql
BEGIN READ ONLY;
SELECT session_user='bridge_app', has_schema_privilege('bridge_private','USAGE'),
       has_database_privilege(current_database(),'CREATE');
SET LOCAL ROLE bridge_runtime;
SELECT current_user='bridge_runtime', row_security_active('bridge_private.resources'),
       row_security_active('bridge_private.workspaces'),
       has_column_privilege('bridge_private.workspaces','expires_at','UPDATE'),
       has_function_privilege('bridge_private.purge_expired()','EXECUTE');
ROLLBACK;
```

After startup approval, verify the API opens the pool and starts successfully. Each new connection checks actual login, role membership, ownership, grants and RLS in a read-only transaction. Test wrong CA, wrong hostname, missing token and owner credential rejection in isolation. Do not weaken checks for poolers that change session identity. The offline demo remains stateless. Production startup still requires healthy storage.

## 5. Schedule expiry only after deletion approval

Check for an external scheduler first. Choose one scheduler. With owner approval enable [Supabase Cron](https://supabase.com/docs/guides/cron/quickstart) in Integrations. As the reviewed function owner verify the invoker function only deletes rows with expires_at <= now() from both private tables, and ensure the job name is unused. Never give cron rights to bridge_app. Run once and record the returned numeric job ID.

```sql
SELECT cron.schedule('bridge-expiry-v1', '* * * * *',
                     'SELECT bridge_private.purge_expired()');
```

Check the job in the dashboard and inspect the last five statuses without printing command text. Alert on failed runs or no success for three minutes. Verify an approved synthetic record becomes inaccessible at its original expiry, then disappears on the next successful pass. No timestamp refresh or grace period is allowed. Physical removal can lag by a schedule interval or longer during outages.

```sql
SELECT status, start_time, end_time FROM cron.job_run_details
 WHERE jobid = :job_id ORDER BY start_time DESC LIMIT 5;
SELECT count(*) FILTER (WHERE expires_at <= now()) AS expired,
       count(*) FILTER (WHERE expires_at > created_at + interval '1 hour') AS excessive
 FROM bridge_private.resources;
SELECT count(*) FILTER (WHERE expires_at <= now()) AS expired,
       count(*) FILTER (WHERE expires_at > created_at + interval '1 hour') AS excessive
 FROM bridge_private.workspaces;
```

Set the psql variable with `\set job_id <recorded-number>`. Verify the job identity before using it. Expected excessive counts are zero.

## 6. Rollback and verification

Drain writers and close all API pools. With owner approval stop only the recorded job using `SELECT cron.unschedule(:job_id);`. Confirm it is absent and no run remains active. Restore the prior approved cleanup schedule if applicable. For credential rollback run `ALTER ROLE bridge_app NOLOGIN;` and `REVOKE bridge_runtime FROM bridge_app;`. Confirm no active bridge_app sessions in pg_stat_activity and fresh login denial. Keep traffic disabled until a verified restricted credential works. Never restore the legacy owner credential to the API.

Leave additive schema in place where possible. If separately authorized, follow the [003 rollback](PHASE4G.md) after handles expire. Verify the prior invoker function, resource counts, grants, expiry and RLS. Unscheduling cannot undo deletions. For data loss use the rehearsed isolated restore and owner-reviewed reconciliation, never reset expiry or reactivate revoked capabilities.

## Hosted lifecycle acceptance record · 23 December 2026

The owner reported the following hosted checks as passing:

- Migration 003 applied; restricted `bridge_app` login, `verify-full` TLS,
  and API startup passed.
- Application-schema backup and isolated restore passed.
- Cron job 1 was scheduled to run every minute; the owner confirmed Cron
  corroboration for the observed expiry and purge.
- Hosted delete acceptance passed at commit `62ef1c8`.
- All three restart scenarios passed: Next.js only, API only, and both
  services.
- Isolation passed. Concurrent submissions returned 200/409 as expected, and
  a stale lease returned 409.
- Natural expiry passed with the original one-hour TTL preserved. The record
  was created at `2026-12-23 15:25:45.660137 UTC` and expired at
  `2026-12-23 16:25:45.660137 UTC`.
- Replay returned 404 at `2026-12-23 16:25:47.610269 UTC`, while workspace
  count was 1 and resource count was 2. Subsequent physical purge left
  workspace count 0 and resource count 0.
- Deletion and replay protection passed; there were zero residual test
  records.

**Scoped hosted lifecycle acceptance is complete** for these checks. This
does not claim normal registration acceptance, browser UI recovery acceptance,
or production deployment acceptance.

These results are limited to direct synthetic fixtures and API-level recovery.
Browser validation used Chrome contexts only. Independent CA trust-chain or
fingerprint verification was not performed, so that remains a limitation
despite the successful `verify-full` configuration. Ongoing Cron monitoring
and alerting remain pending. BUG-004 provider availability is unresolved.

No secrets, connection strings, private endpoint details, learner data, or
test payloads are recorded here.

## Local evidence

453 backend tests passed with warnings treated as errors, including configuration rejection, mocked connection authorization, redaction and offline demo isolation. PowerShell syntax passed. These local checks did not exercise a database, TLS handshake, hosted role, scheduler, restore or migration. The separate owner-reported hosted lifecycle results are recorded above; ongoing Cron monitoring remains pending.
