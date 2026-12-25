"""BUG-017 regressions: misconception ID canonicalization and safe generic fallbacks."""
from __future__ import annotations

import pytest

from app.adapters import (
    canonicalize_misconception,
    get_adapter,
    misconception_description,
    misconception_in_pair,
)
from app.insights import attempt, insights
from app.learning import check_snapshot as check_view
from app.models import Application, ConceptScore, Evidence, Finding, Observation, Outcome, TermScore, Thresholds
from app.questions import predefined
from app.semantic import Semantics, observe
from app.teaching import lesson
from app.workflow import Session, State


def _make_session(concept: str, language: str, error_id: str | None, pair_misconceptions: dict[str, str] | None = None):
    pair = predefined(concept)
    if pair_misconceptions is not None:
        pair = pair.model_copy(update={"misconceptions": pair_misconceptions})
    app_ev = Application(
        status="incorrect",
        quote="Position hi velocity hai",
        source_id=pair.excerpt_id,
        misconception=error_id,
    )
    term_ev = Observation(status="incorrect", quote="integral", source_id=pair.excerpt_id)
    finding = Finding(
        concept_id=concept,
        concept=ConceptScore(score=0, misconception=error_id),
        terminology=TermScore(score=0),
        outcome=Outcome.POSSIBLE_MIXED_GAP,
        intervention="both",
        clarification=None,
        source_id=pair.excerpt_id,
        policy=Thresholds(),
        provider="test",
    )
    return Session(
        language=language,
        pair=pair,
        state=State.INTERVENTION_READY,
        application="Position hi velocity hai isliye 4 s par speed 25 m/s hai.",
        terminology="integral",
        evidence=Evidence(application=app_ev, terminology=term_ev, source_quote=pair.quote),
        finding=finding,
        live=pair_misconceptions is not None,
        generated=pair_misconceptions is not None,
        seen_signatures=["sig-1"] if pair_misconceptions is not None else [],
    )


class _FakePlanAI:
    model = "fake-plan"

    def ask(self, _task, data, schema):
        return schema(
            source_id=data["source_id"],
            focus=data["focus"],
            setting="lab",
            emphasis="contrast" if data.get("target_error") else "rule",
            supported=True,
        )


def test_canonicalize_verified_alias_and_preserve_canonical_or_unknown():
    assert canonicalize_misconception("derivative", "confuse_position_with_velocity") == "distance_as_speed"
    assert canonicalize_misconception("derivative", "distance_as_speed") == "distance_as_speed"
    assert canonicalize_misconception("derivative", "average") == "average"
    assert canonicalize_misconception("derivative", "brand_new_unknown_id") == "brand_new_unknown_id"
    assert canonicalize_misconception("derivative", None) is None
    assert canonicalize_misconception("osmosis", "confuse_position_with_velocity") == "confuse_position_with_velocity"
    assert canonicalize_misconception("osmosis", "reversed_gradient") == "reversed_gradient"
    assert canonicalize_misconception("unknown_concept", "anything") == "anything"


def test_pair_lookup_helpers_support_aliased_keys():
    pair = predefined("derivative").model_copy(
        update={"misconceptions": {"confuse_position_with_velocity": "Using position directly as velocity"}}
    )
    assert misconception_in_pair(pair, "distance_as_speed") is True
    assert misconception_in_pair(pair, "confuse_position_with_velocity") is True
    assert misconception_in_pair(pair, "nonexistent") is False
    assert misconception_description(pair, "distance_as_speed") == "Using position directly as velocity"
    assert misconception_description(pair, "confuse_position_with_velocity") == "Using position directly as velocity"
    assert misconception_description(pair, "nonexistent") is None


@pytest.mark.parametrize("stored_id", ["confuse_position_with_velocity", "distance_as_speed"])
def test_semantic_observe_canonicalizes_verified_alias_preserving_scores_and_evidence(stored_id):
    pair = predefined("derivative").model_copy(
        update={"misconceptions": {stored_id: "Using position value directly as velocity"}}
    )

    class _FakeAI:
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
        _FakeAI(),
        applied=True,
    )
    assert ev.status == "incorrect"
    assert ev.misconception == "distance_as_speed"
    assert ev.quote == "9 m/s"


@pytest.mark.parametrize("language", ["en", "hi", "hinglish"])
@pytest.mark.parametrize("error_id", ["confuse_position_with_velocity", "distance_as_speed"])
def test_derivative_teaching_handles_alias_and_canonical_across_languages(language, error_id):
    s = _make_session(
        "derivative",
        language,
        error_id,
        pair_misconceptions={"confuse_position_with_velocity": "Using position value directly as velocity"},
    )
    out = lesson(s, "steps", ai=_FakePlanAI())
    assert out["misconception"] == "distance_as_speed"
    expected_focus = get_adapter("derivative").focus_prompts(language, s.pair.scenario)["distance_as_speed"]
    assert out["focus_prompt"] == expected_focus
    assert check_view(s)["diagnosis"]["misconception"] == "Using position value directly as velocity"


@pytest.mark.parametrize("concept", ["osmosis", "derivative"])
@pytest.mark.parametrize("language", ["en", "hi", "hinglish"])
@pytest.mark.parametrize("error_id", ["unlisted_custom_error", None])
def test_teaching_unknown_or_missing_misconception_uses_safe_generic_fallback(concept, language, error_id):
    s = _make_session(
        concept,
        language,
        error_id,
        pair_misconceptions={"unlisted_custom_error": "Custom unmapped error"} if error_id else None,
    )
    out = lesson(s, "steps", ai=_FakePlanAI() if s.live else None)
    assert out["focus_prompt"]
    assert "focus_prompt" in out
    known_prompts = set(get_adapter(concept).focus_prompts(language, s.pair.scenario).values())
    assert out["focus_prompt"] not in known_prompts


def test_insights_reconciles_persisted_alias_with_canonical_transfer():
    base = _make_session(
        "derivative",
        "hinglish",
        "confuse_position_with_velocity",
        pair_misconceptions={"confuse_position_with_velocity": "Using position directly as velocity"},
    )
    transfer = _make_session(
        "derivative",
        "hinglish",
        "distance_as_speed",
        pair_misconceptions={"distance_as_speed": "Position equals velocity"},
    )
    transfer.pair = transfer.pair.model_copy(
        update={
            "scenario": transfer.pair.scenario.model_copy(update={"a": 1, "b": 2, "c": 1, "seconds": 4}),
            "application": "Position x(t) = t² + 2t + 1 m at 4 s. What is instantaneous velocity?",
        }
    )
    base.selected = "both"
    base.format = "steps"
    base.lessons = {"steps": {"mode": "steps", "objective": "derivative"}}
    base.transfer = transfer
    base_attempt = attempt(base)
    assert base_attempt.misconception == "distance_as_speed"
    assert base_attempt.concept == 0
    ins = insights(base)
    assert ins.state == "complete"
    assert ins.comparison.misconception == "still_evidenced"
