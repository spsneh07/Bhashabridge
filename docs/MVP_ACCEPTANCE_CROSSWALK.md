# Dec 31 technical MVP acceptance crosswalk

Updated 23 December 2026 · original documentation baseline `4ea40e9`;
subsequent owner-reported hosted evidence is dated below.

This crosswalk maps the original observable criteria A1–A13 in
[PROJECT_SPEC.md](PROJECT_SPEC.md) to evidence available at this baseline.
Statuses describe the criterion as a whole: evidence for a component or test
subset is not a pass for the complete criterion. No unverified criterion is
marked passed.

The original seven-phase roadmap was not present in the release documentation,
the archived repository's available documentation, or
[`snapshot-b9be016.zip`](../../snapshot-b9be016.zip). The release tree contains
a delivery schedule and Phase 1–4 implementation records, but no authoritative
names or acceptance mapping for seven original phases. This document therefore
uses A1–A13 as the source of original requirements and records Phases 5–7
separately as proposals below.

## Original acceptance criteria

| ID | Status at baseline | Existing evidence | Missing check(s) | Release blocker |
|---|---|---|---|---|
| A1 Material | Partially verified | PDF/text/demo parsing and input rejection are described in [PHASE2.md](PHASE2.md); browser setup covers demo, paste and PDF paths in [setup.spec.ts](../apps/web/tests/setup.spec.ts). | Complete the operator import → preview → approve flow on the release environment, including an approved pack and confirmation that unusable input is never published. | Yes, for claiming A1 and publishing reviewed packs. |
| A2 Grounding | Partially verified | Source IDs, excerpts and quote validation are implemented and exercised in [PHASE2.md](PHASE2.md) and [PHASE3.md](PHASE3.md). | Verify every prompt, rubric and teaching claim against the approved source/page; test changed quote, wrong page, missing ID and unsupported inference. Educator source/content sign-off is still absent. | Yes, for pack/content acceptance. |
| A3 Language access | Partially verified | English, Hindi and Hinglish UI and deterministic journeys are present in the phase reports and browser tests. | Demonstrate preserved quantities, conditions and reasoning demand, equivalent accepted reasoning, and clarification behavior across both subjects and all three languages. | Yes, for claiming multilingual acceptance. |
| A4 Independence | Implemented; acceptance incomplete | The assessment separates application from English terminology and locks submissions; see [PHASE2.md](PHASE2.md) and [check.spec.ts](../apps/web/tests/check.spec.ts). | Finish the no-answer-leakage and independent-item checks across the required subject/language cases, including inconclusive probes. | Yes, for full assessment acceptance. |
| A5 Evidence | Implemented; acceptance incomplete | Deterministic validators, source/evidence checks and abstention paths are documented in [PHASE2.md](PHASE2.md), [RELIABILITY.md](RELIABILITY.md), and backend tests. | Close the remaining provider-blocked cases and demonstrate that malformed or unsupported output never becomes a wrong answer throughout the release matrix. | Yes; BUG-004 also blocks live diagnosis acceptance. |
| A6 Result | Implemented; acceptance incomplete | Provisional outcomes, separate nullable axes and evidence presentation are covered by [PHASE4D.md](PHASE4D.md) and [insights.spec.ts](../apps/web/tests/insights.spec.ts). | Complete hosted, localized checks for conflict, insufficient evidence, limitations and next steps; verify no permanent ability labels in every result path. | Yes, for full results acceptance. |
| A7 Support | Implemented; acceptance incomplete | Voluntary term-only, concept, mixed, learner-choice and extension routes are described in [PHASE3.md](PHASE3.md); PersonaClass formats and TermBridge have deterministic coverage. | Obtain educator review of factual accuracy, misconception targeting, citations and localized wording for both subjects. | Yes, for educator-reviewed learner release; not for a synthetic technical demo. |
| A8 Reassessment | Implemented; acceptance incomplete | BridgeBack uses a fresh context and retains baseline evidence; restoration contracts are in [test_workspaces.py](../apps/api/tests/test_workspaces.py). | Verify the complete baseline → support → fresh transfer → separate comparison path through the hosted UI for both subjects, including skipped and inconclusive outcomes. | Yes, for full reassessment acceptance. |
| A9 Reliability and privacy | Partially verified; hosted lifecycle and scoped UI integration passed | Owner-reported lifecycle checks (migration 003, restricted role/TLS, backup/restore, expiry, deletion/replay, restarts, isolation, concurrency and stale lease), plus hosted synthetic PDF registration/recovery at revision 0 and locked-assessment recovery at revision 4, authenticated deletion and empty storage after both, are recorded in [PHASE4G.md](PHASE4G.md) and [PHASE4H1.md](PHASE4H1.md). Local browser coverage is in [workspace.spec.ts](../apps/web/tests/workspace.spec.ts). Provider attempts were zero. | Verify deployed HTTPS cookie security and recovery across remaining workflow stages/browsers. Ongoing Cron monitoring and independent CA verification remain open. | Yes, for full A9 and production acceptance. |
| A10 Deployed experience | Not accepted; two hosted synthetic UI paths passed | Hosted API/web startup and the scoped revision-0 and revision-4 UI recovery paths passed; local responsive, keyboard and recovery tests exist. The hosted checks do not constitute production deployment acceptance. | Accept deployed HTTPS cookie security, complete desktop/mobile keyboard journeys, readable Devanagari, focus/error announcements, and user-visible provider-failure recovery. BUG-004 remains open. | Yes; production release is conditional on this criterion. |
| A11 Visual support | Implemented; acceptance incomplete | Controlled diagrams, text alternatives and safe math rendering are described in [PHASE3.md](PHASE3.md); browser regressions cover diagram readability. | Verify source match, text alternatives and keyboard/screen-reader operation for required content and viewports in the release UI. | Yes, for claiming A11. |
| A12 PersonaClass | Implemented; acceptance incomplete | Story, Labelled Visual and Step-by-Step modes, citations and shared lesson constraints are described in [PHASE3.md](PHASE3.md). | Verify factual parity, same misconception target, cited source, retained English terms and preserved progress across all required subject/language/mode combinations; obtain educator review. | Yes, for claiming A12 and reviewed lesson content. |
| A13 Subject coverage | Partially verified | Biology and mathematics packs and synthetic journeys exist; the plan requires separate subject coverage in [DEVELOPMENT_PLAN.md](DEVELOPMENT_PLAN.md). | Complete A1–A12 independently for each subject and check for cross-pack citations or results. Current samples do not establish the full matrix. | Yes, for claiming full original scope. |

### Scoped hosted lifecycle result

The hosted lifecycle subset is recorded as complete, including natural expiry,
replay denial before physical purge, subsequent zero workspace/resource counts,
restart scenarios, isolation, concurrency and stale-lease rejection. Additional
hosted UI acceptance covers synthetic PDF registration/recovery at revision 0
and locked-assessment recovery at revision 4, with authenticated deletion and
empty storage after each. Provider attempts were zero. These scoped checks do
not establish A9 or A10 as a whole. Broader registration, recovery at remaining
stages, deployed HTTPS cookie security and production deployment acceptance
remain outstanding. Live PDF generation was not tested. See [PHASE4G.md](PHASE4G.md)
and [PHASE4H1.md](PHASE4H1.md).

## Minimal remaining registration, cookie and UI recovery checks

Existing evidence includes `workspace.spec.ts` (local API-driven setup,
HttpOnly and SameSite checks, read-only resume, deletion and cookie replay),
`setup.spec.ts` (browser setup for demos, paste and PDF),
`test_workspaces.py` (API-level recovery contracts across stages), and the
owner-reported hosted synthetic PDF and locked-assessment recovery at revisions
0 and 4. The hosted UI checks do not yet constitute full registration, cookie
or all-stage recovery acceptance.

1. **Registration:** The hosted normal synthetic PDF registration path passed.
   Still verify sanitized response and capability secrecy in the hosted UI,
   wrong-origin rejection, and no false success on an API error. Verify
   replacing a setup does not revoke the old workspace until the replacement
   succeeds, and that stale/concurrent replacement is rejected safely. Live
   PDF question generation remains untested.
2. **Cookies and isolation:** Assert `bb_material` and `bb_language` are
   HttpOnly, SameSite Strict, path `/`, and one-hour scoped; assert Secure on
   HTTPS and the documented loopback exception on local HTTP. Verify both
   cookies are cleared on delete, replay of a revoked handle remains denied,
   and a second browser context cannot read the first workspace.
3. **UI recovery:** Hosted recovery passed for setup at revision 0 and a
   predefined locked assessment at revision 4. With the same browser context,
   refresh or reopen Resume at results, selected support, lesson, ready,
   BridgeBack and complete. Compare the visible stage and saved state before
   and after; assert restoration sends no mutation, evaluation, lesson
   generation or answer resubmission. Cover expired/revoked workspace and
   API outage: preserve state/cookie where appropriate, show explicit recovery,
   and never expose stale answers or silently route to a live/demo substitute.

Use existing deterministic fixtures and `MockProvider` for browser/API
regressions. Do not make new AI calls or hosted writes as part of these planned
checks. The owner-reported service restart checks do not substitute for
browser UI recovery.

## Proposed Phases 5–7 (not original requirements)

These are proposed product extensions and do not change A1–A13. They are not
gates for the 31 December technical MVP freeze unless separately approved.
Keep them session-scoped and deterministic: no new AI calls, database tables,
identity, or retention changes.

| Proposed phase | Name | Minimal boundary |
|---|---|---|
| 5 | BridgeReport | Deterministic PDF export of the current session's existing evidence and results. No model-authored narrative, cross-session data or stored export. |
| 6 | BridgeProfile | Session-only visualization of existing Insights, not a persistent learner profile. No account, identity, longitudinal history or new retention. |
| 7 | BridgePath | Present the existing voluntary support pathway clearly. No forced routing, new recommender or change to current advisory choice semantics. |

## Freeze and release decision

Target a technical MVP freeze on **31 December 2026**. Freeze the current build
and evidence, retain the accepted hosted lifecycle subset and existing offline
synthetic demo, and record every remaining criterion as partial or pending.
Do not make educational-validity, provider-availability or production-
readiness claims from synthetic results.

Production release is conditional on the remaining original acceptance
criteria, especially BUG-004/provider-failure recovery, the registration and
cookie/UI recovery checks above, required educator review, and the hosted
deployment/security gates. Ongoing Cron monitoring and independent CA
verification also remain outstanding. If these do not pass by the freeze,
freeze the technical MVP without claiming production release acceptance.
