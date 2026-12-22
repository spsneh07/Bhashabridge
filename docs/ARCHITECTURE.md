# Architecture | Phase 2 local implementation and proposed production deployment

> [Phase 3](PHASE3.md) implements the private PostgreSQL snapshot store, atomic revision checks, nested transfer attempt and /v2/learning routes. Earlier relational tables remain proposals. No browser connects directly to storage.

> [Phase 2.6](RELIABILITY.md) moves live observation contracts, exact span recovery and deterministic application checks to app/semantic.py. Pair carries optional structured scenario data. Session retains validated details in memory. The model has no classification authority.

[Phase 2](PHASE2.md) defines the implemented API, ingestion and storage boundaries. [PROJECT_SPEC](PROJECT_SPEC.md) defines product constraints. The remaining hosting and SQL choices are proposals.

## System and stack decision

Local FastAPI uses pypdf, strict schemas, a bounded in-memory repository and google-genai. Proposed hosting connects a Next.js UI on Vercel to FastAPI on Render and private Supabase PostgreSQL. Verify cookie forwarding, upload size, request limits and timeouts before deployment.

| Choice | Recommendation and cost |
|---|---|
| Next.js, TypeScript, Tailwind, shadcn/ui | Adopt for accessible forms and responsive screens. Copy only needed components. Keep domain rules in Python to avoid drift. |
| FastAPI, Pydantic, Pytest | Adopt for typed contracts, OpenAPI and isolated tests. A second runtime adds deployment work but keeps PDF and scoring logic together. |
| Gemini structured output | Use for draft content and evidence extraction. Require validation and abstention. Pre-review teaching content to reduce latency and unsupported claims. Live scoring still depends on provider availability. |
| Supabase PostgreSQL | Use relational constraints and SQL migrations with a small pooled Python driver. No browser database client, vector store, auth platform integration or ORM needed for this scope. |
| pypdf | Selected for initial text extraction. Reject scans and unreadable pages. No OCR or vector index. |
| SVG and KaTeX | Use reviewed local templates and restricted math rendering where instruction benefits. Never execute model markup. Supply plain text alternatives. |
| Vercel and Render | Keep proposed split for demo. Check cold starts, region, quotas and cost early. If proxy deadlines fail, use direct API with explicitly allowed origin and tested session transport. |

## Proposed tree

    AGENTS.md
    docs/                       spec, decisions, diagnostic rules, plan, progress
    apps/web/                   app routes, components, lib/api.ts, language strings
    apps/api/
      app/                      main.py, routes/, schemas/, persistence/
        diagnostic/             pure rubric, pairing, decision, transfer
        providers/              Gemini adapter and validators
        lessons/                reviewed PersonaClass selection
      scripts/                  import, review, publish and purge
      tests/                    unit, API, integration, synthetic fixtures
    content/                    approved manifests and redistributable samples only
    db/migrations/              ordered SQL
    .github/workflows/          validation and build checks

## Phase 2.5 local verification

The local server accepts language en, hi or hinglish at session creation. Predefined prompts have fixed equivalents. Generated applications require an additional translation and independent equivalence check when localized. All retain the original English recognition task. Select source sentence IDs server-side and validate exact learner and source spans. HTTP 429 is distinguished from transient 503. See [calibration](CALIBRATION.md) for opt-in live runs and measurement limits.

## Content and runtime

1. Accept a PDF up to 5 MiB and 30 pages or a pasted text section. Bind excerpts to the selected page by hash and exact quote. See PHASE2.md for limits.
2. Review application and independent English term recognition items for the same concept, misconception IDs and answer keys against exact excerpts. Human checks entailment, translation parity, absence of hints and page integrity before publishing immutable packs. Never let a model invent citations.
3. Server pins versions and presents application before terminology without feedback. Treat text as untrusted, exclude identity, disable tools. Only offer a matched-language probe after an inconclusive finding.
4. Validate strict evidence per [diagnostic contract](DIAGNOSTIC_ENGINE.md). Reject extra fields, invalid IDs, missing support and mismatched quotes. Semantic review remains essential.
5. Python computes findings and routing. For conceptual or mixed gaps offer Story Mode, Labelled Visual Mode or Step-by-Step Mode targeting the same misconception with grounded facts in Hindi, Hinglish or English retaining English terms. Terminology alone receives term practice. Preserve baseline during switches.
6. Commit each transition atomically after checking session revision. Never hold a database lock during inference. Show pending, retry and skip states. No fake response fallback.

## Implemented local boundary

GET /health and POST /diagnose remain synthetic. The implemented /v2 routes and assessment states are in [PHASE2](PHASE2.md). The v1 table below is a historical proposal only. For Supabase replace Memory with capability-hash lookups and atomic revision-checked session updates. Persist the eight states, immutable responses and single supplemental clarification. Avoid holding locks during live inference by reserving a revision.

## HTTP contract v1

JSON UTF-8 under /api/v1. Opaque UUIDs, UTC timestamps, languages en, hi, hinglish. Anonymous session capability in Secure HttpOnly SameSite=Lax cookie, stored hashed. Validate Origin on mutations. One active session per browser. Require Idempotency-Key on POST and expected_revision on existing-session writes. Replay identical requests, reject changed payloads for a used key. Bind creation retries to a pre-session cookie set by catalog. Never return future items, private keys or answer rubrics.

| Method and path | Input | Success |
|---|---|---|
| GET /catalog | none | 200 approved packs with id, subject, concept, languages and modes |
| POST /sessions | pack_id, language | 201 session view and cookie |
| GET /sessions/current | cookie | 200 session view with current step and saved result if available |
| POST /sessions/current/answers | item_id, action (answer or skip), text if answering (1–2000 characters), optional clarification_of | 200 updated view including clarification, next item, baseline or transfer result |
| POST /sessions/current/lesson | mode, action (start, switch, next or finish) | 200 reviewed step or transfer prompt |
| GET /sources/{id} | cookie, visible excerpt ID | 200 title, page, quote, pack_version |
| DELETE /sessions/current | cookie | 204 purge and clear cookie |
| GET /health | none | 200 ready or 503 unavailable, no sensitive details |

Session view includes revision, phase, language, current item (id, prompt, source_ids), optional lesson (mode, step, text, source_ids), baseline (outcome, concept score, terminology score, evidence and next step) and separate transfer result. Withhold scoring until comparison ends.

Errors return error.code, localized error.message, retryable and request_id. Use 401 missing session, 404 inaccessible resource, 409 stale revision or invalid transition, 422 invalid input, 429 throttled, 503 provider or database unavailable. Failed inference leaves current item unchanged.

## Proposed PostgreSQL schema

Each table has a UUID primary key and created_at. Arrows denote foreign keys. JSONB payloads validated by versioned Pydantic models. Require non-null fields unless optional.

| Table | Columns and constraints |
|---|---|
| packs | subject (catalog key), concept, title, pdf_hash, version, status, optional reviewed_at, unique(subject, concept, version) |
| excerpts | pack_id → packs, page ≥1, page_text, start_offset, end_offset, check range within page, derive quote from offsets |
| items | pack_id → packs, role (application, terminology, clarification or transfer), variant, prompts JSONB, rubric JSONB, unique(pack_id, variant) |
| lessons | pack_id → packs, route, mode, language, steps JSONB, unique(pack_id, route, mode, language) |
| item_sources, lesson_sources | respective parent FK and excerpt_id → excerpts, unique parent/excerpt, enforce same pack via composite FKs |
| sessions | pack_id → packs, token_hash unique, language, policy_version, phase, revision, optional mode and lesson_step, expires_at indexed |
| attempts | session_id → sessions, item_id → items, stage, turn, optional raw_text, status, optional judgment JSONB, model_version and prompt_version when scored, unique(session_id, item_id, turn) |
| findings | session_id → sessions, stage (baseline or transfer), evidence JSONB with attempt IDs, outcome, unique(session_id, stage), append only until purge |
| requests | session_id → sessions, scope_hash, key, payload_hash, response JSONB, unique(scope_hash, key) |

Cascade session deletion to attempts, findings and request cache. Restrict deletion of referenced packs. Enforce assigned item and stage membership on writes. Deny public table access and use restricted runtime and import roles. Proposed expiry 24 hours with scheduled purge and immediate access cutoff. Verify deletion separately from provider and backup retention before accepting real learners.

## Operational risks and controls

- Keep Gemini key and database DSN in API host secrets only. Ignore local env files before setup. Scan staged files, logs and browser bundles. Rate limit sessions and answer calls. Record request ID, latency, failure code and version only.
- Use synthetic data until consent, retention, content rights and third-party processing are reviewed. Warn learners against entering personal information. Reject untrusted HTML, bound input sizes and validate model output as data.
- Test migrations on disposable Postgres and rehearse rollback to previous compatible builds and pack versions. Smoke test both subjects after deployment. On outage show retry and preserved state. A labeled recorded demo may supplement an outage but cannot count as a live pass.
