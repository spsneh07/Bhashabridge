# Progress | 23 December 2026

**Phase 4E and 4F are accepted at technical MVP level. Scoped hosted lifecycle and two synthetic UI integration scenarios are accepted. Full original-scope acceptance and production release remain conditional:** BUG-004 is open; broader registration and multi-stage recovery, deployed HTTPS cookie security, production deployment and educational efficacy are not accepted.

| Area | Status | Evidence or next action |
|---|---|---|
| Planning | Crosswalk recorded | [A1–A13 acceptance crosswalk](MVP_ACCEPTANCE_CROSSWALK.md), [spec](PROJECT_SPEC.md), [architecture](ARCHITECTURE.md), [diagnostic proposal](DIAGNOSTIC_ENGINE.md) and [schedule](DEVELOPMENT_PLAN.md) |
| Decisions | Confirmed | Independent application and English term recognition. Three formats (Story Mode, Labelled Visual Mode, Step-by-Step Mode). Osmosis and preferably derivatives/rate of change, direct proportion fallback. |
| Content | Synthetic development packs | Osmosis and derivative packs exist; educator approval and bilingual content review remain pending. |
| Diagnostic engine | Live model verified, calibration risks open | [Protocol](CALIBRATION.md) and [development results](BASELINE.md). |
| PersonaClass and reassessment | Local API verified | [Phase 3](PHASE3.md), bilingual educator review pending |
| API, database and UI | Scoped hosted lifecycle plus synthetic PDF registration and revision-0/revision-4 UI recovery accepted | [Phase 4G](PHASE4G.md) and [Phase 4H.1](PHASE4H1.md); broader registration, multi-stage recovery and deployed HTTPS cookie security remain pending |
| Hosting | Lifecycle and scoped UI integration accepted | Production deployment acceptance, ongoing Cron monitoring, independent CA verification and resolution of an earlier unexplained intermittent startup failure remain pending |
| Evaluation and release | Technical freeze targeted Dec 31 | Production release is conditional on original acceptance criteria and outstanding provider, hosted UI and educator review gates |

## Update practice

Append dated entries with change, decision owner, revision, criterion IDs, command or review method, observed result, unresolved risks and next action. Keep learner data and credentials out. Record failed and skipped checks. Separate synthetic fixtures, live provider checks and any consented learner study.

## Log

- Dec 17 â€” Conditional approval incorporated. Phase 1 offline implementation complete. No frontend or PersonaClass implementation.
- From apps/api on CPython 3.12.13, ../../.venv/Scripts/python.exe -m pytest -q initially passed 72 with two warnings. Replaced deprecated test client and iterator usage. Added exact excerpt checks. Final run with -W error passed 75 in 1.12 seconds. Covers portions of A3â€“A7, A13. No real source validation or pilot.
- Dec 17 â€” Phase 1 checkpoint 010084c, local only. Added pypdf ingestion, locked sessions, grounded generation and official SDK integration. Offline HTTP transport tested. From apps/api, ../../.venv/Scripts/python.exe -m pytest -q -W error passed 99 in 2.11 seconds. python -m evaluation.run completed 64 mock cases with all abstaining. --live stopped before inference because credentials were unavailable. No student data. See PHASE2.md for metrics and limitations.
- Dec 17 â€” Local Uvicorn smoke run caught PowerShell byte-array conversion causing HTTP 422. Corrected the documented example and reran through INTERVENTION_READY with LIKELY_LANGUAGE_GAP and source retrieval (749 characters). Mock scoring only.
- Dec 17 â€” Phase 2 checkpoint 23c170d. Live model discovery confirmed gemini-3.1-flash-lite. SDK 2.34.0. Generated both subjects and ran six smoke scenarios. Frozen development scoring checkpoint 1a72910. 64 attempts, 57 validated results, 53 label matches. The original set became development data once used for calibration. Added 32 fresh synthetic transfer items before changing the scoring evidence contract. No expected labels changed.
- Dec 17 â€” Revised smoke passed. Independent transfer run yielded 24 matches, 3 confident errors and 5 validation failures in 32 cases. See [calibration](CALIBRATION.md). From apps/api, ../../.venv/Scripts/python.exe -m pytest -q -W error passed 121 tests in 2.23 s. Keep Phase 3 routing on hold pending scenario-sensitive scoring, multilingual partial-answer checks, evidence recovery and stronger citations. No frontend or PersonaClass generation implemented.

- Dec 17 â€” Phase 2.5 approved. Phase 2.6 implemented locally for A2â€“A7 and A13. [Reliability report](RELIABILITY.md) records first freeze 03c2978, failed evaluation 45d33e4 and corrected confirmation 4a31217. New confirmation matched 28/32 after seven transport resumptions. Cross-language consistency missed its gate (6/7 complete, one incomplete). Keep automatic routing on hold. Offline pytest passed 149 with warnings as errors. No push, frontend or lesson implementation.

- Dec 18 â€” Phase 3 authorized. A3â€“A9, A12 and A13 backend work at baseline f3a3618. Learner-selected TermBridge, PersonaClass, extension and BridgeBack with private PostgreSQL snapshots. No forced routing. From apps/api, ../../.venv/Scripts/python.exe -m pytest -q -W error passed 182 tests. PostgreSQL 18 TLS smoke passed on disposable local clusters. Initial live teaching check withheld all three math plans. Revised check passed 6/6. See [Phase 3 report](PHASE3.md) for limitations and Phase 4 plan. No hosted database verification, frontend or pilot.

- Dec 18 â€” Owner approved Phase 3 integration and Phase 4. [4Aâ€“4B](PHASE4.md) on c673571 covers parts of A1, A3, A9â€“A11. From apps/api ../../.venv/Scripts/python.exe -m pytest -q -W error passed 182 in 2.71s. From apps/web npm.cmd run typecheck, lint and build passed after resolving two config warnings. Chrome first rejected a printed UI fixture through FastAPI extraction validation. Replaced it with a readable synthetic course PDF. npm.cmd test passed 3/3 in 5.6s against production Next.js and local FastAPI including both demos, text, PDF, invalid inputs, keyboard and network recovery. Reviewed 1440 and 390 px screenshots. No live scoring, hosted persistence or deployment tested. Review design before 4C and close direct transfer disclosure paths before enabling assessments.

- Dec 18 â€” Added Supabase browser and SSR helpers and proxy. Production build, typecheck and lint passed. A desktop setup run returned English after Hindi selection. Added a checked-state assertion and npm.cmd test passed 4/4 including simulated token refresh. Monitor language selection on cold load. Live read-only example returned PGRST205 for public.todos. No schema changes, real login test or hosted progress verification.

- Dec 18 â€” Owner approved 4A/4B. [Phase 4C](PHASE4C.md) adds the locked multilingual assessment, pilot entry, server capability storage, private gateway and transfer restrictions for A2â€“A9 and A13. Backend 188 passed. Web lint, typecheck and production build passed. Seven offline checks plus three separate opt-in Gemini browser journeys passed. Two inconclusive synthetic cases require review. Generated uploads remain provider-dependent. No changes to scoring, historical datasets, hosting or pilot status. Next is a voluntary Phase 4D result and choice interface.

- Dec 18 - Hosted persistence on baseline a603c71 (A8, A9, A12). Both private migrations committed. RLS, public client denial, synthetic recovery through two FastAPI restarts, stale and concurrent writes, expiry and deletion passed. Initial hosted browser run had three latency failures. Batched transaction controls with the query. Final backend pytest -q -W error passed 193. Frontend typecheck, lint, build and BRIDGE_LIVE=1 npm.cmd test passed all 10, including three synthetic Gemini journeys. See [hosted storage](HOSTED_STORAGE.md). The Next.js handle map remains volatile. Resolve trusted TLS verification, restricted login and scheduled cleanup before production. No change to scoring or historical datasets.

- Dec 18 â€” Phase 4C engineering approved subject to reliability and persistence limits. [Phase 4D](PHASE4D.md) implements multilingual results, evidence, SourceTrace and voluntary support with persisted PersonaClass format. Backend 199 passed, web typecheck/lint/build passed, 17 Chrome tests passed including three live synthetic Gemini journeys. Scoring unchanged. Extraction instructions revised, English clarification still variable. Next is Phase 4E lesson delivery. Deployment hardening remains open.

- Dec 18 â€” Phase 4D approved for continued development. [Phase 4E](PHASE4E.md) adds the lesson workspace, all support paths, explicit activity completion and BridgeBack handoff. Backend 205 passed, web typecheck/lint/build passed, 20 Chrome tests passed. Two synthetic live runs returned 18 validated plans across both subjects. Hosted lesson recovery passed two FastAPI restarts. Next.js restart lost the handle as expected. English biology clarification remains inconclusive. Next is Phase 4F Learning Insights and reassessment polish.

- Dec 20 â€” Owner authorized only the [BUG-001](BUGS.md) Phase 4E correction on a716ebf. Stage-aware Resume, protected baseline recovery, explicit completion gates on both start routes, localized error codes and direct rendering of saved completion. All 205 existing backend cases retained with stricter completion setup in the transfer fixtures. Three new cases bring pytest -q -W error to 208 passed. TypeScript, ESLint and production webpack build passed. All 20 previous browser cases retained, seven added. The full BRIDGE_LIVE=1 Chrome run on the final application passed 26 of 27 in 4.1 minutes with zero skips, including all four synthetic Gemini journeys. The only failure counted a same-document history event as a reload. After the test began counting document requests, --last-failed passed 1/1 and the non-model group passed 23/23. All 27 cases passed across those runs. See the tracker for earlier development failures and the read-only hosted verification. No scoring, prompt, schema or historical evaluation changes. The original unexpected initialization trigger remains unconfirmed. Await owner manual acceptance before any further milestone.


- Dec 20 â€” [Phase 4E.1](PHASE4E1.md) addresses BUG-002 through BUG-006 on c921f56. Conservative evidence checks, bounded provider retries, and separate TermBridge recall. Backend 264 passed. Non-model Chrome 23 passed with four live exclusions, targeted lesson and BUG-001 run 10 passed with one live exclusion, separate live BUG-001 passed. Typecheck, lint and production build passed. All five new Biology transfers stored 2/2. Contradictory math requested clarification and retained null/2 after skip. English, Hindi and Romanized Hindi stored matching 0/0 findings. Hinglish case 133 remains BLOCKED with HTTP 502, locked at revision 4. Owner review is next. Phase 4F remains on hold.

- Dec 20 â€” [Context-aware clarification](PHASE4E1.md#context-aware-clarification-follow-up) now restores the active example and distinguishes term recall from conceptual reasoning. Backend 277 passed, Chrome 28 passed with four live specs excluded, typecheck, lint and production build passed. A separate Hindi Gemini session retained the original 2/null finding and saved 2/2 after terminology clarification. Phase 4E remains on hold.

- Dec 20 â€” [Phase 4E.1 conditional acceptance](PHASE4E1.md#final-verification-and-local-checkpoint). Added sanitized failure classification. Fresh 133 reproduced a conceptual semantic rejection, with both answers preserved and no scores. Live Biology BridgeBack term clarification and skip persisted 2/null independently of the 2/0 baseline. Backend 287 passed, typecheck and lint passed. Full Phase 4E remains on hold.

- Dec 21 â€” [Phase 4E.2](PHASE4E2.md) ready for owner review. Differentiated PersonaClass formats, misconception cues, local TermBridge contrast feedback, readable source context and localized workflow. Backend 294 passed. Production browser 28 passed with four live exclusions. 168 responsive checks. Separate live Mathematics journey passed through transfer entry. Hindi Biology returned 2/0 but story generation timed out. Full Phase 4E remains on hold for case 133. No Phase 4F work.

- Dec 21 â€” Owner-authorized [Phase 4E.2 P2 corrections](PHASE4E2_CORRECTIONS.md) implemented. TermBridge now uses concise terminology context without generated lesson planning or score changes; the recall label is specific and localized. Timeout and temporary-unavailability categories remain privacy-safe and support a saved-workspace explicit retry. SourceTrace distinguishes BhashaBridge demos pending educator review from learner-provided source material. Narrow mathematics graphs scroll within a keyboard-focusable 520px canvas; graph geometry is unchanged. Nine focused backend cases passed; Python syntax, web lint, TypeScript, production build and `git diff --check` passed. The full backend run stalled at Windows `asyncio` self-pipe socket acceptance, and the local web server was unreachable from shell/browser tools, so Playwright tests and after screenshots could not be completed. No live Gemini. The requested local commit is pending successful full-suite/browser verification. Case 133 and full Phase 4E remain blocked; no Phase 4F work.


### Dec 21 â€” Phase 4E.2 deterministic verification

[Corrections verified](PHASE4E2_CORRECTIONS.md) with 297 backend and 31 browser passes, four live skips and ten new synthetic screenshots. Supersedes the socket blocker. Corrected stale fixtures and localized expectations, scoped recovery confirmation to the same session and verified keyboard graph scrolling. No live inference. BUG-004, case 133 and full acceptance remain open.

### Dec 21 â€” Case 133 deterministic investigation

[Investigation](HINGLISH_RELIABILITY_FIX.md) after f64d778. All three historical rejection branches reproduced separately. Exact historical predicate unknown. Added verified source context, private rejection categories and conservative multilingual denial and correction checks. 305 backend tests and ten historical replays passed. Automatic approval review blocked live checks before execution. No new persisted finding. BUG-004 and BUG-005 coverage remain open. Full Phase 4E on hold.


## Final live verification Â· 21 December 2026 IST

[Authorized backend results and timings](HINGLISH_RELIABILITY_FIX.md) supersede the earlier live verification hold. Case 133 reached revision 6 with the expected 0/0 POSSIBLE_MIXED_GAP. Hindi Biology reached revision 8 with the reversed-gradient 0/0 mixed finding and a grounded Hindi Story active. Both retained their answers at INTERVENTION_READY. Two synthetic hosted sessions, six Gemini SDK attempts including one automatic retry, no manual repeats. The case 133 coverage gap is cleared for this run. Continue monitoring BUG-004 provider availability. Historical failure causes remain uncertain. Recommend full technical Phase 4E acceptance pending owner approval. Educator and real-learner evaluation remain outstanding.


## Dec 21 â€” Phase 4F.1

[Learning Insights](PHASE4F1.md) compares locked BridgeCheck and BridgeBack findings without writes or inference. [Read contract](LEARNING_INSIGHTS_API.md) and [Copilot handoff](PHASE4F_FRONTEND_HANDOFF.md) are ready. Backend 359 passed. Lint, TypeScript and build passed. Final browser suite 33 passed and four live tests skipped. One intermediate mobile setup failure is recorded in BUGS.md. No dashboard, hosted writes, live Gemini, deployment or push.

## Dec 21 â€” Phase 4F.2

Owner-authorized `/learn/insights` dashboard implemented over the existing read-only Phase 4F.1 contract. The view preserves separate nullable scores and evidence, shows the recorded learner-selected support path and completion markers, labels demo provenance and pending educator review, and adds a voluntary link after completed BridgeBack. No backend, scoring, inference, or persistence changes.

From `apps/web`, `npm.cmd run typecheck`, `npm.cmd run lint`, and `npm.cmd run build` passed. The localized message-helper Playwright test passed 1/1. A focused UI browser test was attempted but could not navigate to `127.0.0.1:3000` (`ERR_NETWORK_ACCESS_DENIED`); the integrated browser timed out on the same local route. The remaining 25 deterministic UI cases and full suite were not run, and no screenshots were captured. No Gemini requests or hosted writes. Phase 4F.2 acceptance and local commit are pending successful browser verification in a network-enabled environment. See [Phase 4F.2 report](PHASE4F2.md) and [BUGS.md](BUGS.md).

## Dec 21 â€” Phase 4F.3

[Final verification](PHASE4F3.md) supersedes the browser hold below the original 4F.2 entry. All 359 backend tests and 59 deterministic browser tests passed, with four live skips. All five synthetic journeys passed through the real Insights API. TypeScript, lint, production build and whitespace checks passed. Synthetic screenshot artifacts are excluded from this release snapshot. No live calls, hosted writes, push or deployment. Recommend technical Phase 4F acceptance. Await owner decision.

## Dec 21 â€” BUG-004 reliability correction

[Deterministic corrections](BUG004_RELIABILITY_CORRECTIONS.md) cover failure-safe generation logs, cancellation at the shared deadline, retry admission, concurrent evaluation protection and localized recovery. API 375 passed. Browser 68 passed, four live skips. TypeScript, lint, isolated production build and whitespace checks passed. Zero Gemini requests or hosted writes. The owner's running services retain the previous build. Await approval for controlled live verification. Phase 4G has not started.

## Dec 21, 2026 IST - BUG-004 controlled live verification

One authorized synthetic Hindi Biology BridgeCheck on 5cfbde8 failed during application assessment. Gemini returned 504, 503 and 503 across three SDK attempts including two automatic retries. FastAPI returned 503 service_unavailable after 26.928 s (26.937 s through Next.js). Both exact responses remained locked at revision 4, TERMINOLOGY_SUBMITTED, with no diagnostic result. BUG-004 remains open and manual acceptance blocked. No manual retry or intervention. The corrected services remain running. The original workspace cannot resume and the isolated verification client has closed. Further live evaluation requires owner approval.

[Attempt timings and recovery limits](BUG004_RELIABILITY_CORRECTIONS.md)

## Dec 22 â€” Stage 2 single-model follow-up

The owner-reported two-model Stage 2 run stopped after the first two requests: 3.5 passed mandatory checks (HTTP 200, 1,328 ms, 889 tokens) and 3.1 returned HTTP 503 (2,469 ms). Added offline `--single-model` execution for 3.5 across the same four frozen cases, with mandatory validators, zero retries/repairs, stop-on-first-failure behavior, an eight-request cap, and a separate JSONL output. Targeted provider regressions passed 43 tests in 2.72 s; the single-model dry-run reported `network_requests=0`. The existing comparison JSONL was preserved unchanged. No live calls, hosted writes or production changes in this follow-up. Next: owner checks quota and decides whether to run the documented live command.

## Dec 22 â€” Offline synthetic walkthrough and Stage 2 cap

The owner-reported 3.5-only Stage 2 report stopped on its first application
request with HTTP 503 after 6,625 ms. Together with the earlier 3.1 HTTP 503,
this shows that switching Gemini models alone does not provide demonstrated
resilience. Both Stage 2 JSONL reports are preserved unchanged; neither model
is qualified.

Added a separate `/offline-demo` entry for a fixed synthetic BridgeCheck â†’
intervention â†’ BridgeBack â†’ Learning Insights walkthrough. It uses
`MockProvider`, existing deterministic validators and the existing Insights
fixture, displays a persistent offline/not-live label, accepts no learner
inputs, and fails closed without a live fallback. Local usage and limitations
are in [OFFLINE_SYNTHETIC_DEMO.md](OFFLINE_SYNTHETIC_DEMO.md). Production
routes, validators and scoring are unchanged.

The Stage 2 completion line now reports the mode-specific cap (`1/8` for
single-model, `1/16` for comparison), with regression coverage. Validation:
74 targeted backend/provider tests passed, frontend typecheck and lint passed,
both offline-demo Playwright tests passed, and the production web build
passed. The built Next proxy was also exercised against the API on loopback
with in-memory storage and no Gemini credential. No Gemini calls or hosted
writes. This is a local checkpoint only; no deployment or push.

## Dec 22 â€” Offline demo acceptance corrections

At checkpoint `888a196`, the Definition / Worked example / Related terms
buttons reused live `Content` reference controls that intentionally opened
SourceTrace. Because the fixed demo mapped all three controls to the same
quote, they behaved identically. The live `Content` and lesson route remain
unchanged; the demo now has distinct fixed, scientifically grounded story
content, independently toggleable learning panels, reflection, and a
separate SourceTrace disclosure. The story corrects the reversed osmosis
gradient and clearly labels synthetic responses.

Polished demo navigation, hierarchy, responsive widths, terminology
highlighting, diagnostic outcome codes and separate axis scores. The banner
is no longer sticky, so it does not overlap Learning Insights. The Insights
copy now consistently describes fixed synthetic examples rather than saved
learner activity. Regression coverage confirms all controls, four stages,
no live API calls, accessibility state, desktop/mobile containment, and
unchanged live SourceTrace navigation.

Validation on the production frontend build: backend 421 passed; frontend
71 passed and four live-provider cases skipped; typecheck, lint, and build
passed. Before/after desktop and mobile screenshots were captured in the
acceptance review. No fixture, score, validator, production flow, or
dependency changes; no Gemini calls, hosted writes, deployment, or push.

## Dec 22 - Phase 4G.1 through 4G.4

[Durable anonymous workspaces](PHASE4G.md) implemented locally from 79fafe3. Backend 426 passed. Chrome 72 passed, four live tests skipped. Build, lint and typecheck passed. Disposable local PostgreSQL 18 passed fenced writes, deletion, expiry and stage recovery. Separate Next.js, FastAPI and combined restarts preserved a locked revision-4 assessment. No hosted changes or live inference. Migration 003 and hosted acceptance await approval.

## Dec 22 - Phase 4H.1 local security preparation

[Owner runbook](PHASE4H1.md) covers restricted login, verified TLS, backup rehearsal, scheduled expiry and rollback. Local configuration and per-connection authorization checks added. 453 backend tests passed and launcher syntax passed. No hosted actions, migration, purge or provider calls. Hosted role and TLS verification, backup evidence and cleanup approval remain open.

## Dec 22 - Deterministic browser verification

The first run overlapped test edits and reported four BUG-001 failures. Chrome displayed correct Hindi while Playwright expected corrupted text. Restored UTF-8 Hindi and punctuation in seven test files. No application or scoring changes.

Using the existing production build on local web/API ports 3105/8105, `playwright test --grep-invert 'Live Gemini|BUG-001 live'` passed 72/72 after the repair. Both `npm run typecheck` and `npm run lint` passed. Live cases remain unverified. BUG-004 and hosted security prerequisites remain open. Next step is local production-readiness review.

## Dec 23 — Acceptance status reconciliation

The owner-reported hosted lifecycle results are complete as scoped in
[PHASE4G.md](PHASE4G.md) and [PHASE4H1.md](PHASE4H1.md): migration 003,
restricted login/TLS/startup, backup and isolated restore, Cron expiry/purge
corroboration, natural expiry, deletion/replay, restarts, isolation,
concurrency and stale-lease checks. Subsequent owner-reported hosted UI
acceptance passed synthetic PDF registration/recovery at revision 0 and locked
assessment recovery at revision 4, with authenticated deletion and empty
storage after each. This is scoped integration acceptance, not full
registration, all-stage recovery or production deployment acceptance.

[A1–A13 crosswalk](MVP_ACCEPTANCE_CROSSWALK.md) separates evidence from
outstanding checks and records proposed Phases 5–7 separately from the
original criteria. Remaining hosted checks include deployed HTTPS cookie
security and UI recovery at remaining stages. Provider attempts during the
scoped UI acceptance were zero; live PDF generation remains untested. BUG-004
remains open. Target a technical MVP freeze on Dec 31; production release
remains conditional on the outstanding acceptance gates. No code, tests,
hosted calls or deployment were part of this documentation update.

## Dec 23 - BUG-004 recovery

From 8ff6a62, 13 focused Playwright recovery checks and 4 mocked or in-memory backend checks passed. Covered read-only retry recovery, duplicate evaluation, locked responses, unchanged expiry and revisions on restore, and lease fencing. No automatic demo fallback. Backend and offline demo unchanged. BUG-004 remains open for upstream reliability.

## Dec 23 — Hosted UI integration acceptance

Owner-reported hosted API/web startup passed. Normal synthetic PDF registration
and UI recovery preserved revision 0; predefined locked-assessment recovery
preserved revision 4. Authenticated deletion succeeded and storage was empty
after each scenario. Provider attempts were zero. This accepts only the scoped
synthetic integration scenarios, not full registration, all-stage browser
recovery or production deployment. Live PDF generation was not tested;
deployed HTTPS cookie security and educational efficacy validation remain
pending. BUG-004 remains open, and an earlier intermittent startup failure is
unexplained. See [PHASE4G.md](PHASE4G.md) and
[MVP_ACCEPTANCE_CROSSWALK.md](MVP_ACCEPTANCE_CROSSWALK.md). No code, tests,
hosted operations, Gemini calls or deployment were part of this documentation
update.

## Dec 25 — Audit Batch A

BUG-019 through BUG-022 implemented against 770db07. Fresh BridgeCheck and BridgeBack use adapter validation and deterministic application rendering. No persisted schema changes. Targeted offline checks passed (284). One full backend run passed 657 with 19 Windows temporary-directory setup errors. All 19 passed on isolated retries. No live or hosted verification. Scoring contradictions and localization language drift remain separate audit work.

## Dec 25 — Audit Batch B

BUG-023, BUG-024, BUG-018, BUG-025, and BUG-027 implemented offline against f5188b6. Added competing net-flow destination contradiction checks (EN/HI/Hinglish), unchanged-English and insufficient-Hindi localization guards, Hinglish foreign-language drift review + script guard, broad residual placeholder rejection, and consistent canonical misconception IDs inside stored evidence details. Full backend pytest passed **697 passed, 0 failed, 1 warning**. Updated `scripts/mock_qa_api.py` to translate Batch A's canonical templates and verified both Chromium mock journeys (`bio-hi` and `math-hinglish` with BUG-017 alias replay) end-to-end through dedicated 3-page `BridgeReport` PDF export with zero Gemini calls or hosted writes.

## Dec 25 - Audit Batch C

Reproduced BUG-026, BUG-028 and BUG-029 at ddb0e9e. Fixed bounded generated-session history and shared eligibility, atomic workspace replacement, and local-only QA guards. See BUGS.md and PHASE4G.md for compatibility and limits.

Affected pytest suites (dynamic journey, BUG-004, Insights, workspaces, QA, Phase 2 and learning) passed 194 tests with one TestClient deprecation warning. Playwright passed 16 tests in diagnostic-recovery.spec.ts and replacement.spec.ts using intercepted requests and injected gateway responses. Changed web files passed ESLint. The replacement contract also passed on a disposable loopback PostgreSQL 18 cluster with existing migrations, including rollback on missing material, revision conflict, active lease, retained session, single mapping and fixed expiry. No schema change, Gemini calls, hosted writes, deployment or push. BUG-004 awaits authorized live verification. Subject expansion remains NO-GO.

## Dec 25 - Batch D adapter closure

Starting at da5dea8, consolidated scientific generation and localization hooks, registered both active adapters through the same validation path, aligned support and transfer eligibility, and added synthetic persisted fixtures. [Adapter contract and remaining expansion gates](ADAPTER_CONTRACT.md).

One consolidated offline backend run passed 715 of 716 tests. The BUG-010 retry fixture used the historical ID `divided_position` for position divided by elapsed time. Added its canonical mapping to `average` and asserted it in that regression. The final targeted run passed 415 of 415 including BUG-010. Both runs emitted one Starlette TestClient deprecation warning. No second full run, Gemini requests, hosted writes, deployment, push or subject activation. Expansion remains NO-GO.

## Dec 25 — Phase 5D.2A: Chemistry Limiting Reactant Candidate Adapter

Implemented the inactive candidate `limiting_reactant` `ConceptAdapter` against baseline `b8c4617` (`apps/api/app/limiting_reactant.py`), adding `CHEMISTRY` source material in `CANDIDATE_DEMOS`, strict `Reaction` scenario model (`questions.py`) with exact `Fraction` ratio comparison (`moles / coefficient` and exact ties), `StoichiometryDiagram` SVG renderer (`diagrams.py`, hides limiting reactant with `?`), and element-conservation equation balance validation (`is_balanced_equation`). Scientific fingerprints reduce `(coeff_a, coeff_b)` by `gcd` and sort `(reduced_coeff, moles)` pairs to ignore renamed species, reordered reactants, and proportional equation rescaling while distinguishing distinct stoichiometric problems.

Chemistry remains **inactive** in production, `ADAPTERS`, `DEMOS`, `routes.py`, subject chooser, and public demo. Zero Gemini calls, zero hosted writes, zero schema migrations, zero changes to existing scoring thresholds.

- **Focused tests** (`test_limiting_reactant.py`, `test_adapters.py`, `test_batch_d.py`): **60 passed, 0 failed, 0 skipped** in 1.16 s. Caught and fixed two real issues during testing: a `_local()` tuple typo for `"hinglish"` and two reordered-equivalent pool entries detected by our scientific fingerprint (`2CO + O2` and `2Mg + O2` updated so all 16 pool reactions are scientifically distinct).
- **Full backend regression** (`apps/api` `pytest -q`): **816 passed, 0 failed, 0 skipped, 1 warning** (Starlette deprecation) in 8.32 s.
- **Unresolved risks / remaining gates:** Qualified educator review of `CHEMISTRY` source text, answer keys, and misconceptions; Phase 5D.2B dev/test-only integration & Chromium mock journeys (`en`, `hi`, `hinglish`, including exact tie and 3-page `BridgeReport` PDFs); live Gemini QA across all three languages; `BUG-004` upstream provider reliability remains open.

## Dec 25 — Phase 5D.2B: Chemistry Dev/Test Integration & Offline Acceptance

Integrated `limiting_reactant` behind explicit dev/test-only opt-in (`BRIDGE_ENABLE_LIMITING_REACTANT=1` + `BRIDGE_ENV=development|test`, fail-closed in staging/production/Render and via `422` on `/v2/materials/demo/limiting_reactant`). Wired frontend behind `NEXT_PUBLIC_BRIDGE_ENABLE_LIMITING_REACTANT=1` across `api.ts`, `api/material/route.ts`, `workspace.tsx`, `lesson/content.tsx`, `lesson/page.tsx`, and `insights/messages.ts`. Created [LIMITING_REACTANT_EDUCATOR_REVIEW.md](LIMITING_REACTANT_EDUCATOR_REVIEW.md) and updated [ADAPTER_CONTRACT.md](ADAPTER_CONTRACT.md) to reflect Physics and Chemistry dev/test status.

- **Backend regression & 48/48 independent audit** (`apps/api` `pytest -q`): **867 passed, 0 failed, 0 skipped, 1 warning** (Starlette deprecation) in 5.15 s. All 16 balanced reactions × 3 languages verified against hand-derived independent truth table (`test_phase5d2b_chemistry.py`), including flag isolation, production rejection, diagram `?` concealment, persistence round-trip, independent transfer, and legacy Bio/Math/Physics compatibility.
- **Frontend verification:** `typecheck`, `lint`, and `next build --webpack` passed with `NEXT_PUBLIC_BRIDGE_ENABLE_LIMITING_REACTANT=1`.
- **Chromium mock journeys** (`scripts/chemistry_browser_journey.mjs`, zero Gemini calls, 3/3 `PASS`):
  - `en-first`: `Reaction A` (`2H2 + O2 → 2H2O`, `3/2 < 2/1`, H2 limiting) `2/0` `LIKELY_LANGUAGE_GAP` → `TermBridge` → `Reaction B` (O2 limiting) `2/2` `UNDERSTANDING_DEMONSTRATED`.
  - `hi-second`: `Reaction A` (`3 mol H2, 2 mol O2`) `0/2` `POSSIBLE_CONCEPT_GAP` → `PersonaClass (नामांकित चित्र)` → `Reaction B` (`5 mol H2, 2 mol O2`, O2 limiting) `2/2` `UNDERSTANDING_DEMONSTRATED`, `misconception="no_longer_evidenced"`.
  - `hinglish-tie`: `Reaction C` (`4 mol H2, 2 mol O2`, exact tie) `0/0` `POSSIBLE_MIXED_GAP` → `PersonaClass (Steps) + TermBridge` → `Reaction D` (`N2 + 3H2 → 2NH3`, `2 mol N2, 4.5 mol H2`, H2 limiting) `2/2` `UNDERSTANDING_DEMONSTRATED`, `misconception="no_longer_evidenced"`.
- **PDF inspection & limitation:** `chem-hi-second-report.pdf` rendered in 3 exact A4 pages; `chem-en-first-report.pdf` and `chem-hinglish-tie-report.pdf` overflowed 2 lines of the `SourceTrace` quote onto a 4th page. No content was clipped. Chemistry `StoichiometryDiagram` rendered cleanly with Devanagari labels and `?` answer concealment.
- **Test/mock fix:** Initial `hi-second` run stopped at clarification because `OfflineMockGemini` returned a non-matching Hindi `reasoning_quote`; updated mock span matching (no production scoring change).
- **Remaining blockers:** Qualified educator sign-off, authorized live Gemini QA across EN/HI/Hinglish, `BUG-004` upstream reliability, and separate owner approval before production activation.

## Dec 25 — Phase 5D.3A: Audit Corrections & Full Acceptance Evidence

Resolved all 6 Phase 5D.3 findings (`P1-1`, `P1-2`, `P2-1`–`P2-4`) against `d72729c`. Added `apps/web/app/learn/flags.ts` for fail-closed deployed frontend flags, tightened `.br-source-card blockquote` print styling in `report.css` (`8.6pt / 1.48` → `7.9pt / 1.38`), and added QA-only `/_qa/set-circuit-index` in `mock_qa_api.py` (no production sampler changes).

- **Backend regression** (`apps/api` `pytest -q`): **896 passed, 0 failed, 0 skipped, 1 warning** (Starlette deprecation) in 14.47 s (includes 29 new tests in `test_phase5d3a_fixes.py`).
- **Frontend verification:** `typecheck`, `lint`, and `next build --webpack` passed with both `NEXT_PUBLIC_BRIDGE_ENABLE_OHMS_LAW=1` and `NEXT_PUBLIC_BRIDGE_ENABLE_LIMITING_REACTANT=1`.
- **Chromium mock journeys (6/6 `PASS`, zero Gemini calls):**
  - Physics: `en-voltage` (**`unknown="voltage"`**, `Circuit J → K`, `2/0 → 2/2`), `hi-current` (**`unknown="current"`**, `Circuit A → B`, `0/2 → 2/2`), `hinglish-resistance` (**`unknown="resistance"`**, `Circuit N → P`, `0/0 → 2/2`).
  - Chemistry: `en-first` (`Reaction A → B`, `2/0 → 2/2`), `hi-second` (`Reaction A → B`, `0/2 → 2/2`), `hinglish-tie` (`Reaction C → D`, `0/0 → 2/2`).
- **PDF inspection:** All 3 Chemistry PDFs (`chem-en-first-report.pdf`, `chem-hi-second-report.pdf`, `chem-hinglish-tie-report.pdf`) now render on **3 exact A4 pages** with readable Hindi matras and zero clipping.
- **Note:** Caught and fixed a false positive in `_reaction_leak()` where Hindi parenthetical tie prompt `"(या यह सटीक बराबर अनुपात है)"` was flagged as a tie leak during `hi-second` run (`(?<!या यह )`).
- **Remaining gates:** Independent closure review, qualified educator sign-off on both review packets, authorized live Gemini QA across EN/HI/Hinglish, and `BUG-004` upstream reliability.

## Dec 25 — Phase 5D.3C adapter claims and candidate capabilities

- Reproduced 5D.3B on `1038481`. Initial focused suite with new cases had 41 failures and 90 passes. The enabled production build rendered both subjects in Chromium under a production profile even though material POSTs returned 422.
- Added bounded quantity parsing, active answer reconciliation, multilingual disclosure and temperature checks, and scenario-based Hindi/Hinglish templates with independent review retained. Updated the offline mock to extract the answer token from prose after the stricter parser exposed an unintended clarification in Physics journeys. Both workspace entry points consume server capabilities shared with material POST.
- Focused backend run of `test_phase5d3a_fixes.py`, `test_ohms_law.py` and `test_limiting_reactant.py` passed 142 tests. The final offline `python -B -m pytest -q -p no:cacheprovider --basetemp=<fresh-workspace-directory> --tb=line` passed 960 tests in 8.41 s with one existing Starlette TestClient deprecation warning.
- Frontend `npm run typecheck`, `npm run lint` and `npm run build` passed with the public candidate build flags enabled. No scoring threshold, migration, persistence or transfer identity changes.
- Chromium `tests/candidate-capabilities.spec.ts` passed 2/2 with `BRIDGE_ENV=test` and `QA_CANDIDATES=enabled` (visible on /learn and /pilot, POST 200) and 2/2 with `BRIDGE_ENV=production` and `QA_CANDIDATES=disabled` (absent, POST 422). Both used the same local build and loopback mock. Separate probes also confirmed disabled behavior with no profile and with test plus VERCEL.
- All six requested synthetic journeys completed through insights. Physics EN voltage J→K, HI current A→B and Hinglish resistance N→P. Chemistry EN A→B, HI A→B and Hinglish tie C→D. The shared mock initially produced HI C→D and Hinglish E→F, both passed. A fresh mock replay verified the intended Hindi and Hinglish pairs. Evidence in local ignored `.runtime/closure3c-final` and `.runtime/closure3c-chem`. PDF export and QA endpoint revalidation excluded.
- Pending independent review, educator approval, authorized multilingual Gemini QA and BUG-004 reliability work. Production expansion remains NO-GO. No live calls, hosted writes, migrations or deployment.

## Dec 25 — Phase 5D.3E: Chemistry Final Validation Corrections

Resolved `D-01`, `D-02`, `D-03`, and `D-04` in `apps/api/app/limiting_reactant.py` against `f202b3e` without touching Physics, frontend, shared `claims.py`, or scoring thresholds. Added `apps/api/tests/test_phase5d3e_chemistry.py` covering every reported case, adjacent multilingual variants, valid corrections/questions/ties, molar-mass units, and all 48 localized Chemistry templates.

- **Targeted tests** (`test_phase5d3e_chemistry.py`, `test_limiting_reactant.py`, `test_phase5d2b_chemistry.py`, `test_phase5d3a_fixes.py`): **278 passed, 0 failed, 0 skipped, 1 warning** in 1.92 s.
- **Final full backend regression** (`apps/api` `pytest -q`): **1060 passed, 0 failed, 0 skipped, 1 warning** (Starlette deprecation) in 7.69 s.
- **Chemistry Chromium mock journeys (3/3 `PASS`, zero Gemini calls):**
  - `en-first`: `Reaction A → B`, `2/0` `LIKELY_LANGUAGE_GAP` → `TermBridge` → `2/2` `UNDERSTANDING_DEMONSTRATED`.
  - `hi-second`: `Reaction C → D`, `0/2` `POSSIBLE_CONCEPT_GAP` → `PersonaClass (नामांकित चित्र)` → `2/2` `UNDERSTANDING_DEMONSTRATED`, `misconception="no_longer_evidenced"`.
  - `hinglish-tie`: `Reaction E → F`, `0/0` `POSSIBLE_MIXED_GAP` → `PersonaClass (Steps) + TermBridge` → `2/2` `UNDERSTANDING_DEMONSTRATED`, `misconception="no_longer_evidenced"`.
- **Remaining gates:** Independent closure review of 5D.3E, qualified educator approval of both packets, authorized live Gemini QA across EN/HI/Hinglish, and `BUG-004` upstream reliability. Both subjects remain dev/test-only (`NO-GO` for production activation).

## Dec 25 — Phase 5D.3F: Independent Chemistry Closure & Phase 5D Closeout

Independent read-only audit of `bcc783d` closed `D-01`, `D-02`, `D-03`, and `D-04` with zero confirmed P0–P2 defects. All 48 localized Chemistry templates passed association and leak checks (`0/48` failures). Existing Chromium artifacts (`chem-en-first`, `chem-hi-second`, `chem-hinglish-tie`) confirmed first-reactant limiting (`Reaction A`, `Reaction E`), second-reactant limiting (`Reaction B`, `Reaction D`), and exact tie (`Reaction C`, `Reaction F`) with independent transfers and `insightsState="complete"`. Reused `1060 passed, 0 failed, 0 skipped, 1 warning` backend regression at `bcc783d`.

- **Offline technical status:** **Physics (`ohms_law`) — `GO` (offline technically accepted)**; **Chemistry (`limiting_reactant`) — `GO` (offline technically accepted)**. **Neither is production-approved**; both remain dev/test-only.
- **Bounded grammar limitations (non-blocking):** `"Neither reactant is in excess."` is not currently matched by `_TIE_CLAIM` (checks `neither ... limiting`); full-word `"32 g/mole"` safely rejects as `contradictory` (`g/mol`, `g mol⁻¹`, `g mol^-1` pass).
- **Remaining external gates (Production remains `NO-GO`):** Qualified educator sign-off on both review packets, authorized live Gemini QA across EN/HI/Hinglish, `BUG-004` upstream provider reliability, and separate owner approval before removing dev/test-only opt-in gates.


## Dec 27 — Phase 5E.2: Four-Subject Synthetic Demonstration

Expanded the existing stateless `/offline-demo` walkthrough from a single English osmosis fixture to all **4 subjects × 3 languages (12 combinations)** while preserving default `osmosis`/`en` compatibility and leaving production routes, validators, scoring, and fail-closed `flags.ts` capability gates unchanged.

- **Backend (`apps/api/app/offline_demo.py`, `apps/api/app/main.py`):** Added allowlisted `?topic=` (`osmosis`, `derivative`, `ohms_law`, `limiting_reactant`) and `?lang=` (`en`, `hi`, `hinglish`) parameters returning `422` on invalid values. Every attempt executes through `MockProvider` + real `assess()`; every `insights` payload validates against `app.insights.Complete`; baseline and transfer scenarios are distinct. Zero Gemini calls, zero DB writes, zero auth or production adapter activation.
- **Frontend (`apps/web/app/api/offline-demo/route.ts`, `apps/web/app/offline-demo/offline-demo.tsx`, `offline-demo.css`, `apps/web/app/page.tsx`):** Forwarded validated `topic`/`lang` params (fail-closed `422`), added compact Subject & Language chip selectors, explicit `Offline accepted · Not production-approved` badge for Physics/Chemistry, `Reset walkthrough` button, focus/scroll management on stage transitions, stale-response guard (`AbortController` + request sequence ID), localized controls/content, and clarified landing CTAs (`Start Learning` vs `4-Subject Synthetic Demo`).
- **Verification:**
  - **Backend pytest:** `1091` passed total (`31/31` new in `tests/test_offline_demo.py`; default `osmosis/en`, all 12 combos, `422` rejection, and `MockProvider` spy checks).
  - **Frontend:** `typecheck`, `lint`, and `next build --webpack` passed.
  - **Chromium end-to-end (`.runtime/phase5e2/`, zero non-demo API calls):** All 12 combinations verified through the real Next.js proxy + FastAPI backend, including landing CTAs, proxy `422`, independent lesson controls, `Reset walkthrough`, rapid switching stale-response guard, `390px` mobile containment, and `503` error/retry recovery.
  - **3-page A4 `BridgeReport` PDFs:** Verified exact **3 pages** via `pypdf` for `math-en-report.pdf`, `physics-hi-report.pdf`, and `chem-hinglish-report.pdf`; visually inspected `physics-hi-report.pdf` (zero clipping, crisp Devanagari).
- **Remaining non-blocking note:** `apps/web/app/learn/insights/path.tsx` offline next-step line still uses a fixed osmosis phrasing (`net-flow rule with a different pair of concentrations`) across other subjects. Production expansion remains `NO-GO` pending external gates.


## Dec 27 — Phase 5E.4: Demo Correctness & Usability Fixes

Resolved Phase 5E.3 findings (`D-01`, `D-02`, `D-03`, `D-04`, `D-05`, `D-07`) against `0f91d32` with zero backend code changes, zero Gemini calls, zero hosted writes, and unchanged production gates.

- **`D-01`:** Added shared `offlineNextStepMessage(topic, language)` in `apps/web/app/learn/insights/messages.ts`, consumed by both `BridgePath` (`path.tsx`) and `BridgeReport` (`report.tsx`) so all 4 subjects × 3 languages display accurate, localized next-step recommendations with zero osmosis leakage.
- **`D-02`:** Repaired `apps/web/tests/offline-demo.spec.ts` to run against canonical live `/api/offline-demo` responses (no duplicated fixture blobs), covering default `osmosis/en`, Physics/HI & Chemistry/EN recommendations/formats, `390px` touch targets, and localized `503` error/retry recovery.
- **`D-03`:** Added a localized note inside the selector panel explaining that each subject/language combination represents a separate fixed synthetic learner.
- **`D-04`:** Localized demo error states (`unavailable`, `mismatch`) and retry controls in EN/HI/Hinglish.
- **`D-05`:** Fixed `view.tsx` offline format note to render the recorded `messages.format` (`Story Mode` / `Labelled Visual Mode` / `Step-by-Step Mode`) instead of hardcoding `Story Mode`, localized across EN/HI/Hinglish, and verified `TermBridge`-only journeys.
- **`D-07`:** Raised mobile (`<=700px`) touch targets in `offline-demo.css` (`.offline-chip`, `.offline-live-link`, `.offline-insights-actions .btn`, `.offline-stage-button`, `.offline-tool-button`) to `44–48px`.
- **Verification:**
  - Frontend `typecheck`, `lint`, and `next build --webpack`: **passed**.
  - Playwright `tests/offline-demo.spec.ts`: **`4 passed (5.1s)`**.
  - All **12/12** subject × language recommendations verified on-screen and in `BridgeReport` (zero osmosis leaks); mobile `scrollWidth === 390`.
  - Representative PDFs (`math-en-report.pdf`, `physics-hi-report.pdf`, `chem-hinglish-report.pdf`) confirmed **exactly 3 A4 pages** each via `pypdf` (visual inspection of `physics-hi-report.pdf` page 3 confirmed accurate Hindi Ohm's law recommendation).
  - Backend untouched — no backend regression run required.


## Dec 27 — Phase 5E.5: Student-Friendly Visual Modernization

Modernized the frontend visual layer against `152ea41` while retaining the teal identity, Plus Jakarta Sans, Noto Sans Devanagari, existing APIs, assessment flow, scoring, production capability gates, and 3-page A4 PDF print layout. Zero backend changes, zero new dependencies, zero Gemini calls, and zero hosted writes.

- **Global theme & states (`apps/web/app/globals.css`):** Refined ink/paper/border palette, added sticky frosted header (`backdrop-filter: blur(10px)`), stronger teal+amber hero wash, `journeyStrip`/`journeyCard` layout, `subjectGrid` cards with reduced-motion hover lift, `langCard` native-script previews, distinct left-accented `.notice` cards (`error`/`success`/`loading`/`empty`), and dashed read-only styling for locked BridgeCheck/BridgeBack inputs.
- **Landing (`apps/web/app/page.tsx`):** Added 4-step **The learning loop** visual strip (`BridgeCheck → TermBridge & PersonaClass → BridgeBack → Insights & Report`) with clearer hero spacing and dual CTA labeling.
- **Workspace (`apps/web/app/learn/workspace.tsx`):** Upgraded subject selection to an illustrated 2-column card grid (with `FlaskConical`/`ChartSpline`/`Zap`/`Atom` icons and `Dev` badge on dev/test candidates) and language selection to native-script preview cards (EN/HI/Hinglish). Production capability gates unchanged.
- **Diagnosis & Offline Demo (`results.css`, `offline-demo.tsx`, `offline-demo.css`):** Pill-shaped score level badges with higher contrast, subtle `SourceTrace` hover highlight, compact left-accented provenance banner, and collapsible `<details open>` selector panel showing the active subject/language in its summary.
- **Verification:**
  - Frontend `typecheck`, `lint`, and `next build --webpack`: **passed (exit 0)**.
  - Playwright `tests/offline-demo.spec.ts`: **`4 passed (4.3s)`**.
  - Before/after screenshots captured in `.runtime/phase5e5/{before,after}/` across `/`, `/learn`, and `/offline-demo` at `1440px` and `390px` — **zero horizontal overflow (`scrollWidth === viewport`)** on all 6 captures.


## Dec 27 — Phase 5E.6: Interactive Guided Learning Experience

Introduced reusable progressive guided learning interactions across both the lesson workspace (`apps/web/app/learn/lesson/`) and the offline synthetic walkthrough (`apps/web/app/offline-demo/`). Zero backend changes, zero new dependencies, zero Gemini calls, zero hosted writes, and unchanged scoring/assessment/production gates.

- **`ProgressiveBlocks` (`content.tsx`, `lesson.css`):** Reusable keyboard-accessible stepper (`ArrowLeft` / `ArrowRight`, `Previous` / `Next step` / `Replay`, progress bar, `Step X of N`, and `Show all` toggle) for `story` and `steps` modes — reducing text density while preserving full readability.
- **`Diagram` (`content.tsx`):** Added `ArrowLeft` / `ArrowRight` keyboard cycling across label annotations and a localized `Label X of N` counter.
- **`TermBridge` recall-before-reveal (`content.tsx`):** Added a `Try again` control on `practice === "review"` for repeated local-only recall attempts without altering grading or persistence.
- **Offline walkthrough (`offline-demo.tsx`, `offline-demo.css`):** Added progressive `Part X of N` narrative stepper (`Previous`/`Next part`/`Replay` with pill dot indicator), localized `Recall before reveal · local only` flashcard (`Reveal term` / `Hide term` masking the target term until clicked), and `scroll-margin-top: 96px` on stage headings for clean scroll jumps below the sticky header.
- **Verification:**
  - Frontend `typecheck`, `lint`, and `next build --webpack`: **passed (exit 0)**.
  - Playwright `tests/offline-demo.spec.ts`: **`4 passed (4.8s)`**.
  - Interactive Chrome verification (`.runtime/phase5e6/`): EN step deck + `Reveal term`/`Hide term` + `Replay`, Hindi Physics `भाग 1 / 2` at **`390px` (`scrollW === 390`)**, and Hinglish Chemistry recall card — **all `PASS`**.


## Dec 27 — Phase 5E.7A: Learning Insights UX Modernization

Redesigned `Learning Insights` into a summary-first, collapsible layout (`apps/web/app/learn/insights/view.tsx`, `insights.css`) against `424cd25`. Zero backend changes, zero new dependencies, zero Gemini calls, zero hosted writes, and unchanged scoring, APIs, production gates, and 3-page A4 `BridgeReport` PDF layout.

- **Summary-first card:** Combines topic badge, pattern chip, side-by-side baseline/reassessment outcomes, compact independent **Concept / Terminology before → after** score delta rows (`0/2 → 2/2`), subject-specific **next step** (`offlineNextStepMessage` / `messages.suggestion`), concise support/format line, prominent **`Export PDF`** + **`Review evidence`** actions, and limitation disclaimer.
- **Collapsible secondary disclosures (all collapsed by default, `>=44px` summaries, keyboard `Enter` verified):**
  1. `Detailed diagnostic profile` (`BridgeProfile`)
  2. `Reasoning details & fixed intervention` / `support history`
  3. `View step-by-step synthetic roadmap` / `next practice plan` (`BridgePath`)
  4. `Review synthetic responses and source passages` (`#insight-evidence`, `SourceTrace`)
- **Print independence:** `BridgeReport` portal renders full evidence/profile/roadmap regardless of collapsed screen state.
- **Measured height improvements & verification:**
  - `mobileInsightsH` (`390px`): **`1,524 px`** (down from ~`3,800–4,200 px`, **>60% reduction**; well past 40% target).
  - `summaryCardMobileH` (`390px`): **`942 px`** (summary + scores + next step + `Export PDF` within **1.1 mobile viewports**, well inside 2-viewport `1,688 px` budget).
  - `desktopInsightsH` (`1280px`): **`1,248 px`**.
  - `mobileScrollW`: **`390`** (zero horizontal overflow).
  - Representative PDFs (`math-en-report.pdf`, `physics-hi-report.pdf`, `chem-hinglish-report.pdf`): **3 exact A4 pages each** with all screen disclosures collapsed.
  - Frontend `typecheck`, `lint` (**0 errors, 0 warnings** after removing unused `ScoreValue`), and `next build --webpack`: **passed (exit 0)** (also includes Phase 5E.6 `scroll-margin-top: 96px`).
  - Playwright `tests/offline-demo.spec.ts`: **`4 passed (5.8s)`**.


## Dec 27 — Phase 5E.7B: Interactive Scientific Simulations

Added two reusable, deterministic, teaching-only React+SVG simulations (`apps/web/app/learn/lesson/simulations.tsx`, `simulations.css`) integrated strictly inside teaching views (`PersonaClass` visual mode in `content.tsx` and Stage 2 `OfflineLesson` in `offline-demo.tsx`). Zero backend changes, zero new dependencies, zero Gemini calls, zero hosted writes, and unchanged scoring/evidence/production gates.

- **`OsmosisSimulation` (distinct practice jars `M` & `N`):** Adjustable `0%–10%` sugar sliders, selectively permeable membrane SVG, blocked solute dots, net-flow arrow (`M → N` / `N → M`), dynamic equilibrium opposing arrows (`M = N`), presets (`M < N`, `Equal 4% = 4%`, `M > N`), `Reset`, simplified model assumptions, EN/HI/Hinglish labels, and `aria-live="polite"` text alternative.
- **`DerivativeSimulation` (distinct practice curve `f(t) = t² − 4t + 5`, exact `f'(t) = 2t − 4`):** Movable point slider (`t = 0..4`, step `0.5`), SVG parabola + color-coded tangent line, presets (`Negative t=1`, `Zero t=2`, `Positive t=3`), `Reset`, EN/HI/Hinglish labels, and `aria-live="polite"` text alternative.
- **Verification:**
  - Frontend `typecheck`, `lint` (**0 errors, 0 warnings**), and `next build --webpack`: **passed (exit 0)**.
  - Playwright `tests/offline-demo.spec.ts`: **`4 passed (7.1s)`**.
  - Focused simulation Chrome verification (`.runtime/phase5e7b/`): Osmosis `left-to-right` / `equilibrium` / `right-to-left` / `Reset` + keyboard `ArrowLeft`; Derivative `negative (-2 m/s)` / `zero (0 m/s)` / `positive (+2 m/s)` / keyboard `ArrowRight (t=3.5, +3 m/s)` / `Reset`; **zero** simulations on Stage 1 (`BridgeCheck`), Stage 3 (`BridgeBack`), Physics, or Chemistry; Hindi Osmosis at **`390px` (`scrollW === 390`)**.
- **Note / Limitation:** The two simulations cover active subjects (`osmosis`, `derivative`). Interactive simulations for dev/test candidates (`ohms_law`, `limiting_reactant`) are intentionally deferred until educator sign-off and production activation.


## Dec 27 — Phase 5E.9A: Frontend Acceptance Corrections (`F-01`–`F-07`)

Resolved all 7 independent Phase 5E.8 frontend findings (`F-01`–`F-07`) against `2880536` with zero backend changes, zero new dependencies, zero Gemini calls, zero hosted writes, and unchanged scoring/assessment/production gates.

- **`F-01` (`offline-demo.tsx`):** `OfflineLesson` renders strictly from `intervention.choice` and `intervention.format`. `term_only` excludes conceptual decks, simulations, and worked examples; `visual` renders simulations (Bio/Math) or compact static formula SVG cards (Physics/Chemistry); `story`/`steps` render matching decks.
- **`F-02` (`lesson/page.tsx`, `lesson/content.tsx`):** Per-format `step`, `showAll`, and `diagramLabel` progress stored in React state keyed by `w.id` (restores on format switches, resets on session change).
- **`F-03` / `F-04` (`globals.css`):** Scoped sticky nav strictly to `body > header`, added `@media print` reset, and added `html { scroll-padding-top: 96px; }` for visible focused destinations.
- **`F-05` (`offline-demo.tsx`, `insights/view.tsx`):** Programmatic `scrollIntoView` respects `prefers-reduced-motion`.
- **`F-06` (`insights.spec.ts`, `path.spec.ts`, `profile.spec.ts`):** Updated obsolete assertions for collapsed disclosures and switched legacy offline tests to canonical `/api/offline-demo`.
- **`F-07` (`simulations.tsx`):** Changed Osmosis default/presets to `(3, 7)`, `(5, 5)`, `(9, 3)` (strictly distinct from all scored pairs) and rendered exact `2 × pct` dots (`0..20` in 5×4 grid) across `0–10%` with zero clamping.
- **Corrected metric note (Phase 5E.7A):** Exact measured mobile Insights height reduction against the comparable baseline is **`52.4%`** (superseding the earlier `>60%` estimate; still well past the `40%` target).
- **Verification:**
  - Frontend `typecheck`, `lint` (**0 errors, 0 warnings**), and `next build --webpack`: **passed (exit 0)**.
  - Playwright: **`43/43 passed (20.7s)`** across `insights.spec.ts` (excl. live `/pilot` setup), `path.spec.ts`, `profile.spec.ts`, and `offline-demo.spec.ts`; `lesson.spec.ts` **`7/7 passed`** (`50/50` deterministic tests green).
  - `verify_5e9a.mjs`: **12/12** offline combinations matched `choice`/`format` DOM, inner stage headers verified `position: static`, Osmosis density exact `0..10%` (`14 + 2*pct` dots).
  - Fresh 3-page A4 `BridgeReport` PDFs (`math-en`, `physics-hi`, `chem-hinglish`): **exact 3 pages each**, all **9 pages** visually inspected (zero overlap, zero clipping, crisp Hindi matras, complete evidence, accurate localized recommendations).


## Dec 27 — Phase 5E.9C: Residual Frontend Acceptance Fixes

Closed residual Phase 5E.9B findings against `f06da9c` with zero backend changes, zero new dependencies, zero Gemini calls, zero hosted writes, and unchanged scoring/API/persistence/production gates.

- **Physics & Chemistry visual SVGs (`offline-demo.tsx`):** Added localized closed-circuit Ohm's law SVG (`V = 15 V`, `R = 3 Ω`, `I = 5 A`, source/resistor/current arrow) with distinct practice values and white label backing pills, and localized stoichiometry ratio comparison SVG (`CH4 + 2O2 → CO2 + 2H2O`, limiting `O2` `1.5 < 2.0` plus `2 mol CH4 & 4 mol O2` exact-tie check).
- **`term_only` vocabulary concealment (`offline-demo.tsx`):** Neutral localized heading, term masking inside `Definition` / `Related terms`, and hidden `SourceTrace` / reflection until reveal (re-conceals on hide).
- **Durable regression coverage (`offline-demo.spec.ts`, `insights.spec.ts`):** Added tests for both visual SVGs and all 4 `term_only` fixtures (`osmosis/hi`, `derivative/hi`, `ohms_law/en`, `limiting_reactant/en`), restored exact axis-specific baseline/reassessment score assertions (`complete`, `partial`, `inconclusive`), and restored explicit `Review evidence` → `#insight-evidence > summary` focus assertion.
- **Simulation reachability note:** Bio (`OsmosisSimulation`) and Math (`DerivativeSimulation`) simulations remain available in `PersonaClass` visual mode (`apps/web/app/learn/lesson/content.tsx`), but are not reachable in the current 12 offline fixtures (`osmosis` uses `story`, `derivative` uses `steps`).
- **Verification:**
  - Frontend `typecheck`, `lint` (**0 errors, 0 warnings**), and `next build --webpack`: **passed (exit 0)**.
  - Playwright `offline-demo.spec.ts` + `insights.spec.ts` (excl. live `/pilot` setup): **`32/33 passed`** on first run (`partial` fixture had typo expecting `2/2` instead of `0/2 → 0/2`); after fixing, **`partial fixture` passed (`1.7s`)** → **`33/33` green**.
  - Mobile `390px` screenshots (`.runtime/phase5e9c/`): `physics-circuit-390.png` and `chem-stoich-390.png`, both **`scrollW === 390`**.
  - Prior PDF & unrelated regression evidence reused (not repeated).

### Phase 5E.9C follow-up on d0b9856

The open subject selector and its summary repeated the English answer outside the lesson. Both now show only the selected subject during term-only intervention. Regression checks cover page text before reveal and after hiding across four fixtures, plus ordered baseline and reassessment pairs for both score rows.

Targeted local Playwright run passed 6/6 (diagrams, recall, complete, partial, inconclusive and evidence focus) using the synthetic fixture builder and mocked insights. Offline simulations remain outside the fixed story and steps fixtures. No live or hosted checks.


## Dec 27 — Phase 5E Closeout: Independent 5E.9F `GO`

Independent Phase 5E.9F acceptance review issued **`GO`** at checkpoint **`258245b`** (`feat/production-readiness`). All Phase 5E objectives are closed and accepted offline:

- **Checkpoint:** **`258245b`** (preceded by `0f91d32`, `152ea41`, `a9638c8`, `424cd25`, `c0cc05b`, `2880536`, `f06da9c`, `d0b9856`).
- **Key verification evidence:**
  - Backend pytest (baseline `0f91d32`, backend untouched thereafter): **`1,091 passed, 0 failed`** (`31/31` new in `tests/test_offline_demo.py`; 1 pre-existing Starlette deprecation warning).
  - Frontend build (`258245b`): `typecheck`, `lint` (**0 errors, 0 warnings**), and `next build --webpack` **passed**.
  - Playwright & Chromium verification: `43/43` across `insights.spec.ts` (excl. live `/pilot` setup), `path.spec.ts`, `profile.spec.ts`, and `offline-demo.spec.ts`; `7/7` `lesson.spec.ts`; **`8/8` targeted Phase 5E.9E recall/score regressions** (`body.innerText()`/`ariaSnapshot()` concealment across all 4 `term_only` fixtures; exact ordered `baseline→reassessment` pairs).
  - Visual & PDF evidence: All **12/12** offline subject × language combinations verified (`choice`/`format` DOM match, distinct Physics circuit & Chemistry stoichiometry SVGs, zero osmosis leakage); **9/9 pages** visually inspected across 3 fresh A4 `BridgeReport` PDFs (`math-en`, `physics-hi`, `chem-hinglish`, exact 3 pages each); **zero horizontal overflow** at `390px` mobile and `1440px` desktop.
  - **Measured mobile Insights height reduction (Phase 5E.7A):** **`52.4%`** (summary card + independent scores + next step + `Export PDF` within first two mobile viewports).
  - **Simulation reachability:** `OsmosisSimulation` and `DerivativeSimulation` remain available in `PersonaClass` visual mode (`content.tsx`), but are not reachable in the current 12 offline fixtures (`osmosis` uses `story`, `derivative` uses `steps`).
- **Remaining external production gates (`NO-GO` for production expansion):**
  1. Qualified educator sign-off on [OHMS_LAW_EDUCATOR_REVIEW.md](OHMS_LAW_EDUCATOR_REVIEW.md) & [LIMITING_REACTANT_EDUCATOR_REVIEW.md](LIMITING_REACTANT_EDUCATOR_REVIEW.md).
  2. Authorized live Gemini QA for Physics, Chemistry, and Math Hinglish Stage 2C closure.
  3. `BUG-004` upstream provider reliability / `503` mitigation.
  4. Owner approval prior to removing dev/test-only opt-in gates (`flags.ts` / `/api/material`) or merging to `main`.


## Dec 27 — Phase 5F.2: Bounded Live QA Infrastructure Hardening

Hardened live QA harnesses and accounting against `6d207f6` with zero live Gemini calls, zero hosted writes, zero new dependencies, and zero production routing/scoring/gate changes. See [BOUNDED_LIVE_QA.md](BOUNDED_LIVE_QA.md).

- **Changes:** Added `scripts/qa_budget.py`, `scripts/qa_browser.mjs`, `apps/api/tests/test_qa_budget.py`, and `docs/BOUNDED_LIVE_QA.md`; updated `scripts/instrumented_live_api.py`, `scripts/mock_qa_api.py`, `scripts/stage2c_journey_qa.py`, `scripts/provider_smoke_test.py`, `scripts/provider_stage2_eval.py`, `scripts/*_browser_journey.mjs` (`105s` waits), `apps/api/app/live.py` (comment only: two shared retries), `apps/api/tests/test_provider_smoke.py`, `docs/PROVIDER_SMOKE_TEST.md`, and `docs/PROVIDER_STAGE2.md`.
- **Verification:**
  - Focused mocked pytest (`tests/test_qa_budget.py`, `tests/test_provider_smoke.py`): **`53 passed in 4.83s`** (concurrent race safety, request/cost/time/model/transient limits, acceptance rejection of mock/truncated/stale/axis/score defects, SDK `countTokens` boundary, worker kill/timeout cleanup, dry-run default without `--authorize-live`).
  - QA matrix dry-runs (`stage2c_journey_qa.py`, `instrumented_live_api.py`): **`0` network requests**, `79` expected / **`96` max generations + `96` max `countTokens`**, **`USD 0.5308416` max reservation**, **`3,600s` total monotonic deadline**.
  - `provider_stage2_eval.py --dry-run`: safely failed closed (`credential missing`) with zero network calls.
  - Browser runners (`stage2c`, `physics`, `chemistry`): aligned to **`105,000 ms`** provider-operation waits.
- **Remaining blockers (Production expansion = `NO-GO`):** Separate owner authorization + `--verified-billing` attestation before any live Gemini run, qualified educator sign-off on Physics & Chemistry review packets, and open `BUG-004` upstream provider availability.


## Dec 27 — Phase 5F.3A: Minimal QA Safeguard Closure

Closed the 3 residual Phase 5F.3 findings against `543ee84` with zero production changes, zero Gemini/countTokens calls, zero hosted writes, and zero new dependencies.

- **Changes:** Disabled `scripts/stage1_live_qa.py --execute` (preserving dry-run), wrapped `run.closed = True` in `with run.lock:` in `scripts/instrumented_live_api.py`, allowed credential-free `scripts/provider_stage2_eval.py --dry-run` fixture/schema validation (`credential=absent`), updated `docs/BOUNDED_LIVE_QA.md`, and added 3 focused regression tests in `apps/api/tests/test_qa_budget.py`.
- **Remaining limitations:** Budgets are strictly per-process in memory (no distributed ledger); operators must enforce explicit per-case authorization, prohibit restarts/retries under the same approval, and track cumulative spend across runs. `BUG-004`, educator sign-off, and live Gemini QA remain open (`NO-GO` for production expansion).


## Dec 28 — Phase 5F.3B: Bounded QA Safeguards Accepted (`CONDITIONAL GO` for `A1`)

Independent targeted review of `543ee84..d2ac05d` accepted Phase 5F.2/5F.3A bounded QA safeguards with **`CONDITIONAL GO` for supervised, single-process `A1` (`bio-hi`, `gemini-3.1-flash-lite`)**:

- **Accepted checkpoint:** **`d2ac05d`** (`feat/production-readiness`; zero production code changes beyond the 1-line `live.py` retry comment in `543ee84`).
- **Evidence recorded:** **`56/56` passed** in `tests/test_qa_budget.py` + `tests/test_provider_smoke.py`; legacy `stage1_live_qa.py --execute` blocked (exit `2`); lock-safe exception close with no deadlock; credential-free Stage 2 dry-run verified (`network_requests=0`, `output_file_created=false`).
- **Accepted limitation:** Single-process in-memory budget only (no distributed ledger) — supervised per-case execution, no restarts/retries under the same approval, and operator-maintained cumulative allowance.
- **Pending before execution:** `--verified-billing` attestation, explicit owner authorization for `A1`, and clean loopback setup with fresh `>=32`-char `BRIDGE_GATEWAY_TOKEN`. Unattended automation, Batch B/C without separate per-case authorization, and production expansion remain **`NO-GO`**.

## Phase 5F.4A.2 - Offline question validation diagnostics

Aligned the fresh prompt with existing application and English stem lengths, punctuation, word count and option format. Kept the two-candidate cap, independent review, grounding, scoring, localization and provider routing. Browser create and navigation share the existing 105-second budget. Removed raw prompt, scenario, answer, console and arbitrary error text from journey summaries.

Offline verification passed 44 focused backend cases (test_bug010, test_bug012, test_bug013 and test_integrity::test_failure_category) and 3 browser harness checks (intercepted Chromium 422 and 200 navigation, plus error redaction). All three journey scripts passed node --check. Synthetic ordered failures and recovery establish the mechanism only. No live calls or hosted writes. A1 requires separately authorized supervised verification. Math Hinglish Stage 2C, Physics/Chemistry live acceptance, educator review and BUG-004 remain open. Production expansion remains NO-GO.


## Dec 28 — Phase 5F.4A.3A: QA Summary Privacy Redaction

Closed the P1 nested evidence exposure in `scripts/stage2c_browser_journey.mjs` against `a5bed7a` with zero production changes, zero live Gemini/countTokens calls, zero hosted writes, and zero new dependencies.

- **Retained allowlisted fields (`summary.steps.insights`):** `state`, `sourcePage`, `baseline.{concept, terminology, outcome}`, `reassessment.{concept, terminology, outcome}`, `comparison.{concept, terminology, pattern, misconception}`. Acceptance reconciliation (`complete()`) preserved unchanged.
- **Sibling audit:** `scripts/physics_browser_journey.mjs` and `scripts/chemistry_browser_journey.mjs` verified free of raw `baseline`/`reassessment` objects.
- **Regression:** Added `test_browser_summary_redacts_nested_evidence_sentinels` executing the exact extracted JS serializer via `node` against nested sensitive sentinels (`response`, `excerpt`, `clarification`, `reasoning`, `source`, extra keys).
- **Deferred:** P2 exception wording refactor.


## Dec 28 — Independent Acceptance at `27b3203`: Question Generation QA Safeguards

Independent acceptance recorded at **`27b3203`** (`feat/production-readiness`):

- **Original Stage 2C P1:** **CLOSED** (`stage2c_browser_journey.mjs` summary allowlist verified; `36/36` in `tests/test_qa_budget.py`, `node --check` exit `0`).
- **Retained P2:** Apply explicit `comparison` field allowlist to `scripts/physics_browser_journey.mjs` and `scripts/chemistry_browser_journey.mjs` before candidate live QA.
- **Current status:** **`A1` — `CONDITIONAL GO`** (single supervised process, verified billing, clean loopback); **`BUG-004` — `OPEN`**; **Production expansion — `NO-GO`**.

## Phase 5F.4A.6 - Grounding and terminology contract

Kept the exact quotation, suspicious-content, application leakage and independent review gates. Generation instructions now require a verbatim span of at least 40 trimmed characters containing the target and supporting rule, preserved line breaks, an ASCII target with letters, nonblank rubric and genuine variants. Only the predefined osmosis demo requests the whole source. Pasted and uploaded documents retain the supporting-span contract. The existing two-candidate limit, provider routing, localization and scoring are unchanged.

202 affected backend tests passed offline, including 16 grouped predicates, ordered raw/canonical rejections, static retry feedback, sensitive sentinels, alias preservation, distractor rejection, recovery, terminal 422, SDK 502 and all 16 Biology concentration configurations reaching mocked review. One Starlette TestClient deprecation warning. No live generation, token counting, hosted writes or full regression. Historical A1 causes remain unresolved. BUG-004, multilingual live acceptance and educator sign-off remain pending.


## Dec 28 — Phase 5F.4A.7A: Unicode-Equivalent Distractor Fix

Closed the Unicode distractor P1 against `3e0daed`: applied `unicodedata.normalize("NFKC", value)` before `.casefold().split()` in `apps/api/app/questions.py` `_term_key()` without altering global scoring, localization, or retry contracts. Added focused NFKC regression cases (`ｆiltration`, `filtratiｏn`) in `apps/api/tests/test_grounding_contract.py` confirming rejection before `Review` or scoring. Zero live calls, hosted writes, or pushes.


## Dec 28 — Independent Acceptance at `e04071d`: Grounding & Terminology Integrity

Independent acceptance recorded at **`e04071d`** (`feat/production-readiness`):

- **Unicode distractor P1:** **CLOSED** (`NFKC` normalization in `questions.py` `_term_key()`, `26/26` passed in `tests/test_grounding_contract.py`).
- **Retained P2:** Physics/Chemistry browser serializer `comparison` allowlist prior to candidate live QA.
- **Current gate status:** **`A1` — `CONDITIONAL GO`** (single supervised process, verified billing, clean loopback); **`BUG-004` — `OPEN`**; **Production expansion — `NO-GO`**.

## Phase 5F.5A - Deterministic supported assessments

Fresh Osmosis and Derivative demos and BridgeBack now use canonical adapter applications, exact page grounding and fingerprint-based A/B/C placement. Construction provenance is separate from live review and evidence calls. A1 now expects 5 successful calls and B1 expects 11. Original caps remain 8 and 16 respectively.

Focused offline pytest run passed 567 tests, including 32 scenarios, raw and canonical leakage, negative review, three languages, provenance, QA rejection cases, ownership and candidate routing. Six SDK boundary simulations were excluded to avoid token-count requests. One Starlette TestClient deprecation warning. Both local Chromium mock journeys passed with complete Insights. Biology Hindi scored 2/0 then 2/2 (5 calls through diagnosis, 10 total). Mathematics Hinglish scored 0/0 then 2/2 (11 total). These are synthetic checks only.

No live calls, token counting, hosted writes or full regression. Independent acceptance and separately authorized bounded A1 remain pending. BUG-004 and educator review remain open. Production expansion stays NO-GO.

## Phase 5F.5B.1 - QA evidence reconciliation

QA-only correlation now joins session usage to each transport attempt. A1/B1 retain 5/11 nominal successes and 8/16 attempt caps. No assessment, scoring or budget changes.

Offline verification passed 85 tests in test_qa_budget.py and test_qa_counter.py, including seven mocked SDK simulations. Both supported cases rejected fabricated retries, duplicate identities, wrong attribution and token discrepancies. Clean runs, recovered retries and verified repairs passed. One Starlette TestClient deprecation warning. No live or hosted requests. Independent acceptance and separately authorized live verification remain pending.

## Dec 28 — Phase 5F.5B Independent Acceptance at `27f436e`

Independent acceptance recorded at **`27f436eb7b915495f3a83db1ba52fed8f4034261`** (`feat/production-readiness`):

- **Deterministic assessment architecture (`b64ace3`):** **ACCEPTED**.
- **QA reconciliation P1 (`27f436e`):** **CLOSED**.
- **Independent probes:** **36/36** passed; **30/30** inconsistent cases rejected.
- **Current gate status:** **Revised `A1` — `CONDITIONAL GO`** (single supervised process, verified billing, clean loopback); **`BUG-004` — `OPEN`**; **Production expansion — `NO-GO`**.

## Phase 5F.5B.3 - Semantic repair reconciliation

Reproduced all four 5F.5B.2 false acceptances and a partial B1 transfer history before fixing the QA gate. The gate now pairs every initial failure with one verified repair on the same axis and trace, limits repairs to one per evaluation and requires all three shared B1 setup calls. Separate BridgeCheck and BridgeBack repairs and recovered transport retries passed.

Offline QA verification passed 112 tests in test_qa_budget.py and test_qa_counter.py, with one Starlette TestClient deprecation warning. Assessment, scoring and operational budgets are unchanged. No live or hosted requests. A1 remains on hold pending independent acceptance. BUG-004 remains open.

## Phase 5F.5B.5 - Consolidated QA evidence closure

Extended the existing QA fixtures to cover the reconstructed 119 probes and
additional lifecycle checks. A1/B1 now reconcile request traces, shared transfer
history, finding provenance, per-instance retries and the preflight reservation
ledger. Valid independent retries and repairs pass. No scoring or budget changes.

Offline verification from apps/api with python -m pytest -q tests/test_qa_budget.py
tests/test_qa_counter.py passed 173 tests with one Starlette deprecation warning.
No live provider requests, token counting or hosted writes. A1 remains on hold
pending independent acceptance. Production expansion remains NO-GO.

## Dec 28 — Phase 5F.5B.6: QA Evidence Blockers at `bce64c9`

Audit recorded at **`bce64c9b74c6fd3cacec42bf5368d43124996339`** (`feat/production-readiness`):

- **Results:** **157/157** persisted regressions passed; **40/49** invalid mutations rejected; **5/5** legitimate recoveries accepted.
- **P1 OPEN:** Incomplete reservation field sets permit coordinated identity corruption.
- **P2 OPEN:** B1 transfer history equality permits `bool`/`int`/`float` mismatches.
- **Retained:** Candidate serializer P2 (`comparison` allowlist in Physics/Chemistry browser scripts), **`BUG-004` — `OPEN`**, educator sign-off gates.
- **Gate status:** **Deterministic architecture — `ACCEPTED`**; **`A1`/`B1` — `NO-GO`**; **Production expansion — `NO-GO`**.

## Dec 28 — Phase 5F.6: Application Runtime Diagnosis (Read-Only)

Confirmed UI error (`"Generation is unavailable. Contact the operator before trying again."`) is **provider-free configuration**: `POST /api/check` → `POST /v2/sessions/evaluate` returned **HTTP `503`** (`provider_configuration`, `category=configuration`) with **zero provider calls** (`attempts=0`, `retries=0`, `key_present=False`). Running local processes predated `bce64c9` (QA script/test/doc commits only). No app edits, restarts, live calls, or hosted writes.

## Dec 28 — Phase 5G.2A restricted provider-free staging

Added independent server allowlists on Next.js and FastAPI, strict mode and credential checks, localized demo-only navigation and a [deployment checklist](RESTRICTED_STAGING.md). Staging requires explicit mode on each service. No migration or assessment changes. Hosted startup still requires verified storage.

Local evidence on the production web build with loopback test API and memory storage:

- 74 focused pytest passes (test_restricted_demo, test_offline_demo, test_storage_configuration). All 12 combinations passed with Gemini construction and store put/get/edit/delete forbidden.
- Web build, typecheck and lint passed. Restricted Chrome 8/8 passed (offline-demo and restricted-demo). Normal Chrome 8/8 passed (offline-demo and disabled candidate-capabilities). Eight separate invalid web configurations returned 503 across health, learning and demo pages.
- Initial concurrent normal browser and configuration probes timed out. Separate reruns passed with longer test deadlines. No application timeout changes.

No live requests, token counting, hosted writes, deployment or feature activation. Platform enforcement and current hosted readiness remain unverified. Keep ingress closed. A1/B1 and production expansion remain NO-GO.

## Dec 28 - Phase 5G.2C cross-service mode consistency

Added a per-request HMAC challenge and response, private web readiness and a second mode check on demo data. Both staging processes require explicit restricted mode. Normal deployments outside staging retain unset or explicit normal mode and need an upgraded API and shared gateway key. See [startup and ingress requirements](RESTRICTED_STAGING.md).

Focused local evidence with memory storage and production web build:

- 75 pytest passes across restricted demo, offline demo and storage configuration. Initial Windows temporary directory permissions caused 17 setup errors. A fresh workspace basetemp resolved all 17.
- Web production build including TypeScript passed. Targeted ESLint covered the three changed web files.
- scripts/check_demo_modes.py passed all four combinations, stopped API, forged client headers, missing, malformed, forged and replayed proof, mixed replica response, internal routing headers and staging configuration checks.
- Chrome restricted 8/8 including all 12 synthetic combinations. Normal offline 6/6 plus 2/2 disabled candidate checks after setting QA_CANDIDATES=disabled for the initially skipped cases.

No hosted verification, live generation, migrations, deployment or assessment changes. Restricted staging ingress and production expansion remain NO-GO.


## Dec 28 — Phase 5G.2D Closeout: Restricted Staging Application Controls Accepted

Independent Phase 5G.2D acceptance recorded at **`d12c36c`** (`feat/production-readiness`, preceded by `4d6b5f6`):

- **Closed locally:** `G1-01`, `G1-03`, and `G1-10`.
- **Verified evidence:** **4/4** web/API mode matrix; **HMAC / freshness / route isolation** passed; **25 distinct challenges** verified.
- **Deferred:** `P3` challenge reuse hardening.
- **Gate status:** **Infrastructure preparation — `GO`**; **Ingress — `NO-GO`**; hosting blockers, coordinated web/API upgrade & rollback requirements, `BUG-004`, educator sign-off, and existing live QA gates remain open. See [RESTRICTED_STAGING.md](RESTRICTED_STAGING.md).

## 2026-12-28 Phase 5G.3B offline implementation

Added single-VM deployment templates, pair and ingress checks. Local production web build and lint passed, mode matrix 4/4, Playwright offline and restricted suites 8/8 including 12 fixtures and route denials. Initial pytest inherited restricted settings and hit temp permissions. Clean test environment with unique workspace basetemp passed 1,316 tests. Disposable TLS API returned web readiness 503 untrusted and 200 trusted. Node route/framing/subject checks, synthetic pair mismatch and Compose config/missing gateway checks passed. Disposable Docker internal network had no default route. Only postgres:17 was cached. No image builds, real proxy/Access, VM firewall, load, hosted operations or rollback rehearsal. Ingress NO-GO. See RESTRICTED_STAGING.md and BUGS.md.


## Dec 28 — Phase 5G.3B.2: Nginx/njs Compatibility Closure

Fixed the P0 `njs` syntax incompatibility caught during Phase 5G.3B.1 local Docker rehearsal (`deploy/identity.js`: replaced `for...of` with indexed loop while preserving exact framing, duplicate-header, and JWT checks). Re-ran the isolated multi-container rehearsal against `nginx:alpine` + `bridge-api:rehearsal` + `bridge-web:rehearsal` (`RELEASE=d41f4c24d40a1e15a7c93bf8949b0027f65441fe`):

- **`nginx.conf` syntax:** `ok` (the standalone one-shot `-t` exited non-zero only on `bind() to 172.29.1.3:8443` without that network interface; the running proxy container mounted the exact config cleanly and returned `{"status":"ok"}` on `/ready`).
- **All 30/30 live container probes passed:** image revision labels, staging DB fail-closed, private TLS health, web `/ready`, proxy `/ready`, egress isolation (`BLOCKED OSError`), direct-origin `403`, 4 JWT rejection checks (`403`), `/offline-demo` & `/api/offline-demo` `200`, `Cache-Control: private, no-store` / no `Set-Cookie`, 8 denied routes (`404`), `POST` `405`, override `400`, body `413`, large headers `400`, long URI `414`, rate limit `[200, 200, 429, 429, 429]`, and mismatched gateway `503`.
- **Linux-host-only checks pending:** `egress.nft` nftables rules, live Cloudflare Access/Tunnel, hosted PostgreSQL TLS from the VM, and coordinated upgrade/rollback rehearsal on target host. **Ingress remains `NO-GO`** pending those host checks plus `BUG-004`, educator sign-off, and live QA gates.

## 2026-12-28 Phase 5G.3B.4

Closed G3-02/04/05 locally. Final deploy/rehearse.py run passed 155/155 network probes on cached images with Nginx 1.31.11 and njs 1.0.2. Two outsider connections were blocked. The 153 requests included nine raw cases, 16 held streams, two concurrency denials after allowing reviewer refill, one recovery, 62 requests per rate axis and one slow stream. Each axis admitted 32 and rejected 30 over 61 seconds. The deadline ended 48 continuing reads at 9.701 s. The synthetic upstream saw all 17 disconnects. See G3_REHEARSAL.txt for sanitized digests, labels and output.

Passed nginx -t, Compose ingress config --quiet with placeholders, node deploy/check.mjs and python deploy/test_manifest.py (temporary Ed25519 round trip, changed digest, config drift and tampering). Reused 1,316 backend passes and 30 prior container probes. No assessment changes or live operations. The relay and web fixture exercised transport cancellation only. Require independently signed host artifacts and the remaining gates in BUGS.md before ingress.

## Dec 28 — Phase 5G.3B.6 Closeout: Formal Local Deployment Acceptance

Independent acceptance recorded at **`92e685f55c96f0454b8a9e4dc34dcee7ac68bf08`** (`feat/production-readiness`):

- **Closed locally:** `G3-02`, `G3-04`, and `G3-05`.
- **Reused evidence:** **155/155** network probes, **17/17** cancellations, and **1,316** backend passes.
- **P2 (required before ingress):** Trusted-path readiness.
- **P3 (deferred):** Rehearsal readiness barrier.
- **Gate status:** **Private provisioning — `GO`**; **Startup — conditional**; **Ingress — `NO-GO`**.
- **Retained blockers:** Host-only checks (`egress.nft`, DNS isolation, Cloudflare Access identity & edge framing, hosted PostgreSQL `verify-full` TLS, log inspection, load, and paired rollback), `BUG-004`, qualified educator sign-off, and live Gemini QA gates. See [BUGS.md](BUGS.md) and [RESTRICTED_STAGING.md](RESTRICTED_STAGING.md).

## Dec 28 — Phase 5G.5B.3 / 5G.5B.4: Independent Release Audit & Owner Signing Prep

- **5G.5B.3 Audit at `da995bc`:** **Conditional `GO`** for owner private release signing; **zero P0/P1 blockers**; **31/31** checksums matched; **4/4** exact digest imports verified; `37/37` `runtime.lock` wheels hashed; `npm` absent from `web.sbom.json`; all `16` Critical / `256` High matches independently classified (no unresolved vendor-fixable Criticals, no new advisories).
- **5G.5B.4 Prep (`D:\BhashaBridge\5G5B4`):** Prepared canonical `release.manifest.payload.json` (`17379320...`), `release.env` (non-approving 64-zero `TUNNEL_DIGEST` sentinel excluding connector), `rollback.first-deploy.env`, `host-overlay.final.json` (unresolved host/secret fields marked `UNRESOLVED`), `transfer.inventory.json`, `SHA256SUMS`, and `OWNER_SIGNING_CHECKLIST.md` (with encrypted Ed25519 signing compatible with `deploy/manifest.py verify` / `check_pair.py`).
- **Owner-pending:** Residual-risk acceptance, offline encrypted Ed25519 keygen, fingerprint pinning, and detached signing. **Ingress remains `NO-GO`** pending target-host firewall/DNS, Access/edge framing, DB TLS, log/load/rollback, `BUG-004`, educator sign-off, and live Gemini QA.

## Dec 28 — Phase 5F.5B.8 Acceptance & Phase 5F.6A Startup Abort

- **5F.5B.8 Independent QA Acceptance at `8dfac89`:** **`GO`** for individually authorized `A1`/`B1`/`C1–C6` live QA. Closed `5F.5B.6` P1 + both P2 findings (`196` focused pytest passed, `14/14` independent Python probes passed). Deferred P3: scalar-only guard on the 4 allowlisted `comparison` fields across `stage2c`, `physics`, and `chemistry` serializers.
- **5F.6A `A1` (`bio-hi`, `gemini-3.1-flash-lite`) attempt (`b66115c4c17943bb99b0a2f71e38f504`):** **`ABORTED` before browser launch / first request** (launcher waited 10 s for the API startup snapshot; API finished writing `count=0` right after timeout). **`events.jsonl` is 0 bytes; 0 generations, 0 `countTokens`, 0 tokens, \$0.00 spent.** Ports `18001`/`13000` verified closed, temporary secrets cleared. No restart attempted under single-process rule.
- **Next:** Re-authorize one fresh `A1` process with a 30 s API startup wait if live evidence is desired for GHCI; otherwise the 4-subject offline demo remains **`GO`**.

## Dec 28 — Phase 5F.6A.1: Fresh Authorized `A1` Live Run (`435a422e09a64d7385ca2828cfe481ac`)

- **Result:** **`FAIL` on `/_qa/accept` (`HTTP 409`)**, though the **entire live `bio-hi` Gemini pipeline succeeded**: **`concept=2` (`2/2`), `terminology=0` (`0/2`), `LIKELY_LANGUAGE_GAP`, `recommended="term_only"`, `available=true`**.
- **Usage:** `6` generations (`5` nominal + `1` auto-recovered `503` on `questions/Review`) + `6` `countTokens` (`HTTP 200`), **`2,735` in / `325` out tokens**, **`17,718 ms` provider latency**, **`$0.03072` reserved** (under `$0.04096` ceiling), `202.7 s` remaining on `240 s` deadline.
- **Note:** Exact failing `run.require(...)` predicate inside `/_qa/accept` was not logged before exit (`safeFailure` emits `"Browser journey failed"`). Ports `18001`/`13000` closed, secrets cleared, zero restarts. **`BUG-004` stays OPEN** (`1× HTTP 503` recovered automatically).
- **Next:** Either (a) add sanitized `accept_rejected` reason logging in `instrumented_live_api.py` before another `A1` attempt, or (b) proceed directly to GHCI PPT + 3–5 min MP4 using the accepted 4-subject `/offline-demo`.

## Dec 28 — Phase 5F.6A.2: Offline `A1` `409` Root Cause Closed

- **Exact root cause:** QA-harness defect — Next.js `/api/check` (`route.ts:108`) auto-calls `/v2/sessions/continue` after `evaluate`, transitioning clean no-clarification `A1` sessions from `State.DIAGNOSIS_READY` to **`State.INTERVENTION_READY`**, while `instrumented_live_api.py` checked only `s.state == State.DIAGNOSIS_READY`. Offline replay of `435a422e09a64d7385ca2828cfe481ac/events.jsonl` passed `Run.accept()` cleanly (`count=6`, `[(2, 0, "LIKELY_LANGUAGE_GAP")]`). Original evidence left untouched; no fabricated `acceptance.json`.
- **Fix:** Allow `s.state in (State.DIAGNOSIS_READY, State.INTERVENTION_READY)` for `A1`, emit sanitized `accept_rejected` enum reason codes in `instrumented_live_api.py`, and add 4 targeted regressions reproducing the `503→200` retry sequence and sanitized logging in `apps/api/tests/test_qa_budget.py`.
- **Fresh `A1` live QA:** **`GO`** (once owner authorizes one fresh process). `BUG-004` remains **OPEN**.

## Dec 28 — Phase 5F.6A.3: Authorized `A1` Live Acceptance **`PASS`** (`70e20a5b353f4612bb3041305f92e2bf`)

- **Result:** **`PASS`** — real `/_qa/accept` `HTTP 200`, valid `acceptance.json`, verified `gemini-3.1-flash-lite` provenance, deterministic construction, full telemetry reconciliation.
- **Usage:** `6` generations (`5` nominal + `1` auto-recovered `504` on `bridgecheck/Recognition`) + `6` `countTokens` (`HTTP 200`), **`2,735` in / `325` out tokens**, **`27,562 ms` summed provider latency** (`7,937 ms` successful + `19,625 ms` retried `504`), **`$0.03072` reserved** (under `$0.04096` ceiling), `197.6 s` remaining on `240 s` deadline.
- **Diagnosis & Scores:** **`concept=2` (`2/2`), `terminology=0` (`0/2`), `LIKELY_LANGUAGE_GAP`, `recommended="term_only"`, `available=true`**.
- **Cleanup & Status:** Ports `18001`/`13000` closed, secrets cleared. **`BUG-004` stays OPEN** (`1× HTTP 504` auto-recovered). **`B1` (`math-hinglish`, `gemini-3.5-flash-lite`) — `GO`** pending explicit single-process owner authorization.

## Dec 28 — Phase 5F.6B: Authorized `B1` Live Acceptance **`FAIL`** (`0372ca82006043ce8c157e473fa5b633`)

- **Result:** **`FAIL`** — `questions` passed 3/3 `HTTP 200` on `gemini-3.5-flash-lite` (`5,436 ms`), then baseline `bridgecheck/application` recovered from `1× HTTP 503` and was **rejected with `HTTP 502` `semantic_rejection.unsupported_rule`** (no `acceptance.json`, no false finding, answers remained locked).
- **Usage:** `5` generations (`4` `HTTP 200` + `1` auto-recovered `503`) + `5` `countTokens` (`HTTP 200`), **`2,580` in / `229` out tokens**, **`14,327 ms` summed provider latency**, **`$0.037888` reserved** (under `$0.1212416` ceiling), `356.0 s` remaining on `480 s` deadline.
- **Cleanup & Status:** Ports `18001`/`13000` closed, secrets cleared, zero restarts. **`A1` — `PASS`**; **`B1` — `FAIL`**; **`BUG-004` — `OPEN`** (`1× HTTP 503` auto-recovered); **`C1`/`C4` — `NO-GO`** pending separate authorization.

## Dec 28 — Phase 5F.6B.2: Semantic `S1` Grounding & Browser Fail-Fast

- Merged verified verbatim `derivative` `rule_context` into `data["sources"]["S1"]` in `apps/api/app/semantic.py` (preserving `AppliedEvidence.source_quote` verbatim inside `pair.quote` and keeping non-verbatim `ohms_law`/`limiting_reactant` summaries separate). All fail-closed predicates, rubric, and `SpanRepair` scope unchanged.
- Added `clickAndWaitEval()` fail-fast response handler in `scripts/qa_browser.mjs` across `stage2c`, `physics`, and `chemistry` browser runners (aborts immediately on terminal `>=400` without logging raw bodies).
- **Verified offline:** `248/248` targeted pytest passes + `node --check` `0,0,0,0`. **`B1` / `C1` / `C4` — `GO`** for individually authorized single-process live QA; **`BUG-004` remains OPEN**.

## Dec 28 — Phase 5F.6B.3 Acceptance & Phase 5F.6B.4 `B1` Live Run (`6ce4e56e`)

- **5F.6B.3 Independent Acceptance (`d070137`):** **`GO`** for individually authorized `B1`/`C1`/`C4` live QA. Deferred P3: `failPromise.catch(() => {})` in `clickAndWaitEval()`.
- **5F.6B.4 `B1` (`math-hinglish`, `gemini-3.5-flash-lite`, `6ce4e56e957c489e9c9d9ffd575574cd`):** **`FAIL`** at **`lesson/Plan` (`stage=persona`)** — **`5F.6B.2` `S1` merge resolved the baseline `unsupported_rule` failure!**
  - **Baseline succeeded (0 retries):** `questions` 3/3 `HTTP 200`, `bridgecheck` 2/2 `HTTP 200` → **`concept=0` (`0/2`), `terminology=0` (`0/2`), `POSSIBLE_MIXED_GAP`, `recommended="both"`, `available=true`**.
  - **Stopped at `lesson/Plan`:** `HTTP 200` (`488 in / 117 out`) rejected by **`HTTP 502` `semantic_rejection`** (`stage=persona`).
  - **Totals:** `6/6` `HTTP 200` generations + `6/6` `countTokens`, **`3,473` in / `405` out tokens**, **`15,467 ms` provider latency**, **`$0.0454656` reserved** (under `$0.1212416` ceiling), `346.3 s` remaining on `480 s` deadline. Ports closed, secrets cleared.
- **Status:** **`A1` — `PASS`**; **`B1` full — `FAIL`** (`teaching.py` `Plan` rejection to inspect); **`C1`/`C4` — `GO`** pending individual owner authorization; **`BUG-004` — `OPEN`**.

## Dec 28 — Phase 5F.6B.6: `PersonaClass` Grounding & Lesson Fail-Fast

- Clarified `plan_for()` prompt in `apps/api/app/teaching.py` (general governing rule suffices; exact scenario numbers not required in excerpts; truly unsupported corrections must still return `supported=false`) and added sanitized `plan_rejected` warning logging. Schema, identifier checks, templates, and fail-closed validation unchanged.
- Closed deferred `5F.6B.3` P3 (`failPromise.catch(() => {})`) in `scripts/qa_browser.mjs` and extended `clickAndWaitEval()` to `Start ·` (`POST /api/lesson`) across `stage2c`, `physics`, and `chemistry` runners.
- **Verified offline:** `247` targeted pytest passes + `node --check` `0,0,0,0`. **`B1` / `C1` / `C4` — `GO`** for individually authorized single-process live QA; **`BUG-004` remains OPEN**.

## Dec 28 — Phase 5F.6B.7 Acceptance & Phase 5F.6C.1 `C1` Live Run (`0a276213`)

- **5F.6B.7 Independent Acceptance (`70a47b8`):** **`GO`** for individually authorized `B1`/`C1`/`C4`. Reconciled exact test count: **`247`** (`5F.6B.2` real total `243` + `4` new = `247`, zero removed coverage). Deferred P3: `term_only` `Start ·` click unwrapped (zero LLM calls).
- **5F.6C.1 `C1` (Physics `en-voltage`, `gemini-3.1-flash-lite`, `0a276213d4ec4c39a5e79db6cbd28658`):** **`FAIL`** at **`stage=attach`** (`HTTP 502`, **`schema_validation`** on LLM `SelectedPair`). `1` generation (`932 in / 493 out`, `2,172 ms`) + `1` `countTokens`, **`$0.00512` reserved** (under `$0.0512` ceiling). Ports closed, secrets and candidate flags cleared.
- **Status:** **`A1` — `PASS`**; **`B1` — `GO`** (after `5F.6B.6`); **`C1` — `FAIL`**; **`C4` — `NO-GO`** (shares LLM `SelectedPair` path); **`BUG-004` — `OPEN`**.

## Dec 28 — Phase 5F.6B.8: Authorized `B1` Live Acceptance **`PASS`** (`dfca44f823de46ca8e161b57c6e0a66e`)

- **Result:** **`PASS`** — real `/_qa/accept` `HTTP 200`, valid `acceptance.json`, verified `gemini-3.5-flash-lite` provenance, strict parent/transfer history, complete telemetry reconciliation (`~1m16s`).
- **Both fixes confirmed live:** `5F.6B.2` (`S1` merge) and `5F.6B.6` (`plan_for()` general-rule clarification) passed end-to-end (with `1× HTTP 503` auto-recovered on `bridgecheck/Semantics`).
- **Usage:** `12` generations (`11` nominal + `1` retry) + `12` `countTokens` (`HTTP 200`), **`6,496` in / `664` out tokens**, **`49,795 ms` summed provider latency**, **`$0.0909312` reserved** (under `$0.1212416` ceiling), `411.2 s` remaining on `480 s` deadline.
- **Scores & Insights:** **`0/0` `POSSIBLE_MIXED_GAP` (`distance_as_speed`)** → grounded `PersonaClass` + `TermBridge` → fresh **`2/2` `UNDERSTANDING_DEMONSTRATED`** → complete Insights (`both_improved`, `no_longer_evidenced`) → `BridgeReport` PDF (`4870` chars, cleaned up).
- **Updated status:** **`A1` — `PASS`**; **`B1` — `PASS`**; **`C1` — `FAIL`** (`schema_validation`); **`C4` — `NO-GO`**; **`BUG-004` — `OPEN`**. Both primary subjects (Biology Hindi + Math Hinglish) now have verified live acceptance!

## Dec 28 — Phase 5F.7B: Unified Deterministic Construction (Physics & Chemistry)

- Extended `supported_demo()` (`questions.py`) and `build_supported_pair()` (`adapters.py`) to predefined Physics (`Circuit`) and Chemistry (`Reaction`) strictly behind existing dev/test opt-in gates, preserving mandatory Gemini `Review`, localization, semantic evaluation, `Plan`, provenance, leak guards, and unchanged Bio/Math/upload paths.
- Updated `C1–C6` QA gates (`qa_budget.py`, `instrumented_live_api.py`): `C1`/`C4` nominal **`6`** (cap `10`), `C2`/`C3`/`C5`/`C6` nominal **`11`** (cap `13`), total nominal `76` → **`72`**, rejecting `SelectedPair` substitution across all cases.
- **Verified offline:** `296/296` targeted pytest passes across 6 suites (`test_phase5f7b_deterministic.py`, `test_qa_budget.py`, `test_qa_counter.py`, `test_grounding_contract.py`, `test_ohms_law.py`, `test_limiting_reactant.py`). Ready for independent review before fresh `C1`/`C4` live QA.

## Dec 28 — Phase 5F.7C Acceptance & Phase 5F.7D `C1` Live Run (`7b15dc37`)

- **5F.7C Independent Acceptance (`2202dfb`):** **`GO`** for individually authorized `C1`/`C4` (`10/10` adversarial probes passed; `296` tests collected).
- **5F.7D `C1` (Physics `en-voltage`, `gemini-3.1-flash-lite`, `7b15dc379bc748899b6fc5d79bb9f6c3`):** **`FAIL`** on browser `.finding` timeout — **deterministic backend passed 3/3 `HTTP 200` with 0 retries!**
  - `questions` `Review` (`1,312 ms`, **NO `SelectedPair`**) + `bridgecheck` `Semantics` (`1,515 ms`) + `Recognition` (`1,109 ms`) all `HTTP 200` (`outcome=success status=200`).
  - **`2,686` in / `202` out tokens**, **`3,936 ms` provider latency**, **`$0.01536` reserved** (under `$0.0512` ceiling). Likely clarification requested instead of `.finding`. Ports closed, secrets and Physics flags cleared.
- **Status:** **`A1` — `PASS`**; **`B1` — `PASS`**; **`C1` — backend confirmed live, browser `FAIL`**; **`C4` — `GO`** pending individual owner authorization; **`BUG-004` — `OPEN`**.

## Dec 28 — Phase 5F.7D.1 / 5F.7D.2: QA Answer Reasoning & Clarification Fail-Fast

- Confirmed `C1` `7b15dc37` rendered legitimate `CLARIFICATION_PENDING` (script omitted formula, substitution, and `+` sign — zero product defect).
- Updated `physics_browser_journey.mjs` (`answerForCircuit`) and `chemistry_browser_journey.mjs` (`answerForReaction`) to derive complete dynamic reasoning/calculations (preserving intentional errors), and added `CLARIFICATION_RE` fail-fast detection to `clickAndWaitEval()` in `scripts/qa_browser.mjs`.
- **Verified offline:** `node --check` exit `0`, `12/12` Physics, `12/12` Chemistry, and clarification fail-fast (`listeners_left=0`). **`C1` / `C4` — `GO`** for individually authorized live runs.

## Dec 28 — Phase 5F.7D.3 Acceptance & Phase 5F.7D.4 `C1` Live Run (`311903aa`)

- **5F.7D.3 Independent Acceptance (`61a4bf5`):** **`GO`** (`32/32` real pool probes passed: `16` circuits + `16` reactions, no false aborts). Deferred P3: commit inline Node probes as standalone test file.
- **5F.7D.4 `C1` (Physics `en-voltage`, `gemini-3.1-flash-lite`, `311903aa6eb84a00ba8b6115d0f60a25`):** **`FAIL`** — **pure `BUG-004` (`2× consecutive HTTP 503` on `bridgecheck/Recognition`)**, aborted cleanly in **`31 s`** by both two-transient-failure abort and browser fail-fast (no validation/semantic/clarification error).
  - `questions` `Review` (`200`, `891 ms`) + `bridgecheck` `Semantics` (`200`, `2,969 ms`) + `2× 503` on `Recognition` (`1,938 ms`, `6,625 ms`). **`2,123` in / `153` out tokens**, **`12,423 ms` provider latency**, **`$0.02048` reserved** (under `$0.0512` ceiling). Ports closed, secrets and Physics flags cleared.
- **Status:** **`A1` — `PASS`**; **`B1` — `PASS`**; **`C1` — `FAIL` (`BUG-004` `2× 503`)**; **`C4` — `GO`** pending individual owner authorization; **`BUG-004` — `OPEN`**.

## Dec 28 — Phase 5F.7E: Authorized `C4` Chemistry Live Acceptance **`PASS`** (`bd97ba2e8e974626a44375eb91ffb2df`)

- **Result:** **`PASS`** — real `/_qa/accept` `HTTP 200`, valid `acceptance.json`, verified `gemini-3.1-flash-lite` provenance, deterministic `Review`-only construction (**NO `SelectedPair`**, `overlap=1`), recovering live from **`1× HTTP 503`** (`questions/Review`) and **`1× HTTP 504`** (`bridgeback/Recognition`) in `~1m12s`.
- **Usage:** `8` generations (`6` nominal + `2` auto-retries) + `8` `countTokens` (`HTTP 200`), **`6,186` in / `460` out tokens**, **`51,516 ms` summed provider latency**, **`$0.04096` reserved** (under `$0.0512` ceiling).
- **Scores & Insights:** **`2/0` `LIKELY_LANGUAGE_GAP`** (`term_only`) → **`2/2` `UNDERSTANDING_DEMONSTRATED`** → complete Insights (`terminology_improved`, `misconception="insufficient"`). Ports closed, secrets and Chemistry flags cleared.
- **Updated status:** **`A1` (Bio HI) — `PASS`**; **`B1` (Math Hinglish) — `PASS`**; **`C4` (Chem EN) — `PASS`**; **`C1` (Physics EN) — `GO`** for one fresh authorized retry; **`BUG-004` — `OPEN`**.

## Dec 28 — Phase 5F.7F: Final `C1` Physics Run (`822cf902`) & Four-Subject Summary

- **5F.7F `C1` (Physics `en-voltage`, `gemini-3.1-flash-lite`, `822cf902fdf04eadb99c2b5d5bcac16e`):** **`FAIL`** — **pure `BUG-004` (`read_timeout` / `provider_timeout` `503` at `20,250 ms` on `bridgecheck/Semantics`)**, aborted cleanly in **`39 s`** (no code/validation/clarification defect).
  - `questions` `Review` (`200`, `2,609 ms`, `1,148 in / 24 out`) + `Semantics` (`read_timeout`, `20,250 ms`). **`$0.01024` reserved** (under `$0.0512` ceiling). Ports closed, secrets and Physics flags cleared.
- **Final four-subject readiness:** **`3/4` live `PASS`** (**`A1` Bio HI**, **`B1` Math Hinglish**, **`C4` Chem EN**); **`C1` Physics EN** offline `GO` + deterministic construction confirmed live (blocked from full live `PASS` only by `BUG-004` `503`/`read_timeout`); **all 4 subjects × 3 languages `/offline-demo` — `GO` (`5E.9F`)** for GHCI submission!

## Phase 5G.4 closed | Private Azure host only

Owner-reported Azure results reviewed against 469fa43bff6edd2c693800376f203f4c0ae16538. The private B2ls_v2 VM runs Ubuntu 24.04.5, kernel 7.0.0-1027-azure, Docker 29.10.2 and Compose 5.8.1. No public IP. Effective NSG priority 100 denies all inbound traffic. Outbound connectivity and Azure Agent remained available. Host addresses, account identifiers and credentials are omitted.

Owner scripts 01 through 05 passed. After initial manual loading of br_netfilter, the persistent guard loaded before the current Docker process on reboot. Both bridge filtering sysctls were 1, IPv6 forwarding was 0, and policy hashes matched. Synthetic IPv4 denial checks passed 72/72 initially and 72/72 after reboot. Script 03 reported ERR lines 30 and 31 while repeating deletion of already removed test resources. Final assertions passed and the owner confirmed cleanup. Persistence canceled the trial timer. These results cover the empty host and synthetic bridges only. No rollback exercise is claimed.

**GO for Phase 5G.5A artifact preparation. Hold transfer for owner approval. Workload startup and ingress remain NO-GO.** The previous [local evidence](G3_REHEARSAL.txt) remains separate. See [open gates](BUGS.md) and [deployment controls](RESTRICTED_STAGING.md).

### Phase 5G.5A | Release and transfer plan

1. **Jan 1 | Freeze and verify.** Select one reviewed full source revision. Build Linux amd64 API and web together off the VM using approved Python and Node base digests. Record build provenance, scans, exact repository digests, matching revision labels, Nginx with njs, Python relay and an approved cloudflared digest even with ingress disabled. The five rehearsal references and six template hashes match the local evidence. Both app labels identify d41f4c24d40a1e15a7c93bf8949b0027f65441fe. The apps tree is unchanged through 469fa43, but this pair has no release approval. Never relabel it.
2. Fill the protected rollback record for each approved pair. Sign the release and retain the last accepted pair separately. Pin the Ed25519 public key and trusted verifier independently. Verify with deploy/manifest.py and deploy/check_pair.py. The manifest binds RELEASE, six digest fields and six configuration files. Separately sign archive hashes, target platform, rendered configuration, host units, firewall, certificate and secret version references. Keep keys and secret values outside the bundle. Rehearse import on a clean matching Docker store before transfer. Require all exact Compose image references to resolve offline after import. Tags and archive hashes alone are insufficient.
3. **Jan 2 | Owner-approved staging only.** Prefer a private Hot LRS Blob container for a one-off transfer. Budget roughly 0.3 to 1 GiB compressed for API, web, Nginx and Python plus small verification files. This is a planning allowance from the Dockerfiles. Measure final archive bytes before upload. Exclude Node build layers, connector payload and secrets from the private startup bundle. Size rollback separately. [Blob pricing](https://azure.microsoft.com/en-us/pricing/details/storage/blobs/) depends on capacity and operations. [ACR Basic](https://azure.microsoft.com/en-us/pricing/details/container-registry/) adds a registry charge but simplifies recurring digest pulls. [Premium](https://learn.microsoft.com/en-us/azure/container-registry/container-registry-skus) supports Private Link. Consider an existing approved registry if archive import loses digest resolution. Registry-qualified names require reviewed Compose and verifier alignment.

#### Owner portal steps after approval

- VM > Identity > System assigned > On > Save. Storage accounts > Create > Central India > Standard StorageV2 > LRS > Hot. Require HTTPS, minimum TLS 1.2, disable anonymous blob access and shared key authorization. Use a dedicated account or an approved equivalent.
- Storage account > Security + networking > Networking > Public network access > Enabled from selected networks. Under virtual networks add the existing VM subnet and enable Microsoft.Storage after reviewing subnet routing impact. Allow only the uploader's temporary public IPv4 for upload. Remove unneeded exceptions. Save. This uses a filtered public service endpoint. Keep VM inbound denied. See [network rules](https://learn.microsoft.com/en-us/azure/storage/common/storage-network-security-virtual-networks).
- Data storage > Containers > Create a private container. Under container > Access control (IAM) > Add role assignment, grant Storage Blob Data Reader to Managed identity > Virtual machine > target VM. Use an authorized Entra uploader with container-scoped Storage Blob Data Contributor and management-plane Reader for portal navigation. [Role guidance](https://learn.microsoft.com/en-us/azure/storage/blobs/assign-azure-role-data-access).
- Container > Upload via Microsoft Entra user account. Use unique flat object names. Remove temporary uploader access and IP rule. After approval, use RunShellScript with reviewed owner 06-fetch.sh once per object and independently authenticated SHA-256. No SAS or tokens in commands. Verify before extraction, inspect imported digests, run pair checks and remove temporary VM read access before workloads. Confirm revocation. Keep a protected rollback copy.
- **Jan 3 | Submission decision.** Prioritize the accepted offline demo and evidence. Attempt a separately authorized private smoke test only after the [pre-start gates](BUGS.md) pass. Keep the connector off and avoid making submission dependent on live ingress.


## 29 December 2026 | Phase 6R.2A

R-01 recovered a mocked Gemini read timeout at 20,250 ms within the unchanged 20 s request and 65 s operation limits. QA retains each reservation because upstream completion is unknown and stops after two consecutive transients. Targeted offline retry, cancellation, locked-answer recovery and QA accounting checks passed (244 tests). Proceed to R-02. Live reliability and actual provider charges remain unverified.

## 29 December 2026 | Phase 6R.2B

R-02 raises Gemini transport and shared operation limits to 25 s and 75 s. The 95 s gateway and 105 s QA wait remain unchanged. All 246 affected offline tests passed, including simulated 22 s success, cross-axis exhaustion and cancellation. Three full 25 s waits plus backoff cannot fit. Remote completion and live latency remain unverified. Proceed to R-03.

## 29 December 2026 | Phase 6R.3

Added a separate opt-in synthetic English osmosis case to the bounded launcher. Source provenance for Phase 6D.2 was unavailable. The original fixture uses paste or equivalent single-page PDF ingestion. Mocked verification reached diagnosis and recommendation, with custom lessons and transfer still blocked. All 257 targeted tests passed. No live calls. See BOUNDED_LIVE_QA.md for caps and independent authorization prerequisites. Actual latency, provider charges and live quality remain unverified.

## 29 December 2026 | Phase 6R.4B

Added session-scoped recovery for sequential diagnostic retries. See
[the recovery contract](BUG004_RELIABILITY_CORRECTIONS.md). All 86 targeted offline
tests passed. Synthetic terminology timeout followed by a successful retry took four
SDK attempts then one, with identical scores and evidence to a two-call fresh evaluation.
QA accounting stays sequential. Recovery requires the same process within the 90-second
window. No migration or live calls. BUG-004 remains open pending supervised live verification.

## Phase 6R.7B | Offline decision diagnostics

The instrumented QA launcher writes application decisions to verdicts.jsonl separately from provider events. Only allowlisted stage, axis, status and shared/adapter codes are recorded. No scores, thresholds or attempt limits changed. The initial pytest temporary directory failed during setup. With an isolated workspace temp directory, 453 targeted tests passed. Historical rejection branches remain unknown.

### Extraction and normalization

Aligned the four application extraction contracts and incremented the evaluation recovery version. Synthetic historical Math and Physics examples are development regressions. The targeted offline set passed 536 tests, including independent scoring, single clarification, abstention, recovery, controls and budget checks. Fresh live acceptance remains unverified.

### Browser acceptance

The shared Biology/Math journey now aborts immediately on clarification at baseline and transfer. No follow-up is submitted. The final targeted offline set passed 538 tests, including both simulated browser races. Node syntax and diff checks passed. Real provider and full browser runs remain outside this checkpoint.

## Phase 6R.7E | Motion prediction attribution

The synthetic B1 baseline contained a single wrong velocity claim. Offline reconstruction reproduced the historical SPAN_CONFLICT with multiple schema-valid normalized predictions. The original model fields remain unknown. Motion now distinguishes an extraction discrepancy from competing learner claims and permits only a fully grounded single-turn position error to resolve that discrepancy to zero. The development regressions include a correct transfer, scientific safeguards, multilingual controls and independent scoring. Focused offline checks passed 562 tests. No new live evidence or provider requests.

## Phase 6S.2 | 29 December 2026

Localized learner topic labels and separated reasoning prompts from terminology recall. Reserved 96px for the sticky lesson sidebar. Focus mode normally hides the site header, so the browser tests also expose it for overlap checks at 1440 and 390px.

Reduced A4 margins and card spacing and gave reasoning more column width. Chrome and pypdf checks covered 20 synthetic three-page reports including the four subjects in English, Hindi and Hinglish, longer Chemistry clarifications and the historical multiline Chemistry source. The final source sentence remained on page two. The 28 focused frontend, lesson and report tests passed across runs, along with lint, typecheck and production build. No live provider checks. Longer arbitrary records may paginate further to preserve evidence. Check other print engines before extending the page-count guarantee.

## Phase 6S.3 | 29 December 2026

Modernized frontend UI and interactivity while preserving the teal/navy palette, accessibility, reduced-motion support, Phase 6S.2 PDF fixes, scoring, API contracts, and candidate gates. No new dependencies or live provider calls.

- **BridgeBack completion & workspace (`lesson/page.tsx`, `lesson.css`):** Replaced the bare completion screen with a structured card showing journey progress pills (`BridgeCheck saved`, `Support completed`, `BridgeBack saved`), primary `View Learning Insights` CTA, and secondary actions. Added a sidebar card with required-activity progress bar, inline `Done` badges, and contextual next-step guidance.
- **PersonaClass (`lesson/content.tsx`, `lesson/simulations.tsx`):** Added `Prev`/`Next` label step controls alongside keyboard navigation and label pills, and increased `OsmosisSimulation` `viewBox` bottom padding so the membrane label has breathing room.
- **Learning Insights (`insights/view.tsx`, `insights.css`):** Added rotating chevrons and tightened closed accordion padding, plus 2-segment before/after visual score meters (keeping `null` distinct as dashed `N/A`).
- **BridgeCheck, setup, homepage & loading (`ui.tsx`, `globals.css`, `page.tsx`, `learn/workspace.tsx`, `learn/generate.tsx`, `learn/check/assessment.tsx`):** Added a CSS-only `PanelSkeleton` with truthful processing and answer-preservation messages (no fake percentages/stages), a 3-stage BridgeCheck stepper, live character counter and draft pill, equalized setup cards with language checkmarks and summary row, and card framing for homepage sections.
- **Verification:** `npm run lint`, `npm run typecheck`, and `npm run build` passed. Before/after screenshots captured at `1440px` and `390px` (including `.navDoneBadge` wrap fix verified). Playwright: 42/47 passed in batch 1 (`workspace`, `lesson`, `offline-demo`, and all mocked `insights` tests passed), 20/22 in batch 2 (`path`, `profile`, `results`, and full end-to-end `workspace.spec.ts:130` passed), and 3/3 `frontend-correctness.spec.ts` `Extension` tests passed. Known test-env notes against the pre-existing `next dev` server at `:3000`: `check.spec.ts:12` asserts no `osmosis|derivative` text on pre-existing subject subtitles; `check.spec.ts:267` hit React Strict Mode double-mount on aborted reload (`times: 1`); `insights.spec.ts:40` timed out waiting on cold dev-route compile for `textarea` (same cold-compile timeout seen on batch 1 of `workspace.spec.ts:130`, which passed once warm).

## Phase 6S.3A | 29 December 2026

Closed all Phase 6S.3 Playwright failures against an isolated provider-free `next start` production stack (`18001`/`13001`), without weakening tests, adding dependencies, calling Gemini, or touching scoring/API/PDF files.

- **Root causes & fixes:**
  - `check.spec.ts:38` (1440px & 390px) failed on pre-existing subject subtitles (`Osmosis`, `Derivative`, added earlier in `a9638c8`) shown on `/pilot`. Restored non-priming `/pilot` subtitles in `apps/web/app/learn/workspace.tsx` (`Two solutions · Membrane`, `Motion & time`, `Circuits · Voltage & current`, `Reaction stoichiometry`) so `check.spec.ts:12` passes unmodified.
  - `check.spec.ts:267`, `insights.spec.ts:40`, and `workspace.spec.ts:130` all passed immediately on `next start` (confirming their earlier failures were `next dev` Strict Mode / cold-compile artifacts).
  - Updated the BridgeBack completion card pills in `apps/web/app/learn/lesson/page.tsx` to match only facts guaranteed by the `stage: "complete"` payload (`BridgeCheck saved`, `BridgeBack saved`, `Ready for Insights`) instead of claiming `Support completed`.
  - Deduplicated the draft-loss copy in `apps/web/app/learn/check/assessment.tsx` into the `.draftPill` (`Unsaved draft · lost on refresh`).
- **Verification (`next start`):** `npm run lint`, `npm run typecheck`, `npm run build` exited `0`. Playwright full focused suite (`check`, `lesson`, `insights`, `workspace`, `offline-demo`, `frontend-correctness` incl. 12 A4 3-page PDF & 3 Extension tests): **62 passed, 0 failed, 3 skipped (live Gemini) in 46.8s**.
- **Production browser performance (1440px Chrome):** Cold TTFB `12.7–20.1 ms` (target `<100 ms`), warm TTFB `13.1–14.6 ms` (`<35 ms`), LCP `84–268 ms` (`≤2.5 s`), CLS `0.0002–0.0125` on `/`, `/learn`, `/pilot` and `0.0506` on `/offline-demo` (just above `0.05` due to client fetch expansion). Zero page/hydration errors; `/learn` logs an expected `404` on `GET /api/material` when no session cookie exists. Reduced-motion (`0s` chevron transition), keyboard accordion toggle, `0 / 2 done` incomplete sidebar, clarification stepper (`0` active, `1` done), and truthful completion pills all verified.


## Phase 6S.4 | 29 December 2026

- The local launcher accepts -Production and rebuilds with the selected public subject flags before next start. The API remains in memory. Provider-free self-tests passed with both candidate settings. A dummy-key Live plus candidates self-test checked setup, recovery and deletion only. Its sandbox cleanup required separately stopping the two owned process trees. Automatic review blocked repeating the Live matrix outside the sandbox. PowerShell parameter and start-branch checks covered all four combinations, including Live without candidates (static only). No Gemini requests.
- The offline loading panel reserves 60vh until the fixture resolves. The lesson skeleton uses the studio width. Fresh setup skips recovery only when the HTTP-only material cookie is absent. Existing-cookie recovery and API status handling remain unchanged. The proxy calls verifyMode once per eligible request, so independent request proofs remain uncached.
- Chrome on loopback, optimized Next.js and in-memory API with the repository offline mock, three rounds at 1440x940 and 390x844. Each route used a fresh browser context followed by a warm navigation on the same page after server readiness. The 96 samples cover home, offline demo, pilot, fresh setup, cookie-backed setup, BridgeCheck, lesson and completed Insights. Cold/warm TTFB medians were 15.6/14.2 ms and maxima 48.8/31.2 ms. LCP medians were 156/72 ms and maxima 552/172 ms. Maximum CLS was 0.03575, with offline demo at 0.0003 and lesson at zero. No HTTP, console, page or hydration errors during these samples. Desktop home median cold TTFB (24 ms) and offline demo median cold LCP (288 ms) exceeded the earlier range by 3.9 ms and 20 ms. Local timings vary with startup and host load.
- Deferring KaTeX until an equation appears reduced initial lesson JS from 263 to 189 KiB and removed about 5 KiB of CSS on the measured routes. Font transfers matched visible scripts (27 KiB Latin, 145 KiB with Devanagari), so the fonts remain unchanged. Check deployed performance separately before drawing conclusions about real learners.
- Production build, lint and typecheck passed. After correcting the expired lesson styling and stale setup navigation selectors, the production Playwright rerun passed 122 tests with zero failures and six skips (four live, two restricted-only). All 20 synthetic PDFs retained three A4 pages and passed the text checks.
