# BUG-004 · Provider reliability and diagnostic recovery

21 December 2026 · Based on the accepted Phase 4F checkpoint `d5c27ea`. Manual live acceptance remains blocked pending explicit approval for controlled verification.

## Evidence and limits

The owner reported repeated failure evaluating the Hindi Biology demonstration. Three backend records identified application extraction failures, in order, with service unavailable at 21.533 s and provider timeout at 20.486 s and 60.491 s. These were FastAPI elapsed times with local HTTP 503. None reached the gateway's 95 s limit. The historical provider statuses, request counts, quota conditions and cause of the longest delay cannot be reconstructed. The earlier read-only inspection found revision 4, TERMINOLOGY_SUBMITTED, both responses present, no diagnosis and no transfer. The expected 2/0 remains a hypothesis until independently evaluated.

The failing edit never committed the provider call history. The old deadline check ran only before calls. Revision checking alone prevented stale commits but allowed two concurrent workers to start inference. QA-4F-01 showed lesson copy while evaluating an assessment.

## What changed

Provider attempts now emit allow-listed key/value logs independently of database writes. A server-created correlation ID connects attempts to the final HTTP operation, including errors after a successful SDK response. The attempt counter spans application, terminology and any verified repair. Retry flags and final retry totals separate transport retries from distinct model tasks. An HTTP response hook reads only the status number. Missing status stays unknown. No request body, credentials, session key, provider payload, arbitrary exception string or source material is included.

Synthetic illustration only, with deliberately fictional timings and correlation ID

```text
generation_attempt id=000000000000000000000001 operation=bridgecheck axis=application attempt=1 model=gemini-3.1-flash-lite retry=False duration_ms=150 elapsed_ms=155 remaining_ms=64845 upstream_status=503 category=service_unavailable eligible=True decision=retry
generation_attempt id=000000000000000000000001 operation=bridgecheck axis=application attempt=2 model=gemini-3.1-flash-lite retry=True duration_ms=20000 elapsed_ms=20705 remaining_ms=44295 upstream_status=unknown category=read_timeout eligible=False decision=stop
generation_outcome id=000000000000000000000001 operation=bridgecheck attempts=2 outcome=failure category=provider_timeout retries=1 status=503 elapsed_ms=20730
```

An attempt describes the SDK invocation, including local preparation and cleanup. It cannot establish that the remote service received, completed or billed a request. The final outcome includes the API transaction and validation. A successful HTTP exchange can still produce invalid structured output, a schema error, unsupported semantics or invalid evidence. Existing validation errors retain their specific internal categories. Transport telemetry distinguishes connection and read timeouts, network failures, gateway failures, service availability, rate limits, configuration and unknown failures. The gateway continues forwarding only safe learner categories.

## Deadline and retries through Phase 6R.2B

| Boundary | Previously | Corrected behavior |
| --- | --- | --- |
| SDK request | 20 s transport timeout, one SDK attempt | 25 s transport timeout, one SDK attempt. QA token counting uses the same timeout |
| Generation operation | 65 s checked before dispatch | 75 s shared across axes, calls and backoff. Await the SDK coroutine under the remaining deadline, cancel cooperatively and reject late results |
| Application retries | Up to two across the operation | Same cap. Admit a retry only with room for delay and a full 25 s request. Recheck after waiting |
| Next.js and browser | 95 s per gateway fetch, 125 s BridgeCheck and 115 s BridgeBack POST | Unchanged. Browser GET limits remain 15 s and 20 s respectively |

Connection errors, connection timeouts, eligible generation read timeouts and HTTP 500/502/503/504 can retry. A 429 requires Retry-After. Invalid guidance or a delay above five seconds stops retries. Otherwise wait the larger of provider guidance and 0.5/1 s exponential delay, plus up to 250 ms jitter. Invalid model output and authentication failures stop immediately. Subsequent dimensions use the remaining budget. QA retains every reservation, stops after two consecutive transients and limits each operation to the remaining journey time. Its 105 s browser wait exceeds the gateway fetch limit by 10 s.

Cancellation bounds the local asynchronous generation wait. Client construction, OS scheduling, cooperative cleanup, database access and gateway follow-up calls can add wall time. No worker is detached to finish inference in the background. Remote cancellation is not guaranteed. The production adapter uses Python 3.11+ asyncio.timeout and was tested with Python 3.12. Injected synchronous test clients have pre/post deadline checks.

## Concurrency and recovery

The UI locks actions immediately, disables the button and announces separate reasoning and term checks. The gateway retains its busy flag. A process-local reservation now spans the read, evaluation and commit or rollback for each session, including BridgeBack. Overlap returns concurrent_request (409) before extraction. Other sessions do not share a generation lock. The database still uses optimistic revisions without holding a transaction open during inference. Separate API processes can still initiate duplicate work.

A stale evaluation after success remains a 409. The UI reads the saved snapshot and restores the next step or completed result without regenerating. Explicit retry after failure starts fresh extraction from locked answers. No partial findings or intermediate model output are cached. Both original answers must be locked on a restored snapshot with the same workspace ID and state before the UI claims they are saved. The retry button is explicit in all three languages. Setup, assessment, BridgeBack and lesson timeout or availability messages use their respective contexts. Unconfirmed recovery asks the learner to check progress. Expiry and reassessment isolation remain unchanged.

## Deterministic verification

The API suite used the project virtual environment from apps/api with `python -m pytest -p no:cacheprovider --tb=short`. All 375 collected tests passed, including 16 new reliability cases. The existing 54 Insights cases and semantic rejection tests passed. New tests use simulated clocks, the actual SDK with an HTTPX mock transport, cancellable fake I/O and the PostgreSQL edit method with in-memory snapshots and simulated revisions. They check timeout rollback, privacy, duplicate rejection, explicit retry, result restoration and independent transfer isolation. No live SDK request or hosted database access was needed.

The isolated web copy omitted environment files, used separate build output and ran `npm.cmd run typecheck`, `npm.cmd run lint`, `npm.cmd run build` and `npm.cmd run test -- --reporter=list`. Playwright targeted Chrome on loopback port 3057 and the memory API on 8057 after HTTP preflight. Of 72 collected tests, 68 passed, zero failed and four live cases were skipped. The nine new cases cover three languages, both checks, processing, double clicks, confirmed and unconfirmed recovery and separate setup and lesson messages. The 390px language-selection test passed. Historical screenshots and the running owner services were left intact. Git whitespace checks passed.

Intermediate runs exposed two fixture issues. The first concurrent test returned a callback instead of executing it (372 passed, two failed). The first browser run still selected the original button after a failure (66 passed, two failed, four skipped). The corrected test requires the localized retry button for subsequent attempts and retains the saved-state and reload assertions.

## Controlled live verification proposal

1. Obtain owner permission for live inference, any hosted writes and service restart or a separate live instance. Preserve the current workspace. A restart can lose its in-process gateway handle. Never extend expiry.
2. Use the same browser only if the workspace is still authorized and targets the corrected build. Otherwise obtain approval for one new synthetic session. Check the revision and both lock flags without reading answer content.
3. Evaluate one synthetic Hindi Biology language-gap example once. Watch only generation_attempt, generation_failure and generation_outcome records in the corrected service log. Compare the correlation ID, status, axis, elapsed time and retry count. Stop on a quota or configuration failure.
4. On a transient failure, confirm no partial result and unchanged revision before considering one owner-approved explicit retry. On success, check the independently produced scores and finding, refresh to confirm restoration and verify no additional inference. Record deviations without changing scoring. Keep BUG-004 open until live evidence is reviewed.

## Dec 21, 2026 IST - BUG-004 controlled live verification

One authorized synthetic Hindi Biology BridgeCheck on 5cfbde8 failed during application assessment. Gemini returned 504, 503 and 503 across three SDK attempts including two automatic retries. FastAPI returned 503 service_unavailable after 26.928 s (26.937 s through Next.js). Both exact responses remained locked at revision 4, TERMINOLOGY_SUBMITTED, with no diagnostic result. BUG-004 remains open and manual acceptance blocked. No manual retry or intervention. The corrected services remain running. The original workspace cannot resume and the isolated verification client has closed. Further live evaluation requires owner approval.

The old frontend and API stopped via Ctrl+C. No Hindi revision-4 row was found before shutdown. An existing matching revision-6 record was excluded. Restarting Next.js cleared the in-process gateway vault. No capability was reconstructed or expiry extended. Production build succeeded, health, home and pilot returned 200, and an unauthenticated private route returned 403. The authorized gateway created one fresh predefined Biology demo session using hosted PostgreSQL. Browser access was blocked by privacy review, so an isolated HTTP client exercised the production gateway.

| BridgeCheck application attempt | Duration | Remaining | HTTP | Category | Decision | Approximate gap to next attempt |
|---|---:|---:|---:|---|---|---:|
| 1 | 19.804 s | 45.183 s | 504 | gateway_timeout | retry | 0.524 s |
| 2 | 2.454 s | 42.205 s | 503 | service_unavailable | retry | 1.160 s |
| 3 | 2.559 s | 38.486 s | 503 | service_unavailable | stop | none |

Gaps include backoff and overhead, calculated from rounded elapsed and duration fields. Exact sleep durations were not logged. All attempts used gemini-3.1-flash-lite within the shared 65 s budget. One operation trace ended in failure. No terminology inference or duplicate operation appeared. Concurrent rejection was not exercised live.

A same-client GET restored both lock flags without further inference. Read-only PostgreSQL inspection found one new Hindi session in the run window, still valid with no evidence, recorded successful calls, scores, outcome, recommendation, selection or lessons. The expected 2/0 LIKELY_LANGUAGE_GAP and TermBridge recommendation remain unverified. The saved state supported recovery while the client was open. No browser handoff is available. This run establishes the observed upstream statuses only, not the cause of earlier failures.

## 29 December 2026 | Phase 6R.4B sequential retry recovery

After a validated live application observation, a terminology timeout, operation deadline,
unavailable service or rate limit may leave one private observation in the serving process.
An explicit retry still needs the locked session in TERMINOLOGY_SUBMITTED and the usual
evaluation slot, revision and lease checks. No failure writes a partial diagnosis or
advances a workspace revision. The entry is separate from session snapshots and API views.

Each store holds at most 128 observations keyed by a digest of the session capability.
Reuse ends 90 seconds after application completion or when session access expires,
whichever comes first. Repeated failures never extend the window. The API schedules
idle cleanup after transient terminology errors. Eviction, a process change or a full
store can cost another application call. No recovery data goes to PostgreSQL.

Match the store revision where available, workspace material identity, session start,
both answers, full question pair and source, language, generation mode, model, adapter
flags and evaluation version. Bump EVALUATION_VERSION for incompatible prompt or rule
changes. Recheck the frozen observation against current text, source and misconception
rules. A repaired application consumes the repair allowance on reuse. Clarification
continues to use the existing completed evidence path. Only both validated axes can
produce a finding. Thresholds and scoring are unchanged.

The outcome log adds application_recovery=hit, miss or none. Count actual attempts
per operation. A hit creates no synthetic usage or retry. The bounded QA launcher
disables recovery to retain same-trace, ordered reservation and repair reconciliation.

Offline acceptance requires identical final scores and evidence, unchanged failed
revision, one terminology call on a hit, no second repair after a repaired application,
and a miss on changed inputs, revision, configuration or expiry. Live acceptance remains open.
