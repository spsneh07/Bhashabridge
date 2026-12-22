# Phase 3 · Adaptive learning, reassessment and persistence

18 December 2026 · Local implementation. Target a functional MVP on December 26 and final completion by December 31. The [Phase 2.6 limitations](RELIABILITY.md) remain open. No learner study, causal claim or educational validation.

## What changed

| File under apps/api unless stated | Responsibility |
|---|---|
| app/learning.py | Advisory recommendations, learner decisions, lesson cache, BridgeBack and outcomes |
| app/teaching.py | Evidence checks, Gemini plan, localized content, TermBridge and PersonaClass |
| app/diagrams.py | Strict membrane and tangent specifications, fixed SVG templates |
| app/storage.py, requirements.txt | psycopg 3, snapshot serialization and PostgreSQL store |
| app/workflow.py | Session progress, clarification history and skip, separate mock transfer fixtures, memory deletion |
| app/routes.py | Storage-backed updates, learning endpoints and restoration |
| db/migrations/001_learning.sql at repository root | Private schema, expiry, deletion and revision control |
| tests/test_learning.py | Offline regression and API journeys |
| evaluation/teaching_smoke.py, evaluation/storage_smoke.py | Opt-in provider and disposable database checks |
| docs/examples at repository root | Synthetic service outputs for the frontend |

The original classifier, live semantic scoring rules, historical tests and evaluation data are unchanged. A session owns a pinned question pair and source, two independent evidence axes, a provisional finding, intervention choices and cached outputs. A child session holds the transfer attempt. Both use the same transitions and scoring. Baseline evidence from before a clarification is retained in history.

## Advisory policy

| Provisional outcome | Suggested choice |
|---|---|
| LIKELY_LANGUAGE_GAP | term_only |
| POSSIBLE_CONCEPT_GAP | concept |
| POSSIBLE_MIXED_GAP | both |
| UNDERSTANDING_DEMONSTRATED | extension |
| INCONCLUSIVE after clarification or skip | learner_choice |

Nothing selects a lesson automatically. Any learner can choose a different route before starting transfer. A learner who chooses both retrieves TermBridge and one PersonaClass format in either order. A learner choosing learner_choice can use any one or more. Retrieving a lesson counts as viewing it, never as proof of learning. Switching modes keeps the other lessons and evidence intact.

## Grounding and examples

The server verifies the pinned demo source, excerpt ID, pair metadata and evidence. It provides contiguous excerpts for the rule, worked example and terminology. In live mode Gemini returns a strict plan with source ID, focus, support flag, setting and emphasis. The server owns the actual multilingual claims, labels and calculations. An invalid schema or identifier gets one repair. Explicit unsupported decisions abstain immediately. No provider outage falls back to mock mode. Uploaded packs without verified teaching templates return available=false and HTTP 422 for lessons or transfer. Original assessment and source review remain available.

Each block carries refs into sources plus a kind of fact, illustration or worked. The fictional setup supplies context only. Exact source membership is separate from factual review. Learner words are quoted as evidence, never instructions. Keep all returned strings as plain text. The service omits suspect answers from the teaching quote. English technical terms stay visible in all languages.

[Generated example responses](examples/lessons.json) use synthetic offline inputs. The lesson examples below are excerpts.

**TermBridge · Hindi**
Learner wrote “पानी A से B जाएगा क्योंकि B में चीनी अधिक है।” and selected evaporation.
“आपने यह संबंध सही समझाया है। इसका अंग्रेज़ी शब्द osmosis है।”
“यहाँ अधिक चीनी वाले घोल की ओर पानी के शुद्ध बहाव को osmosis कहते हैं।”
“Evaporation में तरल गैस बनता है।”
“परिभाषा ढकें। पानी के बहाव और तरल से गैस बनने के अंग्रेज़ी नाम बताएं।”

**Story · English**
“In a campus lab, Mira labels two chambers A and B. She can track each water molecule. Which side gains water?” The correction explains that water moves both ways. At equal pressure only water crosses and the net movement is toward B, the higher sugar concentration.

**Labelled visual**
The membrane specification uses A at 1%, B at 5%, equal pressure, water passing, solute blocked and destination B. Symbols are schematic. The tangent specification uses a=1, b=c=0 and time 3 seconds. Its validated point is (3, 9) and slope +6 m/s. The renderer emits a controlled SVG and alt text. No arbitrary SVG or user strings are interpolated into markup.

![Osmosis diagram](examples/osmosis.svg)

![Position and tangent](examples/derivative.svg)

**Steps · Hinglish**
1. Position jagah batati hai. Speed ke liye change ki rate dekho.
2. Time ke respect mein position ka derivative us pal ki velocity deta hai.
3. Power rule se tangent ki slope nikalo. \(x(t)=t^2,\quad \frac{dx}{dt}=2t\).
4. 3 seconds par velocity positive direction mein hai. \(v(3)=2(3)=+6\,\mathrm{m/s}\).

## API and frontend contract

Use /v2 and the existing [material and assessment sequence](PHASE2.md). The server reads SUPABASE_DB_URL and GEMINI_API_KEY from process environment. The evaluation CLI can also read the ignored key file. Use the validated gemini-3.1-flash-lite model. Keep API credentials and resource capabilities server-side. Use X-Session-Key on every learning request. Send JSON only where indicated.

| Method and path under /v2 | Body and result |
|---|---|
| GET /learning/recommendation | Suggested choice, five available choices, feasibility, language, formats and enforced=false |
| POST /learning/select | {"choice":"both"} or another choice in the table. Returns progress |
| POST /learning/termbridge | No body. Returns term_only lesson, exercise, evidence and excerpts |
| POST /learning/personaclass | {"format":"story"} or visual or steps. Returns selected lesson |
| POST /learning/switch | Same format body. Returns cached or newly generated lesson |
| POST /learning/extension | No body. Grounded practice question |
| POST /learning/bridgeback/{action} | Same locking protocol as baseline. Returns progress |
| GET /learning/outcomes | Initial and final provisional scores, selected route, format, language, viewed lessons, clarification usage, completion and elapsed seconds |
| GET /learning/progress | Restore stage baseline, support, bridgeback or complete. Only current question during assessment |
| DELETE /sessions | Remove session, answers, lessons and transfer with X-Session-Key |
| DELETE /materials and DELETE /questions | Independently remove reusable resources with X-Material-Key and X-Pair-Key respectively |

Use start → application → reveal → terminology → evaluate → continue. Only application, terminology and clarification take {"text":"..."}. If CLARIFICATION_PENDING, submit clarification → evaluate → continue, or skip. These actions work under /sessions and /learning/bridgeback. A single clarification can supplement each attempt. Repeated answer submissions and invalid transitions return 409. On a lost response restore first. For 429, 502 or 503 show a retry option. On 404 the capability is missing or expired. On 422 show the unsupported state. During transfer hide earlier lessons, sources, prior feedback and stale questions. No answer key is included in the question payload.

BridgeBack changes the biology labels and reverses concentration ordering. The mathematics prompt uses a trolley and a new time. Term choices are reordered and reworded. One transfer form per demo is available. The limited mock dictionary is for offline tests only. Use live extraction for free text.

Example synthetic outcome in the linked JSON starts at 2/0, likely language gap. After Hindi term_only support it ends at 2/2, understanding demonstrated. Format is null. Unknown scores remain null. Timing measures wall time from session creation including idle time, not active attention. A completed assessment may still be inconclusive.

## PostgreSQL and retention

Apply [001_learning.sql](../db/migrations/001_learning.sql) to a fresh Supabase PostgreSQL database with a private migration role. Configure the API with a server-only PostgreSQL DSN in SUPABASE_DB_URL. Without it the bounded in-memory store runs. A configured connection failure returns 503. No automatic migration, privileged browser key or fallback database.

The private resources table keys each material, pair or session by kind and SHA-256 digest of a random bearer capability. Values are JSONB snapshots with revision, created_at and expires_at. Sessions embed their own pair, source excerpt, locked answers, validated evidence including rich spans, history, findings, lessons and child attempt. No identity fields are required. Possession of the scoped key authorizes access. Independent material and pair capabilities allow reuse. Deleting one does not delete already pinned copies. Delete all three for a full application-level purge.

The schema revokes public access and uses row-level security. Run the adapter as table owner in an isolated test database. For deployment provision a dedicated private role with scoped schema and table permissions and matching RLS policy. Never expose it through the public API. psycopg requires TLS. Each update checks the read revision and expiry atomically and releases its connection before inference. Concurrent writes cannot overwrite committed progress. Concurrent generation may still spend duplicate provider calls. No global idempotency ledger.

Resources become inaccessible one hour after creation. Inserts opportunistically delete expired rows. Schedule SELECT bridge_private.purge_expired() at least hourly in deployment, including during idle periods. Backup and provider retention require a separate privacy review. Keep synthetic-only operation until reviewed.

## Verification and known limits

From apps/api with the repository virtual environment run python -m pytest -q -W error. The original 149 tests passed before work. The expanded suite passed 182 tests. A new test initially failed on English capitalization and was corrected. No web package exists to lint or build.

The storage smoke command is python -m evaluation.storage_smoke with BRIDGE_TEST_DB_URL set only for a disposable empty database. It refuses an existing resources table. Windows sandbox token restrictions prevented the first local server startup. Two isolated PostgreSQL 18 TLS runs then passed migration, material and pair retrieval, stale-write rejection, Hindi response preservation, lesson and transfer restoration, deletion, expiration and purge. Both servers were stopped. Hosted Supabase verification is blocked by missing credentials. Pooler, deployed role and scheduled purge have not been verified.

Run python -X utf8 -m evaluation.teaching_smoke only for opt-in synthetic checks. Both passes used gemini-3.1-flash-lite, fixed offline diagnoses and live plan generation. The smoke checks examine support decisions and structural source membership. They do not measure student performance, live diagnosis or translation accuracy.

| Subject and format | Language | First latency ms | Revised latency ms | Revised input/output tokens |
|---|---|---:|---:|---:|
| Osmosis story | en | 1379 | 1027 | 474 / 121 |
| Osmosis visual | hi | 1003 | 907 | 474 / 121 |
| Osmosis steps | hinglish | 913 | 886 | 475 / 121 |
| Derivative story | en | 1421 | 1072 | 442 / 117 |
| Derivative visual | hi | 1059 | 2080 | 442 / 117 |
| Derivative steps | hinglish | 979 | 827 | 443 / 117 |

The first six calls consumed 2,396 input and 714 output tokens. All three math plans explicitly withheld support, yielding recoverable 502 errors. The revised prompt identifies the misconception as an error to correct and includes its description and worked reference. All six revised calls passed with 2,750 input and 714 output tokens, mean 1,133 ms, median 967 ms and maximum 2,080 ms excluding pacing. Total usage was 12 requests and 6,574 tokens. No transport failures or repair calls occurred. Subsequent localized wording, response context and step splitting were tested offline. All 18 subject, format and language combinations were exercised offline.

## Phase 4 recommendation

Keep recommendations voluntary. The previous cross-language consistency was 6/7 complete groups with one incomplete. Seven earlier diagnostic service interruptions required resumption. Do not treat lesson smoke checks as resolution of those issues. Seek bilingual educator review, particularly for changed gradients and partial answers.

1. Verify Supabase migration, restricted role, pooler, retention and deletion on staging.
2. Add a Next.js server boundary with secure HttpOnly capability cookies, origin checks, rate limits and retry-safe restore. Avoid raw capability URLs or browser storage.
3. Build the locked assessment, optional support selector, lesson tabs, cited source panel, accessible SVG image and KaTeX rendering, transfer and comparison. Render learner text as text only. Show provisional language and preserve null scores.
4. Verify both subjects on mobile and desktop by December 26, stage deployment for December 28 and reserve December 29–31 for regression, review and handoff.
