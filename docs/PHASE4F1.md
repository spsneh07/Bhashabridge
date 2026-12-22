# Phase 4F.1 · Learning Insights

21 December 2026. The owner accepted Phase 4E at the technical MVP level at 3dd0f8d. Recommend accepting the Phase 4F.1 backend and API contract for the dashboard handoff. Phase 4F.2 requires separate authorization.

## Architecture

The [original plan](PHASE4.md) calls for a comparison after the fresh BridgeBack attempt. [Project requirements A5–A9](PROJECT_SPEC.md) require traceable evidence, uncertainty, separate reassessment and private session access. The implementation adds one read path.

1. Next.js resolves the current workspace cookie and forwards its session capability to FastAPI. The caller cannot select another workspace by ID.
2. FastAPI reads one session through the existing store and holds the in-memory session lock during projection. The PostgreSQL adapter already stores the original session and its transfer in one snapshot. No migration, extra table, write, additional inference or new dependency is required.
3. The [projection](../apps/api/app/insights.py) returns a typed stage until both attempts reach INTERVENTION_READY. Closed records must have different scenarios, matching source and concept, matching language and stored findings. Unavailable or unmatched records do not get a fabricated comparison.
4. The response uses final recorded findings, scores and source-checked observation spans. It never rescores old evidence. Explicit finished_lessons markers supply activity completion. Cached lessons, guided recall, model traces, elapsed time and browsing behavior do not supply independent assessment evidence.
5. The frontend owns display translations. [Typed messages](../apps/web/app/learn/insights/messages.ts) reuse the existing English, Hindi and Hinglish feedback helper. The backend supplies stable IDs, evidence and optional next steps. No dashboard, automatic redirects or session transitions were added.

## Interpretation

Compare each axis separately. Higher, equal and lower numeric scores describe only the two examples. If either value is unknown the comparison for that axis is insufficient. A partial improvement can coexist with an inconclusive diagnosis. When scores move in opposite directions report both. Repeated gaps describe the current evidence. The absence of an error code alone cannot establish resolution.

Suggestions follow the BridgeBack outcome and remain optional. The [API contract](LEARNING_INSIGHTS_API.md) gives the full precedence rules, safety boundary and evidence fields. See [five synthetic responses](insights-examples.json) and the [Copilot handoff](PHASE4F_FRONTEND_HANDOFF.md).

## Verification

| Check | Result |
| --- | --- |
| Virtual environment python -m pytest -q -p no:cacheprovider --tb=short from apps/api | 359 passed, including 54 Insights cases |
| npm run lint, npm run typecheck, npm run build from apps/web | Passed |
| Production build with Playwright and local in-memory API | Final run 33 passed, 4 live tests skipped |
| Hosted verification writes and Gemini requests | Zero |

Coverage includes 25 ordered outcome transitions, each incomplete child state, unknown scores at either end, partial and mixed changes, extension and combined activity, override, source and learner quote checks, legacy storage round trips, both demonstration topics, multilingual copy, typed examples, unauthorized requests and immutable repeated reads. Tests fail on an attempted session edit or Gemini construction during the read. The new browser tests exercise a real gateway with incomplete state and the localization contract. Completed payloads were tested through FastAPI and the offline workflow.

One intermediate full browser run had 32 passes, four live skips and a failure in the existing 390px setup test when Hindi remained unchecked. The initial and final full runs passed. No setup assertions were changed. Monitor the intermittent behavior. Historical screenshots were isolated from test output.

## Limits

Only the two supported demo packs currently have an independent transfer. A saved format does not prove which format was completed. Earlier snapshots may lack explicit completion markers or separate reasoning quotes. The session vault and retention policy are unchanged. No hosted test, learner dashboard, educator sign-off, learner study or educational-effectiveness estimate is part of this checkpoint.
