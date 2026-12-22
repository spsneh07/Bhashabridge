# Learning Insights · GitHub Copilot handoff

**Phase 4F.2 requires separate owner approval.** Phase 4F.1 provides a read-only contract and localized presentation helpers. No dashboard or automatic navigation has been added.

## Integration

Build the planned /learn/insights route after approval. Offer a learner-controlled link from the completed BridgeBack screen in [lesson/page.tsx](../apps/web/app/learn/lesson/page.tsx). Keep existing recovery and completion behavior. Opening Insights must never call evaluate, continue, select, finish, lesson generation or workspace start.

Use [GET /api/insights](LEARNING_INSIGHTS_API.md) with same-origin cookies, no body, no IDs, no-store and an AbortController. Import [Insights and CompleteInsights](../apps/web/app/learn/insights/contracts.ts) and [insightMessages](../apps/web/app/learn/insights/messages.ts). Narrow on state before passing a result to the helper. The API uses a discriminated union.

~~~ts
type ScreenData =
  | { state: "baseline" | "support" | "bridgeback" | "unavailable";
      language: "en" | "hi" | "hinglish" }
  | CompleteInsights;
~~~

Use the checked-in definitions for nested fields. No browser access to FastAPI, gateway credentials or session keys. Never accept an assessment or source ID from search parameters. Clear prior evidence immediately on a new load, logout, expiry or session switch. Abort stale requests on navigation. Do not log results or store them in local storage, telemetry, URLs or long-lived caches.

## Screen states

| State | What to present |
| --- | --- |
| Loading | A single status message, busy region and stable heading. Hide all previous evidence. |
| baseline | Invite the learner to resume BridgeCheck. |
| support | Explain that the independent follow-up has yet to be completed. Offer the existing resume flow. |
| bridgeback | Offer resume only. Omit all baseline scores, responses, lesson content, hints and sources. |
| unavailable | Explain that this session lacks a comparable independent pair. Keep a route back to the existing workspace. |
| complete | Render both attempts even when the final diagnosis is inconclusive. |
| Missing evidence | Localized unavailable text. Never substitute a score, quote or invented reason. |
| 404 | Explain missing or expired access using the sanitized code. Clear old state and offer setup. |
| Network, 503 or unexpected response | Announce a brief error and offer a user-triggered GET retry. Never auto-submit an assessment. |

## Suggested component structure

1. **InsightsPage** handles loading, errors, language and session changes. Reuse the learning shell, [shared controls](../apps/web/app/ui.tsx), typography, focus treatment and spacing from the results and lesson views.
2. **AttemptComparison** shows BridgeCheck and BridgeBack in that order. Keep conceptual reasoning and English terminology as separate labeled rows. Show score meanings in words with optional values 0, 1 and 2. Null means insufficient evidence. Show each recorded outcome via the helper. Include the change for each row, the summary and its limitation. Higher evidence on one axis can coexist with an inconclusive outcome. Avoid total scores, mastery bars, causal claims and rankings.
3. **GuidedJourney** uses the localized recommended and selected labels, last retained format and explicit completion markers. Show an override only for true. Show a combined path as completed only for combinedCompleted. Distinguish guided activity from the fresh BridgeBack check. A format selection alone proves no completion.
4. **EvidencePanel** groups by attempt and axis. Label learner response, follow-up, cited learner span, reasoning and original educational source separately. Avoid repeating identical spans. Show ambiguous, contradictory, missing, partial or skipped evidence plainly. Render plain escaped text, preserving the supplied language and punctuation. No HTML injection or Markdown interpretation.
5. **SourceTrace** can reuse the [results component](../apps/web/app/learn/check/results.tsx) when source text and page metadata exist. Map sourceId to id, evidence.source to quote, topic to term for the two current packs, sourceTitle to title and sourcePage to page. Use bhashabridge_demo provenance and retain pending educator review. If metadata is absent, show a plain available quote without inventing a page. Never display the long internal ID as the learner-facing citation.
6. **NextStep** shows the localized suggestion and allows the learner to decide. Do not automatically begin another journey. A lower score on a different example cannot establish learning loss.

## Copy and accessibility

The backend owns scoring, patterns, outcome IDs, suggestions and evidence. The frontend owns translated display text. Use insightMessages for the outcomes, activity labels, comparison, misconception summary, next step and limitation. Reuse feedback(language).t for new labels and remaining UI copy in English, Hindi and Hinglish. Keep English terminology intact. Provide descriptive localized names for reversed_gradient, solute_crosses, distance_as_speed and average without presenting a misconception as fact. Unknown codes get a neutral fallback. Avoid translating quoted responses or original sources.

Use a single h1, semantic headings, accessible table headers or labeled definition lists, and visible text for every direction of change. Stack comparisons on narrow screens with the attempt name repeated. Keep 44px touch targets, visible focus, keyboard-operable disclosure controls, aria-expanded, polite loading announcements and role=alert for errors. Use appropriate lang attributes and readable Devanagari line spacing. Check 360, 390, 768 and 1440px, 200% zoom, long unbroken replies and navigation without a mouse.

## Synthetic development fixtures

Use each value of [insights-examples.json](insights-examples.json) as a separate mocked GET response in browser tests. Keep fixtures out of the production bundle.

| Key | Before → after (concept, terminology) | Required distinction |
| --- | --- | --- |
| complete | 0,0 → 2,2 | Both improved after combined support. The earlier error was absent on this example. |
| partial | 0,0 → 1,0 | Concept score increased. The follow-up remains inconclusive. |
| persistent | 0,0 → 0,0 | Reversed gradient still evidenced. Suggest combined practice. |
| inconclusive | 2,2 → null,2 | Skipped clarification. Concept cannot be compared. Terminology stayed the same. |
| incomplete | Active BridgeBack | Only state and language exist. |

Also exercise an override, crossed changes, a lower score, no available excerpts, unsupported source, empty activity history, all three languages, 404, 503, aborted fetch and stale tabs. Assert zero mutations, zero model calls and no baseline leakage before completion. Retain the setup, lesson and BridgeBack regression tests.
