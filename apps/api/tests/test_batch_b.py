"""Batch B regressions: BUG-018, BUG-023, BUG-024, BUG-025, BUG-027."""
from __future__ import annotations

import pytest

from app.adapters import _osmosis_verify
from app.languages import Translation, _restore_math, localize
from app.materials import Problem
from app.questions import Gradient, Review, predefined
from app.semantic import Semantics, observe


def _gradient_pair(low="Beaker P", high="Beaker Q", c_low=2, c_high=9):
    base = predefined("osmosis")
    scen = Gradient(
        concentrations={low: c_low, high: c_high},
        water_passes=True,
        solute_passes=False,
        equal_pressure=True,
    )
    return base.model_copy(
        update={
            "scenario": scen,
            "application": (
                f"Given {low} ({c_low}% sugar) and {high} ({c_high}% sugar) "
                "at equal pressure, only water passes. Which way is net water flow and why?"
            ),
            "expected_application": f"Net water movement is from {low} to {high}.",
        }
    )


def _osm_obs(prediction="Beaker Q", span="Beaker Q", reasoning_quote="higher sugar"):
    return Semantics(
        source_key="S1",
        relevant=True,
        supports_rule=True,
        student_answer_span=span,
        prediction=prediction,
        prediction_correct=True,
        reasoning_present=True,
        reasoning_quote=reasoning_quote,
        reasoning="correct",
        misconception=None,
        contradictory=False,
        unsupported_guess=False,
    )


# --- BUG-023: competing net-flow destinations ---


def test_bug023_rejects_audit_counterexample_competing_destination():
    pair = _gradient_pair()
    text = (
        "Water flows towards Beaker Q because of higher sugar. "
        "It also flows net towards Beaker P."
    )
    res = _osmosis_verify(pair.scenario, _osm_obs(), text)
    assert res.override == "contradictory"


@pytest.mark.parametrize(
    "text",
    [
        "पानी Beaker Q की ओर जाएगा। साथ ही पानी Beaker P की ओर भी बहेगा।",
        "Water Beaker Q ki taraf jaega. Phir bhi paani Beaker P ki taraf flow karega.",
        "Net flow is Beaker Q to Beaker P at equal pressure.",
        "Water moves into Beaker Q. In addition water moves into Beaker P.",
    ],
)
def test_bug023_rejects_multilingual_competing_destinations(text):
    pair = _gradient_pair()
    res = _osmosis_verify(pair.scenario, _osm_obs(), text)
    assert res.override == "contradictory"


@pytest.mark.parametrize(
    "text,expected_override,expected_correct",
    [
        ("Water flows towards Beaker Q because of higher sugar. It does not flow towards Beaker P.", "ambiguous", None),
        ("Initially I thought water flows towards Beaker P. Actually, water flows towards Beaker Q.", None, True),
        ("Water flows towards Beaker Q. If Beaker P had higher sugar, water would flow towards Beaker P.", None, True),
        ("पानी Beaker P (2%) से Beaker Q (9%) की ओर जाएगा क्योंकि अधिक चीनी उधर है।", None, True),
    ],
)
def test_bug023_preserves_negation_correction_hypothetical_and_valid_answers(text, expected_override, expected_correct):
    pair = _gradient_pair()
    res = _osmosis_verify(pair.scenario, _osm_obs(), text)
    assert res.override == expected_override
    assert res.correct is expected_correct


# --- BUG-024: unchanged English and insufficient Hindi ---


class _ScriptedTranslator:
    def __init__(self, text_or_fn):
        self.text_or_fn = text_or_fn
        self.tasks: list[tuple[str, str]] = []

    def ask(self, task, data, schema):
        self.tasks.append((schema.__name__, task))
        if schema is Translation:
            out = self.text_or_fn(data["application"]) if callable(self.text_or_fn) else self.text_or_fn
            return Translation(question=out)
        if schema is Review:
            return Review(grounded=True, independent=True, safe=True)
        raise AssertionError(f"Unexpected schema {schema}")


def test_bug024_rejects_unchanged_english_echo_for_hindi():
    pair = _gradient_pair()
    echo = _ScriptedTranslator(pair.application)
    with pytest.raises(Problem):
        localize(pair, "hi", echo)


def test_bug024_rejects_insufficient_hindi_outside_protected_entities():
    pair = _gradient_pair()
    mostly_en = _ScriptedTranslator(
        "Given Beaker P (2% sugar) and Beaker Q (9% sugar) at equal pressure, only water passes. किधर?"
    )
    with pytest.raises(Problem):
        localize(pair, "hi", mostly_en)


def test_bug024_accepts_meaningful_hindi_with_protected_entities():
    pair = _gradient_pair()
    tr = _ScriptedTranslator(
        lambda s: s.replace(
            "Which way is net water flow and why?",
            "शुद्ध पानी किस दिशा में जाएगा और क्यों?",
        ).replace(
            "Given", "दिया गया है"
        ).replace(
            "sugar", "चीनी"
        ).replace(
            "and", "और"
        ).replace(
            "at equal pressure, only water passes.", "में समान दबाव पर केवल पानी जा सकता है।"
        )
    )
    out = localize(pair, "hi", tr)
    assert "शुद्ध पानी" in out.application


def test_bug024_rejects_unchanged_english_echo_for_hinglish():
    pair = predefined("derivative")
    echo = _ScriptedTranslator(pair.application)
    with pytest.raises(Problem):
        localize(pair, "hinglish", echo)


# --- BUG-018: Hinglish foreign-language drift review & script guard ---


def test_bug018_hinglish_review_checks_foreign_drift_and_rejects_foreign_script():
    pair = predefined("derivative")
    tr = _ScriptedTranslator(lambda s: s + " Iska velocity aur kyun batao.")
    out = localize(pair, "hinglish", tr)
    assert "kya" in out.application or "batao" in out.application
    review_task = next(t for name, t in tr.tasks if name == "Review")
    assert "boyunca" in review_task or "unrelated language" in review_task.lower()

    # Foreign script (Cyrillic) is deterministically rejected.
    cyrillic = _ScriptedTranslator(lambda s: s + " скорость kya hai?")
    with pytest.raises(Problem):
        localize(pair, "hinglish", cyrillic)


# --- BUG-025: residual placeholder variants ---


@pytest.mark.parametrize(
    "bad_text",
    [
        "Value __MATH_2__ here",
        "Value __MATH_A1__ here",
        "Value __math_b__ here",
        "Value __ENT_0__ here",
        "Value __TOKEN_1__ here",
    ],
)
def test_bug025_restore_math_rejects_all_placeholder_variants(bad_text):
    assert _restore_math(f"__MATH_A__ {bad_text}", {"__MATH_A__": "x=t²"}) is None


def test_bug025_localize_rejects_residual_placeholder_without_allocated_tokens():
    pair = predefined("osmosis")
    tr = _ScriptedTranslator("Beaker P (1%) aur __MATH_2__ mein paani kidhar jaega?")
    with pytest.raises(Problem):
        localize(pair, "hinglish", tr)


# --- BUG-027: canonical misconception ID consistent in stored evidence ---


def test_bug027_canonical_misconception_consistent_across_evidence_and_details():
    pair = predefined("derivative").model_copy(
        update={
            "misconceptions": {
                "confuse_position_with_velocity": "Using position value directly as velocity."
            }
        }
    )

    class _AliasEvalAI:
        model = "fake-eval"

        def ask(self, _task, _data, schema):
            return schema(
                source_key="S1",
                relevant=True,
                supports_rule=True,
                student_answer_span="9 m/s",
                prediction="9 m/s",
                prediction_correct=False,
                reasoning_present=True,
                reasoning_quote="Position hi velocity hai",
                reasoning="wrong",
                misconception="confuse_position_with_velocity",
                contradictory=False,
                unsupported_guess=False,
            )

    ev = observe(
        pair,
        "Position hi velocity hai isliye 3 s par speed 9 m/s hai.",
        None,
        _AliasEvalAI(),
        applied=True,
    )
    assert ev.status == "incorrect"
    assert ev.misconception == "distance_as_speed"
    assert ev.details.misconception == "distance_as_speed"
