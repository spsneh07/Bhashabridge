"""Phase 5D.3A regression tests for all 6 independent audit findings (P1-1..P2-4)."""
from __future__ import annotations

from fractions import Fraction
import pytest

from app import adapters
from app.languages import localize
from app.questions import Review
from app.limiting_reactant import (
    _REACTION_POOL,
    _reaction_canonical_prompt,
    _make_reaction,
    _reaction_leak,
    _reaction_validated_application,
    _reaction_verify,
    build_limiting_reactant_adapter,
)
from app.materials import Problem
from app.ohms_law import (
    _CIRCUIT_POOL,
    _ohm_canonical_prompt,
    _make_circuit,
    _ohm_associations_ok,
    _ohm_verify,
    _ohm_leak,
    _ohm_offline_transfer,
    _parse_ohm_value,
    build_ohms_law_adapter,
)
from app.semantic import Semantics


def _obs(prediction: str, span: str | None = None) -> Semantics:
    return Semantics(
        source_key="S1",
        relevant=True,
        supports_rule=True,
        student_answer_span=span if span is not None else prediction,
        prediction=prediction,
        prediction_correct=True,
        reasoning_present=True,
        reasoning_quote="ratio",
        reasoning="correct",
        misconception=None,
        contradictory=False,
        unsupported_guess=False,
    )


# --- P1-1: Chemistry excess-reactant answer leakage ---


@pytest.mark.parametrize(
    "prompt",
    [
        "In Reaction A, 2H2 + O2 → 2H2O, O2 is in excess. Which is limiting?",
        "In Reaction A, the excess reactant is O2. Which is limiting?",
        "In Reaction A, H2 is the limiting reactant. Why?",
        "Reaction A में O2 अतिरिक्त है। कौन-सा सीमांत है?",
        "Reaction A mein O2 excess mein hai. Kaunsa limiting hai?",
    ],
)
def test_p1_1_reaction_leak_rejects_limiting_and_excess_declarations(prompt):
    rxn = _make_reaction("2H2 + O2 → 2H2O", "H2", "O2", 2, 1, 3.0, 2.0, "Reaction A")
    assert _reaction_leak(prompt, rxn) is True


def test_p1_1_reaction_leak_allows_legitimate_questions():
    rxn = _make_reaction("2H2 + O2 → 2H2O", "H2", "O2", 2, 1, 3.0, 2.0, "Reaction A")
    prompt = (
        "In Reaction A, consider 2H2 + O2 → 2H2O with 3 mol of H2 and 2 mol of O2. "
        "Which reactant is limiting and which reactant is in excess?"
    )
    assert _reaction_leak(prompt, rxn) is False


# --- P1-2: Physics word-form unit contradiction detection ---


@pytest.mark.parametrize(
    "body",
    [
        "Current is 3 A. It is also 5 amps.",
        "Current is 3 A. Also 5 amperes flows.",
        "Current is 3 amps and 5 A.",
    ],
)
def test_p1_2_ohm_verify_catches_word_form_competing_values(body):
    scen = _make_circuit(12, 4, "current", "Circuit A")
    res = _ohm_verify(scen, _obs("3 A"), body)
    assert res.override == "contradictory"


def test_p1_2_ohm_verify_catches_voltage_word_form_competing_values():
    scen = _make_circuit(10, 5, "voltage", "Circuit J")
    res = _ohm_verify(scen, _obs("10 V"), "Voltage is 10 V. It is also 20 volts.")
    assert res.override == "contradictory"


# --- P2-1: Physics negation, hypothetical, and self-correction ---


@pytest.mark.parametrize(
    "body",
    [
        "Current is 3 A, not 5 A.",
        "First I got 48 A. Actually I = V/R = 3 A.",
        "Current is 3 A. If voltage were 20 V, current would be 5 A.",
        "Pehle 48 A laga. Balki I = V/R = 3 A hai.",
        "धारा 3 A है, 5 A नहीं।",
    ],
)
def test_p2_1_ohm_verify_respects_negation_correction_and_hypothetical(body):
    scen = _make_circuit(12, 4, "current", "Circuit A")
    res = _ohm_verify(scen, _obs("3 A"), body)
    assert res.override is None
    assert res.correct is True


# --- P2-2: Chemistry explanatory mass/volume notes vs prediction claims ---


@pytest.mark.parametrize(
    "body",
    [
        "O2 is limiting. I know 16 g is not used without molar mass.",
        "O2 is limiting because its ratio is smaller. 16 g cannot be compared directly as moles.",
        "O2 सीमांत है। मोलर द्रव्यमान के बिना 16 g की तुलना नहीं हो सकती।",
    ],
)
def test_p2_2_reaction_verify_allows_explanatory_mass_notes(body):
    rxn = _make_reaction("2H2 + O2 → 2H2O", "H2", "O2", 2, 1, 5.0, 2.0, "Reaction B")
    res = _reaction_verify(rxn, _obs("O2"), body)
    assert res.override is None
    assert res.correct is True


def test_p2_2_reaction_verify_rejects_mass_unit_in_prediction_claim():
    rxn = _make_reaction("2H2 + O2 → 2H2O", "H2", "O2", 2, 1, 5.0, 2.0, "Reaction B")
    res = _reaction_verify(rxn, _obs("O2 16 g", "O2 16 g"), "O2 16 g is limiting.")
    assert res.override == "contradictory"
    assert res.correct is False


# --- P2-3: Physics constant-temperature assumption required ---


def test_p2_3_ohm_associations_require_constant_temperature():
    scen = _make_circuit(12, 4, "current", "Circuit A")
    missing = "In Circuit A, a 12 V source is connected across a 4 Ω resistor. What is the current?"
    assert _ohm_associations_ok(missing, scen) is False

    valid_en = "In Circuit A, a 12 V source is connected across a 4 Ω resistor at constant temperature."
    assert _ohm_associations_ok(valid_en, scen) is True

    valid_hi = "Circuit A में स्थिर तापमान पर 12 V स्रोत 4 Ω प्रतिरोधक से जुड़ा है।"
    assert _ohm_associations_ok(valid_hi, scen) is True

    pair = build_ohms_law_adapter().build_predefined_pair().model_copy(update={"application": missing})
    with pytest.raises(Problem):
        from app.ohms_law import _ohm_validated_application
        _ohm_validated_application(pair)


# --- P2-4: Physics exact SI-prefix conversion ---


@pytest.mark.parametrize(
    "raw,expected",
    [
        ("4 kΩ", (Fraction(4000, 1), "Ω")),
        ("2.5 kΩ", (Fraction(2500, 1), "Ω")),
        ("500 mA", (Fraction(1, 2), "A")),
        ("3000 mA", (Fraction(3, 1), "A")),
        ("12000 mV", (Fraction(12, 1), "V")),
        ("250 μA", (Fraction(1, 4000), "A")),
        ("4 ohms", (Fraction(4, 1), "Ω")),
        ("3 amps", (Fraction(3, 1), "A")),
    ],
)
def test_p2_4_exact_si_prefix_conversion(raw, expected):
    assert _parse_ohm_value(raw) == expected


def test_p2_4_si_prefix_accepted_when_equivalent_and_rejected_when_wrong():
    scen = _make_circuit(12, 4, "current", "Circuit A")  # expected 3 A
    assert _ohm_verify(scen, _obs("3000 mA"), "Current is 3000 mA.").correct is True
    assert _ohm_verify(scen, _obs("500 mA"), "Current is 500 mA.").correct is False


@pytest.mark.parametrize("raw,value", [
    (".3 A", Fraction(3, 10)), ("1e3 A", 1000), ("+३E-3 kA", 3),
    ("3 MA", 3000000), ("3 mA", Fraction(3, 1000)), ("3 UA", None),
    ("3 KA", None), ("3 A2", None), ("1.2.3 A", None), ("x3 A", None),
    ("9" * 500 + " A", None), ("1e99999 A", None), ("1/3 A", None),
])
def test_complete_quantity(raw, value):
    assert _parse_ohm_value(raw) == (value, "A" if value is not None else None)


@pytest.mark.parametrize("body", [
    "3 A. Actually 5 A", "3 A. असल में 5 A", "3 A nahi, balki 5 A",
    "3 A and 5.3 A", "3 A. Correction: 3 V", "3 A. Actually not 3 A",
    "3 A, not 3 A", "3 A?", "3 A or 4 A", "3 A. Instead 1e3 A", "not 3 A", "3 A. Actually .3 A",
])
def test_stale_or_conflicting_claim(body):
    s = _make_circuit(12, 4, "current", "Circuit A")
    assert _ohm_verify(s, _obs("3 A"), body).override in {"ambiguous", "contradictory"}
    assert _ohm_offline_transfer(s, body)[0] != "correct"


@pytest.mark.parametrize("body", ["Not sure. 3 A", "3 A and not 5 A", "3 A and 3.0 A", "3000 mA = 3 A", "4 A. Actually 3e0 A"])
def test_equivalent_active_claims(body):
    s = _make_circuit(12, 4, "current", "Circuit A")
    assert _ohm_verify(s, _obs("3 A"), body).correct is True
    assert _ohm_offline_transfer(s, body)[0] == "correct"


@pytest.mark.parametrize("text,leak", [
    ("The current is 3 amperes.", True), ("धारा ३००० mA है।", True),
    ("Current 3e0 amps hai.", True), ("Current is not 3 amps.", False),
    ("Is the current 3 A?", False), ("3 A नहीं है।", False),
])
def test_physics_disclosures(text, leak):
    assert _ohm_leak(text, _make_circuit(12, 4, "current", "Circuit A")) is leak


@pytest.mark.parametrize("text,leak", [
    ("O2 is the excess reactant", True), ("O2 बच जाता है", True),
    ("H2 limiting reactant hai", True), ("O2 remains in excess.", True),
    ("O2 is present in excess.", True), ("सीमांत अभिकारक H2 है।", True),
    ("H2 is not limiting.", False), ("क्या O2 अतिरिक्त है?", False),
    ("Is H2 the limiting reactant?", False), ("O2 excess mein nahi hai.", False),
])
def test_reaction_claims(text, leak):
    assert _reaction_leak(text, _make_reaction("2H2 + O2 → 2H2O", "H2", "O2", 2, 1, 3, 2, "Reaction A")) is leak


@pytest.mark.parametrize("text,leak", [
    ("It is a tie", True), ("Dono poori tarah khatam hote hain", True),
    ("दोनों पूरी तरह खत्म होते हैं।", True), ("Neither is limiting.", True),
    ("(या यह  सटीक बराबर अनुपात है)", False), ("क्या यह बराबर अनुपात है?", False),
    ("Is it an exact tie?", False), ("It is not a tie.", False),
])
def test_tie_claims(text, leak):
    assert _reaction_leak(text, _make_reaction("2H2 + O2 → 2H2O", "H2", "O2", 2, 1, 4, 2, "Reaction C")) is leak


@pytest.mark.parametrize("condition", [
    "not at constant temperature", "अस्थिर तापमान", "स्थिर तापमान नहीं है",
    "constant temperature but temperature rises", "constant temperature nahi hai", "constant temperature. Temperature varies.",
])
def test_temperature_contradiction(condition):
    s = _make_circuit(12, 4, "current", "Circuit A")
    assert not _ohm_associations_ok(f"Circuit A: 12 V, 4 Ω, {condition}.", s)


@pytest.mark.parametrize("language", ["hi", "hinglish"])
@pytest.mark.parametrize("build,pool,make,prompt", [
    (build_ohms_law_adapter, _CIRCUIT_POOL, _make_circuit, _ohm_canonical_prompt),
    (build_limiting_reactant_adapter, _REACTION_POOL, _make_reaction, _reaction_canonical_prompt),
])
def test_candidate_templates_preserve_scenarios_and_review(monkeypatch, language, build, pool, make, prompt):
    class Reviewer:
        def ask(self, task, data, schema):
            assert schema is Review
            return Review(grounded=True, independent=True, safe=True)

    adapter = build()
    monkeypatch.setitem(adapters.ADAPTERS, adapter.concept_id, adapter)
    base = adapter.build_predefined_pair()
    for args in pool:
        scenario = make(*args)
        pair = base.model_copy(update={"scenario": scenario, "application": prompt(scenario)})
        translated = localize(pair, language, Reviewer())
        assert translated.application == localize(pair, language).application
        assert translated.scenario == scenario
        assert translated.terminology == pair.terminology
        assert adapter.associations_ok(translated.application, scenario)
        assert not adapter.leaks_prediction(translated.application, scenario)
