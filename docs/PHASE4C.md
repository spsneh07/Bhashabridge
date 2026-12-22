# Phase 4C · BridgeCheck

Owner approved 4A and 4B. This is the initial check only. The local pilot entry is a rehearsal path. Use synthetic material and responses until educator, consent and privacy review.

## Run from the repository root

The ignored root .env supplies GEMINI_API_KEY. Both servers need the same unpredictable BRIDGE_GATEWAY_TOKEN. On a fresh checkout append a randomly generated 32-byte hex token to apps/web/.env.local, keep it server-only and never use NEXT_PUBLIC for this setting. The local machine is already configured.

1. Run ./scripts/start-check.ps1 in PowerShell. It starts one private FastAPI worker on loopback 8001, pins gemini-3.1-flash-lite and disables the access log. Bare Uvicorn without the gateway variable is for isolated backend development only. The token gates even the docs in the private profile.
2. In a second terminal change to apps/web. Run npm.cmd ci for a fresh install, npm.cmd run build and npm.cmd run start -- -H 127.0.0.1. The default API_BASE_URL is http://127.0.0.1:8001.
3. Open http://127.0.0.1:3000/pilot in a fresh browser profile for a demo-only check without navigation, examples or uploads. The regular /learn route allows PDF and pasted passages. /learn/check restores the active assessment. The public illustration uses shared bread. Neither demo name nor receipt identifies the target English term.

## Contract and privacy

- POST /api/material takes multipart kind biology, math, text or pdf and language en, hi or hinglish. It returns a neutral title, page_count, language and a non-authorizing X-Setup-Id. GET restores pending setup metadata only. One HttpOnly SameSite Strict cookie holds a random handle. Secure is required outside local HTTP. A single-process Next.js map holds scoped keys, selected material and language for up to one hour. Material, pair and session records expire independently in FastAPI. Possession of the cookie authorizes access. Use separate browser profiles for different learners.
- POST /api/check requires a matching Origin, an action and matching setup id. Create takes a one-based page and a topic for uploaded material. It chains /v2/questions, /v2/sessions in Gemini mode and start. The other actions are start, application, reveal, terminology, evaluate, continue, clarification and skip. Answer actions take text up to 2,000 characters. Evaluate includes continue. Never resubmit after an uncertain write without checking state. A busy guard and FastAPI transitions reject competing writes. A failed create can leave an unused resource until expiry.
- GET /api/check restores the typed snapshot via private GET /v2/sessions/check under the session lock. No-store responses include the active question, language, lock flags and clarification state. The server retains submitted text. Unsaved drafts disappear on refresh. The final diagnosis contains nullable scores, outcome, uncertainty, learner quotes, pinned excerpt and voluntary choices. See apps/web/app/learn/check/contracts.ts. No scores, citations or recommendation are sent to this UI while clarification is pending.
- 403 means private or cross-origin, 404 missing/expired, 409 stale or forbidden transition, 422 invalid or ungrounded material, 429 rate limit, 502 invalid evidence, 503 unavailable. Retry the failed step. There is no automatic mock fallback.
- During active transfer, baseline check, outcomes, recommendation, lesson calls and sources are blocked. Sessions and progress expose the active attempt. The web gateway exposes no general FastAPI forwarding, material text, lesson or transfer routes. Revisiting cached pages reloads the check, and completed views revalidate on returning to a tab. This cannot retract previously viewed or copied information, prevent use of another profile, or hide a learner's own upload. A deployment must isolate FastAPI, require the token, control logs and restrict the pilot environment. An independent operator with server credentials and retained material keys can still retrieve original resources.
- With [hosted storage](HOSTED_STORAGE.md), the FastAPI process can restart without losing active sessions. The Next.js map remains volatile. Before scaling, move handles to shared expiring storage and verify cross-worker writes, cleanup and authentication. No live learner access is authorized by these tests.

## Verification

From apps/api run ../../.venv/Scripts/python.exe -m pytest -q -W error. All 188 passed, including the 182 baseline. From apps/web lint, typecheck and production build passed. npm.cmd test passed seven offline tests with three opt-in checks skipped. Chrome captured [desktop](preview/check-1440.png) and [mobile](preview/check-390.png). Offline failures simulate 429, invalid evidence and unavailability, including retry with locked answers, client network loss and cross-session requests. No real quota exhaustion was induced. The original setup checks now assert neutral subject labels. The first live browser harness captured a pending terminology response before evaluation. It now waits for the evaluation control. A network test selector was scoped to the main alert to exclude the Next.js announcer.

For explicit synthetic inference only, set BRIDGE_LIVE=1 in the test process and run npm.cmd test -- --grep "Live Gemini". Three browser workflows completed on Dec 18. These are smoke observations, not an accuracy estimate.

| Input | Concept | Term | Final outcome |
| --- | --- | --- | --- |
| Biology in Hindi | 2 | 0 | LIKELY_LANGUAGE_GAP |
| Mathematics in Hinglish | 1 | 2 | INCONCLUSIVE after skipping clarification |
| Ambiguous English biology | null | 2 | INCONCLUSIVE after submitting clarification |

Review both inconclusive results with bilingual educators. The Hinglish response supplied a slope and signed value. The English clarification supplied a direction and reasoning. No rubric edits, relabelling or historical evaluation changes. Phase 4D should use the typed snapshot, localize feedback, render evidence side by side with SourceTrace and offer voluntary alternatives. Keep phase 4E teaching UI separate.


### Uploaded material

The first custom mathematics passage returned 503, then 422, then 503 with an alternate concept label. A pasted biology passage was also rejected. A synthetic diagnostic found that Gemini changed the concept identifier despite a matching quote and excerpt ID. Generation now constrains the concept and excerpt ID with request-specific Pydantic literals. The existing strict checks and independent review still run. A fresh pasted biology request then reached APPLICATION_PENDING with no diagnosis. Math generation returned 503 twice more after the change. These checks cover generation only. The live results table uses predefined demonstration questions with live extraction.

### Phase 4D priorities

1. Render each nullable score with its own plain-language explanation and learner evidence. Show missing evidence honestly and review clarification interpretation before pilot use.
2. Link SourceTrace to the pinned excerpt. Distinguish a source quote from a student's words. Check multilingual readability and keyboard focus.
3. Offer the advisory recommendation, alternatives and an unsupported state. Validate any selection against current session state. Test transfer isolation before exposing lesson navigation.

Keep the Dec 26 functional checkpoint, Dec 28 deployment target and Dec 31 deadline.
