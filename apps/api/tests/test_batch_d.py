"""Adapter contracts and frozen synthetic snapshots from the pre-Batch-D format."""
import json
from dataclasses import replace
from pathlib import Path
from types import SimpleNamespace

import pytest

from app import adapters, learning
from app.insights import insights
from app.materials import Problem
from app.questions import generate_fresh, predefined, scenario_fingerprint
from app.storage import decode, encode
from app.teaching import is_supported_demo
from app.workflow import State, transition
from test_bug012 import ScenarioAwareAI


def restore(name):
    path = Path(__file__).parent / "fixtures" / f"legacy_{name}.json"
    return decode("session", json.loads(path.read_text(encoding="utf8")))


@pytest.mark.parametrize("concept", adapters.list_active_concepts())
def test_pool_exhaustion_precedes_inference(concept):
    adapter = adapters.get_adapter(concept)
    excluded = set()
    for _ in range(16):
        scenario = adapter.sample_scenario(excluded)
        assert type(scenario) is adapter.scenario_type
        assert scenario.prediction() not in (None, "none")
        assert adapter.canonical_expected_application(scenario)
        fingerprint = scenario_fingerprint(scenario)
        assert fingerprint not in excluded
        excluded.add(fingerprint)
    ai = ScenarioAwareAI(concept=concept)
    with pytest.raises(Problem) as error:
        generate_fresh(adapter.document, concept, 1, ai, exclude_scenarios=excluded)
    assert error.value.code == "scenario_exhausted" and not ai.calls


def test_original_pool_fingerprints_remain_excluded(monkeypatch):
    monkeypatch.setattr(adapters, "_OSMOSIS_CURSOR", 0)
    monkeypatch.setattr(adapters, "_MOTION_CURSOR", 0)
    for concept, legacy in (("osmosis", "4f06f78720edeb1dfe7e"), ("derivative", "e8656d3dffd9cac9436c")):
        adapter = adapters.get_adapter(concept)
        original = adapter.sample_scenario()
        assert scenario_fingerprint(adapter.sample_scenario([legacy])) != scenario_fingerprint(original)


def test_equivalence_ignores_renaming_and_position_offset():
    gradient = predefined("osmosis").scenario
    renamed = gradient.model_copy(update={"concentrations": {"Jar X": 5, "Jar Y": 1}})
    assert scenario_fingerprint(gradient) == scenario_fingerprint(renamed)
    assert scenario_fingerprint(gradient) != scenario_fingerprint(
        renamed.model_copy(update={"solute_passes": True}))
    s = restore("transfer")
    shifted = s.pair.scenario.model_copy(update={"c": 99})
    s.transfer.pair = s.transfer.pair.model_copy(update={"scenario": shifted})
    assert insights(s).state == "unavailable"


def test_duplicate_ambiguous_and_incomplete_registration(monkeypatch):
    original = adapters.get_adapter("osmosis")
    monkeypatch.setattr(adapters, "ADAPTERS", {"osmosis": original})
    for candidate in (original, replace(original, concept_id="other"),
                      replace(original, concept_id="OSMOSIS")):
        with pytest.raises(ValueError):
            adapters.register_adapter(candidate)
    assert adapters.get_adapter("osmosis") is original
    monkeypatch.setattr(adapters, "ADAPTERS", {})
    for field in ("scenario_type", "validated_application", "canonical_expected_application",
                  "leaks_prediction", "entity_patterns", "associations_ok", "verify_verdict",
                  "sample_scenario", "scientific_key"):
        with pytest.raises(ValueError):
            adapters.register_adapter(replace(original, **{field: None}))
    with pytest.raises(ValueError):
        adapters.register_adapter(replace(original, misconception_aliases={"alias": "unknown"}))
    assert not adapters.ADAPTERS


@pytest.mark.parametrize("concept,span,prediction,conflict,leak", [
    ("osmosis", "A to B", "B", "A to B. Water also flows toward A.", "A se B"),
    ("derivative", "6 m/s", "6", "6 m/s and 8 m/s", "Velocity is 6 m/s"),
])
def test_prediction_and_contradiction_contract(concept, span, prediction, conflict, leak):
    adapter = adapters.get_adapter(concept)
    scenario = predefined(concept).scenario
    obs = SimpleNamespace(student_answer_span=span, prediction=prediction, reasoning_quote=None, misconception=None)
    assert adapter.leaks_prediction(leak, scenario)
    assert adapter.verify_verdict(scenario, obs, span).correct
    assert adapter.verify_verdict(scenario, obs, conflict).override == "contradictory"


def test_generated_alias_is_canonical_before_review():
    def candidate(payload, attempt):
        payload["misconceptions"] = {"confuse_position_with_velocity": "Position equals speed"}
        return payload

    ai = ScenarioAwareAI(concept="derivative", mutator=candidate)
    pair = generate_fresh(adapters.get_adapter("derivative").document.model_copy(update={"origin": "pasted"}), "derivative", 1, ai)
    assert set(pair.misconceptions) == {"distance_as_speed"}
    assert ai.prompts[1][1]["candidate"]["misconceptions"] == pair.misconceptions


@pytest.mark.parametrize("keys", [("invented_error",), ("distance_as_speed", "confuse_position_with_velocity")])
def test_unknown_or_colliding_errors_rejected_before_review(keys):
    def candidate(payload, attempt):
        payload["misconceptions"] = dict.fromkeys(keys, "Using position as speed")
        return payload

    ai = ScenarioAwareAI(concept="derivative", mutator=candidate)
    with pytest.raises(Problem, match="misconception"):
        generate_fresh(adapters.get_adapter("derivative").document.model_copy(update={"origin": "pasted"}), "derivative", 1, ai)
    assert all(schema != "Review" for _, _, schema in ai.prompts)


def test_legacy_clarification_resumes_without_new_history():
    s = restore("clarification")
    assert learning.check_snapshot(s)["clarification"] == "pending"
    assert not s.seen_scenarios and s.fresh_demo is None
    transition(s, "clarification", "B has more sugar")
    restored = decode("session", encode("session", s))
    assert restored.state == State.TERMINOLOGY_SUBMITTED
    assert restored.application == "A to B" and restored.clarification == "B has more sugar"


def test_legacy_alias_and_completed_transfer_are_read_only():
    s = restore("transfer")
    before = encode("session", s)
    result = insights(s)
    assert result.state == learning.stage(s) == "complete"
    assert result.baseline.misconception == result.reassessment.misconception == "distance_as_speed"
    assert result.comparison.misconception == "still_evidenced"
    assert encode("session", s) == before
    s.transfer = None
    s.lessons = {"steps": {}, "term_only": {}}
    assert learning.can_start(s)
    s.fresh_demo = False
    assert not is_supported_demo(s) and not learning.can_start(s)
    assert insights(s).state == "unavailable"
