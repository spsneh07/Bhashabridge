# Learning Insights API · Phase 4F.1

## Read the current session

| Caller | Method and path | Authorization |
| --- | --- | --- |
| Browser | GET /api/insights | Same-origin session cookie managed by the existing gateway |
| Next.js gateway | GET /v2/learning/insights | Private X-Bridge-Gateway and X-Session-Key from server configuration and the current workspace |

No request body, ID, query parameters or language override. The gateway ignores caller-supplied session headers and IDs. Never place a key in a URL. The gateway's existing process-local vault and expiry rules apply. Each GET projects one stored snapshot under the session lock. Repeating a request for the same snapshot returns the same result. It cannot advance a state, create a resource, refresh expiry, generate a lesson or call Gemini. Responses use no-store. The existing outcomes endpoint remains unchanged.

~~~ts
import type { Insights } from "../insights/contracts";

async function readInsights(signal: AbortSignal): Promise<Insights> {
  const response = await fetch("/api/insights", {
    credentials: "same-origin", cache: "no-store", signal,
  });
  if (!response.ok) throw new Error(String(response.status));
  return response.json();
}
~~~

### Response contract

Use [the TypeScript union](../apps/web/app/learn/insights/contracts.ts) directly. FastAPI [response models](../apps/api/app/insights.py) also publish the contract through OpenAPI. A successful read always returns HTTP 200. Narrow on `state` before accessing any other fields except `language` (en, hi, hinglish).

| State | Meaning | Payload |
| --- | --- | --- |
| baseline | Initial check has not reached INTERVENTION_READY | State and language only |
| support | Baseline closed, no independent child yet | State and language only |
| bridgeback | Child exists but has not reached INTERVENTION_READY, including diagnosis or clarification pending | State and language only |
| unavailable | Unsupported uploaded journey or insufficiently matched records for comparison | State and language only |
| complete | Two closed attempts on distinct scenarios of the same topic and pinned source | Full contract below |

For example, an active independent check returns exactly `{"state":"bridgeback","language":"en"}`. No baseline responses, lesson choices or source hints are available here.

### Complete payload

| Field | Interpretation |
| --- | --- |
| topic, sourceId | Concept and pinned excerpt identifier shared by both attempts. Keep the identifier internal to the evidence component. |
| sourceTitle, sourcePage | Nullable title and one-based page. Resolved only when the demo ID and text both match the stored source. |
| baseline, reassessment | Final locked BridgeCheck and BridgeBack findings, each including the independent scores, outcome, clarificationSkipped, misconception and two evidence records. |
| comparison | concept and terminology change IDs, pattern and misconception comparison. |
| journey | recommended and selected choices, override, format, completed activity IDs, combinedCompleted and bridgeBackCompleted. |
| nextStep | Optional learning action suggested by the reassessment outcome. The field is always present on complete responses. |

Each score is 2 (strong evidence), 1 (partial), 0 (explicit incorrect understanding) or null (insufficient evidence). Blank, conflicting and unresolved responses cannot be converted into a wrong score. The persisted outcome remains authoritative even when a score rises from 0 to 1.

Each of `applicationEvidence` and `terminologyEvidence` may be null when evidence is missing or its source cannot be verified. Preserve the recorded score in this case. An available record contains these fields.

| Field | Meaning |
| --- | --- |
| status | Recorded correct, partial, incorrect, missing, ambiguous, contradictory or application-only definition_only observation. |
| response | Excerpt of the original learner submission for this axis. |
| clarification | Separate excerpt of a follow-up on this axis, when recorded. |
| excerpt | Stored answer span verified against the original or clarification. |
| reasoning | Stored learner explanation span, when separately available and verified. Never private model reasoning. |
| source | Exact educational material from the pinned source, separate from learner text. Older and offline observations can have only the full pinned passage. |

Learner text fields are optional and limited to the first 240 Unicode code points. Unsafe, blank or unverifiable quotes may be null. The excerpt can come from a later part of the original response. Never concatenate excerpts into a reconstructed answer. No hidden prompts, raw provider output, usage traces, operational identifiers or session keys are included. The diagnostic explanation comes from the two statuses, recorded outcome, supported misconception and learner spans. Some records have no separate reasoning quote.

### Comparison rules

Apply the same ordering to both axes. Either score null gives `insufficient`. Otherwise compare reassessment to baseline for `improved`, `lower` or `unchanged`. Keep the two outcome IDs as the ordered transition. No numerical distance is assigned to outcomes.

The first matching row supplies the pattern.

| Condition | Pattern |
| --- | --- |
| Any insufficient axis | inconclusive |
| One higher and one lower | mixed |
| Any other lower axis | lower |
| Both higher | both_improved |
| Only concept higher | concept_improved |
| Only terminology higher | terminology_improved |
| Both unchanged with unresolved diagnosis | inconclusive |
| Both unchanged with demonstrated understanding | stable_strength |
| Other unchanged scores | persistent_gap |

An inconclusive pattern can coexist with one known change. A lower result describes performance on that example only. A changed outcome cannot establish an intervention effect.

For a specific misconception, the finding and application evidence must agree on a listed identifier with an incorrect zero score, verified response span and source. Matching supported errors give `still_evidenced`, distinct supported errors give `different`. A supported earlier error followed by correct, sourced application evidence scoring 2 gives `no_longer_evidenced` for this example only. All other pairs give `insufficient`. A null label alone never demonstrates resolution.

### Guided activity records

Recommendations and selections use existing Choice IDs. A recorded abstention is presented as learner_choice. Override is null if there is no selection or no specific recommended path. Otherwise it reports whether the final saved choice differs from the suggestion. This cannot reconstruct switches. Format is the retained PersonaClass format, not proof of completing that particular format.

Completed contains only explicit conceptual activity (concept), TermBridge (term_only) or extension completion markers. An empty array means none recorded, including older snapshots without markers. Combined completion requires selected both and both underlying markers. BridgeBack completion refers to a closed independent check, including an inconclusive one. No recall answer, lesson cache hit or interaction duration contributes evidence.

### Suggested next step

| Reassessment | ID |
| --- | --- |
| UNDERSTANDING_DEMONSTRATED | independent_application |
| LIKELY_LANGUAGE_GAP | term_practice |
| POSSIBLE_CONCEPT_GAP | concept_practice |
| POSSIBLE_MIXED_GAP | combined_practice |
| INCONCLUSIVE | more_evidence |

### Errors and examples

The browser gateway returns 404 with missing_session or expired_session for absent, invalid or expired workspace access. Connection or service failures use the existing sanitized gateway handling, typically 503. Access to FastAPI without the configured gateway token returns 403. Missing the required FastAPI session header returns 422. POST is unsupported (405). Error messages must never echo submitted evidence.

[Five full synthetic JSON responses](insights-examples.json) are keyed by example name for fixtures. Each value is a single HTTP response. The enclosing dictionary is documentation only. The [frontend handoff](PHASE4F_FRONTEND_HANDOFF.md) explains each example.
