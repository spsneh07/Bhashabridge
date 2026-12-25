"""Phase 5D.3E Chemistry final validation regressions (D-01, D-02, D-03, D-04)."""
from __future__ import annotations

import pytest

from app.limiting_reactant import (
    _REACTION_POOL,
    _make_reaction,
    _reaction_associations_ok,
    _reaction_canonical_prompt,
    _reaction_leak,
    _reaction_localized_application,
    _reaction_verify,
)
from app.semantic import Semantics


def _obs(pred: str, span: str | None = None) -> Semantics:
    return Semantics(
        source_key="S1",
        relevant=True,
        supports_rule=True,
        student_answer_span=span if span is not None else pred,
        prediction=pred,
        prediction_correct=True,
        reasoning_present=True,
        reasoning_quote="ratio",
        reasoning="correct",
        misconception=None,
        contradictory=False,
        unsupported_guess=False,
    )


_R_H2 = _make_reaction("2H2 + O2 → 2H2O", "H2", "O2", 2, 1, 3.0, 2.0, "Reaction A")   # H2 limiting
_R_O2 = _make_reaction("2H2 + O2 → 2H2O", "H2", "O2", 2, 1, 5.0, 2.0, "Reaction B")   # O2 limiting
_R_TIE = _make_reaction("2H2 + O2 → 2H2O", "H2", "O2", 2, 1, 4.0, 2.0, "Reaction C")  # Exact tie


# --- D-01: Sentence-level tie disclosures (EN/HI/Hinglish) ---


@pytest.mark.parametrize(
    "text",
    [
        "Both H2 and O2 are consumed completely. Which is limiting?",
        "दोनों H2 और O2 खत्म हो जाते हैं।",
        "Dono H2 aur O2 khatam ho jaate hain.",
        "Neither H2 nor O2 is limiting.",
        "Neither reactant is limiting.",
        "Both reactants run out together.",
        "Both ratios are equal.",
        "दोनों एक साथ खत्म होंगे।",
        "Dono ek saath khatam honge.",
        "यह सटीक बराबर अनुपात है।",
    ],
)
def test_d01_tie_disclosures_rejected_multilingual(text):
    assert _reaction_leak(text, _R_TIE) is True


@pytest.mark.parametrize(
    "text",
    [
        "Which reactant is limiting (or is it an exact stoichiometric tie)?",
        "कौन-सा अभिकारक सीमांत है (या यह सटीक बराबर अनुपात है), और क्यों?",
        "Kaunsa reactant limiting hai (ya exact tie hai), aur kyun?",
        "Is this an exact tie?",
        "This is not an exact tie.",
    ],
)
def test_d01_legitimate_tie_questions_and_negation_preserved(text):
    assert _reaction_leak(text, _R_TIE) is False


# --- D-04: Direct declarations & relative consumption-order leaks ---


@pytest.mark.parametrize(
    "text",
    [
        "H2 is completely consumed before O2.",
        "The limiting reactant in this reaction is H2.",
        "H2 is used up first.",
        "H2 runs out first.",
        "O2 is in excess.",
        "O2 remains after reaction.",
        "H2 सीमांत अभिकारक है।",
        "O2 अतिरिक्त है।",
        "H2 pehle khatam hoga.",
        "O2 bach jayega.",
    ],
)
def test_d04_direct_and_relative_order_leaks_rejected(text):
    assert _reaction_leak(text, _R_H2) is True


@pytest.mark.parametrize(
    "text",
    [
        "Which reactant is limiting and which is in excess?",
        "H2 is not in excess.",
        "O2 is not the limiting reactant.",
        "In 2H2 + O2 → 2H2O, which reactant runs out first?",
    ],
)
def test_d04_legitimate_questions_and_negation_allowed(text):
    assert _reaction_leak(text, _R_H2) is False


# --- D-02: Active-assertion reconciliation in _reaction_verify() ---


@pytest.mark.parametrize(
    "pred,body",
    [
        ("O2", "O2 is not limiting."),
        ("O2", "O2 सीमांत नहीं है।"),
        ("O2", "Not sure, maybe O2 is limiting."),
        ("O2", "शायद O2 सीमांत है।"),
        ("O2", "First I thought O2 is limiting. Actually H2 is limiting."),
    ],
)
def test_d02_negated_uncertain_or_stale_never_gets_credit(pred, body):
    res = _reaction_verify(_R_O2, _obs(pred), body)
    assert res.correct is not True
    assert res.override in ("ambiguous", "contradictory")


@pytest.mark.parametrize(
    "body",
    [
        "O2 is limiting. Also H2 is limiting.",
        "O2 सीमांत है और H2 पहले खत्म होगा।",
        "O2 limiting hai aur H2 pehle khatam hoga.",
        "O2 is limiting. Also both are consumed in an exact tie.",
    ],
)
def test_d02_competing_first_exhaustion_claims_contradictory(body):
    res = _reaction_verify(_R_O2, _obs("O2"), body)
    assert res.override == "contradictory"
    assert res.correct is not True


@pytest.mark.parametrize(
    "rxn,pred,body",
    [
        (_R_O2, "O2", "First I thought H2 is limiting. Actually O2 is limiting."),
        (_R_O2, "O2", "O2 is limiting, not H2."),
        (_R_O2, "O2", "O2 सीमांत है। H2 सीमांत नहीं है।"),
        (_R_TIE, "both", "Both H2 and O2 run out together."),
        (_R_TIE, "बराबर", "दोनों का अनुपात बराबर है।"),
        (_R_H2, "H2", "H2"),
    ],
)
def test_d02_valid_answers_corrections_and_ties_pass(rxn, pred, body):
    res = _reaction_verify(rxn, _obs(pred), body)
    assert res.override is None
    assert res.correct is True


# --- D-03: Molar-mass units (g/mol, g mol⁻¹) vs standalone mass/volume ---


@pytest.mark.parametrize(
    "body",
    [
        "O2 is limiting. Molar mass of O2 is 32 g/mol.",
        "O2 is limiting. Molar mass is 32 g mol⁻¹.",
        "O2 is limiting. Molar mass is 32 g mol^-1.",
        "O2 is limiting. 16 g cannot be used without molar mass.",
    ],
)
def test_d03_molar_mass_and_explanatory_notes_allowed(body):
    res = _reaction_verify(_R_O2, _obs("O2"), body)
    assert res.override is None
    assert res.correct is True


def test_d03_associations_allow_molar_mass_reject_standalone_mass():
    ok = "In Reaction B, 2H2 + O2 → 2H2O. 5 mol H2 (2 g/mol) and 2 mol O2."
    assert _reaction_associations_ok(ok, _R_O2) is True
    bad = "In Reaction B, 2H2 + O2 → 2H2O. 5 g H2 and 2 mol O2."
    assert _reaction_associations_ok(bad, _R_O2) is False


@pytest.mark.parametrize("body", ["O2 16 g is limiting.", "O2 is limiting because there are 16 grams of O2.", "O2 is limiting because there are 2 L of O2."])
def test_d03_standalone_incompatible_units_rejected(body):
    res = _reaction_verify(_R_O2, _obs("O2"), body)
    assert res.override == "contradictory"
    assert res.correct is False


# --- All 48 localized Chemistry templates ---


@pytest.mark.parametrize("lang", ["en", "hi", "hinglish"])
@pytest.mark.parametrize("row", _REACTION_POOL)
def test_all_48_chemistry_localized_templates_clean(row, lang):
    rxn = _make_reaction(*row)
    text = _reaction_canonical_prompt(rxn) if lang == "en" else _reaction_localized_application(lang, rxn)
    assert _reaction_associations_ok(text, rxn) is True
    assert _reaction_leak(text, rxn) is False
