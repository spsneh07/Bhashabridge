# Gemini Stage 1 Smoke Test

Phase 5F.2 defaults to dry-run. Only add `--authorize-live` after separate authorization for the standalone smoke request. See [bounded QA](BOUNDED_LIVE_QA.md).

21 December 2026 IST · Results supplied by the owner

## Result summary

The following live results were provided by the owner. This review did not make
any Gemini requests and did not independently verify provider telemetry.

| Model | HTTP | Latency | Reported tokens | JSON / schema / evidence-copy / source / semantic | Original `scientific` check |
|---|---:|---:|---:|---|---|
| `gemini-3.5-flash-lite` | 200 | 1,750 ms | 889 total | Pass | False |
| `gemini-3.8-flash` | 504 | 19,094 ms | Not reported | No structured result | Not evaluated |
| `gemini-3.1-flash-lite` | 200 | 3,094 ms | 888 total | Pass | False |

The successful rows report total token counts only, without input/output/thinking
breakdown; their exact cost cannot be calculated from these figures. The 3.8
timeout is an operational failure, not a semantic or accuracy result.

## Scientific-check investigation

**Root cause: smoke-test assertion defect, not a fixture mismatch or production
validation gap.**

The Hindi Biology fixture is the predefined osmosis scenario: A has 1% sugar,
B has 5%, and the expected net destination is B. The synthetic submitted answer
also says water moves from A to B. The production [semantic validator](../apps/api/app/semantic.py)
does not require the model's normalized `prediction` string to equal `"B"`.
Instead, `verdict()` passes it through `destination()`, which accepts complete
equivalents including `"towards B"`, `"B की ओर"`, `"B ki taraf"` and `"A to B"`.

The original [smoke assertion](../scripts/provider_smoke_test.py) used raw
equality (`observation.prediction == scenario.prediction()`). Because the
reported production semantic check passed, the validator had normalized the
model's destination to B and accepted its correctness flag and reasoning. The
false `scientific` result therefore came from the smoke assertion's stricter
string comparison. The exact model wording was not retained in the supplied
summary, so this review does not infer or reproduce either model's literal
response.

The smoke check now uses the production `destination()` normalization and the
scenario's expected label. Its overall status is the conjunction of all required
checks: HTTP 200, exactly one request with no retry, JSON and schema validity,
exact evidence copying, source grounding, scientific correctness and a
`correct` semantic result. Any failed mandatory check yields `status=fail`,
even if the production semantic result alone is `correct`. Production scoring
and semantic validation were not changed.

## Offline regression evidence

The updated [smoke-test suite](../apps/api/tests/test_provider_smoke.py) uses
deterministic mocked provider results with the real production
`Semantics`/`observe()` pipeline. It verifies the accepted destination forms,
that a wrong destination fails, and that a false mandatory scientific check
cannot produce an overall pass. No live requests are part of these tests.

## Stage 2 runner prepared: 3.5 and 3.1 only

Advance `gemini-3.5-flash-lite` as a provisional candidate and
`gemini-3.1-flash-lite` as the control to a small
multilingual diagnostic matrix. Do not advance 3.8 in this round after its
reported 504. One successful extraction per model is compatibility evidence
only; it does not establish reliability, comparative accuracy or educational
effectiveness. The Stage 2 runner is implemented, but no Stage 2 live request
was made during this work.

| Language / subject | Frozen synthetic case | Expected independent scores | Expected diagnostic |
|---|---|---:|---|
| Hindi Biology | Predefined A/B osmosis; correct A-to-B application with `filtration` terminology response | Concept 2 / term 0 | `LIKELY_LANGUAGE_GAP`, `term_only` |
| English Biology | Independent fixture line 5: reversed L/R osmosis gradient; correct term | Concept 0 / term 2 | `POSSIBLE_CONCEPT_GAP`, `concept` |
| Hinglish Mathematics | Independent fixture line 24: average `x/t` substituted for instantaneous velocity; wrong term | Concept 0 / term 0 | `POSSIBLE_MIXED_GAP`, `both` |
| Hinglish Mathematics | Independent fixture line 28: contradictory forward/backward directions; correct term | Concept null / term 2 | `INCONCLUSIVE`; clarify once, then stop |

This is four case/model evaluations, eight total. Each baseline evaluation
extracts application and terminology independently, for a hard cap of 16
generation requests. The [Stage 2 runner](../scripts/provider_stage2_eval.py)
sets one SDK attempt per request and disables application retries, repairs,
fallback, generated localization and hosted writes. Its first two requests are
the Hindi Biology application extraction, one per shortlisted model. It runs
both for the initial comparison, then stops before request 3 if either failed
any mandatory check. Any later mandatory failure also stops the run.

The runner records sanitized HTTP status, category, latency, token usage,
scientific/grounding/schema/semantic checks, expected evidence verdicts,
deterministic scores and final intervention in JSONL. It omits prompts,
responses, answers and credentials. It refuses to overwrite an existing report.
The [Stage 2 report and exact PowerShell commands](PROVIDER_STAGE2.md) describe
the offline preflight and owner execution. No live result or reliability claim
is available until the owner runs the command.

The existing [independent fixtures](../apps/api/evaluation/independent.jsonl)
remain development regressions, not a held-out measure of classroom outcomes.
Review Hindi/Hinglish meaning manually, and use fresh independent cases before
making reliability or educational-effectiveness claims.
