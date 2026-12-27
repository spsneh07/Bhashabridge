# Stage 2 multilingual provider evaluation

22 December 2026 IST · owner-reported single-model follow-up failed on request one

## Scope and status

This is a bounded comparison of `gemini-3.5-flash-lite` and
`gemini-3.1-flash-lite` only. It follows the four synthetic cases and expected
diagnostic outcomes in [PROVIDER_MODEL_STRATEGY.md](PROVIDER_MODEL_STRATEGY.md).
The owner-reported comparison run stopped after two requests: 3.5 returned
HTTP 200 and passed mandatory checks in 1,328 ms (889 tokens); 3.1 returned
HTTP 503 in 2,469 ms. A separate owner-reported 3.5-only run returned HTTP 503
after 6,625 ms on its first request, with zero retries and repairs and no token
usage. See the preserved
[`PROVIDER_STAGE2_35_RESULTS.jsonl`](PROVIDER_STAGE2_35_RESULTS.jsonl) report.
The comparison report
[`PROVIDER_STAGE2_RESULTS.jsonl`](PROVIDER_STAGE2_RESULTS.jsonl) is also
preserved unchanged. These results do not qualify either model, and model
switching alone is insufficient for provider resilience. This task made no
live provider calls.

The runner uses the existing production `Semantics` and `Recognition` schemas,
`observe()` evidence and semantic validation, production source passage
selection, the production `destination()` / `velocity()` normalization, and
the deterministic `classify()` and score mapping. It makes no production
configuration changes, hosted writes, lesson creation or live localization.
Each request is sequential. SDK attempts are set to one; application retries
and evidence repair are disabled. Comparison mode has a hard maximum of 16
generation requests. The new `--single-model` mode runs only
`gemini-3.5-flash-lite` against the same four frozen cases and mandatory
validators, with an eight-request cap. It stops immediately after the first
failed mandatory axis or case-summary check and writes to a separate file.

| Case | Subject / response language | Application verdict / terminology verdict | Expected scores | Expected outcome / intervention |
|---|---|---|---:|---|
| `biology_hindi_language_gap` | Biology / Hindi | correct / incorrect | 2 / 0 | `LIKELY_LANGUAGE_GAP` / `term_only` |
| `biology_english_concept_gap` | Biology / English | incorrect / correct | 0 / 2 | `POSSIBLE_CONCEPT_GAP` / `concept` |
| `mathematics_hinglish_mixed_gap` | Mathematics / Hinglish | incorrect / incorrect | 0 / 0 | `POSSIBLE_MIXED_GAP` / `both` |
| `mathematics_hinglish_inconclusive` | Mathematics / Hinglish | contradictory / correct | null / 2 | `INCONCLUSIVE` / `clarify` |

The Biology/English and Mathematics/Hinglish answers come from the frozen
one-based lines 5, 24 and 28 of
[independent.jsonl](../apps/api/evaluation/independent.jsonl). The Hindi
Biology answer is the existing synthetic BUG-004 osmosis fixture; its
terminology response is the incorrect distractor `filtration`. No fixture or
historical evaluation evidence was changed.

## Request order and stop conditions

The first two requests are the Hindi Biology application axis, one for each
model. The runner completes this pair even if the first request fails, then
stops before request three if either result fails a mandatory check. If both
pass, it completes both Hindi terminology requests. Remaining cases run one
model and axis at a time in the selected model order. Any later mandatory
request or final diagnostic mismatch stops further requests. A failure is not
repaired, retried, routed to another model, or replaced by a synthetic result.

`--first-model` accepts only the two shortlisted IDs. The default is
`gemini-3.5-flash-lite`; use the other model first if the owner elects to rotate
the order for this one run. The per-model generation configuration reuses the
corrected smoke harness: temperature is omitted for 3.5 and set to zero for
3.1. The runner's dry-run validates all fixture payloads, schemas and model
configuration without constructing a provider client.

With `--single-model`, the runner executes the application and terminology
axes sequentially for each of the four cases using 3.5 only. A mandatory
failure ends the run immediately; a case summary is emitted only after both
axes pass. The default output is `docs/PROVIDER_STAGE2_35_RESULTS.jsonl`, which
is distinct from the existing comparison report. Exclusive file creation
prevents either report from being overwritten. The owner-reported follow-up
stopped at its first application request with HTTP 503 after 6,625 ms, so no
case was completed.

## Recorded metadata

The output JSONL contains a run header, one sanitized record per attempted
axis, completed case summaries, and a final run summary. Records include model,
case, language, axis, HTTP status, failure category, elapsed milliseconds,
attempt/retry/repair counts, JSON/schema/evidence/source/semantic/scientific
checks, expected and actual evidence verdicts, expected and actual diagnostic
scores/outcomes/actions, input/output/thinking/total tokens, and estimated
cost where usage and known rates allow it. It excludes credentials, prompts,
student/model response text and raw provider payloads.

The default result file is
`docs/PROVIDER_STAGE2_RESULTS.jsonl`. Output uses exclusive creation, so a
previous report is never overwritten; choose a different `--output` path for
any separately authorized run. Partial JSONL records remain useful if the
hard process deadline is reached. The comparison worker deadline is 510 seconds
(16 × 30 seconds per request plus 30 seconds startup/cleanup allowance);
single-model mode uses 270 seconds (8 × 30 seconds plus the same allowance).

## Owner PowerShell commands

Run from the repository root. Since Phase 5F.2, live execution requires separate approval and the exact flag `--authorize-live`. See [bounded QA](BOUNDED_LIVE_QA.md). The dry-run contacts no provider and creates no
result file:

```powershell
Set-Location 'D:\BhashaBridge\BhashaBridge'
& '.\.venv\Scripts\python.exe' -u '.\scripts\provider_stage2_eval.py' --first-model gemini-3.5-flash-lite --dry-run
if ($LASTEXITCODE -ne 0) { throw 'Stage 2 dry-run failed.' }
```

The single-model dry-run validates only the 3.5 configuration and never
contacts Gemini or creates a report:

```powershell
Set-Location 'D:\BhashaBridge\BhashaBridge'
& '.\.venv\Scripts\python.exe' -u '.\scripts\provider_stage2_eval.py' --single-model --dry-run
if ($LASTEXITCODE -ne 0) { throw 'Stage 2 single-model dry-run failed.' }
```

After checking quota and limits, the exact owner command for the 3.5-only
follow-up is:

```powershell
Set-Location 'D:\BhashaBridge\BhashaBridge'
& '.\.venv\Scripts\python.exe' -u '.\scripts\provider_stage2_eval.py' --single-model --authorize-live --output '.\docs\PROVIDER_STAGE2_35_RESULTS.jsonl'
if ($LASTEXITCODE -ne 0) { throw 'Stage 2 single-model evaluation failed; inspect the JSONL report.' }
```

It may make at most eight Gemini generation requests. The default output is
the same separate `PROVIDER_STAGE2_35_RESULTS.jsonl` path. The owner subsequently ran this command; its first request failed with HTTP
503 after 6,625 ms. The saved report must not be overwritten; choose a fresh
output path for any separately approved run. The original two-model comparison
command remains available only for a separately authorized comparison:

```powershell
Set-Location 'D:\BhashaBridge\BhashaBridge'
& '.\.venv\Scripts\python.exe' -u '.\scripts\provider_stage2_eval.py' --first-model gemini-3.5-flash-lite --authorize-live --output '.\docs\PROVIDER_STAGE2_RESULTS.jsonl'
if ($LASTEXITCODE -ne 0) { throw 'Stage 2 evaluation failed; inspect the JSONL report.' }
```

Check project quota and limits before the live command. A nonzero exit means
the runner stopped on a failed check, provider/operational error, local
configuration issue, or hard deadline; inspect only the sanitized output.
The command is not evidence that the evaluation has been completed.

## Offline verification

The targeted provider regressions passed: **43 passed in 2.72 seconds**
(`apps/api/tests/test_provider_stage2.py` and
`apps/api/tests/test_provider_smoke.py`). The single-model dry-run validated
the four frozen fixtures and 3.5 generation configuration, reported an
eight-request cap with zero retries and repairs, and confirmed
`network_requests=0` and `output_file_created=false`. The existing comparison
JSONL remained unchanged. No Gemini requests were made by this change.

The full backend suite was attempted but could not be completed in this
environment. An isolated `test_api.py::test_health` reproduced the stall:
Python 3.12.13 remained inside Windows asyncio Proactor initialization at
`socket.accept` in `_fallback_socketpair` before the ASGI request ran. The full
suite was stopped after more than two minutes. This is an execution-environment
blocker, not a reported test assertion failure; the full suite should be rerun
in an environment where Windows asyncio self-pipe initialization completes.
No Gemini requests were made. Live telemetry, manual translation review of
model outputs, comparative reliability, educational effectiveness and account
cost remain unverified.

## Local offline demo and request-cap correction

The Stage 2 worker now prints the active mode's cap, so a single-model run
reports `requests=1/8` rather than `requests=1/16`. Regression coverage checks
both single-model and comparison denominators.

The separate [`/offline-demo` walkthrough](OFFLINE_SYNTHETIC_DEMO.md) uses
fixed synthetic fixtures and the deterministic `MockProvider`; it is not a
provider evaluation or fallback. Backend API, Stage 2 and provider tests
passed (74 total), as did frontend typecheck, lint, and the two focused
Playwright tests. The production web build is recorded in the local progress
checkpoint. Both Stage 2 JSONL reports were left unchanged; no live provider
calls, hosted writes, deployment or push were part of this implementation.
