# Diagnostic contract v1

> [Phase 3](PHASE3.md) keeps the five outcomes and all scoring rules. Learners can skip clarification and override any suggestion. BridgeBack preserves the baseline and runs the same diagnostic workflow on a fresh pair.

> [Phase 2.6](RELIABILITY.md) supersedes the live extraction rules below. An explicit zero needs both a wrong prediction and supported misconception reasoning. A correct prediction alone earns 1. Unresolved cases allow learner-selected support.

Confirmed baseline — one application question answerable in Hindi, English or Hinglish, then one independent English terminology recognition question about the same concept. Withhold feedback and avoid giving the term in the application. Neither score influences the other. Preserve original Unicode and ignore spelling, grammar and script.

## Phase 6R.7B application extraction, evaluation version 2

Keep the original result span and a separate calculation or explanation. Normalize Motion to signed numerical velocity, Circuit to a signed quantity with its physical unit, Gradient to a destination or `none`, and Reaction to a reactant or `tie`. A bare Circuit model number requires an exact matching learner quantity in the correct dimension and an unambiguous active claim. Motion also accepts a complete signed velocity phrase with a recognized unit. Never derive a missing learner unit from the scenario.

Model disagreement still yields ambiguity. Thresholds, independent terminology scoring, one optional clarification and final abstention are unchanged. The instrumented QA launcher records only allowlisted application verdict codes in a separate file. These codes describe validation decisions, not learner content or provider attempts.

## Phase 6R.7E Motion attribution, evaluation version 3

Normalize the learner's own prediction even when incorrect. Incompatible active velocity claims remain contradictory. A disagreement between the normalized number and the copied quantity alone is ambiguous (`EXTRACTION_DISAGREEMENT` or `SIGN_CONFLICT`).

A single-turn exception can support zero credit only. The entire response must express a direct position–velocity equivalence and one complete velocity quantity equal to position at the requested time, different from the true velocity. The grounded misconception, wrong reasoning and negative correctness judgment must agree. Preserve the original observation and report `GROUNDED_POSITION` separately. Unparsed qualifications, conflicting signs, multiple turns or insufficient evidence prevent this reconciliation. No expected answer is substituted.

## Proposed rubric and configuration

The Gemini interface requests semantic observations only. Strict JSON contains an exact source_quote for the pack excerpt and separate application and terminology objects with status, verbatim answer quote and source ID. Explicit application errors require an approved misconception ID. Reject extra fields, invented quotes, mismatched IDs and absent references. Structural validation cannot prove semantic support.

- Application — 2 correct applied reasoning, 1 incomplete application, 0 explicit misconception. Memorized definition without application, ambiguity, contradiction or blank → null.
- Terminology — 2 recognizes the English term, 1 partial association, 0 explicit incorrect association. Ambiguous, contradictory or absent evidence → null.
- Configure Thresholds in Python independently per axis. Defaults require 2 for success and at most 0 for a gap, leaving partial evidence undecided. This conservative proposal avoids turning omissions into errors. Record policy settings with findings before persistence. Never average scores.

| Application | Term | Provisional outcome | Next action |
|---|---|---|---|
| High | High | UNDERSTANDING_DEMONSTRATED | Extension |
| High | Low | LIKELY_LANGUAGE_GAP | Term reinforcement only |
| Low | High | POSSIBLE_CONCEPT_GAP | Target misconception |
| Low | Low | POSSIBLE_MIXED_GAP | Target misconception and terminology |
| Either unresolved | Any | INCONCLUSIVE | Clarify unresolved axis, application first |

Ask one neutral question, then allow abstention. Optional matched-language tasks only after inconclusive evidence. Never infer overall ability. Chance recognition and unequal prompt difficulty remain risks. After intervention use a fresh parallel item on the affected dimension, preserve baseline and show separate follow-up evidence. No causal claims.

## Phase 2.5 evidence policy

[Calibration](CALIBRATION.md) records the tested model, dataset and caveats. Blank and obvious injected turns abstain locally. Accept verbatim learner evidence only. Map a selected source sentence back to the exact excerpt. If the model marks a nonempty unassessable response missing, treat it as ambiguous after evidence validation. Neither state implies an error. The classifier and thresholds remain unchanged. Clarify in the selected language with no additional hints. Keep the English term task independent.

### Post-baseline calibration

On application evidence, request consistency and an exact reasoning_quote. Conflicting assertions, unsupported guesses and unclear material must stay unscored even if there is also a proposed misconception. Only a coherent response with a known error can earn an explicit zero. A result without a quoted explanation is capped at partial. A claimed method outside the response is an evidence failure. The reference ID and claim must still pass provenance checks. Exact copying alone does not establish that quoted words constitute a valid method.

The [development baseline](BASELINE.md) motivated these changes. Preserve the subsequent transfer results without tuning on them. Before using scores to route learners, independently verify prediction direction and reasoning presence across all language forms, especially on modified scenarios.

## Phase 2 assessment

[Phase 2 contract](PHASE2.md) adds independent per-axis evidence extraction. Original answers are locked. One clarification may supplement an unresolved axis. Unknown evidence stays null. The last unresolved finding remains INCONCLUSIVE with action abstain. Preserve source IDs and exact quotes for review. Only an explicit mock mode uses lookup tables.

## Legacy offline API

POST /diagnose with concept_id (osmosis or derivative), application and terminology as strings. See tests for synthetic examples. Response contains outcome, independent scores, policy, intervention, misconception and optional clarification. Unsupported pack or invalid request → 422. Invalid provider output → 502. Missing reference → 503. Mock lookup only, unfamiliar text remains unknown. GET /health checks process liveness.

From the repository root with uv, create a Python 3.12 virtual environment and install dependencies. Only setup requires downloads. Existing workspace already has the environment.

    uv venv --python 3.12
    uv pip install -r apps/api/requirements.txt
    Set-Location apps/api
    ../../.venv/Scripts/python.exe -m pytest -q -W error
    ../../.venv/Scripts/python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8000

Open http://127.0.0.1:8000/docs and submit this example to POST /diagnose for LIKELY_LANGUAGE_GAP.

    {"concept_id":"osmosis","application":"पानी A से B जाएगा क्योंकि B में चीनी अधिक है।","terminology":"evaporation"}

Review synthetic expected labels against the table independently of provider implementation. Test all combinations, malformed evidence, injection and multilingual equivalence. Before live use obtain bilingual educator review with held-out examples, report disagreements and denominators separately from synthetic tests.
