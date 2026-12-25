# Adapter contract and expansion decision

Batch D starts from `da5dea8`. **Expansion remains NO-GO.** Only osmosis and derivative are registered. Offline contract tests establish deterministic behavior for synthetic cases. They do not establish provider reliability, instructional quality or learning outcomes.

## Active contract

- Register through `register_adapter`. Each canonical concept owns one distinct scenario model in `Pair.scenario`. Duplicate concept IDs, overlapping model dispatch, missing scientific hooks and ambiguous misconception mappings are rejected. Planned entries grant no runtime access.
- The typed prediction and canonical worked answer determine the expected result. Validate raw labels, conditions, equations, evaluation time, signed result and units as applicable before deterministic rendering. Fresh generation must reproduce the exact requested scenario. An equivalent scenario with altered labels still fails this check.
- The adapter supplies prompt rules, leak detection, protected entity patterns, association checks, contradictory-answer verification and canonical misconception IDs. Localization also retains the shared placeholder, quantity, language, terminology and independent review checks. Only known aliases can map to canonical errors. Reject unknown or colliding IDs during generation. Preserve stored raw evidence.
- Guided support and BridgeBack use the same eligibility predicate. Generated attempts need demo provenance or the historical source and history checks. Insights validates each generated attempt and rejects scientifically equivalent transfers. Exact source IDs and quotes remain mandatory. Decoding a historical snapshot does not rewrite it.

## Transfer and exhaustion

| Subject | Scientific identity | Example of reuse |
| --- | --- | --- |
| Osmosis | Unordered concentrations, water and solute permeability, equal pressure flag | The same percentages in renamed or reordered vessels |
| Derivative | Quadratic and linear coefficients and evaluation time | Only the initial position changes, so the velocity calculation is unchanged |

Each current pool has 16 scientific identities. The sampler compares scientific fingerprints, including recognition of previous pool hashes, and raises HTTP 422 with code `scenario_exhausted` before generation if none remain. The existing 16-entry histories remain bounded. BridgeBack also derives the baseline fingerprint directly from the typed scenario. Neither prompt wording nor label changes alone establish independent transfer.

## Integration points before activation

1. Add reviewed source material to `content.py`, synthetic examples to `synthetic.py`, and a strict scenario to the `questions.py` union. Preserve decoding of existing snapshots.
2. Implement one complete adapter in `adapters.py`. Supply deterministic arithmetic, valid domains and units, misconception and contradiction checks, independent sampling, question and localization checks, grounded lessons, clarification, and a transfer template. Extend `diagrams.py` validation and rendering. Review the shared observation prompt in `semantic.py` for the new answer format.
3. Only after acceptance, enable the demo in `routes.py`, the web material route, subject chooser and lesson renderer. Check the offline demo separately. Verify SourceTrace and independent transfer in English, Hindi and Hinglish.

| Planned subject | Narrow first task | Required checks |
| --- | --- | --- |
| Ohm’s Law | Circuit with voltage and positive resistance, solving for current | Bind V and Ω to the correct quantities, return A, reject invalid resistance and inconsistent units, ignore component renaming for freshness |
| Limiting Reactant | Balanced reaction with two reactants and amounts in moles | Bind species to coefficients and amounts, compare moles divided by coefficients, handle exact ties explicitly, ignore species ordering and proportional rescaling of the equation |

Both subjects still need reviewed sources, independently checked solutions, localization and misconception cases, diagram and persistence fixtures, and end-to-end acceptance. The stricter generation prompts and provider failure recovery remain unverified live. BUG-004 stays open.

## Regression evidence

`apps/api/tests/test_batch_d.py` covers registration, exhaustion, legacy hashes, identity, canonical errors, leakage and conflicting claims. Its frozen JSON fixtures are synthetic. One resumes a pending clarification with missing optional fields. The other compares a legacy misconception alias with a canonical completed transfer without rewriting the saved evidence. See `PROGRESS.md` for exact run outcomes.
