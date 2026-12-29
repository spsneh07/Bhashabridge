"""Isolated Phase 5D.1A tests for the inactive candidate Ohm's Law adapter."""
from __future__ import annotations

from fractions import Fraction
import pytest

from app import adapters
from app.content import CANDIDATE_DEMOS, DEMOS
from app.diagrams import CircuitDiagram, draw
from app.materials import Problem
from app.ohms_law import (
    _CIRCUIT_POOL,
    _circuit_fp,
    _make_circuit,
    _ohm_canonical_expected,
    _ohm_canonical_prompt,
    _ohm_leak,
    _ohm_offline_transfer,
    _ohm_sample_scenario,
    _ohm_scientific_key,
    _ohm_validated_application,
    _ohm_verify,
    build_ohms_law_adapter,
)
from app.questions import Circuit
from app.semantic import Semantics, observe


@pytest.fixture()
def ohms_adapter():
    adapter = build_ohms_law_adapter()
    adapters.register_adapter(adapter)
    try:
        yield adapter
    finally:
        adapters.ADAPTERS.pop("ohms_law", None)


def _obs(prediction: str, span: str | None = None) -> Semantics:
    return Semantics(
        source_key="S1",
        relevant=True,
        supports_rule=True,
        student_answer_span=span if span is not None else prediction,
        prediction=prediction,
        prediction_correct=True,
        reasoning_present=True,
        reasoning_quote="I = V / R",
        reasoning="correct",
        misconception=None,
        contradictory=False,
        unsupported_guess=False,
    )


def test_ohms_law_remains_inactive_by_default():
    assert "ohms_law" not in adapters.ADAPTERS
    assert "ohms_law" not in adapters.list_active_concepts()
    assert "ohms_law" not in DEMOS
    assert "ohms_law" in CANDIDATE_DEMOS
    assert adapters.PLANNED_CONCEPTS["ohms_law"].status == "planned"


def test_contract_registration_and_predefined_pair(ohms_adapter):
    assert ohms_adapter.subject == "physics"
    assert ohms_adapter.diagram_kind == "circuit"
    pair = ohms_adapter.build_predefined_pair()
    assert isinstance(pair.scenario, Circuit)
    assert adapters.adapter_for_scenario(pair.scenario) is ohms_adapter
    assert pair.scenario.prediction() == "3"
    assert ohms_adapter.canonical_expected_application(pair.scenario) == (
        "At constant temperature, I = V / R = 12 V / 4 Ω = +3 A."
    )


@pytest.mark.parametrize(
    "v,r,unknown,expected",
    [
        (12, 4, "current", "3"),
        (9, 2, "current", "4.5"),
        (-12, 4, "current", "-3"),
        (10, 5, "voltage", "10"),
        (-12, 3, "voltage", "-12"),
        (16, 4, "resistance", "16" if False else "4"),
    ],
)
def test_deterministic_solver_all_unknowns_and_signs(v, r, unknown, expected):
    scen = _make_circuit(v, r, unknown, "Circuit T")
    assert scen.prediction() == expected
    key = _ohm_canonical_expected(scen)
    assert key is not None and expected in key


def test_invalid_or_non_ohmic_scenarios_rejected():
    with pytest.raises(Exception):
        Circuit(voltage_v=12, current_a=3.0, resistance_ohm=0, unknown="current")
    with pytest.raises(Exception):
        Circuit(voltage_v=12, current_a=3.0, resistance_ohm=-4, unknown="current")
    non_ohmic = Circuit(
        voltage_v=12, current_a=3.0, resistance_ohm=4, unknown="current", constant_temperature=False
    )
    assert non_ohmic.prediction() is None
    mismatched = Circuit(voltage_v=12, current_a=5.0, resistance_ohm=4, unknown="current")
    assert mismatched.prediction() is None
    indeterminate = Circuit(voltage_v=0, current_a=0.0, resistance_ohm=4, unknown="resistance")
    assert indeterminate.prediction() is None


def test_prompt_validation_rejects_mismatch_leak_and_bad_units(ohms_adapter):
    pair = ohms_adapter.build_predefined_pair()
    assert _ohm_validated_application(pair) == _ohm_canonical_prompt(pair.scenario)

    # Leaked answer inside prompt
    leaked = pair.model_copy(
        update={"application": pair.application + " The answer is 3 A."}
    )
    assert _ohm_leak(leaked.application, pair.scenario) is True
    with pytest.raises(Problem):
        _ohm_validated_application(leaked)

    # Missing circuit label / wrong unit
    bad_prompt = pair.model_copy(update={"application": "A 12 A source drives a 4 V resistor."})
    with pytest.raises(Problem):
        _ohm_validated_application(bad_prompt)

    # Wrong raw expected unit or sign
    bad_key_unit = pair.model_copy(update={"expected_application": "I = 3 W."})
    with pytest.raises(Problem):
        _ohm_validated_application(bad_key_unit)
    bad_key_sign = pair.model_copy(update={"expected_application": "I = -3 A."})
    with pytest.raises(Problem):
        _ohm_validated_application(bad_key_sign)


def test_contradiction_wrong_units_polarity_and_aliases(ohms_adapter):
    scen = _make_circuit(12, 4, "current", "Circuit A")
    # Valid signed answer
    ok = _ohm_verify(scen, _obs("+3 A"), "At constant temperature I = V/R = +3 A.")
    assert ok.override is None and ok.correct is True

    # Competing current values
    competing = _ohm_verify(scen, _obs("3 A"), "Current is 3 A. It is also 5 A.")
    assert competing.override == "contradictory"

    # Wrong unit (watts)
    watts = _ohm_verify(scen, _obs("3 W"), "I = 3 W.")
    assert watts.override == "contradictory" and watts.correct is False

    # Wrong sign (opposite polarity)
    neg = _ohm_verify(scen, _obs("-3 A"), "Current is -3 A.")
    assert neg.correct is False

    # Ambiguous uncertainty
    amb = _ohm_verify(scen, _obs("3 A", "3 A or 4 A"), "Maybe 3 A or 4 A.")
    assert amb.override == "ambiguous"

    # Canonical misconception aliases
    assert adapters.canonicalize_misconception("ohms_law", "multiply_voltage_resistance") == "multiplied_vr"
    assert adapters.canonicalize_misconception("ohms_law", "reversed_ohms_ratio") == "inverted_ratio"

    # Offline transfer verdicts
    assert _ohm_offline_transfer(scen, "3 A") == ("correct", None)
    assert _ohm_offline_transfer(scen, "48 A") == ("incorrect", "multiplied_vr")


def test_scientific_transfer_equivalence_and_exhaustion():
    a = _make_circuit(12, 4, "current", "Circuit A")
    renamed = _make_circuit(12, 4, "current", "Circuit Z")
    assert _ohm_scientific_key(a) == _ohm_scientific_key(renamed)
    assert _circuit_fp(a) == _circuit_fp(renamed)

    fps = {_circuit_fp(_make_circuit(v, r, u, lbl)) for v, r, u, lbl in _CIRCUIT_POOL}
    assert len(fps) == 16
    with pytest.raises(Problem) as exc_info:
        _ohm_sample_scenario(fps)
    assert exc_info.value.code == "scenario_exhausted"


@pytest.mark.parametrize("language", ["en", "hi", "hinglish"])
def test_all_language_teaching_diagrams_and_transfer(ohms_adapter, language):
    pair = ohms_adapter.build_predefined_pair()
    assert ohms_adapter.localized_application(language)
    assert ohms_adapter.term_lesson_text(language)
    assert ohms_adapter.rule_summary(language)
    assert ohms_adapter.reflection_prompt(language, pair.scenario)
    assert ohms_adapter.extension_exercise(language, pair.scenario)
    assert set(ohms_adapter.focus_prompts(language, pair.scenario)) == {"multiplied_vr", "inverted_ratio"}

    # Diagram shows '?' for the requested unknown (never leaks answer)
    spec = ohms_adapter.build_diagram(pair.scenario)
    assert isinstance(spec, CircuitDiagram)
    rendered = draw(spec, language)
    assert rendered["svg"].startswith("<svg")
    assert "I = ?" in rendered["svg"]

    # All 3 PersonaClass modes produce non-empty grounded blocks
    for mode in ("story", "visual", "steps"):
        blocks, meta = ohms_adapter.build_lesson_blocks(mode, language, "In a lab", pair.scenario)
        assert len(blocks) >= 2
        if mode == "visual":
            assert meta.get("diagram") is True

    # Independent transfer pair
    transfer = ohms_adapter.build_transfer_pair(pair, language)
    assert _ohm_scientific_key(transfer.scenario) != _ohm_scientific_key(pair.scenario)
    assert transfer.excerpt_id == pair.excerpt_id
    assert transfer.quote == pair.quote
    assert transfer.scenario.prediction() is not None


@pytest.mark.parametrize("prediction", ["+10 V", "10 V", "+10", "10.0"])
@pytest.mark.parametrize("text,span,method", [
    ("At constant temperature, Ohm's law gives V = I × R = 2 × 5 = +10 V.", "+10 V", "V = I × R"),
    ("At constant temperature, voltage and current are directly proportional; "
     "using the stated reference polarity/direction as positive, Ohm's law gives "
     "V = I × R = 2 A × 5 Ω = +10 V.", "+10 V", "V = I × R"),
    ("ओम के नियम से V = I × R = +१० V है।", "+१० V", "V = I × R"),
    ("Ohm's law se V = I × R = +10 V hai.", "+10 V", "V = I × R"),
])
def test_voltage_extraction(ohms_adapter, prediction, text, span, method):
    scenario = _make_circuit(10, 5, "voltage", "Circuit J")
    pair = ohms_adapter.build_predefined_pair().model_copy(update={"scenario": scenario})

    class AI:
        def ask(self, task, data, schema):
            assert "signed numerical result with its physical" in task
            return _obs(prediction, span).model_copy(update={"reasoning_quote": method})

    evidence = observe(pair, text, None, AI(), True)
    assert evidence.status == "correct" and evidence.quote == span


@pytest.mark.parametrize("prediction,span,text,reason", [
    ("10", "10", "V = 10", "MISSING_UNIT"),
    ("10 V", "10", "V = 10", "NO_ACTIVE_QUANTITY"),
    ("10", "10 A", "10 A", "UNIT_CONFLICT"),
    ("10", "10 V", "10 V^2", "UNIT_CONFLICT"),
    ("10", "10 mV", "10 mV", "SPAN_CONFLICT"),
    ("10", "-10 V", "-10 V", "SIGN_CONFLICT"),
    ("10", "10 V", "-10 V", "COMPETING_CLAIMS"),
    ("10", "10 V", "10 V and 20 V", "COMPETING_CLAIMS"),
    ("10", "10 V", "not 10 V", "NO_ACTIVE_QUANTITY"),
    ("10", "10 V", "10 V or 20 V", "NO_ACTIVE_QUANTITY"),
    ("10 junk", "10 V", "10 V", "PREDICTION_PARSE"),
])
def test_voltage_normalization_rejects_unsafe_evidence(prediction, span, text, reason):
    result = _ohm_verify(_make_circuit(10, 5, "voltage", "Circuit J"), _obs(prediction, span), text)
    assert result.override in {"ambiguous", "contradictory"}
    assert result.reason == reason
