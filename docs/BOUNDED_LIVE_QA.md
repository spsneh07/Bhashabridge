# Phase 5F.2 | Bounded provider verification

BUG-004 is open. This procedure grants no live authorization. Use synthetic data only.
From the repo root with the existing API environment, run these offline checks first.

```powershell
python scripts/stage2c_journey_qa.py
python scripts/stage2c_journey_qa.py --mock-verify
python scripts/instrumented_live_api.py
```

The first and third commands print the plan. The second rehearses the two original
full synthetic journeys (21 mock calls). The live control A1 stops after BridgeCheck.
For offline Chromium use `scripts/mock_qa_api.py` with the same loopback setup below
and omit the browser live arguments. Mock summaries carry `MOCK_PASS` or `FAIL`.

## R-03 custom material

Run `python scripts/instrumented_live_api.py --custom-material` for an offline plan.
The separate CUSTOM case uses an original synthetic English passage on osmosis.
The launcher calls the existing paste ingestion function by default. Optional
`--material-file PATH` accepts only a UTF-8 text file or single-page PDF whose
extracted words match the launcher's PASSAGE exactly. Never use learner files.
The deterministic case matrix excludes CUSTOM.

Only after explicit approval and the billing checks below, add both
`--authorize-live CUSTOM --verified-billing` to the custom command. Use the existing
local memory environment, private gateway token and credential. Leave GEMINI_MODEL
unset or set it to gemini-3.1-flash-lite. This one-shot run opens no HTTP listener.
It allows one validated SelectedPair construction, independent Review, Semantics
and Recognition. Expected scores are 2 and 0 with a term-only recommendation.
The product excludes custom sources from lessons and transfer. Acceptance checks
that restriction and cannot certify a completed BridgeBack journey.

Allow at most six generation attempts and six countTokens checks within 240 seconds.
Each attempt reserves 8,192 input and 2,048 output tokens including thinking.
The ceiling is 30,720,000 nanodollars at repository rates. Failed preflights,
retries and unknown upstream completions retain their reservations. The 25 s
transport timeout, 75 s shared operation deadline and two-transient stop apply.
Only sanitized events and successful acceptance metadata go to
`.runtime/qa/<run-id>/`. An ABORT exits nonzero and grants no new allowance.

## One case per authorized process

| Case | Browser script prefix | Mode | Baseline concept/term | Expected generations | Generation cap | Seconds |
|---|---|---|---|---:|---:|---:|
| A1 | stage2c | bio-hi | 2/0 | 5 | 8 | 240 |
| B1 | stage2c | math-hinglish | 0/0 | 11 | 16 | 480 |
| C1 | physics | en-voltage | 2/0 | 8 | 10 | 480 |
| C2 | physics | hi-current | 0/2 | 11 | 13 | 480 |
| C3 | physics | hinglish-resistance | 0/0 | 11 | 13 | 480 |
| C4 | chemistry | en-first | 2/0 | 8 | 10 | 480 |
| C5 | chemistry | hi-second | 0/2 | 11 | 13 | 480 |
| C6 | chemistry | hinglish-tie | 0/0 | 11 | 13 | 480 |

A1 and C use gemini-3.1-flash-lite. B1 pins gemini-3.5-flash-lite for historical comparison.
B1 requires distance_as_speed. B1 and C require complete Insights and a distinct
2/2 transfer. The QA launcher seeds local candidate scenario cursors before starting
a single worker. It never enables an adapter. No mock scenario endpoint is needed live.

## Supported case evidence (5F.5A)

A1 and B1 require deterministic construction provenance on each assessed session. Local construction consumes no provider request. Record only allowlisted response schema names from actual requests. A1 requires five successful operations in order.

1. Independent question review (`Review`)
2. Application localization (`Translation`)
3. Localization review (`Review`)
4. Application evidence (`Semantics`)
5. Terminology evidence (`Recognition`)

B1 adds a lesson plan and the same five operations for BridgeBack, for eleven nominal successes. Existing span repair must immediately follow the corresponding evidence request. Transport attempts and repairs still consume the original budget. A missing review, wrong schema, mock provider, mismatched model, missing provenance or wrong score cannot pass. The C cases retain their previous requirements.

### Per-call reconciliation (5F.5B.1)

The QA launcher identifies a logical call by operation trace ID and first attempt number.
Acceptance consumes the ordered log exactly once against session usage, counting shared
BridgeBack generation once. Each unique call requires matching model, operation, axis,
schema and preflight count across its attempts. A recovered call has one preceding
connection failure or HTTP 500/502/503/504 and one terminal success. Two consecutive
failures still close the run. Failed attempts retain their reservation and preflight
count. Provider usage and version are unavailable for those attempts and must be absent
or null. Successful input and total tokens must match session usage, including matching
candidate and thinking counts when supplied. Missing identities, extra attempts and
inconsistent evidence fail closed. Historical logs cannot substitute for a new run.

### Semantic repair reconciliation (5F.5B.3)

Each BridgeCheck or BridgeBack evaluation uses one request trace across both axes.
Logical call ordinals include transport attempts. An initial failure must identify
one or more distinct fields checked by semantic.py (source_key, student_answer_span,
or application-only reasoning_quote). The next logical call must be a verified
SpanRepair on that trace, operation and axis. Every repair requires that failure.
Only one repair is allowed per evaluation. A recovered transport retry remains part
of its original call. B1 can repair once in each evaluation and must share the full
Review, Translation, Review transfer history between parent and child sessions.

### Runtime evidence closure (5F.5B.5)

For A1/B1, workspace setup (routes.py), each evaluation (workflow.py), lesson
and transfer setup (learning.py) each create one Gemini instance per request.
Each operation owns a distinct 24-character lowercase hexadecimal trace. Its
first call starts at ordinal 1. Advance by one plus the recovered retry count
after every logical call, including repairs. live.py allows two transport retries
per instance across all its calls. Separate instances have independent allowances.
The consecutive failure stop and overall case cap still apply.

The B1 parent ends with the three transfer setup calls. The child starts with
the identical ordered calls and contains only BridgeBack evaluation calls after
them. Count the setup once. Each finding must match its assessed concept and
nonempty excerpt ID. Both attempts use the case language, concept and same source.

Before preflight the run retains a separate in-memory reservation for each attempt,
including run, ordinal, model, operation, axis, logical ID, schema and reserved_nusd.
Require exact agreement with the ordered events and the case rate, including
failed transports. Remaining funds must equal unused slots times the reservation.

From apps/api run `python -m pytest -q tests/test_qa_budget.py tests/test_qa_counter.py`.
The reconstructed 119 probes share fixtures in test_qa_budget.py. The original
60 and 43 extended cases use test_assessment_gate, with source and concept
checked independently. The 16 operational checks use test_limits,
test_concurrent_requests_fail_closed, test_acceptance and the B1 log and replay
checks in test_assessment_gate. The suites also exercise additional cases.

## Bounds and prerequisites

- Get explicit owner authorization for the named case, model, synthetic inputs,
  time, generation requests **and separate countTokens requests**. Run sequentially.
  Never reuse approval for another process, restart, manual retry or follow-up.
- Each generation attempt reserves the full 8,192 input and 2,048 output tokens
  including thinking before any HTTP request. One countTokens preflight uses the
  actual SDK generation payload, including system instruction and response schema.
  Over-limit, missing or rejected counts block generation. No reservation is refunded.
  Each transport retry, regeneration, review, translation or repair consumes a new slot.
- Each case permits at most its cap in count requests and again in generations.
  One pass through the table permits 76 expected generations, at most 96 generations
  plus 96 counts (192 HTTP requests), and 3,600 seconds summed across cases.
  No shared allowance across server restarts. A process is closed to new calls at
  its monotonic deadline. The browser uses 105-second operation waits within that limit.
- **Per-process budget limitation (operator responsibility):** Each `Run` tracks its
  budget in memory inside a single process only; there is no distributed ledger or
  cross-process cap. Operators must authorize each case explicitly, never restart
  or retry a failed/interrupted process under the same approval, and maintain the
  cumulative request/cost allowance manually across sequential authorized runs.
  Legacy `scripts/stage1_live_qa.py --execute` is disabled; use only
  `scripts/instrumented_live_api.py --authorize-live CASE --verified-billing`.
- Rates in the repository are planning assumptions. Before using `--verified-billing`,
  verify the provider contract for this account and pinned model. Require free counts,
  an authoritative count covering every billed input token, a hard maxOutputTokens
  limit including thoughts, no other charges and rates at most USD 0.25/1.50 per
  million input/output for 3.1 or 0.30/2.50 for 3.5. If any condition is uncertain,
  **do not authorize execution**. The flag is operator attestation. The harness
  cannot inspect account terms or impose a provider billing limit.
- Reservations are 5,120,000 or 7,577,600 nanodollars per slot respectively.
  One pass reserves at most USD 0.5308416 against the proposed USD 0.60 ceiling.
  Stop if provider usage or reported model disagrees. A failed call can still be billed.

## Local execution after separate authorization

1. Use a clean local development/test environment. Unset hosted, staging and database
   variables. Share a fresh random gateway secret of at least 32 characters via
   `BRIDGE_GATEWAY_TOKEN` only between the three local processes. Supply the Gemini
   key only to the live API process. Never print keys. Use a dedicated browser profile.
2. Start the local web app on 127.0.0.1:13000 with `BRIDGE_ENV=test` and
   `API_BASE_URL=http://127.0.0.1:18001`. Use the same API URL in the browser runner.
   C cases require existing development opt-ins for the relevant subject in the API
   and the matching NEXT_PUBLIC flag at web build time. Never change production gates.
3. After verifying the constraints above, the API command shape is
   `python scripts/instrumented_live_api.py --authorize-live CASE --verified-billing`.
   Use the printed run_id and check the case and model. The clock starts at launch.
4. From the repo root use `node scripts/PREFIX_browser_journey.mjs MODE --authorize-live RUN_ID`.
   Substitute the table entries and the exact run ID. Use only the matched local app.
   Stop both services after the case. Review evidence before any further authorization.
5. Verify the exclusive `.runtime/qa/RUN_ID/` directory. Require matching
   `events.jsonl`, `acceptance.json` and `browser/*summary.json`. Check every event,
   model, attempt sequence, scores, scientific key, source, Unicode, language and
   transfer. The browser directory contains synthetic answers and screenshots.
   Keep all these files local. An incomplete run, stale summary, mock, missing event,
   mismatch or browser error cannot close a gate.

Stop on two consecutive transient generation failures, any quota/authentication error,
preflight failure, deadline, unresolved provider failure, invalid scientific result,
unverified evidence, lost answers or unexpected routing. No model switch or silent
retry of a journey. The API retains production retry policy inside the stricter QA
budget. A successful run establishes that case only. Educator and release approvals
remain separate.

The standalone smoke and Stage 2 comparison tools default to dry-run and require
`--authorize-live` for their separate protocols. Their calls are outside this matrix.
Do not combine them with a case authorization.
