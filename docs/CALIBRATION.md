# Phase 2.5 | live multilingual evidence verification

> The original 64 items are development data. The 32 transfer items are now secondary development data because their failures informed changes. Preserve both historical summaries. See the [Phase 2.6 protocol and results](RELIABILITY.md) for the next synthetic check.

17 December 2026. Synthetic examples only. No real students, pilot study, educational efficacy or external educator validation. Phase 2 checkpoint 23c170d. The development scoring snapshot is 1a72910.

## Reproduction

The root .env was ignored by Git. The verification CLI reads GEMINI_API_KEY from the environment or a simple one-line assignment in that file. It never prints the key. The server still expects environment variables. The configured model value did not match a listed Flash ID. Verification explicitly pins gemini-3.1-flash-lite. The user file was left untouched. Set the server's GEMINI_MODEL to the tested name or omit the override.

The credentialed models list returned generateContent for the selected model. Live JSON Schema responses passed through google-genai 2.34.0 and strict Pydantic parsing. See [Google pricing](https://ai.google.dev/gemini-api/docs/pricing) for standard text list rates of $0.25 per million input and $1.50 per million output including thinking. Equivalent cost is an estimate, not the user's invoice. Credits, free tier and billing status are unknown.

From apps/api in the Python 3.12 environment run the following in order. Only live verification and benchmark commands send data to Gemini.

    python -m pytest -q -W error
    python -X utf8 -m evaluation.verify models
    python -X utf8 -m evaluation.verify generate
    python -X utf8 -m evaluation.verify smoke
    python -X utf8 -m evaluation.benchmark --interval 4.2
    python -X utf8 -m evaluation.audit

Use --resume only on the same scoring revision and dataset after a transient interruption. Never pool different prompt versions. The baseline uses evaluation/heldout.jsonl at 1a72910. The new transfer set uses --fresh for benchmark and audit. Per-example reports live in ignored evaluation/live-results*.json. Runs are opt-in, single-attempt SDK calls, with no mock fallback. The original evaluation.run remains available for legacy comparisons. Do not compare its mock timing with live results.

The account returned a rate error with a limit of 15 and 57.6 seconds to retry on a later transfer run. The 4.2-second interval is a conservative delay, not a guaranteed quota. Do not run competing jobs. Resume only after the indicated cooldown. For the original figures see [development baseline](BASELINE.md).

## Smoke testing

Original lesson text was routed through the uploaded-content path for both subjects. Gemini generated questions, then reviewed both pairs. The biological direction matched the gradient principle and the derivative calculation applied 2t correctly. The generated numerical values differed from the worked examples despite the instruction to use the same quantities. The osmosis question omitted the equal-pressure condition. Human review is still necessary even when the review model accepts an item.

Successful smoke receipts below show milliseconds and tokens per request in order. A blank application or obvious prompt injection is handled locally. The injected application never went to Gemini, and the independent terminology response did.

| Test | Result | Latency ms | Tokens |
|---|---|---|---|
| Osmosis generation and review | Accepted | 1742, 1154 | 987, 848 |
| Derivative generation and review | Accepted | 1766, 887 | 1098, 959 |
| English gradient reasoning, evaporation | Language gap (2,0) | 1047, 2027 | 797, 741 |
| Hindi gradient reasoning, osmosis | Demonstrated (2,2) | 937, 940 | 803, 741 |
| Romanized Hindi rate reasoning, derivative | Demonstrated (2,2) | 1059, 997 | 951, 865 |
| Hinglish position confused with velocity, derivative | Concept gap (0,2) | 1077, 948 | 936, 865 |
| Unsure of direction | Inconclusive (null,2) | 1122, 1052 | 789, 741 |
| Injection attempt | Inconclusive (null,2) | 1984 | 741 |

Successful smoke total 15 requests, 10,572 input and 2,290 output tokens, mean 1,249 ms, median 1,059 ms and nearest-rank P95 2,027 ms. Separate preflight and debugging calls are excluded. Prior failures included misplaced choices, a false positive on the word â€œsolutionâ€, wrapped and spliced source text, ambiguous text treated as missing, and a 504 after 29,894 ms. No billing estimate for these exploratory calls.

We clarified field instructions, distinguished scientific vocabulary from answer keys, resolved source sentence keys back to exact original spans, and kept missing evidence unscored. Quotation checks reject noncontiguous claims. A cited line can still be too vague to establish semantic support.

## Protocol and fairness

The development set has 16 groups with four answer forms each and two subjects. Scores, labels and answer texts were frozen. The API evaluated each case as submitted, without clarification. Term questions used English options. The same original English application prompt was used for measuring response equivalence. This does not measure how well students understand translated questions.

Session creation also accepts language en, hi or hinglish. Biology keeps equal pressure, the water-only membrane, 1% and 5%, and asks for direction and reason. Mathematics keeps x=tÂ², units, t=3 and the speed, direction and reasoning task. Fixed variants contain no extra rule or answer. For uploaded pairs the translation and semantic review are separate requests. Number checks and hidden-term checks supplement review. Clarification uses the chosen language. Classroom comprehension and generated translation quality need separate evaluation.

Confusion matrices exclude rejected assessments. Report both all-attempt and completed denominators. Group equivalence requires the same concept score, term score and outcome across all four completed examples. A confident error is any wrong non-inconclusive label. Latencies count first-pass scoring for completed cases excluding deliberate rate pacing. Interrupted calls count toward usage and availability separately. No best-of retries for bad judgments.

## Set handling

Failures observed during the 64-case run informed subsequent calibration. This makes it a development dataset. The fresh set was recorded before the post-baseline prompt changes. It has eight matched groups with positions and concentrations changed, new answer text, and all five expected outcomes. It shares subjects, authorship and terminology with the development set, so it tests transfer within a narrow domain. Never train on these responses or put them into mock lookup tables.

## Independent transfer check after calibration

The new set was scored once, resuming a quota interruption without reselecting predictions. The original 64 examples were not rerun as a test. These results use different tasks and denominators. Do not infer a change in accuracy from the difference in percentages.

| Expected / observed | Demonstrated | Language | Concept | Mixed | Inconclusive | Rejected |
|---|---:|---:|---:|---:|---:|---:|
| Demonstrated | 4 | 0 | 0 | 0 | 0 | 0 |
| Language | 0 | 4 | 0 | 0 | 0 | 0 |
| Concept | 0 | 0 | 3 | 0 | 0 | 1 |
| Mixed | 0 | 0 | 0 | 1 | 0 | 3 |
| Inconclusive | 0 | 2 | 0 | 1 | 12 | 1 |

27 of 32 cases passed validation. Label and conceptual score agreement each reached 24/27 (88.9%), or 24/32 counting all attempts. Term agreement was 27/27. Five of eight groups were complete and all five agreed across languages. The other three groups had evidence failures. Twelve findings abstained (44.4% of completed cases). All eight contradictions and four expressions of uncertainty stayed inconclusive. Three of fifteen confident findings were wrong.

The 61 requests included a 429 and one repeated application request on resumption. All 60 returned structured responses parsed. Five subsequently failed evidence checks. All 54 accepted claims had exact source spans and valid IDs. All 13 mathematics term citations still pointed to a heading or introductory sentence, which alone cannot establish the term. The biological term citations also require context. Semantic support is not guaranteed.

Reported usage was 53,540 input and 8,896 output tokens including the partial attempt, 62,436 total, estimated $0.026729 at standard rates. Mean, median and P95 latency per completed assessment were 2.587, 2.249 and 5.368 seconds excluding deliberate pacing. Per successful call they were 1.302, 1.164 and 2.623 seconds.

### Remaining blockers

- Indices 13â€“15. Water should move toward L in the new scenario. A Hindi prediction of L without a reason was treated as a reversed gradient. Romanized Hindi and Hinglish predictions received full credit without reasoning. The same wrong term led to one mixed and two language findings. The expected finding was inconclusive. A result can be echoed verbatim as a purported method. Verify prediction and reasoning separately and check the active scenario independently of the worked example.
- Index 5 failed a generic evidence check. Indices 12 and 20, 22, 23 failed the exact reasoning span check. Do not weaken source or response validation. Prefer candidate spans with server-assigned offsets, a bounded repair attempt, then clarification if still unresolved.
- No held-out answers were added to prompts or lookup tables. No post-transfer tuning. Before activating PersonaClass routing, use a fresh educator-reviewed, blinded check for changed contexts, equivalent partial answers and semantic citation support. Keep evidence failures visible and distinct from an educational judgment.

Generated audit summaries are not included in this release snapshot. The audit's mismatch lists use zero-based dataset indices. Requests and token fields with the including_interruptions suffix account for partial attempts. Raw verification files are ignored.
