# Adapter contract and expansion status

Updated in Phase 5D.2B (`d9fc9b4` baseline). **Normal learner activation remains Biology (`osmosis`) and Mathematics (`derivative`) only.** Physics (`ohms_law`) and Chemistry (`limiting_reactant`) are implemented as **dev/test-only opt-in candidates** and remain fail-closed in staging/production.

## Active contract

- Register through `register_adapter`. Each canonical concept owns one distinct scenario model in `Pair.scenario`. Duplicate concept IDs, overlapping model dispatch, missing scientific hooks and ambiguous misconception mappings are rejected. Planned entries grant no runtime access.
- The typed prediction and canonical worked answer determine the expected result. Validate raw labels, conditions, equations, evaluation time, signed result and units as applicable before deterministic rendering. Fresh generation must reproduce the exact requested scenario. An equivalent scenario with altered labels still fails this check.
- The adapter supplies prompt rules, leak detection, protected entity patterns, association checks, contradictory-answer verification and canonical misconception IDs. Localization also retains the shared placeholder, quantity, language, terminology and independent review checks. Only known aliases can map to canonical errors. Reject unknown or colliding IDs during generation. Preserve stored raw evidence.
- Guided support and BridgeBack use the same eligibility predicate. Generated attempts need demo provenance or the historical source and history checks. Insights validates each generated attempt and rejects scientifically equivalent transfers. Exact source IDs and quotes remain mandatory. Decoding a historical snapshot does not rewrite it.

## Subject status matrix

| Subject | Concept ID | Scenario Model | Runtime Status | Scientific Identity |
| --- | --- | --- | --- | --- |
| Biology | `osmosis` | `Gradient` | Active | Unordered concentrations, water and solute permeability, equal pressure flag |
| Mathematics | `derivative` | `Motion` | Active | Quadratic and linear coefficients and evaluation time |
| Physics | `ohms_law` | `Circuit` | **Dev/test opt-in only** (`BRIDGE_ENABLE_OHMS_LAW=1` + `BRIDGE_ENV=development\|test`) | `(voltage_v, exact current_a, resistance_ohm, unknown, constant_temperature)`; ignores `circuit_label` renaming |
| Chemistry | `limiting_reactant` | `Reaction` | **Dev/test opt-in only** (`BRIDGE_ENABLE_LIMITING_REACTANT=1` + `BRIDGE_ENV=development\|test`) | `gcd`-reduced coefficients paired with exact `Fraction` mole strings, sorted; ignores species renaming, reordering, and proportional equation rescaling |

## Remaining gates before learner activation (Physics & Chemistry)

1. Qualified educator review and sign-off:
   - [OHMS_LAW_EDUCATOR_REVIEW.md](OHMS_LAW_EDUCATOR_REVIEW.md)
   - [LIMITING_REACTANT_EDUCATOR_REVIEW.md](LIMITING_REACTANT_EDUCATOR_REVIEW.md)
2. Authorized live Gemini QA across EN, HI, and Hinglish (neither subject has had live provider evaluation yet).
3. `BUG-004` upstream provider reliability remains open.
4. Separate owner approval before removing dev/test-only opt-in gates or activating in production.

## Phase 5D.3A verification note

All six Phase 5D.3 audit findings (`P1-1`, `P1-2`, `P2-1`–`P2-4`) are resolved and covered by `apps/api/tests/test_phase5d3a_fixes.py`. Frontend opt-in flags now fail closed via `apps/web/app/learn/flags.ts` when deployed env markers are present, independently of `NODE_ENV`.
