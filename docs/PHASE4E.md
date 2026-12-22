# Phase 4E · Adaptive learning delivery

Phase 4D approved with diagnostic limitations. December 26 remains the functional target, December 28 the deployment target and December 31 the deadline. Use synthetic examples until privacy and educator review.

## Learner journey

Save an advisory or alternate path in /learn/check, then follow Open workspace to /learn/lesson. A learner action opens a lesson. Restoring a page never requests new AI generation. For combined support, finish PersonaClass in any format before TermBridge. Learner-directed support permits any activity. An extension poses a new practice question. Practice notes stay in the component and are discarded on navigation, format change or reload. They are ungraded and never become diagnostic evidence.

TermBridge quotes the original answer, identifies the technical word, shows a supported contrast when available and allows hiding the definition during recall. PersonaClass separates an illustrative lab/project scene from supported explanations. Diagram details and the text transcript share lesson blocks. Steps number the reasoning and render only the two server formula templates with restricted KaTeX. The diagram uses a fixed, server-validated membrane or tangent SVG in an isolated image context. The learner can zoom and explore the relationships by keyboard. The AI supplies a constrained teaching plan. It cannot supply HTML, SVG paths or equations.

The reusable SourceTrace panel links factual statements and exercises to exact rule, worked example or related-term excerpts with document title, page and excerpt ID. Illustration text is labelled separately. Matching quotations do not establish independent factual validation. Only the osmosis and derivative packs support lessons. Uploaded content retains its assessment and evidence view.

## State and security

GET /api/lesson reads the private /v2/learning/workspace projection. POST accepts the current setup id and a fixed open, finish, start or answer command. It uses the existing gateway credential, opaque HttpOnly cookie, capability lookup, origin and body checks, a single-flight guard and private no-store responses. It never accepts an API path, material capability, session key, model or expected answer from the browser. Stale writes are protected by PostgreSQL revisions. After an uncertain write the client re-reads the authorized state. A failed provider call does not create a lesson. Only explicit actions retry.

The server stores active_lesson, finished_lessons, format, choice and cached lessons in the existing one-hour session snapshot. No migration or additional process-local store. Switching a PersonaClass format changes the view, not activity completion. POST /v2/learning/finish requires the current cached activity. POST /v2/learning/workspace/start verifies completion and invokes the backend transfer workflow. The private /v2/learning/bridgeback/start route also requires explicit completion as of BUG-001. The browser gateway accepts start only as a separate workspace action. Keep FastAPI private. Completion is a learner declaration, not evidence of mastery.

BridgeBack asks for confirmation, then shows a fresh application question with locked review, separate terminology recognition and optional clarification. During transfer only a neutral subject, active question and lock state are available through the workspace. Baseline check, source, recommendation, lesson and outcome access is blocked. Completed transfer shows a saved confirmation. Phase 4F will add Learning Insights. Blocking requests cannot retract copied material.

## BUG-001 restoration contract

Resume opens /learn/resume. The browser calls GET /api/resume with the same HttpOnly cookie as the other gateway routes. The gateway resolves the existing session capability and calls GET /v2/sessions/stage. The backend reads the current snapshot under the session lock and projects a single stage. Only a fixed destination reaches the browser. Each destination loads its own authorized, private, no-store projection. Navigation never finishes practice, generates lessons or starts an assessment.

| Stored stage | Resume destination | Learner sees |
|---|---|---|
| check | /learn/check | Current initial assessment step |
| results | /learn/check | Original results and advisory choices |
| selected | /learn/lesson | Saved intervention, ready to open |
| lesson | /learn/lesson | Current activity, including TermBridge or PersonaClass |
| ready | /learn/lesson | Completed support and the separate confirmation flow |
| bridgeback | /learn/lesson | Pending or active independent question |
| complete | /learn/lesson | Existing saved completion message |

Review choice may still open /learn/check before reassessment. During reassessment, GET /api/check returns HTTP 409 with active_bridgeback and language. Only this specific assessment restoration failure replaces the page with /learn/lesson. Other errors retain an actionable recovery screen. A learner who opens the lesson page before selecting support can use Resume. The workspace does not automatically redirect back to BridgeCheck.

The gateway forwards allowlisted classifications and language, never raw upstream detail. concurrent_request covers overlapping writes and stale database revisions. invalid_transition covers unavailable steps and stale setup IDs. missing_session means no usable session was supplied. expired_session covers a stale handle or an unavailable previously authorized backend record. Once the cookie disappears, expiry cannot be distinguished from a fresh browser. provider_failure covers generation and verification failures. Unknown service errors use unavailable. A language cookie affects copy only. Recovery messages support English, Hindi and Hinglish.

A persisted history entry conceals the page on pagehide and reloads on pageshow. Returning to a backgrounded results or lesson tab also rechecks the session. These safeguards cannot retract earlier displays, screenshots, downloads, or copies. The one-hour capability and process-local gateway vault remain limiting factors.

See [BUG-001](BUGS.md) for verification and acceptance steps.

## Restoration findings

Hosted Chrome runs verified restoration of saved choice, format, visual, completion state and isolated BridgeBack question after reload. Reopening Story returned the same lesson including its original provider metadata. A backend regression fails if that cache hit constructs a Gemini client.

With SUPABASE_DB_URL configured privately, run ../../.venv/Scripts/python.exe -m evaluation.lesson_restart from apps/api. This passed with three separate FastAPI processes using hosted PostgreSQL, an explicitly offline synthetic lesson and test-only resource cleanup. The first restart preserved both activities, selected format, exact cached lesson and completion. The second preserved the isolated transfer.

Next.js restart recovery still fails. A separate temporary production instance returned 200 for GET /api/material before restart and 404 afterward with the same unexpired handle. The globalThis map in app/api/gateway.ts disappears with the process. Before scaling, replace it with an expiring shared capability store with protected secrets and atomic mutation leases. Recheck cross-worker ownership, duplicate prevention and restart recovery. PostgreSQL revision checks alone cannot prevent duplicate external inference across workers. See [hosted deployment risks](HOSTED_STORAGE.md).

## Captures

All lesson captures use live synthetic journeys in Chrome. The outline on a focused control shows keyboard focus.

| Mode | Biology in Hindi | Mathematics in Hinglish |
|---|---|---|
| TermBridge | [Desktop](preview/lesson-Biology-term-1440.png) · [Mobile](preview/lesson-Biology-term-390.png) | [Desktop](preview/lesson-Mathematics-term-1440.png) · [Mobile](preview/lesson-Mathematics-term-390.png) |
| Story | [Desktop](preview/lesson-Biology-story-1440.png) · [Mobile](preview/lesson-Biology-story-390.png) | [Desktop](preview/lesson-Mathematics-story-1440.png) · [Mobile](preview/lesson-Mathematics-story-390.png) |
| Labelled visual | [Desktop](preview/lesson-Biology-visual-1440.png) · [Mobile](preview/lesson-Biology-visual-390.png) | [Desktop](preview/lesson-Mathematics-visual-1440.png) · [Mobile](preview/lesson-Mathematics-visual-390.png) |
| Steps | [Desktop](preview/lesson-Biology-steps-1440.png) · [Mobile](preview/lesson-Biology-steps-390.png) | [Desktop](preview/lesson-Mathematics-steps-1440.png) · [Mobile](preview/lesson-Mathematics-steps-390.png) |

## Reliability and next work

The English biology response remained inconclusive after clarification in the first live run. Both direction and reasoning excerpts were present. Keep [the Phase 4D investigation](PHASE4D.md) open. No change to diagnostic extraction, thresholds or historical evaluation data. These checks do not measure student outcomes.

Phase 4F should add an authorized post-transfer comparison of initial and final independent evidence with missing data and clarification history, accessible recovery links for active reassessment, and a localized Learning Insights screen. Preserve original evidence, avoid causal claims, and test unfinished, inconclusive and completed paths in both subjects. Only one fresh scenario per concept is available.

## Live generation measurements

Two synthetic production-browser passes used gemini-3.1-flash-lite with hosted PostgreSQL. Each returned nine validated lesson plans with one call per plan, no reported validation failures or repair calls. Token counts cover lesson generation only. They exclude diagnostic requests. Request time includes the gateway, database access and restoration. Timings below are from the second run.

| Activity | Provider ms | Browser request ms | Input + output tokens |
|---|---:|---:|---:|
| Biology Hindi story | 697 | 2068 | 467 + 119 |
| Biology Hindi visual | 727 | 2198 | 467 + 119 |
| Biology Hindi steps | 945 | 2554 | 467 + 119 |
| Biology Hindi TermBridge | 699 | 2362 | 469 + 119 |
| Mathematics Hinglish story | 721 | 2043 | 436 + 113 |
| Mathematics Hinglish visual | 1376 | 2734 | 436 + 113 |
| Mathematics Hinglish steps | 689 | 2202 | 436 + 113 |
| Mathematics Hinglish TermBridge | 732 | 2342 | 438 + 113 |
| Biology English extension | 1000 | 2295 | 469 + 119 |

Each run used 5,132 reported lesson tokens, 10,264 across both. First-run provider latency ranged from 695 to 1,490 ms and request time from 1,985 to 3,043 ms. Cached Story switches took 1,814 ms and 1,604 ms in the second run. Both runs returned independent baseline scores of 2/0, 2/2 and null/2 for Hindi, Hinglish and English respectively. The live tests started and restored fresh transfer scenarios. Completed reassessment was exercised offline.

## Engineering checks

From apps/api, ../../.venv/Scripts/python.exe -m pytest -q -W error passed 205 tests in 2.32 s. From apps/web, npm.cmd run typecheck, lint and production build passed. A first ESLint check flagged synchronous state updates in the mount effect. Scheduling restoration with cleanup resolved it. With BRIDGE_LIVE=1, npm.cmd test passed the original 17 journeys including the new live lesson assertions, then the expanded 20 tests in 2.9 minutes with no skips. Provider outage, missing sessions, duplicate clicks and retry used browser fixtures. The private API suite also exercised blocked access, provider retries, caching and independent transfer completion. A scan of 241 working-tree and static-build files found no literal matches for the configured private gateway token, Gemini key or database URL. This is a targeted check, not a production security audit.
