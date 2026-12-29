"""Focused Phase 5D.2A tests for the inactive Chemistry Limiting Reactant adapter."""
from __future__ import annotations

from fractions import Fraction
import pytest

from app import adapters
from app.content import CANDIDATE_DEMOS, DEMOS
from app.diagrams import StoichiometryDiagram, draw
from app.limiting_reactant import (
    _REACTION_POOL,
    _make_reaction,
    _reaction_canonical_expected,
    _reaction_canonical_prompt,
    _reaction_fp,
    _reaction_leak,
    _reaction_offline_transfer,
    _reaction_sample_scenario,
    _reaction_scientific_key,
    _reaction_validated_application,
    _reaction_verify,
    build_limiting_reactant_adapter,
    is_balanced_equation,
)
from app.materials import Problem
from app.questions import Reaction, scenario_fingerprint
from app.semantic import Semantics


@pytest.fixture()
def chem_adapter():
    adapter = build_limiting_reactant_adapter()
    adapters.register_adapter(adapter)
    try:
        yield adapter
    finally:
        adapters.ADAPTERS.pop("limiting_reactant", None)


def _obs(prediction: str, span: str | None = None) -> Semantics:
    return Semantics(
        source_key="S1",
        relevant=True,
        supports_rule=True,
        student_answer_span=span if span is not None else prediction,
        prediction=prediction,
        prediction_correct=True,
        reasoning_present=True,
        reasoning_quote="moles / coefficient",
        reasoning="correct",
        misconception=None,
        contradictory=False,
        unsupported_guess=False,
    )


def test_chemistry_remains_inactive_by_default():
    assert "limiting_reactant" not in adapters.ADAPTERS
    assert "limiting_reactant" not in adapters.list_active_concepts()
    assert "limiting_reactant" not in DEMOS
    assert "limiting_reactant" in CANDIDATE_DEMOS
    assert adapters.PLANNED_CONCEPTS["limiting_reactant"].status == "planned"


def test_contract_registration_and_predefined_pair(chem_adapter):
    assert chem_adapter.subject == "chemistry"
    assert chem_adapter.diagram_kind == "stoichiometry"
    pair = chem_adapter.build_predefined_pair()
    assert isinstance(pair.scenario, Reaction)
    assert adapters.adapter_for_scenario(pair.scenario) is chem_adapter
    assert pair.scenario.prediction() == "H2"
    expected = _reaction_canonical_expected(pair.scenario)
    assert expected is not None and "H2 is the limiting reactant" in expected


@pytest.mark.parametrize(
    "eq,balanced",
    [
        ("2H2 + O2 → 2H2O", True),
        ("N2 + 3H2 -> 2NH3", True),
        ("CH4 + 2O2 → CO2 + 2H2O", True),
        ("4Fe + 3O2 → 2Fe2O3", True),
        ("Ca(OH)2 + 2HCl → CaCl2 + 2H2O", True),
        ("H2 + O2 -> H2O", False),
        ("N2 + H2 -> NH3", False),
        ("Fe + O2 -> Fe2O3", False),
        ("2H2 + O2", False),
        ("Ca(OH2 -> CaO", False),
    ],
)
def test_equation_balance_validator(eq, balanced):
    assert is_balanced_equation(eq) is balanced


@pytest.mark.parametrize("row", _REACTION_POOL)
def test_all_16_pool_reactions_exact_ratios(row):
    rxn = _make_reaction(*row)
    assert is_balanced_equation(rxn.equation)
    ra = Fraction(str(rxn.moles_a)) / Fraction(rxn.coeff_a)
    rb = Fraction(str(rxn.moles_b)) / Fraction(rxn.coeff_b)
    expected = "tie" if ra == rb else (rxn.reactant_a if ra < rb else rxn.reactant_b)
    assert rxn.prediction() == expected
    prompt = _reaction_canonical_prompt(rxn)
    assert _reaction_leak(prompt, rxn) is False
    key = _reaction_canonical_expected(rxn)
    assert key is not None


def test_invalid_units_zero_moles_and_unbalanced_rejected(chem_adapter):
    with pytest.raises(Exception):
        _make_reaction("2H2 + O2 → 2H2O", "H2", "O2", 2, 1, 0.0, 2.0, "Bad")
    with pytest.raises(Exception):
        _make_reaction("2H2 + O2 → 2H2O", "H2", "O2", 2, 1, -1.0, 2.0, "Bad")

    dup = _make_reaction("2H2 + O2 → 2H2O", "H2", "H2", 2, 1, 2.0, 2.0, "Dup")
    assert dup.prediction() is None

    unbalanced_flag = Reaction(
        equation="2H2 + O2 → 2H2O",
        reactant_a="H2",
        reactant_b="O2",
        coeff_a=2,
        coeff_b=1,
        moles_a=3.0,
        moles_b=2.0,
        balanced=False,
    )
    assert unbalanced_flag.prediction() is None

    pair = chem_adapter.build_predefined_pair()
    assert _reaction_validated_application(pair) == _reaction_canonical_prompt(pair.scenario)

    # Unbalanced equation in scenario rejected
    bad_eq = pair.model_copy(update={"scenario": pair.scenario.model_copy(update={"equation": "H2 + O2 -> H2O"})})
    with pytest.raises(Problem):
        _reaction_validated_application(bad_eq)

    # Mass unit (grams) rejected in prompt
    bad_unit = pair.model_copy(
        update={"application": "In 2H2 + O2 → 2H2O, you have 3 g of H2 and 2 mol of O2."}
    )
    with pytest.raises(Problem):
        _reaction_validated_application(bad_unit)

    # Swapped species-to-mole binding rejected
    swapped = pair.model_copy(
        update={"application": "In Reaction A, 2H2 + O2 → 2H2O. You start with 2 mol of H2 and 3 mol of O2."}
    )
    with pytest.raises(Problem):
        _reaction_validated_application(swapped)

    # Answer leakage rejected
    leaked = pair.model_copy(
        update={"application": pair.application + " H2 is the limiting reactant."}
    )
    assert _reaction_leak(leaked.application, pair.scenario) is True
    with pytest.raises(Problem):
        _reaction_validated_application(leaked)


def test_contradictions_ties_negation_correction_and_aliases(chem_adapter):
    rxn = _make_reaction(*_REACTION_POOL[0])  # H2 limiting (3/2=1.5 < 2/1=2)
    tie_rxn = _make_reaction(*_REACTION_POOL[2])  # 2H2 + O2 -> 2H2O, 4 mol & 2 mol (tie)

    assert _reaction_verify(rxn, _obs("H2"), "H2 is limiting because 3/2 < 2/1.").correct is True
    assert _reaction_verify(rxn, _obs("O2"), "O2 is limiting.").correct is False
    assert _reaction_verify(tie_rxn, _obs("exact tie"), "Both ratios are equal, exact tie.").correct is True

    # Competing limiting claims across EN/HI/Hinglish
    comp_en = _reaction_verify(rxn, _obs("H2"), "H2 is limiting. Also O2 is limiting.")
    assert comp_en.override == "contradictory" and comp_en.reason == "COMPETING_CLAIMS"
    comp_hi = _reaction_verify(rxn, _obs("H2"), "H2 सीमांत है। O2 सीमांत है।")
    assert comp_hi.override == "contradictory"

    # Wrong unit (grams)
    grams = _reaction_verify(rxn, _obs("H2"), "H2 has 6 g so H2 is limiting.")
    assert grams.override == "contradictory" and grams.correct is False

    # Negation, explicit correction, and hypothetical preserved
    assert _reaction_verify(rxn, _obs("H2"), "H2 is limiting. O2 is not limiting.").override is None
    assert _reaction_verify(rxn, _obs("H2"), "First I thought O2 is limiting. Actually, H2 is limiting.").override is None
    assert _reaction_verify(rxn, _obs("H2"), "H2 is limiting. If O2 had 1 mol, O2 is limiting.").override is None

    # Canonical misconception aliases
    assert adapters.canonicalize_misconception("limiting_reactant", "smaller_amount_only") == "smaller_moles_only"
    assert adapters.canonicalize_misconception("limiting_reactant", "ignored_coefficient") == "smaller_moles_only"
    assert adapters.canonicalize_misconception("limiting_reactant", "mass_not_moles") == "smaller_moles_only"

    # Offline transfer verdicts
    assert _reaction_offline_transfer(rxn, "H2") == ("correct", None)
    assert _reaction_offline_transfer(rxn, "O2") == ("incorrect", "smaller_moles_only")
    assert _reaction_offline_transfer(tie_rxn, "exact tie") == ("correct", None)


def test_scientific_fingerprint_equivalence_and_exhaustion(chem_adapter):
    base = _make_reaction("2H2 + O2 → 2H2O", "H2", "O2", 2, 1, 3.0, 2.0, "Reaction A")
    renamed = _make_reaction("2X + Y → 2Z", "X", "Y", 2, 1, 3.0, 2.0, "Reaction Z")
    reordered = _make_reaction("O2 + 2H2 → 2H2O", "O2", "H2", 1, 2, 2.0, 3.0, "Reaction W")
    rescaled = _make_reaction("4H2 + 2O2 → 4H2O", "H2", "O2", 4, 2, 3.0, 2.0, "Reaction Q")
    different = _make_reaction("2H2 + O2 → 2H2O", "H2", "O2", 2, 1, 5.0, 2.0, "Reaction B")

    assert _reaction_scientific_key(base) == _reaction_scientific_key(renamed)
    assert _reaction_scientific_key(base) == _reaction_scientific_key(reordered)
    assert _reaction_scientific_key(base) == _reaction_scientific_key(rescaled)
    assert _reaction_scientific_key(base) != _reaction_scientific_key(different)
    assert _reaction_fp(base) == _reaction_fp(rescaled)
    assert scenario_fingerprint(base) == scenario_fingerprint(reordered)

    # All 16 pool reactions have unique scientific fingerprints
    fps = {_reaction_fp(_make_reaction(*row)) for row in _REACTION_POOL}
    assert len(fps) == 16
    with pytest.raises(Problem) as exc_info:
        _reaction_sample_scenario(fps)
    assert exc_info.value.code == "scenario_exhausted"


@pytest.mark.parametrize("language", ["en", "hi", "hinglish"])
def test_multilingual_teaching_diagrams_transfer_and_persistence(chem_adapter, language):
    pair = chem_adapter.build_predefined_pair()
    assert chem_adapter.localized_application(language)
    assert chem_adapter.term_lesson_text(language)
    assert chem_adapter.rule_summary(language)
    assert chem_adapter.reflection_prompt(language, pair.scenario)
    assert chem_adapter.extension_exercise(language, pair.scenario)
    assert set(chem_adapter.focus_prompts(language, pair.scenario)) == {
        "smaller_moles_only",
        "larger_amount_excess_only",
    }

    # Diagram hides limiting reactant with '?'
    spec = chem_adapter.build_diagram(pair.scenario)
    assert isinstance(spec, StoichiometryDiagram)
    svg = draw(spec, language)["svg"]
    assert svg.startswith("<svg") and "?" in svg

    # All 3 PersonaClass formats render non-empty grounded blocks
    for mode in ("story", "visual", "steps"):
        blocks, meta = chem_adapter.build_lesson_blocks(mode, language, "In a lab", pair.scenario)
        assert len(blocks) >= 2
        if mode == "visual":
            assert meta.get("diagram") is True

    # Independent transfer pair
    transfer = chem_adapter.build_transfer_pair(pair, language)
    assert _reaction_scientific_key(transfer.scenario) != _reaction_scientific_key(pair.scenario)
    assert transfer.excerpt_id == pair.excerpt_id
    assert transfer.quote == pair.quote
    assert transfer.scenario.prediction() is not None

    # JSON persistence round-trip
    reloaded = type(pair).model_validate_json(pair.model_dump_json())
    assert reloaded.scenario == pair.scenario
    assert reloaded.scenario.prediction() == pair.scenario.prediction()
