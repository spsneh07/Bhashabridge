# Adapter contract and expansion status

Updated in Phase 5D.2B (`d9fc9b4` baseline). **Normal learner activation remains Biology (`osmosis`) and Mathematics (`derivative`) only.** Physics (`ohms_law`) and Chemistry (`limiting_reactant`) are implemented as **dev/test-only opt-in candidates** and remain fail-closed in staging/production.

## Fresh supported assessments (5F.5A)

Only the exact predefined Osmosis and Derivative documents use deterministic construction for fresh baseline and BridgeBack attempts. Sample a new scientific key with the existing exclusions and exhaustion rules. Reuse canonical application renderers, worked answers, aliases, rubric and misconception metadata. Ground each pair in the full matching source page. Use a separate transfer stem and place the single correct English option by scenario fingerprint. Never show terminology before application lock.

Run raw checks, dynamic structure validation, canonical checks and duplicate detection before mandatory independent semantic review. A failed deterministic candidate ends the operation without regeneration or fallback. Non-English applications still require translation and review. Diagnosis, evidence, scoring and teaching retain their existing contracts.

The direct questions endpoint reports `generation=deterministic`. New supported fresh sessions and their transfers persist `construction=deterministic` separately from provider call history. `generated` still selects fresh live workflows. Missing historical provenance stays unknown. Pasted text, uploads, candidate subjects and fixed offline exercises retain their prior construction paths.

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

## Phase 5D.3C candidate validation

- Candidate adapters supply a scenario-specific application template for Hindi and Hinglish. Both baseline and BridgeBack render the actual validated givens, including the circuit unknown and affirmative constant-temperature assumption. English uses the canonical prompt. The existing language, quantity, disclosure, association and terminology checks still apply. Provider-backed localization retains independent review. Other subjects retain the protected translation path.
- Physics accepts a signed decimal (including leading decimals) with up to 24 digits per integral or fractional part and an optional signed exponent of one or two digits. A complete unit is required. Prefixes are case sensitive (`k`, `M`, `m`, `μ`, `µ`, `u`). Exact Fraction conversion does not change Circuit bounds. Unsupported or ambiguous evidence cannot establish a correct prediction.
- The last explicit correction governs active Physics claims. Discard hypothetical claims and compare non-negated target values with the extracted prediction before checking the canonical answer. Contradictions or missing evidence trigger the existing abstention path. Offline transfer uses the same active values.
- Prompt checks separate questions and negation from assertions before checking numerical disclosures, species roles or ties. The grammar is bounded. It cannot establish equivalence for arbitrary natural-language paraphrases.
- The frontend server requires explicit `BRIDGE_ENV=development|test`, no recognized deployment markers, and the matching build-time `NEXT_PUBLIC_BRIDGE_ENABLE_OHMS_LAW=1` or `NEXT_PUBLIC_BRIDGE_ENABLE_LIMITING_REACTANT=1`. The server passes both booleans to the workspace and uses the same policy for material POSTs. The API still checks its own opt-ins. Local production builds can run with a test profile. Missing or unknown profiles disable both candidates.

## Phase 5D.3E Chemistry note

Chemistry now mirrors Physics active-assertion reconciliation using `claims.py`, performs sentence-level tie-disclosure checks before conjunction splitting, blocks direct and relative consumption-order disclosures, and distinguishes molar-mass units (`g/mol`, `g mol⁻¹`) from standalone incompatible mass/volume quantities.

## Phase 5D closeout status (`bcc783d`)

- **Physics (`ohms_law`):** **Offline technically accepted (`GO`)** — dev/test opt-in only, **not production-approved**.
- **Chemistry (`limiting_reactant`):** **Offline technically accepted (`GO`)** — dev/test opt-in only, **not production-approved**.
- **Bounded grammar limitations:** Chemistry's `_TIE_CLAIM` matches `neither ... limiting` but not `"Neither reactant is in excess."`; molar-mass allowance covers `g/mol`, `g mol⁻¹`, and `g mol^-1` (full-word `"g/mole"` safely rejects as `contradictory`). Arbitrary natural-language paraphrases remain outside the deterministic grammar.
- **Production activation:** Remains **`NO-GO`** pending qualified educator review, authorized live Gemini QA across EN/HI/Hinglish, `BUG-004` upstream reliability, and explicit owner approval.
