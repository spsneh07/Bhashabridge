# BhashaBridge bug tracker

## BUG-001 · TermBridge completion and session conflict

**High · Phase 4E · Awaiting manual acceptance**

On 20 December 2026, the reported Hindi Biology session contained completed term_only support and a BridgeBack child at APPLICATION_PENDING. Baseline restoration correctly raised 409 Finish BridgeBack first. The gateway discarded that reason, Resume targeted the baseline and Retry reloaded the same forbidden view.

The controlled pre-patch browser fixture at 1440 and 390 px sent only finish after a double-click. After explicit start, reopening BridgeCheck followed by Retry sent two failed GET /api/check requests. The original unexpected start and navigation were not reproduced. No historical request trace establishes their trigger. The older private start path allowed a viewed lesson to qualify without completion. It was not reachable through the browser answer gateway and is not an established cause.

The [Phase 4E contract](PHASE4E.md) describes the patch. The backend enforces completion on both start routes. Browser confirmation remains a separate learner action. The API rejects duplicate starts and withholds the baseline during transfer.

### Verification notes

A synthetic live Hindi Biology run produced LIKELY_LANGUAGE_GAP with TermBridge recommended. A double-click recorded one completion. Ready left the session in support. Explicit confirmation created one BridgeBack. Retried starts, stale IDs, finish and reopen requests were refused. Back, direct BridgeCheck navigation, Resume and refresh restored the independent question. [Desktop](preview/bug001-1440.png) and [mobile](preview/bug001-390.png) captures show the recovered workspace.

The learner fixture supplied a clarification when requested. The completed workspace rendered immediately and survived Resume. A read-only hosted PostgreSQL check found revision 18, term_only completed, both assessments at INTERVENTION_READY and gemini-3.1-flash-lite recorded for each. The investigation session remained at revision 10, APPLICATION_PENDING. Only synthetic sessions were used for writes. The isolated test API suppressed automatic expired-row deletion during inserts. The original one-hour expiry policy still applies.

During development the test initially captured the preceding terminology POST, then assumed no clarification would be needed. Both test assumptions were corrected. The browser also lost access to a completed response body when the client forced a reload. The workspace now renders completion directly from the authorized response. This separate race does not establish why DevTools showed blank bodies in the original incident. The no-reload assertion counts document requests because a same-document history event also triggered the earlier navigation counter. An intermediate mobile setup run missed the Hindi selection. The existing setup test was retained unchanged.

### Manual acceptance

1. In a fresh browser context, select Biology and Hindi. Explain the water movement from A to B using the concentration difference and submit evaporation as the term.
2. With a likely language gap, select TermBridge, open it, enter practice notes and mark the activity complete. Verify the status survives reload and no reassessment begins. The notes themselves are unsaved.
3. Choose readiness, cancel and verify the lesson remains available. Confirm readiness a second time and explicitly start BridgeBack.
4. Refresh, use Back, open /learn/check directly, then use Resume from the home page. Each should recover the same pending independent question without revealing the original answer, lesson or sources.
5. Submit both independent responses and any optional clarification. Verify the saved completion message after Resume. Repeat on a mobile viewport.
6. If an unexpected start recurs, record only the path, method, action name, status, timing and navigation order. Exclude headers, cookies, request bodies and learner text.

Keep the issue open until owner acceptance. Phase 4F remains on hold.


## Phase 4E.1 · Owner review pending

See [implementation and evidence](PHASE4E1.md). BUG-001 remains open pending owner acceptance. The original unexpected start trigger is still unconfirmed. Its live Hindi journey passed on this patch.

| Ticket | Priority | Reproduction and corrective status |
|---|---|---|
| BUG-002 | P1 | Correct Y-to-X answers produced “Toward X” and null/2. Full destination matching preserved raw evidence. Five historical replays and five new stored Biology transfers yielded 2/2 |
| BUG-003 | P1 | Conflicting +6 and +3 m/s predictions yielded a definite conceptual gap. The validator now checks consistency. The real case prompted for signed velocity and remained null/2 after skip |
| BUG-004 | P1 | 429, 502 and 503 blocked evaluations. Added shared bounded retry handling for transient transport failures and clearer messages. Open. Hinglish case 133 again returned 502 on evaluation and retained both submissions at revision 4 without a finding. Historical upstream causes remain uncertain |
| BUG-005 | P2 | Romanized equation span yielded uncertainty where equivalent short spans identified a misconception. Bounded numeric equality checks align the captured cases. See the live comparison in Phase 4E.1 |
| BUG-006 | P1 | A learner entering recall could see the target in the lesson. Explicit practice now removes answer-bearing elements until submission. Local comparison, retry and handoff were regression-tested |

Ticket numbering follows the owner authorization. Acceptance QA-04 maps to BUG-005. No stored results or original acceptance artifacts were edited.

### Final verification · 20 December 2026

BUG-004 remains open. One fresh live case 133 produced HTTP 502 at semantic verification of application evidence. Both exact submissions persisted at revision 4 without a finding. The event cannot distinguish source support from an unrecognized misconception. The latter now has a separate diagnostic subcategory. BUG-005 therefore retains a live coverage gap. See [final verification](PHASE4E1.md#final-verification-and-local-checkpoint). No scoring rules changed.

## Phase 4E.2 · 21 December 2026

[Educational review](PHASE4E2.md) covers differentiated teaching, localized assessment controls, recall feedback and source presentation. BUG-006 concealment passed. BUG-004 remains open. The live Hindi Biology story request returned 503 provider_timeout after 20523 ms, with both responses and the selected path retained at revision 8. No false completion. The separate Hinglish Mathematics correct-response journey passed through BridgeBack entry. BUG-005 multilingual coverage remains limited by case 133, an unresolved semantic rejection. No change to scoring or semantic verification.

### Owner-authorized P2 corrections · verification pending

See [correction record](PHASE4E2_CORRECTIONS.md). TermBridge now limits teaching to source-linked terminology context, gives concise correct/incorrect feedback, preserves accepted equivalents, and keeps guided recall separate from diagnostic scores and BridgeBack. Its field has a localized technical-term label. SourceTrace now identifies BhashaBridge-authored demos as pending educator review and distinguishes learner-provided sources. Mobile mathematics diagrams use a larger scrollable canvas without changing graph values.

The learner-facing timeout path now distinguishes the privacy-safe `provider_timeout` and `service_unavailable` categories from ordinary connectivity errors, restores the existing support workspace, and offers an explicit retry. No automatic retry or assessment restart was added. Nine focused backend tests, web lint, TypeScript and production build passed. Full backend and Playwright verification are blocked by sandbox socket/loopback restrictions; post-correction screenshots were not captured. BUG-004, case 133, educator review and full Phase 4E acceptance remain open.


### Dec 21 — Phase 4E.2 deterministic verification

[Corrections verified](PHASE4E2_CORRECTIONS.md) with 297 backend and 31 browser passes, four live skips and ten new synthetic screenshots. Supersedes the socket blocker. Corrected stale fixtures and localized expectations, scoped recovery confirmation to the same session and verified keyboard graph scrolling. No live inference. BUG-004, case 133 and full acceptance remain open.

### Dec 21 — Case 133 deterministic investigation

[Investigation](HINGLISH_RELIABILITY_FIX.md) after f64d778. All three historical rejection branches reproduced separately. Exact historical predicate unknown. Added verified source context, private rejection categories and conservative multilingual denial and correction checks. 305 backend tests and ten historical replays passed. Automatic approval review blocked live checks before execution. No new persisted finding. BUG-004 and BUG-005 coverage remain open. Full Phase 4E on hold.


## Final live verification · 21 December 2026 IST

[Authorized backend results and timings](HINGLISH_RELIABILITY_FIX.md) supersede the earlier live verification hold. Case 133 reached revision 6 with the expected 0/0 POSSIBLE_MIXED_GAP. Hindi Biology reached revision 8 with the reversed-gradient 0/0 mixed finding and a grounded Hindi Story active. Both retained their answers at INTERVENTION_READY. Two synthetic hosted sessions, six Gemini SDK attempts including one automatic retry, no manual repeats. The case 133 coverage gap is cleared for this run. Continue monitoring BUG-004 provider availability. Historical failure causes remain uncertain. Recommend full technical Phase 4E acceptance pending owner approval. Educator and real-learner evaluation remain outstanding.


## Dec 21 — Phase 4F.1 regression watch

Phase 4E technical acceptance at 3dd0f8d supersedes earlier hold notes. The existing setup.spec.ts Learning setup 390 check once found the Hindi radio unchecked after selection. The preceding and subsequent full offline runs passed without setup changes. Cause unconfirmed. Monitor on the next browser run. Both new Insights checks passed throughout. See [verification](PHASE4F1.md).

## Phase 4F.2 · browser verification gate · 21 December 2026

The owner authorized the learner-facing Learning Insights dashboard. No new application defect is confirmed from runtime evidence. TypeScript, ESLint, production build, the localized presentation-helper test, and `git diff --check` passed. The focused dashboard Playwright case could not navigate to the production app: the browser returned `net::ERR_NETWORK_ACCESS_DENIED` for `127.0.0.1:3000`; the integrated browser also timed out. The local web and API processes were stopped after the sandbox denied local access.

The deterministic UI matrix is present in `apps/web/tests/insights.spec.ts`, but it has not been run end to end. No Phase 4F.2 screenshots were captured. Do not accept the dashboard or create its local checkpoint until the Playwright suite and responsive screenshot review pass in an environment with local browser networking. No backend changes, live Gemini requests, or hosted writes were made. See [Phase 4F.2 verification](PHASE4F2.md).

## Dec 21 — Phase 4F final verification

The earlier browser blocker did not reproduce with loopback services and Playwright Chrome in this execution environment. The historical denial's cause remains unknown. Both complete passing runs included Learning setup 390. The intermittent Hindi selection failure did not recur. Continue monitoring.

- Dashboard corrections verified. Skipped clarification was visible only inside closed evidence. The relevant attempt now explains it in the summary. Secondary action links measured 24px high and now measure 44px. At 768px the first navigation link touched the logo. Dashboard-specific spacing now leaves a 14px gap.
- Test corrections. A partial improvement has one improvement summary and an inconclusive follow-up finding. Assert both in their proper places. The repeated misconception appears twice. Require both visible. Scope alerts to the page to exclude the framework announcer, match the full comparison label and wait for data-driven focus before Tab. Set the actual mobile viewport for the four restricted captures.
- [Final evidence](PHASE4F3.md) clears the local browser gate. BUG-004 provider availability remains outside this offline run.

## Dec 21 — BUG-004 and QA-4F-01 after Phase 4F acceptance

**BUG-004 · P1 · open for controlled live verification.** Three Hindi Biology application evaluations returned FastAPI 503 in 21.533, 20.486 and 60.491 seconds. The first recorded service unavailability and the next two recorded provider timeouts. The historical upstream cause and retry counts are unknown. Earlier read-only inspection confirmed both submissions locked at revision 4 with no finding. [Corrections and verification](BUG004_RELIABILITY_CORRECTIONS.md) add independent attempt and outcome logs, bound in-flight generation, reserve retry budget and reject duplicate in-process evaluations before inference. No scoring or semantic changes. Local verification passed 375 API and 68 browser tests with four live skips.

**QA-4F-01 · corrected locally.** Shared timeout and unavailable copy incorrectly described lesson generation during assessment. BridgeCheck, BridgeBack, setup and lesson messages now use the correct context in English, Hindi and Hinglish. A same-workspace restore with both lock flags is required for saved-answer reassurance. A retry is learner-initiated. The running owner build has not been restarted.

## Dec 21, 2026 IST - BUG-004 controlled live verification

One authorized synthetic Hindi Biology BridgeCheck on 5cfbde8 failed during application assessment. Gemini returned 504, 503 and 503 across three SDK attempts including two automatic retries. FastAPI returned 503 service_unavailable after 26.928 s (26.937 s through Next.js). Both exact responses remained locked at revision 4, TERMINOLOGY_SUBMITTED, with no diagnostic result. BUG-004 remains open and manual acceptance blocked. No manual retry or intervention. The corrected services remain running. The original workspace cannot resume and the isolated verification client has closed. Further live evaluation requires owner approval.

[Attempt timings and recovery limits](BUG004_RELIABILITY_CORRECTIONS.md)

## Dec 23 - BUG-004 recovery mitigation (P1, open)

BridgeCheck and BridgeBack reread saved progress on explicit evaluation retry. Only the same pending assessment with both answers locked can retry. A completed result renders directly. A failed read blocks evaluation. English, Hindi and Hinglish guidance covers timeouts, outages and quota limits. Upstream availability still requires authorized live verification.

## Dec 25 — Batch A, fixed offline against 770db07

- BUG-019. Story Mode and average-velocity feedback use displacement divided by elapsed time. The sign of the quadratic coefficient determines whether the slope increases or decreases.
- BUG-020. Fresh gradient applications must bind each label to its own percentage. Raw answers giving percentages must preserve the same associations.
- BUG-021. Fresh motion applications must match the full polynomial and explicit evaluation time. Raw keys must include the correct signed velocity with units before canonicalization. This supersedes the BUG-013 missing-unit allowance.
- BUG-022. Adapters check prediction leaks and render fresh application questions from typed givens before semantic review and localization. The generated terminology item and source trace remain intact.

See apps/api/tests/test_batch_a.py. All 16 sampled motions are covered in English, Hindi and Hinglish. Provider acceptance of the stricter raw formats remains unverified.

## Dec 25 — Batch B, fixed offline against f5188b6

- BUG-023. `_osmosis_verify()` now detects conflicting destination-only net-flow claims across learner responses in EN/HI/Hinglish via `_osmosis_competing_destination()`. Explicit corrections inspect only the final segment, hypothetical clauses are ignored, negated clauses preserve the abstention rubric, and valid answers remain unaffected.
- BUG-024. `languages.localize()` now rejects unchanged English output (outside protected entities) for `hi`/`hinglish` and requires meaningful Devanagari content (≥8 letters and ≥35% of non-protected letters) for `hi`, on both baseline and BridgeBack.
- BUG-018. Strengthened Hinglish localization translation and Review prompts to explicitly reject unrelated foreign-language drift (e.g., Turkish `boyunca`), without brittle allowlists, and added deterministic foreign-script rejection (`_FOREIGN_SCRIPT_RE`).
- BUG-025. `_restore_math()` and `localize()` now reject all residual reserved placeholder variants (`__[A-Za-z0-9]+_[A-Za-z0-9_]*__`, including `__MATH_2__`, `__MATH_A1__`, `__math_b__`, `__ENT_0__`, `__TOKEN_1__`), even when no tokens were allocated.
- BUG-027. `semantic.observe()` now canonicalizes `obs.misconception` before constructing `fields = dict(details=obs, ...)`, keeping `ev.misconception` and `ev.details.misconception` consistent while preserving historical persisted-session reconciliation.

See `apps/api/tests/test_batch_b.py`. Full backend pytest passed (697 passed, 0 failed) and both Chromium mock journeys (`bio-hi`, `math-hinglish` with BUG-017 alias replay and dedicated 3-page `BridgeReport` PDF export) passed with zero Gemini calls.

## Dec 25 - Batch C, reproduced against ddb0e9e and fixed offline

- BUG-026. Both direct and workspace generated sessions now retain up to 16 recent scenario fingerprints and question signatures. Teaching and Insights share demo eligibility checks. New snapshots distinguish fresh demos from uploads. Historical sessions retain their source and history checks. Older unconsumed pair records without provenance cannot authorize generated demo support.
- BUG-028. A revision conflict previously left a new workspace unreachable. Registration now checks the prior capability, lease and revision and swaps mappings under one lock or PostgreSQL transaction. A rejected insert rolls back prior revocation. No follow-up cleanup request is needed. Old resources keep their original expiry. A response lost after commit can still leave the new handle undelivered until expiry.
- BUG-029. Both QA launchers reject deployed profiles and database configuration before app import. Both endpoints require a local development/test environment and a loopback peer. Forwarded addresses cannot supply loopback identity. The production app excludes these endpoints.
- BUG-004 remains open. Offline BridgeCheck and BridgeBack regressions cover application success followed by terminology timeout, unchanged persisted answers and revision, explicit retry, duplicate rejection and continuation after interrupted DIAGNOSIS_READY. These tests do not establish provider reliability.

## Dec 25 - Batch D adapter closure

The previous samplers could return an excluded fallback, and renamed labels could evade the duplicate check. Scientific equivalence now governs sampling and completed transfer comparisons. Exhaustion returns 422 `scenario_exhausted`. Duplicate or ambiguous registrations and unknown or colliding generated misconception keys fail closed. Verified historical aliases include `confuse_position_with_velocity` → `distance_as_speed` and `divided_position` → `average`. See [adapter contract](ADAPTER_CONTRACT.md). BUG-004 remains open.

## Dec 25 — Phase 5D.3A: Independent Physics & Chemistry Audit Corrections

Resolved all 6 findings reproduced in the Phase 5D.3 audit against `d72729c` (zero Gemini calls, zero hosted writes, both subjects remain dev/test-only):

- **P1-1 (Chemistry leak):** `_reaction_leak()` now rejects declarative excess-reactant disclosures (`O2 is in excess`, `O2 अतिरिक्त है`, `O2 excess mein hai`) as well as limiting disclosures while preserving legitimate questions (including Hindi parenthetical `(या यह सटीक बराबर अनुपात है)`).
- **P1-2 (Physics word-form units):** `_ohm_verify()` now normalizes symbol and word-form units (`amp`/`amps`/`ampere`/`amperes`, `volt`/`volts`, `ohm`/`ohms`) consistently across competing-value contradiction detection.
- **P2-1 (Physics negation/correction/hypothetical):** `_ohm_verify()` scopes contradiction checks to the active post-correction segment and skips hypothetical and negated clauses (`"3 A, not 5 A"`, `"First I got 48 A. Actually I = V/R = 3 A."`, `"धारा 3 A है, 5 A नहीं।"`).
- **P2-2 (Chemistry explanatory mass/volume notes):** `_reaction_verify()` checks incompatible mass/volume units inside prediction spans and non-negated quantitative claims while allowing valid explanatory notes (`"16 g cannot be used without molar mass"`).
- **P2-3 (Physics constant temperature):** `_ohm_associations_ok()` now requires a constant-temperature assumption phrase (`constant/same/fixed temperature`, `स्थिर तापमान`, `समान तापमान`) when `constant_temperature=True`.
- **P2-4 (Physics SI prefixes):** `_parse_ohm_value()` now performs exact `Fraction` SI-prefix conversion (`kΩ`, `MΩ`, `mA`, `μA`/`uA`, `mV`, `kV`).
- **Frontend fail-closed flags:** Added `apps/web/app/learn/flags.ts` (`isDeployedEnv()` guards `BRIDGE_ENV`, `RENDER`, `VERCEL`, `FLY_APP_NAME`, `APP_ENV`, `ENVIRONMENT`) while preserving local production-build QA.
- **Shared print PDF fix:** Adjusted `.br-source-card blockquote` in `apps/web/app/learn/insights/report.css` from `8.6pt / 1.48` to `7.9pt / 1.38`. All 3 Chemistry PDFs now render on **3 exact A4 pages** with readable Hindi matras and zero clipping.

## Dec 25 — Phase 5D.3C corrections pending independent review

The 5D.3B audit supersedes the broader 5D.3A closure claim. The original cases passed, but adjacent cases failed.

- **Physics parsing and correction** — Partial numeric matches, decimal sentence breaks and stale extracted answers could change credit. Bounded quantity tokens, exact conversion and agreement with the active claims now govern verification and offline transfer.
- **Physics and Chemistry disclosures** — Separate patterns for literal values and individual phrasings missed equivalent units, excess roles and ties. Shared clause boundaries now distinguish questions and negation before adapter-specific checks. Candidate localization uses scenario templates.
- **Constant temperature** — A substring could match a negated or opposing condition. Every temperature mention must affirm the condition.
- **Frontend isolation** — Hydration lost private deployment markers. Both workspace entry points now receive server capabilities shared with the material route. A local-only Playwright regression covers both subjects.
- BUG-004 remains open. No change to production eligibility.

## Dec 25 — Phase 5D.3E: Chemistry Final Validation Corrections

Resolved all 4 Phase 5D.3D Chemistry findings (`D-01`–`D-04`) against `f202b3e`. Physics (`ohms_law.py`), frontend, scoring thresholds, and shared `claims.py` behavior were left untouched.

- **D-01:** Sentence-level tie-disclosure checks run before conjunction splitting in `_reaction_leak()`, catching EN/HI/Hinglish `both ... consumed/khatam`, `neither ... limiting`, `run out together`, and `एक साथ खत्म` while preserving legitimate tie questions (including parenthetical `(या यह सटीक बराबर अनुपात है)`).
- **D-02:** Mirrored Physics' active-assertion reconciliation in `_reaction_verify()` using `claims.py`: negated, uncertain (across full active body), stale, or competing first-exhaustion claims across EN/HI/Hinglish never receive incorrect credit.
- **D-03:** Added complete unit boundary `(?!\s*(?:/\s*mol\b|mol\s*(?:⁻¹|\^-1|\*\*-1)))` to `_MASS_VOL_RE`, allowing molar-mass units (`g/mol`, `g mol⁻¹`, `g mol^-1`) while still rejecting standalone `g`/`grams`/`kg`/`L`/`mL`.
- **D-04:** Expanded `_reaction_leak()` to reject direct declarations (`The limiting reactant in this reaction is H2.`) and relative consumption-order disclosures (`H2 is completely consumed before O2.`).


## Phase 5E.9A — Independent Frontend Acceptance Findings (`F-01`–`F-07`)

| Finding | Resolution | Status |
|---|---|---|
| `F-01` | `OfflineLesson` now renders strictly according to `intervention.choice` and `intervention.format` (`term_only` excludes conceptual deck/sims/worked example; `visual` renders SVG/simulations including lightweight static cards for Physics/Chemistry; `story`/`steps` render decks). | Closed (offline verified 12/12) |
| `F-02` | Lifted per-format progress (`step`, `showAll`, `diagramLabel`) into `useState` in `apps/web/app/learn/lesson/page.tsx` keyed by `w.id`; restores on format switch and resets on session change. | Closed (React 19 lint-clean) |
| `F-03` | Scoped sticky navigation CSS from bare `header` to `body > header` in `apps/web/app/globals.css`; inner stage `<header>` elements verified `position: static`. | Closed |
| `F-04` | Added `@media print { body > header { position: static !important; backdrop-filter: none !important; } }` and `html { scroll-padding-top: 96px; }` so print headers stay normal and focused destinations remain visible below sticky nav. | Closed (9 PDF pages inspected) |
| `F-05` | Respected `prefers-reduced-motion` (`behavior: reduced ? "auto" : "smooth"`) in `offline-demo.tsx` and `insights/view.tsx` programmatic `scrollIntoView` calls. | Closed |
| `F-06` | Updated `insights.spec.ts`, `path.spec.ts`, and `profile.spec.ts` for collapsed default disclosures and canonical `/api/offline-demo` responses while retaining full evidence, misconception, incomplete-state, and independent-check coverage. | Closed (`43/43` + `7/7` lesson tests) |
| `F-07` | Moved `OsmosisSimulation` default/presets to `(3, 7)`, `(5, 5)`, and `(9, 3)` (distinct from all scored pairs `(1,5)`, `(4,2)`, `(2,6)`, `(5,1)`) and rendered exact `2 × pct` dots (`0..20` in 5×4 grid) across `0–10%` with zero clamping. | Closed (verified 0–10%) |


## Phase 5E.9C — Residual Frontend Acceptance Fixes

- **`F-01` (Physics & Chemistry visual diagrams):** Replaced formula-only cards with meaningful localized SVGs using distinct teaching examples: Physics closed-circuit diagram (`V = 15 V`, `R = 3 Ω`, `I = 5 A`, clockwise arrow, source/resistor backing pills) and Chemistry stoichiometry ratio comparison (`CH4 + 2O2 → CO2 + 2H2O`, `2 mol ÷ 1 = 2.0` vs `3 mol ÷ 2 = 1.5` limiting, plus `2 mol CH4 & 4 mol O2` exact-tie check).
- **`F-01` (`term_only` vocabulary concealment):** Neutralized recall heading (`Identify the English technical term`), masked target vocabulary in `Definition` and `Related terms`, and hid `SourceTrace` and reflection until `Reveal term` is clicked (re-concealing on `Hide term`). Verified across all 4 `term_only` fixtures.
- **`F-06` (exact regression assertions):** Restored exact axis-specific baseline/reassessment score assertions (`complete`, `partial`, `inconclusive`) and explicit `Review evidence` → `#insight-evidence > summary` focus assertion in `apps/web/tests/insights.spec.ts`. Added durable Playwright tests for both visual SVGs and all 4 `term_only` fixtures in `apps/web/tests/offline-demo.spec.ts`.
- **Simulation reachability note:** `OsmosisSimulation` and `DerivativeSimulation` remain available in `PersonaClass` visual mode (`apps/web/app/learn/lesson/content.tsx`), but are not reachable in the current 12 offline fixtures (because the 3 osmosis fixtures use `format="story"` and the 3 derivative fixtures use `format="steps"`).


## Phase 5E.9E — Final Residual Recall Masking & Ordered Score Assertions

- Lifted `termRevealed` state to `OfflineDemo` (`apps/web/app/offline-demo/offline-demo.tsx`) so the selected subject chip, `<summary>`, and stage kicker conceal the target vocabulary during `term_only` recall until revealed, restore on reveal, re-conceal on hide, and reset on stage/topic/lang changes while keeping selectors usable.
- Strengthened all 4 `term_only` regression tests in `apps/web/tests/offline-demo.spec.ts` to assert whole-page `body.innerText()` and `body.ariaSnapshot()` (not just `.offline-lesson`).
- Restored exact ordered axis-specific `baseline→reassessment` assertions in `apps/web/tests/insights.spec.ts`: complete (`0/2→2/2`, `0/2→2/2`), partial (`0/2→1/2`, `0/2→0/2`), inconclusive (`2/2→N/A`, `2/2→2/2`), and missing evidence (`0/2→2/2`, `0/2→2/2`).


## Phase 5E Closeout — Independent 5E.9F `GO`

Independent Phase 5E.9F review accepted **`258245b`** with **`GO`** for the Phase 5E offline four-subject demo, student-friendly UI modernization, interactive guided learning, Learning Insights summary-first redesign, teaching-only simulations, and all residual acceptance fixes (`D-01`–`D-05`, `D-07`, `F-01`–`F-07`).

- **Accepted code checkpoint:** **`258245b`** (`feat/production-readiness`).
- **Remaining open external gates (Production expansion = `NO-GO`):** Qualified educator sign-off (`OHMS_LAW_EDUCATOR_REVIEW.md`, `LIMITING_REACTANT_EDUCATOR_REVIEW.md`), authorized live Gemini QA across EN/HI/Hinglish (Physics, Chemistry, and Math Hinglish Stage 2C closure), `BUG-004` upstream provider reliability, and explicit owner approval before removing dev/test-only opt-in gates.


## Phase 5F.2 — Bounded Live Provider Verification Hardening

Closed Phase 5F.1 QA harness risks while preserving production routing, retries, deadlines, scoring, persistence, and dev/test-only subject gates (`BUG-004` remains open for upstream provider availability):

- **Exclusive telemetry & run IDs (`scripts/qa_budget.py`):** UUID4 run IDs with exclusive directory/file creation (`mkdir(..., exist_ok=False)`, `open(..., "x")`) prevent overwrites.
- **Locked pre-call accounting & budgets (`scripts/qa_budget.py`, `scripts/instrumented_live_api.py`):** Thread-locked `Run.reserve()` / `Run.finish()` enforce per-case request caps (`96` total generations + `96` separate `countTokens` requests across 8 cases), conservative `8,192` input / `2,048` output (including thoughts) token bounds, nanodollar cost reservations (`530,841,600` nUSD = USD `0.5308416` max across one pass), monotonic wall-clock deadlines (`240s` A1, `480s` B1/C1–C6; `3,600s` total), and two-consecutive-transient-failure abort.
- **Mock rejection & strict live acceptance (`scripts/qa_budget.py`):** `Run.accept()` requires matching `run_id`, sequential `attempt` numbers, pinned `model` / `version`, `count_status == 200`, token bounds, `events.jsonl` integrity, and expected baseline/transfer scores & outcomes; rejects mocks, stale runs, truncation, and mismatches.
- **Browser waits & authorization (`scripts/*_browser_journey.mjs`, `scripts/provider_smoke_test.py`, `scripts/provider_stage2_eval.py`):** Aligned browser provider waits to `105,000 ms`; defaulted all live runners to dry-run/mock requiring explicit `--authorize-live` (and `--verified-billing` attestation on `instrumented_live_api.py`).
- **Worker cleanup & retry doc fix (`scripts/provider_smoke_test.py`, `apps/api/app/live.py`):** Bounded `_stop_worker()` terminate/kill/join with timeout error; corrected `live.py` comment to accurately reflect two shared retries.


## Phase 5F.3A — Residual Live Execution Safeguard Closure

- **Disabled legacy runner (`scripts/stage1_live_qa.py`):** `--execute` now returns exit code `2` unconditionally and directs operators to `scripts/instrumented_live_api.py --authorize-live CASE --verified-billing`. Offline dry-run preserved.
- **Lock-safe exception close (`scripts/instrumented_live_api.py`):** Wrapped `run.closed = True` in `with run.lock:`.
- **Credential-free Stage 2 dry-run (`scripts/provider_stage2_eval.py`):** Dry-run now validates fixtures and schemas with zero network access and reports `credential=present|absent`; `--authorize-live` remains strictly fail-closed on missing credentials.
- **Per-process limitation documented (`docs/BOUNDED_LIVE_QA.md`):** Explicitly recorded single-process memory budget, explicit per-case authorization, no restarts/retries, and operator-maintained cumulative allowance (no distributed ledger implemented).


## Phase 5F.3B — Targeted Safeguard Acceptance (`CONDITIONAL GO` for `A1`)

Independent review of `543ee84..d2ac05d` issued **`CONDITIONAL GO`** for supervised, single-process execution of **`A1` (`bio-hi`, `gemini-3.1-flash-lite`)** only:

- Legacy `stage1_live_qa.py --execute` confirmed blocked (exit `2`); offline dry-run preserved.
- Exception-path `with run.lock: run.closed = True` verified safe with no deadlock risk.
- Credential-free `provider_stage2_eval.py --dry-run` validates fixtures/schemas with zero network access (`credential=absent`).
- Reused **`56/56`** passing regression tests (`tests/test_qa_budget.py`, `tests/test_provider_smoke.py`).
- Single-process in-memory budget limitation accepted for supervised per-case, no-restart execution only.
- **Pending before any live call:** Operator `--verified-billing` attestation, explicit owner authorization for the single `A1` process, and clean loopback environment with fresh `>=32`-char `BRIDGE_GATEWAY_TOKEN`. (`BUG-004`, educator sign-off, and Batch B/C remain open; production expansion remains `NO-GO`.)

## Phase 5F.4A.2 - A1 question rejection (P1 open)

A1 returned attach 422 after two upstream HTTP 200 responses. The original rejected fields are unknown. API warnings now emit one question_rejection per rejected fresh candidate with trace ID, candidate attempt, stage, category and allowlisted field/rule. Unmapped details collapse to pair/adapter_validation. Review failures use pair/review_failed. Inspect both warnings for the same trace in order. The SDK 502 path remains separate.

The three browser runners stop on failed create responses and retain only the HTTP status in the creation error. Synthetic regression coverage reproduces two rejected candidates without localization or attachment. Live acceptance remains pending. BUG-004 remains separately open.


## Phase 5F.4A.3A — QA Summary Privacy Exposure Closed

- **Fixed P1 in `scripts/stage2c_browser_journey.mjs`:** Replaced raw `insData.baseline`, `insData.reassessment`, and `insData.comparison` serialization in `summary.steps.insights` with explicit allowlisted fields (`concept`, `terminology`, `outcome`; comparison `concept`, `terminology`, `pattern`, `misconception`; `state`; `sourcePage`). Zero raw nested objects, response excerpts, clarification text, or reasoning evidence reach summary JSON.
- **Audited sibling serializers:** Confirmed `scripts/physics_browser_journey.mjs` and `scripts/chemistry_browser_journey.mjs` write only `insightsState` and `comparison` (no `baseline`/`reassessment` objects).
- **Deferred P2:** Exception wording refactor deferred as requested.


## Phase 5F.4A.3B — Independent Acceptance at `27b3203`

- **Original Stage 2C P1 (nested assessment evidence in summary JSON):** **CLOSED** at `27b3203` (`allowAttempt` + explicit `comparison` allowlist verified by `test_browser_summary_redacts_nested_evidence_sentinels`).
- **Retained P2 (non-blocking for `A1`, address before candidate live QA):** Apply the same explicit `comparison` field allowlist in `scripts/physics_browser_journey.mjs` and `scripts/chemistry_browser_journey.mjs`.
- **Gate status:** **`A1` — `CONDITIONAL GO`** (single authorized process, verified billing, clean loopback); **`BUG-004` — `OPEN`**; **Production expansion — `NO-GO`** (pending educator sign-off, live candidate QA, and upstream reliability).

## Phase 5F.4A.6 - A1 grounding diagnostics and variant integrity

P1 live acceptance remains open. The earlier two support_or_leakage events identify only the grouped check. The historical predicate cannot be recovered. The recovered upstream 504 remains separate from the deterministic failures and BUG-004 remains open.

The grouped 422 now has typed field/rule diagnostics for each predicate. Candidate events distinguish raw_validation, canonical_validation and review. The second candidate receives only fixed repair guidance for the rejection. Unmapped adapter details use static scientific guidance. No rejected values or exception messages enter retry_reason. Generated variants must include the canonical target and exclude incorrect options after case folding and whitespace normalization. Missing targets and distractors fail closed without editing answers.

Verified offline. A separately authorized, billing-verified, isolated A1 run is still needed to establish live compatibility. Production expansion remains NO-GO.


## Phase 5F.4A.7A — Unicode Distractor P1 Closed

- Applied `unicodedata.normalize("NFKC", value)` before `.casefold().split()` in `apps/api/app/questions.py` `_term_key()` only (no global scoring normalization).
- Added regressions rejecting `["osmosis", "\uff46iltration"]` (`ｆiltration`) and `["osmosis", "filtrati\uff4fn"]` (`filtratiｏn`) before `Review` or scoring in `apps/api/tests/test_grounding_contract.py`. Ordinary distractor rejection and Hindi alias preservation remain verified.


## Phase 5F.4A.7B — Independent Acceptance at `e04071d`

- **Unicode distractor P1 (`_term_key()` NFKC normalization):** **CLOSED** at `e04071d` (`26/26` in `tests/test_grounding_contract.py`).
- **Retained P2 (before candidate live QA):** Explicit `comparison` field allowlist in `scripts/physics_browser_journey.mjs` and `scripts/chemistry_browser_journey.mjs`.
- **Gate status:** **`A1` — `CONDITIONAL GO`** (single authorized process, verified billing, clean loopback); **`BUG-004` — `OPEN`**; **Production expansion — `NO-GO`**.

## Phase 5F.5A - Supported assessment construction

A1 run `b83f89bbd51c46b5b16b0da3fb2c33ab` returned two HTTP 200 candidates rejected for `term_missing_in_question` before review. Earlier grouped failures remain unattributed. The exact supported demos now construct the target option and its distractors locally and retain leakage, grounding and independent review gates. The provider omission failure mode is removed for these templates. No historical attempt is reclassified.

Offline verification passed. Live A1 remains unverified. BUG-004, educator sign-off and production expansion gates remain open.

## Phase 5F.5B.1 - QA evidence reconciliation

**QA evidence reconciliation P1 closed offline.** Aggregate retry totals previously allowed an unrelated failed request to pass alongside mismatched session usage. A1 and B1 now reject the reproduced evidence and require ordered per-call reconciliation. Live acceptance remains unverified. BUG-004 stays open.

## Phase 5F.5B — Independent Acceptance at `27f436e`

- **Target commit:** `27f436eb7b915495f3a83db1ba52fed8f4034261` (`feat/production-readiness`).
- **Deterministic assessment architecture (`b64ace3`):** **ACCEPTED**.
- **QA evidence reconciliation P1 (`27f436e`):** **CLOSED**.
- **Independent verification:** **36/36** independent probes passed; **30/30** inconsistent cases rejected.
- **Gate status:** **Revised `A1` — `CONDITIONAL GO`** (single authorized process, verified billing, clean loopback); **`BUG-004` — `OPEN`**; **Production expansion — `NO-GO`**.

## Phase 5F.5B.3 - Semantic repair reconciliation

**Repair reconciliation P1 closed offline.** The 5F.5B.2 audit superseded the earlier A1 conditional GO. Both A1 and B1 accepted an unresolved evidence failure or two repairs in one evaluation. All four cases now reject. B1 also rejected a truncated shared transfer history after the fix. Independent acceptance remains pending.

## Phase 5F.5B.5 - Consolidated QA evidence closure

Both 5F.5B.4 P1 findings and both P2 findings closed offline. The prior gate accepted
malformed generation IDs, swapped or foreign transfer calls, unrelated finding
provenance, excess retries and altered reservation amounts. All eight false
acceptances now reject. Independent acceptance remains pending. BUG-004 stays open.

## Phase 5F.5B.6 — QA Evidence Reconciliation Audit at `bce64c9`

- **Target commit:** `bce64c9b74c6fd3cacec42bf5368d43124996339` (`feat/production-readiness`).
- **Verification:** **157/157** persisted regressions passed; **40/49** invalid mutations rejected; **5/5** legitimate recoveries accepted.
- **P1 OPEN:** Incomplete reservation field sets permit coordinated identity corruption.
- **P2 OPEN:** B1 transfer history equality permits `bool`/`int`/`float` mismatches.
- **Retained gates:** Candidate serializer P2 (`comparison` allowlist in `scripts/physics_browser_journey.mjs` and `scripts/chemistry_browser_journey.mjs`), **`BUG-004` — `OPEN`**, qualified educator sign-off gates.
- **Gate status:** **Deterministic architecture — `ACCEPTED`**; **`A1`/`B1` — `NO-GO`**; **Production expansion — `NO-GO`**.

## Phase 5F.6 — Application Runtime Diagnosis (Read-Only)

- **Observed UI error:** `"Generation is unavailable. Contact the operator before trying again."`
- **Root cause:** Confirmed **provider-free configuration** (`scripts/start-local.ps1` without `-Live`, `key_present=False`).
- **Failing call:** `POST /api/check` → `POST /v2/sessions/evaluate` (`bridgecheck`), **HTTP `503`**, `code="provider_configuration"`, `category=configuration`, **0 provider calls** (`attempts=0`, `retries=0`).
- **Note:** Processes were also stale relative to `bce64c9` (`3562f27` / `bce64c9` touched QA scripts/tests/docs only, not app runtime code). No edits, restarts, or live requests performed.

## Phase 5G.2A — Restricted staging findings

- G1-01 application isolation and G1-03 unavailable navigation closed locally for restricted mode only. Normal mode still reports missing generation credentials. The demo is never an automatic fallback.
- G1-10 addressed for restricted requests by bypassing Supabase session refresh. Omit Supabase public settings for this build.
- G1-02 and G1-04 remain open pending platform evidence. G1-05, BUG-004, A1/B1 and educator gates remain open. G1-06 through G1-09 still need operational verification. See the [restricted runbook](RESTRICTED_STAGING.md).

## Phase 5G.2C - Cross-service mode consistency

- **P1 closed locally (G1-01)**. Previously either mixed-mode pair served the demo and a normal web process could expose learning pages. Web now verifies fresh authenticated API mode evidence before dynamic access, including readiness. Both mismatches return 503 for readiness and demo requests. Staging rejects unset mode and explicit normal mode.
- G1-03 and G1-10 remain closed for restricted requests. Direct origin isolation, ingress, egress and other hosting controls remain unverified. A matching normal pair cannot certify restricted staging. Keep ingress closed.


## Phase 5G.2D — Independent Restricted Staging Acceptance (`d12c36c`)

Independent Phase 5G.2D review accepted **`d12c36c`** (`feat/production-readiness`):

- **Closed locally:** `G1-01`, `G1-03`, and `G1-10` (4/4 mode matrix, HMAC/freshness/route isolation passed, 25 distinct readiness challenges).
- **Deferred (non-blocking):** `P3` challenge reuse hardening.
- **Gate status:** **Infrastructure preparation — `GO`**; **Ingress / public access — `NO-GO`** (retaining hosting blockers, coordinated web/API upgrade & rollback requirements, and existing live QA / educator sign-off / `BUG-004` gates).

## 5G.3B platform acceptance remains open

Ingress NO-GO. Missing local image cache prevented container build and actual Nginx/njs, tunnel and Linux firewall rehearsal. Require verified identity and IP replacement, raw framing and header rejection, absolute deadline, concurrency/load, egress counters, log redaction and paired rollback evidence per RESTRICTED_STAGING.md. BUG-004 remains open.


## Phase 5G.3B.2 — Nginx/njs Compatibility Closure (`deploy/identity.js`)

- **Fixed P0 (`deploy/identity.js:18`):** Replaced ES6 `for (const h of r.rawHeadersIn)` with standard `for (let i = 0; i < r.rawHeadersIn.length; i++)` for `nginx:alpine`'s embedded `njs` runtime. Framing, duplicate-header detection, and all JWT/security semantics are preserved unchanged.
- **Verified locally (isolated Docker rehearsal, zero cloud writes):** **`nginx.conf syntax is ok`**; **30/30 live container probes passed** (`api` private TLS `200`, `web` `/ready` `200`, `proxy` `/ready` `200`, staging DB fail-closed, `internal: true` egress isolation, direct-origin `403`, missing/malformed/expired/bad-sub JWT `403`, route allowlist `200` vs 8 denied routes `404`, `POST` `405`, method override `400`, body `413`, large headers `400`, long URI `414`, `Cache-Control: private, no-store` with no `Set-Cookie`, rate limit `[200, 200, 429, 429, 429]`, mismatched gateway `503`).
- **Remaining Linux-host-only / external blockers:** `deploy/egress.nft` host firewall enforcement, live Cloudflare Access/Tunnel (`tunnel` profile) JWT signature verification, hosted PostgreSQL `verify-full` TLS from the Azure VM, capacity/concurrency tuning, `BUG-004`, educator sign-off, and live Gemini QA.

## 5G.3B.4 local closure

- G3-02 closed locally. The relay ends TLS forwarding at 9.7 seconds and closes the Nginx connection. The streaming fixture observed cancellation. The origin now drops unauthorized peers before TLS instead of returning 403.
- G3-04 closed locally. Raw framing, zero-body, duplicate identity headers, sustained limits, concurrent limits, recovery and bypass checks passed in isolated Docker. See G3_REHEARSAL.txt.
- G3-05 closed for local tooling. Digest-pinned replay and signed release verification are available. The earlier image pair is rehearsal evidence only. No production signing key or approved release was created.

Ingress NO-GO pending host firewall and DNS isolation, Access identity and edge framing, DB TLS, log inspection, load and paired rollback on the target. BUG-004, educator review and live QA remain separate gates.

## Phase 5G.3B.6 — Formal Local Deployment Closeout (`92e685f`)

Independent acceptance recorded at **`92e685f55c96f0454b8a9e4dc34dcee7ac68bf08`** (`feat/production-readiness`):

- **Closed locally:** `G3-02`, `G3-04`, and `G3-05`.
- **Reused verified evidence:** **155/155** network probes, **17/17** cancellations, and **1,316** backend passes.
- **Required before ingress (P2):** Trusted-path readiness verification.
- **Deferred (P3):** Rehearsal readiness barrier.
- **Gate status:** **Private provisioning — `GO`**; **Startup — conditional**; **Ingress — `NO-GO`**.
- **Retained blockers:** Linux-host-only verification (`egress.nft`/DNS isolation, Cloudflare Access identity & edge framing, hosted PostgreSQL `verify-full` TLS from target VM, log inspection, load, and paired rollback), `BUG-004`, qualified educator sign-off, and live Gemini QA gates.

## Phase 5G.5B.3 / 5G.5B.4 — Independent Release Audit & Signing Preparation (`da995bc`)

- **Independent security audit (`5G5B3`):** **Conditional `GO` for owner private release signing**; **Ingress remains `NO-GO`**.
  - Zero P0/P1 blockers, zero unresolved vendor-fixable Critical findings, zero new High/Critical advisories (`16` Critical / `256` High matches independently classified across 4 images; `31/31` `5G5B2/SHA256SUMS` matched; `4/4` offline `linux/amd64` digest imports verified; runtime `npm` removed; `37/37` `runtime.lock` wheels pinned with SHA-256 hashes).
  - Documented P2 residual risks retained for explicit owner acceptance: unsigned SLSA v1 provenance / `git archive` source linkage, Bookworm `wont-fix`/`not-fixed` native libraries (`glibc` `CVE-2026-5450`, `openssl 3.0.22-1~deb12u2`, `libsqlite3-0` `CVE-2025-7458`, `perl-base` `Module::Load` overmatch), Alpine `curl 8.23.0-r0` (`unknown`), and Next.js compiled `tar` (`UNKNOWN`).
- **Signing preparation (`5G5B4`, `D:\BhashaBridge\5G5B4`):** Prepared canonical manifest payload, nonsecret `release.env` (using 64-zero `TUNNEL_DIGEST` exclusion sentinel), first-deployment rollback record, host-overlay template with explicit `UNRESOLVED` fields, transfer inventory, and owner signing checklist. Noted `deploy/manifest.py sign` requires `password=None` and provided encrypted-key detached signing compatible with `manifest.py verify` / `check_pair.py`. No production key generated or signed on owner's behalf.

## Phase 5F.5B.8 — Independent QA Acceptance (`8dfac89`)

- **Closed:** `5F.5B.6` **P1** (canonical 8-key `RESERVATION_FIELDS` reconciliation), **P2** (`strict_equal` recursive type-strict B1 transfer history equality), and **P2** (explicit `comparison` allowlist in `scripts/physics_browser_journey.mjs` and `scripts/chemistry_browser_journey.mjs`).
- **Deferred (P3, non-blocking):** Add a `scalarOrNull()` type guard to the 4 allowlisted `comparison` fields across all three browser summary serializers (`stage2c`, `physics`, `chemistry`).
- **Gate status:** **`GO`** for individually authorized `A1` / `B1` / `C1–C6` live QA (`196/196` focused pytest, `14/14` independent Python probes). `BUG-004`, educator sign-off, and Phase 5G ingress remain separate open gates.

## Phase 5F.6A — Single Authorized `A1` Run Aborted at Startup (`b66115c4c17943bb99b0a2f71e38f504`)

- **Result:** **`ABORTED / NO_LIVE_CALLS`** — the launcher's 10 s stdout poll timed out while Python finished importing `instrumented_live_api.py`, which wrote its initial snapshot right after the timeout (`count=0`, `events.jsonl` = **0 bytes**, no `browser/`, no `acceptance.json`).
- **Provider usage:** **0 generations, 0 `countTokens`, 0 tokens, \$0.00 actual cost.** Both ports (`18001`, `13000`) verified closed and temporary secrets cleared.
- **Per `BOUNDED_LIVE_QA.md` (no silent restarts under one approval):** Stopped without launching a second process. A fresh single-case authorization (with a longer 30 s API startup wait) is required to run `A1`.

## Phase 5F.6A.1 — Fresh Authorized `A1` Live Run (`435a422e09a64d7385ca2828cfe481ac`)

- **Result:** **`FAIL` (reconciliation gate `HTTP 409` — live pipeline itself succeeded)**
- **Runtime:** `API_READY` in `2,725 ms`, `WEB_READY` in `5,196 ms`, total run `~43 s` (`202,670 ms` remaining on `240 s` deadline).
- **Calls (within `8/8` cap):** **`6` generations** (`5` nominal + `1` automatic `503` retry on `questions/Review`) and **`6` `countTokens`** (`HTTP 200` × 6):
  1. `questions` `Review` (`1c6a1541b8b543629f694fe5:1`): `HTTP 503` (`3,969 ms`, `counted=1065`) → auto-retried
  2. `questions` `Review` (`1c6a1541b8b543629f694fe5:1`): `HTTP 200` (`3,437 ms`, `1065 in / 24 out`)
  3. `questions` `Translation` (`1c6a1541b8b543629f694fe5:3`): `HTTP 200` (`3,219 ms`, `178 in / 75 out`)
  4. `questions` `Review` (`1c6a1541b8b543629f694fe5:4`): `HTTP 200` (`3,562 ms`, `216 in / 24 out`)
  5. `bridgecheck` `Semantics` (`2cef784aaa770e3ab1a47635:1`): `HTTP 200` (`1,500 ms`, `834 in / 151 out`)
  6. `bridgecheck` `Recognition` (`2cef784aaa770e3ab1a47635:2`): `HTTP 200` (`2,031 ms`, `442 in / 51 out`)
- **Tokens & Cost:** **`2,735` input / `325` output** (`thinking_tokens=null`) across the 5 successful calls (`17,718 ms` summed provider latency). Reserved cost: **`30,720,000` nUSD (`$0.03072`)** under `$0.04096` ceiling.
- **Actual Diagnosis & Scores (matched expected):** **`concept=2` (`2/2`), `terminology=0` (`0/2`), `outcome="LIKELY_LANGUAGE_GAP"`, `recommended="term_only"`, `available=true`**.
- **Failure Taxonomy:** `/_qa/accept` returned `HTTP 409` (run closed, no `acceptance.json`). Exact failing predicate was later **proven offline in Phase 5F.6A.2** below.
- **Cleanup verified:** Ports `18001`/`13000` closed, temporary secrets cleared, zero restarts/retries. `BUG-004` remains **OPEN** (`1× HTTP 503` observed and recovered automatically).

## Phase 5F.6A.2 — Offline `A1` `409` Root Cause & Harness Fix

- **Root cause (QA-harness defect, NOT an evidence failure):** Next.js [apps/web/app/api/check/route.ts](file:///d:/BhashaBridge/BhashaBridge-release/apps/web/app/api/check/route.ts#L108) always calls `POST /v2/sessions/continue` immediately after `POST /v2/sessions/evaluate`. When `evaluate` finishes without clarification (`2/0 LIKELY_LANGUAGE_GAP`), `s.state` transitions from `State.DIAGNOSIS_READY` → **`State.INTERVENTION_READY`**. `scripts/instrumented_live_api.py` previously required `s.state == State.DIAGNOSIS_READY`, rejecting every clean browser `A1` run. Replaying `435a422e09a64d7385ca2828cfe481ac/events.jsonl` offline through `Run.accept()` returned `status="PASS"` (`count=6`, `scores=[(2, 0, "LIKELY_LANGUAGE_GAP")]`). Original evidence directory was left completely untouched (no fabricated `acceptance.json`).
- **Fix (without weakening acceptance):**
  - Updated `A1` state guard in `scripts/instrumented_live_api.py` to accept `State.DIAGNOSIS_READY` or `State.INTERVENTION_READY` (strictly rejecting `CLARIFICATION_PENDING`, `TERMINOLOGY_SUBMITTED`, and all earlier states).
  - Added sanitized enum `accept_rejected run_id=... case=... reason=...` warning logging (non-enum reasons collapse to `gate_closed`; zero raw answers, prompts, or secrets).
  - Added 4 targeted regressions reproducing the exact `503→200` retry sequence and sanitized reason logging in `apps/api/tests/test_qa_budget.py`.

## Phase 5F.6A.3 — Authorized `A1` Live Acceptance **`PASS`** (`70e20a5b353f4612bb3041305f92e2bf`)

- **Result:** **`PASS`** — real `/_qa/accept` `HTTP 200`, valid `acceptance.json`, `source="live"`, `case="A1"`, `model="gemini-3.1-flash-lite"`, `status="PASS"`.
- **Runtime:** `API_READY` `2,753 ms`, `WEB_READY` `1,939 ms`, total `~49 s` (`197,578 ms` remaining on `240 s` deadline).
- **Calls (within `8/8` cap):** **`6` generations** (`5` nominal + `1` auto-recovered `504` retry on `bridgecheck/Recognition`) and **`6` `countTokens`** (`HTTP 200` × 6):
  1. `questions` `Review` (`02e61972f99e890e38f695b4:1`): `HTTP 200` (`1,890 ms`, `1065 in / 24 out`)
  2. `questions` `Translation` (`02e61972f99e890e38f695b4:2`): `HTTP 200` (`2,141 ms`, `178 in / 75 out`)
  3. `questions` `Review` (`02e61972f99e890e38f695b4:3`): `HTTP 200` (`797 ms`, `216 in / 24 out`)
  4. `bridgecheck` `Semantics` (`33df7253b7ac6b872c5cb724:1`): `HTTP 200` (`1,594 ms`, `834 in / 151 out`)
  5. `bridgecheck` `Recognition` (`33df7253b7ac6b872c5cb724:2`): `HTTP 504` (`19,625 ms`, `counted=442`, `gateway_timeout`) → auto-retried
  6. `bridgecheck` `Recognition` (`33df7253b7ac6b872c5cb724:2`): `HTTP 200` (`1,515 ms`, `442 in / 51 out`)
- **Tokens & Cost:** **`2,735` input / `325` output** (`thinking_tokens=null`). Summed provider latency: **`27,562 ms`** (`7,937 ms` successful + `19,625 ms` retried `504`). Reserved cost: **`30,720,000` nUSD (`$0.03072`)** under `$0.04096` ceiling.
- **Scores & Diagnosis:** **`concept=2` (`2/2`), `terminology=0` (`0/2`), `LIKELY_LANGUAGE_GAP`, `recommended="term_only"`, `available=true`**.
- **Cleanup verified:** Ports `18001`/`13000` closed, temporary secrets cleared, zero restarts/manual retries.
- **Remaining gates:** `A1` **`PASS`**. `BUG-004` remains **OPEN** (`1× HTTP 504` observed and auto-recovered). **`B1` (`math-hinglish`, `gemini-3.5-flash-lite`)** is **`GO`** pending explicit owner authorization; `C1–C6`, educator sign-off, and Phase 5G ingress remain separate gates.

## Phase 5F.6B — Authorized `B1` Live Acceptance **`FAIL`** (`0372ca82006043ce8c157e473fa5b633`)

- **Result:** **`FAIL`** — baseline `bridgecheck/application` returned **`HTTP 502`**, **`category=semantic_rejection.unsupported_rule`** (no `acceptance.json`, no false finding, answers remained safely locked).
- **Runtime:** `API_READY` `2,653 ms`, `WEB_READY` `1,660 ms`, total `~2m10s` (browser waited out 105 s `.finding` timeout after `502`; `355,984 ms` remaining on `480 s` deadline).
- **Calls (within `16/16` cap):** **`5` generations** (`4` `HTTP 200` + `1` auto-recovered `503` retry) and **`5` `countTokens`** (`HTTP 200` × 5):
  1. `questions` `Review` (`ef27df3bc24c8337b4265866:1`): `HTTP 200` (`1,266 ms`, `1,319 in / 16 out`)
  2. `questions` `Translation` (`ef27df3bc24c8337b4265866:2`): `HTTP 200` (`2,969 ms`, `184 in / 60 out`)
  3. `questions` `Review` (`ef27df3bc24c8337b4265866:3`): `HTTP 200` (`1,140 ms`, `249 in / 24 out`)
  4. `bridgecheck` `Semantics` (`0ea473dc89e34b08e03f30cb:1`): `HTTP 503` (`2,171 ms`, `counted=828`, `service_unavailable`) → auto-retried
  5. `bridgecheck` `Semantics` (`0ea473dc89e34b08e03f30cb:1`): `HTTP 200` (`6,781 ms`, `828 in / 129 out`) → rejected with `502 semantic_rejection.unsupported_rule`
- **Tokens & Cost:** **`2,580` input / `229` output** (`thinking_tokens=null`). Summed provider latency: **`14,327 ms`** (`12,156 ms` successful + `2,171 ms` retried `503`). Reserved cost: **`37,888,000` nUSD (`$0.037888`)** under `$0.1212416` ceiling.
- **Scores / Diagnosis / Insights:** None (stopped cleanly at baseline `bridgecheck/application` semantic check).
- **Cleanup verified:** Ports `18001`/`13000` closed, temporary secrets cleared, zero restarts/manual retries.
- **Gate status:** **`A1` — `PASS`**; **`B1` — `FAIL`** (`semantic_rejection.unsupported_rule` on `gemini-3.5-flash-lite`); **`BUG-004` — `OPEN`** (`1× HTTP 503` auto-recovered); **`C1`/`C4` — `NO-GO`** pending separate owner authorization.

## Phase 5F.6B.2 — Semantic `S1` Verbatim Grounding & Fail-Fast QA Waits

- **Math `S1` grounding (`apps/api/app/semantic.py`):** Verified `derivative` `rule_context` is a verbatim substring of `MATH` (`pair.quote`), merged it directly into `data["sources"]["S1"]` when `ctx in pair.quote` (eliminating sibling-field ambiguity for `supports_rule`), kept `AppliedEvidence.source_quote` unchanged (`insights.py` provenance contract), and left non-verbatim helper summaries (`ohms_law`, `limiting_reactant`) separate from `S1`. Aligned `APPLICATION` prompt accordingly. Relevance/support predicates, rubric, `SpanRepair` scope, and fail-closed `502` behavior unchanged.
- **Browser fail-fast (`scripts/qa_browser.mjs` + `stage2c`/`physics`/`chemistry`):** Added `clickAndWaitEval()` registering a `POST` response listener before clicking Evaluate so terminal `>=400` responses abort immediately with `Evaluate failed: HTTP <status>` (no raw body logged, no 105 s hang).
- **Verification:** `248/248` targeted tests passed (`test_phase5f6b2_grounding.py`, `test_qa_budget.py`, `test_qa_counter.py`, `test_grounding_contract.py`), `node --check` exit `0` on all 4 JS scripts.
- **Remaining uncertainty:** Exact raw JSON returned by `gemini-3.5-flash-lite` on `0372ca82` was never stored; live `B1` confirmation is still required. `BUG-004` remains **OPEN**.

## Phase 5F.6B.3 — Independent Semantic Grounding Acceptance (`d070137`)

- **Verdict:** **`GO`** for individually authorized `B1` / `C1` / `C4` live QA (no P0/P1/P2 defects; verbatim `MATH` `S1` merge, `source_quote` provenance, non-verbatim `ohms_law`/`limiting_reactant` separation, and `clickAndWaitEval()` probes all passed with `listeners_left=0`).
- **Deferred (P3, non-blocking):** Add `failPromise.catch(() => {})` in `clickAndWaitEval()` before `clickFn()` to eliminate a theoretical unhandled-rejection edge case if `clickFn()` itself throws after a `>=400` response.

## Phase 5F.6B.4 — Fresh Authorized `B1` Live Run (`6ce4e56e957c489e9c9d9ffd575574cd`)

- **Result:** **`FAIL`** at **`lesson/Plan` (`stage=persona`)** — **baseline `questions` + `bridgecheck` passed 5/5 `HTTP 200` with 0 retries after the `5F.6B.2` `S1` merge!**
  - **Baseline diagnosis (matched expected):** **`concept=0` (`0/2`), `terminology=0` (`0/2`), `POSSIBLE_MIXED_GAP`, `recommended="both"`, `available=true`**.
  - **Failure:** `lesson` `Plan` (`e8a2c953a612e6202b0db943:1`) returned `HTTP 200` (`1,984 ms`, `488 in / 117 out`) → rejected with **`HTTP 502` `category=semantic_rejection`** (`stage=persona`, `teaching.py`). No `acceptance.json`, no BridgeBack/Insights.
- **Calls (within `16/16` cap):** **`6` generations** (**6/6 `HTTP 200`, 0 retries**) + **`6` `countTokens`** (`HTTP 200` × 6).
- **Tokens & Cost:** **`3,473` input / `405` output** (`thinking_tokens=null`). Summed provider latency: **`15,467 ms`** (`346,264 ms` remaining on `480 s` deadline). Reserved cost: **`45,465,600` nUSD (`$0.0454656`)** under `$0.1212416` ceiling.
- **Cleanup verified:** Ports `18001`/`13000` closed, temporary secrets cleared, zero restarts/manual retries.
- **Gate status:** **`A1` — `PASS`** (`70e20a5b...`); **`B1` baseline — confirmed live (`0/0 POSSIBLE_MIXED_GAP`)**, **`B1` full journey — `FAIL`** at `lesson/Plan` `semantic_rejection`; **`BUG-004` — `OPEN`** (0 transport errors on this run); **`C1`/`C4` — `GO`** pending individual owner authorization.

## Phase 5F.6B.6 — `PersonaClass` Grounding & Lesson Fail-Fast Correction

- **Prompt & logging (`apps/api/app/teaching.py`):** Clarified `plan_for()` prompt that excerpts need only state the **general governing relationship** and refute `target_error` (exact numbers from the independently verified `scenario`/`worked_application` need not appear in excerpts); truly unsupported corrections must still return `supported=false`. Added sanitized `plan_rejected operation=lesson reason=plan_unsupported concept=...` warning logging. Preserved `Plan` schema, `source_id`/`focus` checks, scientific rubric, deterministic templates, and fail-closed `502` validation.
- **Browser fail-fast & P3 closure (`scripts/qa_browser.mjs` + `stage2c`/`physics`/`chemistry`):** Added `failPromise.catch(() => {})` (closes deferred `5F.6B.3` P3 unhandled-rejection edge case), supported locator-factory targets, and wrapped `Start ·` (`POST /api/lesson`) clicks across all three runners.
- **Verification:** `247` targeted pytest passes + `node --check` exit `0` across all 4 JS scripts (including general-rule grounding, `plan_unsupported` log, `EVIDENCE` mismatch, function target, listener cleanup, and no-unhandled-rejection checks).
- **Remaining uncertainty:** Raw `Plan` JSON from `6ce4e56e` was never stored; live `B1` confirmation is still required. `BUG-004` remains **OPEN**.

## Phase 5F.6B.7 — Focused Independent Acceptance (`70a47b8`)

- **Verdict:** **`GO`** for individually authorized `B1` / `C1` / `C4` live QA (no P0/P1/P2 defects; `plan_for()` clarification, sanitized `plan_unsupported` logging, `clickAndWaitEval()` P3 fix, and `PersonaClass` fail-fast verified).
- **Test count reconciliation:** Confirmed **`247`** tests via `pytest --collect-only` (`5F.6B.2` had `243` total — `1` fixed test had been double-counted as `248`; plus `4` new tests in `5F.6B.6` = **`247`**, zero removed coverage).
- **Deferred (P3, non-blocking):** `term_only` `Start ·` click is unwrapped (safe — zero LLM calls).

## Phase 5F.6C.1 — Authorized `C1` Physics Live Run **`FAIL`** (`0a276213d4ec4c39a5e79db6cbd28658`)

- **Result:** **`FAIL`** at **`stage=attach`** (`BridgeCheck creation failed HTTP 502`, **`category=schema_validation`** on `SelectedPair`). No `acceptance.json`.
- **Calls (within `10/10` cap):** **`1` generation** (`questions` `SelectedPair`, `gemini-3.1-flash-lite`, `HTTP 200`, `2,172 ms`, `932 in / 493 out`, `thinking_tokens=null`) + **`1` `countTokens`** (`HTTP 200`).
- **Cost & Runtime:** Reserved **`5,120,000` nUSD (`$0.00512`)** under `$0.0512` ceiling (`~20 s` total wall time).
- **Scores / Diagnosis / Insights:** None (halted immediately by `createCheck()`).
- **Note:** Unlike Bio/Math (which use deterministic question construction), Physics `ohms_law` (and Chemistry `limiting_reactant`) still call LLM `SelectedPair` generation — first live Physics run hit `schema_validation`.
- **Cleanup verified:** Ports `18001`/`13000` closed, temporary secrets and Physics candidate flags cleared, zero restarts/manual retries.
- **Gate status:** **`A1` — `PASS`**; **`B1` — `GO`** (after `5F.6B.6`); **`C1` — `FAIL`**; **`C4` — `NO-GO`** (shares LLM `SelectedPair` path); **`BUG-004` — `OPEN`** (0 transport errors on this run).

## Phase 5F.6B.8 — Authorized `B1` Live Acceptance **`PASS`** (`dfca44f823de46ca8e161b57c6e0a66e`)

- **Result:** **`PASS`** — real `/_qa/accept` `HTTP 200`, valid `acceptance.json`, `source="live"`, `case="B1"`, `model="gemini-3.5-flash-lite"`, `status="PASS"`.
- **Both `5F.6B.2` (`S1` merge) and `5F.6B.6` (`plan_for()` clarification) confirmed live** (including automatic recovery from `1× HTTP 503` on `bridgecheck/Semantics`).
- **Runtime:** `API_READY` `2,689 ms`, `WEB_READY` `1,666 ms`, total `~1m16s` (`411,219 ms` remaining on `480 s` deadline).
- **Calls (within `16/16` cap):** **`12` generations** (`11` nominal + `1` auto-recovered `503` retry) + **`12` `countTokens`** (`HTTP 200` × 12).
- **Tokens & Cost:** **`6,496` input / `664` output** (`thinking_tokens=null`). Summed provider latency: **`49,795 ms`** (`48,733 ms` successful + `1,062 ms` retried `503`). Reserved cost: **`90,931,200` nUSD (`$0.0909312`)** under `$0.1212416` ceiling.
- **Scores, Diagnosis, Insights & Report:**
  - **Baseline:** **`0/0` `POSSIBLE_MIXED_GAP` (`distance_as_speed`, `recommended="both"`, `available=true`)**
  - **Reassessment (fresh independent `BridgeBack`):** **`2/2` `UNDERSTANDING_DEMONSTRATED`**
  - **Insights (`state="complete"`):** `concept="improved"`, `terminology="improved"`, `pattern="both_improved"`, `misconception="no_longer_evidenced"`
  - **BridgeReport PDF:** `hasReportRoot=true`, `printCalls=1`, `textLength=4870`, `cleanedUp=true`
- **Cleanup verified:** Ports `18001`/`13000` closed, temporary secrets cleared, zero restarts/manual retries.
- **Updated gate status:** **`A1` (`bio-hi`) — `PASS`**; **`B1` (`math-hinglish`) — `PASS`**; **`C1` (`ohms_law`) — `FAIL`** (`schema_validation`); **`C4` (`limiting_reactant`) — `NO-GO`**; **`BUG-004` — `OPEN`** (`1× HTTP 503` auto-recovered).

## Phase 5F.7B — Unified Deterministic Construction for Physics & Chemistry

- **Backend (`apps/api/app/questions.py`, `apps/api/app/adapters.py`):** Extended `supported_demo()` to exact predefined `CANDIDATE_DEMOS` strictly when `get_adapter(concept) is not None` (disabled candidates and uploaded/pasted paths remain unchanged). Extended `build_supported_pair()` for `Circuit` (`voltage`/`current`/`resistance`) and `Reaction` (`first`/`second`/`tie`) reusing existing canonical prompts, distinct baseline/transfer MCQ stems, deterministic `scenario_fingerprint` placement, and exact source provenance. Mandatory Gemini `Review`, `Translation`, localization `Review`, `Semantics`, `Recognition`, `Plan`, and all strict validators remain intact.
- **QA acceptance (`scripts/qa_budget.py`, `scripts/instrumented_live_api.py`):** Updated `C1`/`C4` nominal calls `8` → **`6`** (retaining `cap=10`), kept `C2`/`C3`/`C5`/`C6` at `11`/`13` (matrix nominal total `76` → **`72`**, caps/costs/deadlines unchanged). Enforced deterministic provenance, exact ordered call sequences, and `SelectedPair` rejection across **all** cases (`A1`, `B1`, `C1–C6`).
- **Verification:** `296/296` targeted tests passed across `test_phase5f7b_deterministic.py`, `test_qa_budget.py`, `test_qa_counter.py`, `test_grounding_contract.py`, `test_ohms_law.py`, and `test_limiting_reactant.py`.
- **Gate status:** **`A1` — `PASS`**; **`B1` — `PASS`**; **`C1`/`C4` — ready for independent review** before fresh live QA; Physics/Chemistry remain dev/test-only pending educator sign-off; **`BUG-004` — `OPEN`**.

## Phase 5F.7C — Independent Deterministic Construction Acceptance (`2202dfb`)

- **Verdict:** **`GO`** for individually authorized `C1` / `C4` live QA (0 defects; `10/10` independent adversarial probes passed; exact `296` tests collected across 6 targeted suites; staging/disabled gates verified `False`; all 6 configs leak-free with 3 unique NFKC options).

## Phase 5F.7D — Authorized `C1` Physics Live Run (`7b15dc379bc748899b6fc5d79bb9f6c3`)

- **Result:** **`FAIL`** (browser timeout waiting for `.finding` — **ALL 3 backend AI calls succeeded `HTTP 200` with 0 retries!**).
  - `5F.7B` deterministic construction confirmed live: `questions` ran **`Review`-only** (`1,312 ms`, **NO `SelectedPair`**), `bridgecheck` `Semantics` (`1,515 ms`) + `Recognition` (`1,109 ms`) both returned **`HTTP 200`** (`outcome=success status=200`).
  - No `>=400` response occurred, so `physics_browser_journey.mjs` timed out waiting for `.finding` (`steps: {}`, likely clarification requested instead of direct `.finding` — no `acceptance.json`).
- **Calls & Cost (within `10/10` cap):** **`3` generations** (**3/3 `HTTP 200`, 0 retries**) + **`3` `countTokens`** (`HTTP 200`). **`2,686` in / `202` out tokens** (`thinking_tokens=null`), **`3,936 ms` summed provider latency**, **`$0.01536` reserved** (under `$0.0512` ceiling).
- **Cleanup verified:** Ports `18001`/`13000` closed, temporary secrets and Physics candidate flags cleared, zero restarts/manual retries.
- **Gate status:** **`A1` — `PASS`**; **`B1` — `PASS`**; **`C1` backend deterministic pipeline — confirmed live (`3/3 HTTP 200`)**, **`C1` full browser — `FAIL`** (`.finding` timeout); **`C4` — `GO`** pending separate owner authorization; **`BUG-004` — `OPEN`**.

## Phase 5F.7D.1 / 5F.7D.2 — `C1` Clarification Root Cause & QA Script Fix

- **5F.7D.1 Audit (`physics-en-voltage-error.png`):** Actual state was legitimate **`CLARIFICATION_PENDING`** (*"State your answer with units and show how you connected V, I, and R."*). `physics_browser_journey.mjs` previously sent `"At constant temperature, Ohm's law gives 10 V."` without formula, substitution, or `+` sign. **Zero product defect.**
- **5F.7D.2 Fix (QA scripts only — zero product/rubric/scoring changes):**
  - `scripts/physics_browser_journey.mjs`: `answerForCircuit()` now dynamically derives formula, substitution, units, and requested `+` sign (`V = I × R = ... = +10 V`, `I = V / R = ...`, `R = V / I = ...`) across EN/HI/Hinglish while preserving intentionally incorrect answers.
  - `scripts/chemistry_browser_journey.mjs`: `answerForReaction()` now dynamically shows both `moles / coeff` ratios for `first`/`second`/`tie` across EN/HI/Hinglish while preserving misconception answers.
  - `scripts/qa_browser.mjs`: Added `CLARIFICATION_RE` and optional `abortLocator` on `clickAndWaitEval()` so unexpected `CLARIFICATION_PENDING` fails fast in `<1 s` with listener cleanup instead of hanging `105 s`.
- **Verified offline:** `node --check` exit `0` across all 3 scripts; `12/12` Physics answer checks, `12/12` Chemistry answer checks, `4/4` localized clarification regex checks, and clarification fail-fast (`listeners_left=0`). **`C1` / `C4` — `GO`** for individually authorized live runs.

## Phase 5F.7D.3 — Focused QA Correction Acceptance (`61a4bf5`)

- **Verdict:** **`GO`** for individually authorized `C1` / `C4` live QA (`0` defects; `16/16` real `_CIRCUIT_POOL` including `3` negatives, `16/16` real `_REACTION_POOL` including `3` exact ties, and no-false-abort check with `listeners_left=0`).
- **Deferred (P3, non-blocking):** Persist the reproducible inline Node probes as a standalone test file under `apps/api/tests/`.

## Phase 5F.7D.4 — Authorized `C1` Physics Live Run (`311903aa6eb84a00ba8b6115d0f60a25`)

- **Result:** **`FAIL`** — **pure `BUG-004` upstream outage (`2× consecutive HTTP 503` on `bridgecheck/Recognition`)**, aborted cleanly in **`31 s`** by both `qa_budget.py` two-transient-failure abort and `clickAndWaitEval()` browser fail-fast. No `acceptance.json`.
- **Calls (within `10/10` cap):** **`4` generations** (`2` `HTTP 200` + `2× HTTP 503`) + **`4` `countTokens`** (`HTTP 200` × 4):
  1. `questions` `Review` (`d62f1b0bc482936f4ad32e73:1`): `HTTP 200` (`891 ms`, `1,148 in / 24 out`)
  2. `bridgecheck` `Semantics` (`ad01d38a14153aafce258ad3:1`): `HTTP 200` (`2,969 ms`, `975 in / 129 out`)
  3. `bridgecheck` `Recognition` (`ad01d38a14153aafce258ad3:2`): `HTTP 503` (`1,938 ms`, `counted=575`) → retry #1
  4. `bridgecheck` `Recognition` (`ad01d38a14153aafce258ad3:2`): `HTTP 503` (`6,625 ms`, `counted=575`) → abort (`decision=stop`)
- **Tokens & Cost:** **`2,123` input / `153` output** (`thinking_tokens=null`). Summed provider latency: **`12,423 ms`**. Reserved cost: **`20,480,000` nUSD (`$0.02048`)** under `$0.0512` ceiling.
- **Cleanup verified:** Ports `18001`/`13000` closed, temporary secrets and Physics candidate flags cleared, zero restarts/manual retries.
- **Gate status:** **`A1` — `PASS`**; **`B1` — `PASS`**; **`C1` — `FAIL` (`BUG-004` `2× 503`)**; **`C4` — `GO`** pending separate owner authorization; **`BUG-004` — `OPEN`**.

## Phase 5F.7E — Authorized `C4` Chemistry Live Acceptance **`PASS`** (`bd97ba2e8e974626a44375eb91ffb2df`)

- **Result:** **`PASS`** — real `/_qa/accept` `HTTP 200`, valid `acceptance.json`, `source="live"`, `case="C4"`, `model="gemini-3.1-flash-lite"`, `status="PASS"`.
- **Deterministic construction & resilience confirmed live:** `Review`-only generation (**NO `SelectedPair`**, `overlap=1`), recovering automatically from **`1× HTTP 503`** (`questions/Review`) and **`1× HTTP 504`** (`bridgeback/Recognition`).
- **Runtime:** `API_READY` `1,625 ms`, `WEB_READY` `1,259 ms`, total `~1m12s`.
- **Calls (within `10/10` cap):** **`8` generations** (`6` nominal + `2` auto-recovered retries) + **`8` `countTokens`** (`HTTP 200` × 8).
- **Tokens & Cost:** **`6,186` input / `460` output** (`thinking_tokens=null`). Summed provider latency: **`51,516 ms`** (`27,922 ms` successful + `23,594 ms` retried). Reserved cost: **`40,960,000` nUSD (`$0.04096`)** under `$0.0512` ceiling.
- **Scores & Insights:** Baseline **`2/0` `LIKELY_LANGUAGE_GAP`** (`term_only`) → grounded `TermBridge` → fresh **`2/2` `UNDERSTANDING_DEMONSTRATED`** → Insights (`state="complete"`, `concept="unchanged"`, `terminology="improved"`, `pattern="terminology_improved"`, `misconception="insufficient"`).
- **Cleanup verified:** Ports `18001`/`13000` closed, temporary secrets and Chemistry candidate flags cleared, zero restarts/manual retries.
- **Updated gate status:** **`A1` — `PASS`**; **`B1` — `PASS`**; **`C4` — `PASS`**; **`C1` — `GO`** for one fresh authorized retry (`BUG-004` `2× 503` on prior attempt); **`BUG-004` — `OPEN`**; educator sign-off & Phase 5G ingress remain separate gates.

## Phase 5F.7F — Final Authorized `C1` Physics Live Run (`822cf902fdf04eadb99c2b5d5bcac16e`)

- **Result:** **`FAIL`** — **pure `BUG-004` upstream `read_timeout` (`provider_timeout` `503` at `20,250 ms` on `bridgecheck/Semantics`)**, aborted cleanly in **`39 s`** (no `acceptance.json`, no code/validation/clarification error).
- **Calls (within `10/10` cap):** **`2` generations** (`questions` `Review` `HTTP 200`, `2,609 ms`, `1,148 in / 24 out`; `bridgecheck` `Semantics` `read_timeout`, `20,250 ms`, `counted=975`, `upstream_status=null` → `503`, `decision=stop`) + **`2` `countTokens`** (`HTTP 200`).
- **Tokens & Cost:** **`1,148` input / `24` output** (`thinking_tokens=null`). Summed provider latency: **`22,859 ms`**. Reserved cost: **`10,240,000` nUSD (`$0.01024`)** under `$0.0512` ceiling.
- **Cleanup verified:** Ports `18001`/`13000` closed, temporary secrets and Physics candidate flags cleared, zero restarts/manual retries.
- **Final four-subject live QA status:** **`A1` (Bio HI) — `PASS`**; **`B1` (Math Hinglish) — `PASS`**; **`C4` (Chem EN) — `PASS`**; **`C1` (Physics EN) — `NO-GO` / blocked by `BUG-004` (`read_timeout`/`503`)** (deterministic backend verified live across `7b15dc37`/`311903aa`/`822cf902`). **Offline 4-subject × 3-language demo (`/offline-demo`) remains `GO` (`5E.9F`).** **`BUG-004` — `OPEN`.**

## Phase 5G.4 disposition and 5G.5A gates

**Closed for the empty private host.** Owner verified inbound denial, persistent bridge filtering, policy integrity and guard-before-Docker ordering. Synthetic IPv4 denials passed 72/72 before and 72/72 after reboot. Script 03 cleanup diagnostics were redundant deletion attempts. Final checks passed. See [progress](PROGRESS.md). The timer was canceled after persistence. Recovery and paired release rollback still need rehearsal.

- **Before transfer or import:** No approved signed release, independent trust pin, verified fallback pair or connector digest was evidenced in this review. deploy/rollback.example is blank. Require provenance, signed artifact inventory, digest-preserving import rehearsal and owner approval. A first deployment without a prior accepted pair needs an explicit return-to-empty-host plan. Do not claim paired rollback.
- **Before private startup:** Verify the rendered host configuration separately from signed templates. The trial firewall has empty external sets. Authorize only reviewed DB destinations through a separately approved policy with rollback. Keep connector and Access destinations empty. Verify Docker embedded DNS forwarding controls, IPv6 isolation, real Docker bridge restrictions using isolated peers, storage authorization, private TLS, hosted PostgreSQL verify-full and least privilege. Keep credentials and secret material off Run Command output.
- **Before accepting workloads:** Repeat positive and negative paths in actual service namespaces, including DNS, IPv6, metadata, host, provider and unauthorized egress. Verify private readiness, all 12 fixtures, no unintended writes, log redaction, load, end-to-end deadlines, cancellation and rollback.
- **Ingress remains NO-GO.** Require P2 trusted-path readiness, approved connector pin and rendered configuration, Access signature, issuer and audience verification, header replacement, edge framing and limits, direct-origin denial and separate ingress approval. P3 rehearsal readiness remains deferred. BUG-004, educator review and live QA gates remain open.
