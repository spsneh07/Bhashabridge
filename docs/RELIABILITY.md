# Phase 2.6 reliability review

> December 18 update. Phase 2.6 conditionally approved. [Phase 3](PHASE3.md) implements voluntary support. The consistency miss and provider interruptions remain open.

December 17, 2026. Synthetic data only. No independent educator adjudication, learner pilot or educational efficacy claim.

## Frozen evaluation

The 64 development examples and 32 secondary development examples remain unchanged. The latter informed this work. Commit 03c2978 froze a new 32-case set with eight groups of four responses before implementation. The same author prepared the cases and implementation, so independence is limited to the ordering and separation of data. English prompts and English recognition options stay fixed. Each subject has four English, four Hindi, four Romanized Hindi and four Hinglish answers. The groups include changed labels, a reversed gradient, negative motion, short answers, spelling variants, explicit errors, incompatible assertions and tentative guesses. They do not cover all combinations or translated prompt comprehension.

First scoring snapshot 45d33e4. Final scoring snapshot 4a31217. Use Python 3.12 from apps/api with the existing ignored credentials for live calls. Never use learner data. Keep the same model, dataset and code on resume. Preserve previous reports. The audit runs offline on ignored raw results.

    python -m pytest -q -W error
    python -X utf8 -m evaluation.verify models
    python -X utf8 -m evaluation.benchmark --blind --interval 4.2
    python -X utf8 -m evaluation.audit --blind --export
    python -X utf8 -m evaluation.benchmark --confirm --interval 4.2
    python -X utf8 -m evaluation.audit --confirm --export

The model receives the current question, its own reference material and one axis of evidence. No expected dataset labels, example answers or cross-axis learner responses are sent. The benchmark uses first submissions without clarification. A transport interruption can be resumed with --resume on the same revision. Never retry classifications to select a better result.

## Evidence contract and scoring

The live application contract Semantics contains a normalized prediction, prediction_correct, reasoning_present, reasoning (correct, partial, wrong or unknown), optional listed misconception, contradictory and unsupported_guess flags, and separate literal student_answer_span and reasoning_quote. Recognition retains independent terminology status and quote. Both require source_key, relevant and supports_rule. The server resolves S1 within the pinned excerpt and stores exact source text, excerpt ID and response span IDs in the validated evidence. Response coordinates are turn:start:end, zero-based Unicode code points with an exclusive end. For repeated literal matches the first match wins. Raw evidence remains in session memory. The result view exposes short quotes and the finding.

| Evidence | Concept score |
|---|---|
| Correct result with distinct correct reasoning | 2 |
| Correct result with partial, missing or unverified reasoning, without contrary evidence | 1 |
| Wrong result with a quoted, coherent wrong method matching an approved misconception | 0 |
| Contradiction, unsupported guess, absent result or unresolved correctness | null |
| Wrong answer alone, unlisted explanation, inconsistent flags, correct answer with explicitly wrong reasoning | null |

A method without a final prediction cannot establish successful application. A lucky answer with faulty reasoning cannot establish a specific error either. Classifier thresholds remain 2 and 0 on each axis. Partial and null scores keep the finding inconclusive. The synthetic lookup remains separate.

Gradient uses two concentration labels, pressure equality and water and solute permeability. Blocked water or equal concentrations under supported conditions imply no net flow. With only water crossing at equal pressure, the higher concentration is the destination. Other pressure or permeating-solute cases need review. Motion evaluates signed velocity 2at+b at the active time for x=atÂ²+bt+c with integer inputs. No dynamic expression execution. A mismatch between the structured check and model correctness abstains. More general questions rely on reviewed prompt metadata and semantic extraction. The model still interprets language and methods. The verifier cannot independently prove translation parity, validate every intermediate step or guarantee generated scenario metadata.

For the original demos the server selects a continuous definition with context, omitting worked answers. The math source gives the position derivative and a power-rule example. Applying the coefficient to a new equation requires an inference. Uploaded passages depend on generation review and the model's relevance and factual support flags. Structural membership alone cannot establish either property. Educator review remains required.

One additional request per evaluation can correct invalid quote fields or a source key. The patch schema contains only failing fields, with the exact checks, original turns and scenario supplied unchanged. Only whitespace differences or withdrawal of a quote are accepted. Scoring uses the revalidated result. A fabricated replacement, unknown error ID, unusable JSON or unsupported source yields a recoverable error. No automatic transport retries. Locked submissions survive failures. A repair request is separate from a learner clarification.

## Routing contract

| Outcome | Proposed support |
|---|---|
| UNDERSTANDING_DEMONSTRATED | Optional extension |
| LIKELY_LANGUAGE_GAP | English terminology reinforcement only |
| POSSIBLE_CONCEPT_GAP | PersonaClass targeting the supported misconception |
| POSSIBLE_MIXED_GAP | PersonaClass and terminology reinforcement |
| INCONCLUSIVE | One neutral question on the unresolved axis, then abstain with learner_choice support |

These are routing intentions only. No lesson generation or frontend is included. A provider error does not imply an educational diagnosis.


## First independent run at 45d33e4

Original audit artifact omitted from this release snapshot. All 32 attempts failed application validation before terminology. End-to-end agreement and validation coverage were 0/32. No classifications were returned. Completed-case agreement, structural citation rate and consistency are undefined. All eight groups were incomplete. The five-by-five confusion matrix contains only zeros. Missing results by expected class in routing-table order were 4, 4, 4, 4 and 16.

Every initial result failed the learner quote check. Seven also failed reasoning spans. All 32 repairs failed, including three changed replacements and 29 still-invalid spans. A separate development probe reproduced a source sentence in the generic quote field. The failed benchmark did not retain rejected text, so this cannot be attributed to every case. The 64 requests consumed 30,956 input and 5,543 output tokens. Mean, median and nearest-rank P95 per attempt were 4.411, 1.986 and 26.395 seconds excluding pacing. No completed latency exists.

## Corrections and independent confirmation at 4a31217

The provider now receives an explicit student_answer_span field. The public quote is derived from it. Direct signed integers with supported units and simple label-to-label directions take priority over a conflicting model normalization. Position-as-speed errors also need a value matching the actual position. An initial development smoke check reproduced substitution of the expected velocity for the student's number. A revised instruction led to an overlapping explanation and partial credit. Restoring the focused instruction with the numeric check passed all six familiar synthetic smoke cases (11 calls). These development probes and smoke checks are excluded from benchmark totals.

The original failed run informed development and was never retried. The confirmation data were written after the correction and frozen with that code before live inference. They use different responses, new labels and values, a positive quadratic coefficient, and changed combinations of term and application evidence. Same synthetic authorship and domain limitations apply. No results are pooled. The original --blind command documents the historical run at its own revision. Use --confirm for the corrected build. Audit both from the final checkpoint.

### Confirmation results

Aggregate audit artifact omitted from this release snapshot. These are proposed engineering gates for this small synthetic sample.

| Measure | Observed | Gate | Result |
|---|---:|---:|---|
| End-to-end agreement after transport resumption | 28/32 (87.5%) | â‰¥85% | Pass |
| Completed agreement | 28/31 (90.3%) | â‰¥90% | Pass |
| Wrong confident findings per attempted case | 0/32 | â‰¤5% | Pass |
| Validated assessments | 31/32 (96.9%) | â‰¥95% | Pass |
| Same score pair and outcome across complete groups | 6/7 (85.7%) | â‰¥90% | Miss |
| Exact excerpt IDs and spans in completed findings | 62/62 | 100% | Pass |
| Offline regression tests | 149/149 | All | Pass |

Rows give expected outcomes. Columns give observed outcomes. Language means likely language gap. Concept and mixed mean possible gaps.

| Expected | Demonstrated | Language | Concept | Mixed | Inconclusive | Missing |
|---|---:|---:|---:|---:|---:|---:|
| Demonstrated | 1 | 0 | 0 | 0 | 2 | 1 |
| Language | 0 | 4 | 0 | 0 | 0 | 0 |
| Concept | 0 | 0 | 4 | 0 | 0 | 0 |
| Mixed | 0 | 0 | 0 | 3 | 1 | 0 |
| Inconclusive | 0 | 0 | 0 | 0 | 16 | 0 |

Concept scores matched 28/31 and terms 31/31. Twelve confident findings were correct. Of 19 abstentions, 16 were expected. Every disagreement was in biology (12/16 matches vs 16/16 mathematics). Each style had 7/8 matches end to end. Equal marginal rates hide different missed cases.

- Group 0 was incomplete. English index 0 failed the reasoning quote check. One repair attempted, zero recovered. Hindi index 1 returned a destination phrase instead of the normalized label. Hinglish index 3 repeated the whole answer for both spans, earning partial. Only Romanized Hindi reached full credit.
- Group 1 was complete but inconsistent. At Romanized Hindi index 6 the explicit reversed direction disagreed with the model's correctness flag. Python abstained. Groups 2â€“7 were consistent. The single failed repair offers little evidence about recovery rates.
- Zero confident errors here does not establish safety. The procedure still depends on model interpretation. The demo passages define the concepts, but the structural check does not measure factual entailment or independently verify every calculation. Generated packs and translation quality were not live-tested in this phase.

### Availability, cost inputs and decision

Gemini 3.1 Flash Lite returned seven transient failures recorded as HTTP 503 at indices 6, 9, 10, 12, 18, 21 and 25. Same-revision resumption repeated incomplete assessments only. First attempts alone completed 24/32 and matched 22/32 (68.8%). Thus the resumed agreement depends on recovery. No failed evidence judgment was reselected.

The confirmation used 75 calls including interruptions. Usage was available for 68 calls, totaling 32,511 input and 6,109 output tokens. Seven failed calls lack usage. The 64 calls excluding interrupted attempts reported 35,786 tokens. Completed assessment mean, median and nearest-rank P95 were 4.331, 3.097 and 10.683 seconds excluding pacing and interruptions. Per metered call these were 2.176, 1.222 and 5.816 seconds. These are provider measurements, not classroom wait times or invoice estimates.

From apps/api, ../../.venv/Scripts/python.exe -m pytest -q -W error passed 149 tests. No web package exists. No frontend, PersonaClass or deployment work was performed.

**Recommendation** â€” Hold automatic Phase 3 diagnosis-based routing. Keep December 26 as the functional MVP checkpoint and December 31 as the hard deadline. After authorization, prioritize voluntary support, neutral clarification and recoverable provider errors. Before enabling automatic assignments, use constrained destination labels and server-provided selectable learner spans, then check fresh educator-adjudicated multilingual cases and first-attempt availability. Treat both new sets as development evidence for any follow-up changes.
