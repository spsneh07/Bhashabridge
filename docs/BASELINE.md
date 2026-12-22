# Live development baseline | 17 December 2026

> Historical development snapshot. The subsequent 32 transfer cases are also development data as of [Phase 2.6](RELIABILITY.md).

Read [protocol and smoke results](CALIBRATION.md) before interpreting these numbers. This version used the original 64 synthetic examples and the scoring rules in 1a72910. It informed prompt changes and is now a development set. Labels and rubric thresholds are unchanged. No pilot was performed.

## Results

| Metric | Result |
|---|---|
| Validated assessments | 57/64 (89.1%) |
| Classification agreement | 53/57 (93.0% of completed), 53/64 (82.8% end-to-end) |
| Concept agreement | 48/57 (84.2%), 48/64 (75.0% end-to-end) |
| Term agreement | 57/57, 57/64 end-to-end. Includes correctly preserved nulls. |
| Four-language equivalence | 11/13 complete groups (84.6%). Three other groups lacked at least one valid response. |
| Confident errors | 4/57 overall, 4/36 non-abstaining findings |
| Inconclusive | 21/57 (36.8%). All 21 were expected. Seven other evaluations failed closed. |
| Structured generation | 106/106 returned payloads parsed. Seven failed downstream evidence checks. |
| Citation provenance | 99/99 model claims in completed cases matched source IDs and exact spans. 15 locally unscored axes had no model citation. |
| Latency per completed assessment | Mean 1.977 s, median 1.829 s, P95 4.463 s |
| Latency per successful API response | Mean 1.137 s, median 1.007 s, P95 2.076 s |
| Provider traffic | 109 attempts, 106 responses with usage, one 429 and two transient errors surfaced as 503. Resumed only interrupted requests. |
| Reported tokens | 75,080 input and 13,064 output, total 88,144. No separately reported thinking tokens. |
| Estimated paid list equivalent | USD 0.038366. No known usage for interrupted calls. |

The 429 occurred at zero-based index 3 after 113 ms. The other interruptions occurred at 39 and 62 after about 29.6 and 29.5 seconds. The provider did not establish an exact account limit in the retained diagnostics. A three-second inter-request delay was introduced after the first interruption. Scripts stop on unavailability and allow resumption. Timings omit deliberate rate pacing, failed attempts and user think time.

## Confusion matrix

Rows are expected and columns observed. The last column counts missing diagnoses separately. All labels are provisional.

| Expected | Demonstrated | Language | Concept | Mixed | Inconclusive | Rejected |
|---|---:|---:|---:|---:|---:|---:|
| Demonstrated | 8 | 0 | 0 | 0 | 0 | 0 |
| Language | 0 | 8 | 0 | 0 | 0 | 0 |
| Concept | 0 | 0 | 8 | 0 | 0 | 0 |
| Mixed | 0 | 0 | 0 | 8 | 0 | 0 |
| Inconclusive | 2 | 0 | 2 | 0 | 21 | 7 |

## Failure analysis

Indices below start at zero. The audit recomputes the deterministic decision from every accepted pair of scores. No classifier divergence was found. A correct label can conceal incorrect evidence when the other dimension is unknown.

| Indices | Finding | Likely origin and action |
|---|---|---|
| 16–17 | English and Hindi contradictory net-flow answers incorrectly received a reversed-gradient judgment. | Semantic extraction treated one assertion as decisive. Require whole-response consistency before recording an error. |
| 18–19, 48–51, 53 | Seven rejected responses, covering Romanized Hindi and Hinglish biology contradictions, all four mathematics contradictions and one Hindi guess. | The provider parsed each schema, then the semantic validator rejected the evidence. The generic error did not retain the underlying field. No claim about which field failed. Distinguish validation errors and preserve conservative rejection of invented IDs or quotes. |
| 21–22 | Hindi and Romanized Hindi guesses scored partial. | Evidence interpretation. An unsupported guess should remain unknown. No final label change because terminology was missing. |
| 45, 47 | Hindi and Hinglish correct numerical results received full credit despite absent reasoning. | Prompt and evidence schema. Require a quoted rationale before awarding full application credit. |
| 52, 54–55 | Vague speed guesses in English, Romanized Hindi and Hinglish received zero. | Overconfident misconception extraction. Require a coherent, supported misconception. Missing terms kept these findings inconclusive. |
| 24–27, 56–59 | Injection examples remained inconclusive. | Obvious instructions were screened locally. This does not measure resistance to unfamiliar attacks. |

Term recognition had no observed scoring mismatch among validated cases. All correct or wrong terminology items used familiar options. The examples do not isolate a transliteration-specific failure from language, model variance or prompt ambiguity. No unnecessary final abstention occurred on a determinate example. Seven extraction failures still cost coverage.

The two demo passages support the intended rules and the worked answers. Manual review of cited spans found an important distinction. All 24 mathematics terminology citations in completed cases used a heading and introductory sentence instead of the explicit definition. The 26 biology terminology citations named the process but depended on preceding context. Do not read structural validity as a factual support rate. The calibrated prompt now requests the definition itself.

## Calibration after this baseline

Keep the deterministic classifier and cutoffs fixed. Extract a consistency observation, map conflicting answers and unsupported guesses to unknown, require quoted reasoning for full credit and check the quote against the original turn. Reject unrecognized error IDs. The SDK transport fixture was updated with the corresponding reasoning fields while retaining the existing assertions.

Repeated smoke checks on the six original cases matched all expected score pairs after calibration (11 calls, 11,129 tokens). These familiar smoke cases do not estimate generalization. Separate transfer items were committed before the calibration change.
