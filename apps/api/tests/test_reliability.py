import pytest

from app.engine import classify
from app.materials import Problem
from app.models import ConceptScore, TermScore
from app.questions import Gradient, Motion, predefined
from app.semantic import Semantics, observe, passage, verdict
from app.workflow import Session, transition, view
from evaluation.blind import cases
from evaluation.independent import samples
from evaluation.run import rows


def claim(**updates):
    defaults = dict(source_key="S1", relevant=True, supports_rule=True,
                    prediction="B", prediction_correct=True, student_answer_span="B",
                    reasoning_present=True, reasoning="correct", reasoning_quote="higher sugar",
                    misconception=None, contradictory=False, unsupported_guess=False)
    return Semantics(**{**defaults, **updates})


@pytest.mark.parametrize("fields,status", [
    ({}, "correct"),
    (dict(reasoning_present=False, reasoning_quote=None), "partial"),
    (dict(reasoning_quote="B"), "partial"),
    (dict(reasoning="partial"), "partial"),
    (dict(unsupported_guess=True), "ambiguous"),
    (dict(contradictory=True), "contradictory"),
    (dict(prediction_correct=False), "ambiguous"),
    (dict(prediction="C"), "ambiguous"),
    (dict(prediction="A", student_answer_span="A", prediction_correct=False, reasoning="wrong",
          misconception="reversed_gradient", reasoning_quote=None), "ambiguous"),
    (dict(prediction="A", student_answer_span="A", prediction_correct=False, reasoning="wrong",
          misconception="reversed_gradient", reasoning_quote="less sugar"), "incorrect"),
    (dict(reasoning="wrong"), "ambiguous"),
    (dict(prediction=None), "ambiguous"),
])
def test_verdict(fields, status):
    assert verdict(predefined("osmosis"), claim(**fields)) == status


def test_gradient_limits():
    base = dict(concentrations={"X": 12, "Y": 4}, equal_pressure=True,
                water_passes=True, solute_passes=False)
    for changes, expected in [
            ({}, "X"), (dict(water_passes=False), "none"),
            (dict(solute_passes=True), None), (dict(equal_pressure=False), None),
            (dict(concentrations={"X": 4, "Y": 4}), "none")]:
        assert Gradient(**{**base, **changes}).prediction() == expected


def test_motion_sign_and_time():
    motion = Motion(a=-3, b=2, c=10, seconds=2)
    assert motion.prediction() == "-10"
    pair = predefined("derivative").model_copy(update={"scenario": motion})
    for prediction, quote, expected in [
            ("-10", "-10 m/s", "correct"), ("10", "10 m/s", "ambiguous"),
            ("-10", "+10 m/s", "ambiguous"), ("6", "6 m/s", "ambiguous")]:
        assert verdict(pair, claim(prediction=prediction, student_answer_span=quote,
                                   reasoning_quote="-6t+2")) == expected


class Repair:
    def __init__(self, replacement):
        self.replacement = replacement
        self.calls = []

    def ask(self, task, data, schema):
        self.calls.append({})
        if "failures" in data:
            assert list(schema.model_fields) == ["reasoning_quote"]
            assert data["answer"] == "B higher  sugar"
            assert data["scenario"]["concentrations"] == {"A": 1, "B": 5}
            return schema(reasoning_quote=self.replacement)
        return claim()


def test_repair_bound_and_provenance():
    ai = Repair("higher  sugar")
    args = predefined("osmosis"), "B higher  sugar", None, ai, True
    result = observe(*args)
    assert result.spans == {"student_answer_span": "0:0:1", "reasoning_quote": "0:2:15"}
    assert result.status == "correct"
    assert ai.calls == [{"initial_failure": ["reasoning_quote"]}, {"repaired": True}]
    with pytest.raises(Problem):
        observe(*args)
    assert len(ai.calls) == 3


@pytest.mark.parametrize("replacement", ["higher sugar", "B", "invented"])
def test_repair_cannot_replace_method(replacement):
    ai = Repair(replacement)
    with pytest.raises(Problem):
        observe(predefined("osmosis"), "B higher  sugar", None, ai, True)
    assert len(ai.calls) == 2


def test_grounding():
    assert "instantaneous velocity" in passage(predefined("derivative"), False)
    assert "more dilute" in passage(predefined("osmosis"), False)
    pair = predefined("osmosis").model_copy(update={"quote": "Osmosis and water"})
    with pytest.raises(Problem):
        passage(pair, False)

    class Irrelevant:
        def ask(self, *args):
            return claim(supports_rule=False)
    with pytest.raises(Problem):
        observe(predefined("osmosis"), "B higher sugar", None, Irrelevant(), True)


def test_uncertainty_preserves_support():
    s = Session(predefined("osmosis"), False)
    for action in ("start", "application", "reveal", "terminology", "evaluate",
                   "continue", "clarification", "evaluate", "continue"):
        transition(s, action, "?")
    assert view(s)["support"] == "learner_choice"
    assert s.finding.outcome == "INCONCLUSIVE"
    assert not s.finding.clarification


@pytest.mark.parametrize("confirm", [False, True])
def test_blind_integrity(confirm):
    data = cases(confirm)
    assert not {r["answer"] for r in data} & {r["answer"] for r in cases(not confirm)}
    assert len(data) == 32
    assert not {r["answer"] for r in data} & {r["answer"] for r in rows()+samples()}
    for group in range(8):
        subset = [r for r in data if r["group"] == group]
        assert {r["language"] for r in subset} == {"en", "hi", "roman", "hinglish"}
        assert len({(r["label"], r["c"], r["t"]) for r in subset}) == 1
        for r in subset:
            assert classify(ConceptScore(score=r["c"]), TermScore(score=r["t"]))[0] == r["label"]


@pytest.mark.parametrize("direction,reason", [
    ("A to B", "more sugar there"),
    ("A से B", "वहाँ चीनी अधिक है"),
    ("A se B", "udhar cheeni jyada he"),
    ("A se B", "waha sugar zyada hai"),
])
def test_equivalent_verified_spans(direction, reason):
    class Extractor:
        def ask(self, task, data, schema):
            return claim(student_answer_span=direction, reasoning_quote=reason)

    obs = observe(predefined("osmosis"), direction, reason, Extractor(), True)
    assert obs.status == "correct"
    assert obs.spans["reasoning_quote"].startswith("1:0:")


def test_wrong_normalization_cannot_override_literal():
    pair = predefined("derivative")
    observation = claim(student_answer_span="9 m/s", prediction="6", prediction_correct=False,
                        reasoning_quote="velocity is position", reasoning="wrong",
                        misconception="distance_as_speed")
    assert verdict(pair, observation) == "contradictory"
    assert verdict(pair, observation.model_copy(update={"prediction": "9"})) == "incorrect"
    assert verdict(pair, observation.model_copy(update={"prediction": "8", "student_answer_span": "8 m/s"})) == "ambiguous"


def test_forged_source_is_never_a_student_span():
    class Confused:
        def ask(self, task, data, schema):
            source = data["sources"]["S1"]
            if "failures" in data:
                assert list(schema.model_fields) == ["student_answer_span"]
                return schema(student_answer_span=source)
            return claim(student_answer_span=source)

    with pytest.raises(Problem):
        observe(predefined("osmosis"), "B higher sugar", None, Confused(), True)
