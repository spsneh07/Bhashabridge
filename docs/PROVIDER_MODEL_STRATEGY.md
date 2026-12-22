# Gemini reliability strategy for BridgeCheck

21 December 2026 IST · reviewed at `2cb0f11` · Stage 1 results owner-reported

**Advance `gemini-3.5-flash-lite` and `gemini-3.1-flash-lite` to the proposed Stage 2 matrix only.** Treat 3.5 as the provisional candidate and 3.1 as the control. Do not advance 3.8 in this round after its reported 504. The two successful smoke results are one-case compatibility evidence, not an availability or accuracy ranking. No routing or rollout change is authorized.

The [controlled failure](BUG004_RELIABILITY_CORRECTIONS.md) had one application call and two retries (504, 503, 503) in 26.928 s. It establishes a reason to test different routing, not an availability ranking. No terminology inference occurred. Both answers survived at revision 4.

## Account inventory and lifecycle

One [SDK model listing](https://ai.google.dev/api/models) with the configured Gemini credential returned 75 entries using google-genai 2.34.0. The table covers the general Gemini text candidates and routing traps. Every ID below appeared with generateContent. IDs omit the models/ prefix. This verifies metadata visibility only. Serving entitlement, project tier, billing, available capacity, supported schema details and actual generation remain unverified.

| Listed ID | Status and interpretation |
|---|---|
| gemini-3.1-flash-lite | Stable control. Shutdown scheduled 7 May 2027. Google recommends 3.5 Flash-Lite. |
| gemini-3.5-flash-lite, gemini-3.6-flash, gemini-3.8-flash | Stable, structured output documented, no announced shutdown. [3.6](https://ai.google.dev/gemini-api/docs/models/gemini-3.6-flash) is previous generation at the same current standard text rates as 3.8. Omit from the small trial. |
| gemini-3.5-flash, gemini-3.7-flash | Route to 3.6 and 3.8 respectively. Do not count these as separate capacity. |
| gemini-2.5-flash, gemini-2.5-pro, gemini-4-argon | Deprecated. Documented redirects to 3.5 Flash-Lite, 3.8 Flash and Carbon respectively for applicable projects. |
| gemini-2.5-flash-lite | Stable with prior-use restriction. Listing alone cannot resolve eligibility. |
| gemini-3-flash-preview, gemini-3.1-pro-preview, gemini-3.1-pro-preview-customtools, gemini-3.1-flash-lite-preview | Preview identifiers, including historical entries. Exclude regardless of listing or retirement status. |
| gemini-flash-latest, gemini-flash-lite-latest, gemini-pro-latest | Moving aliases unsuitable for reproducible comparisons. |
| gemini-4-carbon, gemini-4-neon, gemini-4-hydrogen, gemini-helium, gemini-4-helium | Visible. Defer this family to separate compatibility review. Do not infer lifecycle or schema support from names. |

Other entries included Gemma, media, Live, embedding, research, robotics, agent and specialized endpoints. They are outside this text assessment comparison. See Google's [catalog](https://ai.google.dev/gemini-api/docs/models) and [deprecations and redirects](https://ai.google.dev/gemini-api/docs/deprecations). Recheck before the demo.

## Shortlist and cost trade-offs

Standard paid USD per million text input / output tokens including thinking, from [Google pricing](https://ai.google.dev/gemini-api/docs/pricing). No cached, batch or search discounts assumed.

| Model card | Input / output | Why test it | Main uncertainty |
|---|---:|---|---|
| [3.1 Flash-Lite](https://ai.google.dev/gemini-api/docs/models/gemini-3.1-flash-lite) | $0.25 / $1.50 | Cheapest control with historical structured results and known failure evidence | Recurrence of transient failures |
| [3.5 Flash-Lite](https://ai.google.dev/gemini-api/docs/models/gemini-3.5-flash-lite) | $0.30 / $2.50 | Stable successor designed for fast extraction and translation. Closest fit for two short evidence tasks. | Exact Hindi spans, negation and code-switching need direct comparison |
| [3.8 Flash](https://ai.google.dev/gemini-api/docs/models/gemini-3.8-flash) | $0.75 / $3.75 through Dec 31, then $1.50 / $7.50 from Jan 1, 2027 | Stable general Flash alternative for reasoning over source constraints and conflicting evidence | More expensive, potentially slower. No evidence it escapes Lite failures. |

All three cards document structured outputs. [Google's schema guidance](https://ai.google.dev/gemini-api/docs/structured-output) describes a JSON Schema subset. Valid JSON alone cannot establish source support. [Rate limits](https://ai.google.dev/gemini-api/docs/rate-limits) apply by project with model and tier differences. Check [active limits](https://aistudio.google.com/rate-limit?timeRange=last-28-days) for RPM, input TPM, daily limits and spend before approval. A free tier listing does not establish this project's remaining quota. Avoid simultaneous tests.

## Stage 1 smoke results

The owner reported three one-model requests. This review did not make additional
provider calls. See the detailed [smoke-test findings](PROVIDER_SMOKE_TEST.md).

| Model | HTTP / latency | Reported total tokens | Reported checks |
|---|---|---:|---|
| gemini-3.5-flash-lite | 200 / 1,750 ms | 889 | JSON, schema, evidence-copy, source and semantic passed; legacy scientific string assertion false |
| gemini-3.8-flash | 504 / 19,094 ms | Not reported | No structured result; operational failure |
| gemini-3.1-flash-lite | 200 / 3,094 ms | 888 | JSON, schema, evidence-copy, source and semantic passed; legacy scientific string assertion false |

The false scientific flag was caused by the smoke harness comparing the raw
prediction string to `"B"` while production `verdict()` normalizes equivalent
destinations through `destination()`. Deterministic fixtures confirm the
assertion defect; production semantic validation and the A/B scenario are
consistent. The exact model wording was not retained, and the reported token
totals lack input/output/thinking breakdown, so exact costs are unavailable.
The smoke harness now uses the production destination normalizer and makes
overall pass status depend on every mandatory check. This corrects evaluation
logic, not model output or production scoring.

## Compatibility at the checkpoint

- [Provider](../apps/api/app/live.py) reads GEMINI_MODEL per Gemini instance. [Local startup](../scripts/start-check.ps1) pins the control explicitly. [Routes](../apps/api/app/routes.py), [workflow](../apps/api/app/workflow.py) and [learning](../apps/api/app/learning.py) construct instances directly. Operation tags exist for logging, with no per-operation routing policy. Later, resolve an allow-listed profile once per operation and inject it into the existing adapter. Initially restrict model changes to BridgeCheck.
- The provider sends a system instruction, JSON data, temperature zero, application/json and Pydantic response_json_schema, then validates response text. [Google migration guidance](https://aistudio.google.com/docs/whats-new-gemini-3.6#api-changes) calls for omitting deprecated sampling fields on both alternatives. Preserve temperature zero for the control. Use candidate defaults initially. Never force minimal thinking on 3.8, which rejects it. Do not assume Interactions API behavior applies to generateContent. Local SDK config construction succeeded without temperature for Semantics, Recognition and Plan. This checks client types only. Test actual wire compatibility before changing startup.
- [Semantic extraction](../apps/api/app/semantic.py) separates application and terminology, checks exact contiguous evidence and S1, permits one restricted copying repair across axes, validates relevance, support and misconception, and derives the application verdict. [Engine](../apps/api/app/engine.py) classifies separate deterministic scores. Leave all rules, original submissions, nulls and one-clarification limit intact. Changing models can still change extracted evidence.
- [Questions](../apps/api/app/questions.py) and [localization](../apps/api/app/languages.py) have separate generation/review paths. [Teaching](../apps/api/app/teaching.py) validates a typed plan, support, focus and source ID with up to two plan calls, then renders grounded content. These and BridgeBack need separate qualification. Session lessons are keyed by mode with generator metadata. Preserve accepted lessons on resume. Include effective model, generation profile, prompt/schema version, source, language, mode and evidence identity in any new reusable generation cache. Never reuse across learners based on model or mode alone.
- Attempts already log model, trace, axis, timings, status and retry decision. Usage, finding.provider and lesson.generator assume a single model. [Storage](../apps/api/app/storage.py) uses revision-checked JSON snapshots. No table migration is needed for routing. Record actual successful model per axis in existing call metadata, preserve provenance for reused clarification evidence and accurately summarize mixed findings. Check strict readers and history before any serialized contract change. Failed edits may leave no usage in storage, so retain sanitized external attempt logs.

## Proposed bounded policy

1. Keep the existing 65 s monotonic generation budget, 20 s SDK timeout, SDK attempts=1, cancellation and awaited cleanup. Share the clock, counters and repair flag across both axes and every model. No racing, nested retries, background inference or deadline resets. Keep the current single in-process evaluation guard and revision check.
2. Cap baseline evaluation at **five SDK attempts** across two required calls, one existing optional copy repair and two total transport reattempts. A switch consumes one reattempt. Allow at most one switch. A single-axis clarification has at most four attempts. A successful first axis stays private in memory while the second completes. Do not repeat accepted evidence or restart the operation on another model.
3. For upstream 500/502/503/504, prefer one immediate switch after bounded jittered backoff if qualified. Stay on the new model for remaining calls. If both models signal overload, stop. For connect errors/timeouts, prefer one same-model retry since connectivity may be shared. Stop on repeated connectivity loss, ambiguous read timeout, cancellation, exhausted budget or unknown failure. Current code retries eligible errors on the same model only. Never confuse local validation HTTP 502 with an upstream 502.
4. Before retry or switch, reserve 20 s for the retry and 20 s for each still-required later axis. Require remaining time to cover both plus backoff, and recheck after sleeping. Keep existing exponential delay with jitter and honor Retry-After as a floor. Reject malformed or over-five-second hints. In the observed trace 45.183 s remained after attempt one, enough for a short delay and two calls. Whether a switch would have succeeded is unknown.
5. On 429, never change model to escape quota. Permit at most one same-model retry only for a clearly temporary limit with valid short Retry-After and sufficient budget. Stop on hard quota, unknown scope or repeated throttling. Stop on credentials, permissions, invalid configuration, 400/401/403/404, safety blocks, malformed JSON, schema rejection or semantic rejection. Keep only existing narrowly scoped repairs on the producing model. Never shop for a preferred verdict.
6. Log requested and returned model/version when available, operation, axis, attempt index, route reason, retry/switch counts, HTTP status, category, actual sleep, elapsed and remaining time, usage and final result under one correlation ID. Exclude text, prompts, payloads, tokens used for authorization and session handles. Distinguish HTTP success from validation success.
7. Commit only complete validated evidence and finding through the existing session edit. Preserve the separate continue transition. On provider failure restore the locked workspace, verify both flags and identity before reassurance, show localized recovery and require explicit retry. Never substitute a mock or infer a wrong answer. During a broad outage pause live attempts. A separately labeled prior synthetic walkthrough can demonstrate the product without representing a live result.

## Proposed evaluation after separate approval

Use an isolated in-memory harness with frozen source pairs, thresholds, prompts and synthetic answers. No hosted writes, lesson creation, generated questions, live localization, fallback or clarification. Compare only 3.5 Flash-Lite and 3.1 Flash-Lite. Reuse [historical independent fixtures](../apps/api/evaluation/independent.jsonl) by one-based line with their [matching transfer scenarios](../apps/api/evaluation/independent.py). Treat these as development regressions per [calibration](CALIBRATION.md).

**Gate 1 (reported complete).** The owner-reported smoke used one standalone Hindi application extraction per model with the real Semantics schema and BUG-004 synthetic case. 3.5 and 3.1 returned HTTP 200 and passed semantic validation; 3.8 returned HTTP 504. The false legacy scientific flag was an assertion mismatch, documented above. This establishes preliminary compatibility only.

**Gate 2 (incomplete owner-reported runs).** The two-model Stage 2 run stopped after two Hindi Biology application requests: 3.5 passed mandatory checks (HTTP 200, 1,328 ms, 889 tokens) and 3.1 returned HTTP 503 (2,469 ms). A separate 3.5-only run then returned HTTP 503 after 6,625 ms on its first request. The reports are preserved in [the comparison JSONL](PROVIDER_STAGE2_RESULTS.jsonl) and [the 3.5-only JSONL](PROVIDER_STAGE2_35_RESULTS.jsonl). Neither run qualifies either model. The first-two-request gate and the single-model stop-on-first-failure behavior worked as designed. The runner still uses the same four frozen cases and mandatory validators, with an eight-request cap, zero retries and repairs, and separate exclusive output. These repeated 503s show that changing Gemini models alone is insufficient evidence of provider resilience; no routing or rollout change is authorized.

| Synthetic case | Expected concept / term | Required outcome and action |
|---|---|---|
| Hindi Biology, predefined A/B osmosis, owner BUG-004 answer and filtration | 2 / 0 | LIKELY_LANGUAGE_GAP, term_only |
| English Biology, line 5, reversed L/R gradient | 0 / 2 | POSSIBLE_CONCEPT_GAP, concept |
| Hinglish Mathematics, line 24, average vs instantaneous velocity | 0 / 0 | POSSIBLE_MIXED_GAP, both |
| Hinglish Mathematics, line 28, contradictory directions | null / 2 | INCONCLUSIVE, clarify once, stop before follow-up |

Require strict typed JSON, no invented or changed quotes, exact source and answer spans where applicable, correct rule support, independent axes, expected scores, outcome and action on every completed case. Review Hindi and Hinglish meaning manually. Flag any repair separately. Reject invalid evidence even when the final label matches. Count unavailability as an operational failure separately from incorrect scoring. Require all four completions within budget and no integrity failures to advance.

Record first-pass success, wall time, status and input/output/thinking tokens per axis. The minimal matrix has eight model/case evaluations and 16 baseline requests (four cases × two models × two axes); if approved exactly as specified, the hard cap is 16. Prefer fewer semantic and operational failures, then lower latency, then lower cost among models that pass all checks. Four cases cannot estimate tail latency or prove improved uptime. Require later repeated time windows and fresh independent cases before claiming reliability or educational accuracy.

| Stage | Operations | Expected SDK requests | Hard attempt cap |
|---|---:|---:|---:|
| Stage 1 smoke (owner-reported) | 3 | 3 | 3 |
| Proposed Stage 2 | 8 | 16 | 16 |
| Total if Stage 2 is approved | 11 | 19 | 19 |

These are ceilings for the prepared no-retry/no-repair matrix; the owner
execution command and offline verification are documented in
[PROVIDER_STAGE2.md](PROVIDER_STAGE2.md). Stage 1 supplied total-token counts
only, so actual cost cannot be reconstructed. Stage 2 cost can be estimated
from the runner's returned per-axis token breakdowns and current tier pricing;
request limits are not spending caps.

## Decision sequence

1. Reconcile account tier and limits; Stage 1 has been reported, not independently re-run.
2. The two-model Stage 2 run is partial, and the 3.5-only follow-up failed on its first request with HTTP 503 after 6,625 ms. Neither model qualifies. Model switching alone is insufficient; investigate an independent provider only after separate approval and qualification. Do not advance either model unless all four cases pass every mandatory check. No automatic rollout.
3. After implementation approval, add minimal model profiles and shared accounting. Test injected 504/503, quota, deadline, invalid evidence, repair, provenance, duplicate submission, stale revision and reload offline before enabling any switch.
4. Separately authorize a limited live rehearsal, check rollback to single-model operation and repeat owner browser acceptance before GHCI. Leave BUG-004 open pending evidence.

The initial investigation comprised metadata discovery, documentation review
and offline inspection. The owner subsequently reported the three Stage 1
generation results above. This review made no additional provider requests,
hosted writes, configuration changes or service restarts.
