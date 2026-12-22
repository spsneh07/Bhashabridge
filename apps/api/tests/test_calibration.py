import pytest

from app.languages import localize
from app.materials import Problem
from app.questions import check, predefined, DEMOS
from app.workflow import Session, extract_axis, original_span, transition, view


@pytest.mark.parametrize("concept", ["osmosis", "derivative"])
@pytest.mark.parametrize("language,phrase", [("en", "What"), ("hi", "क्या"), ("hinglish", "kya")])
def test_localized_lock_and_clarification(concept, language, phrase):
    original = predefined(concept)
    pair = localize(original, language)
    assert pair.model_dump(exclude={"application"}) == original.model_dump(exclude={"application"})
    assert original.term not in pair.application.lower()
    assert ("t²" if concept == "derivative" else "5%") in pair.application
    session = Session(pair, False, language=language)
    transition(session, "start")
    assert view(session)["question"] == pair.application
    transition(session, "application", "?")
    transition(session, "reveal")
    assert view(session)["question"] == original.terminology
    transition(session, "terminology", concept)
    transition(session, "evaluate")
    transition(session, "continue")
    assert phrase in view(session)["question"]


def test_solution_is_not_always_a_leak():
    pair = predefined("osmosis")
    page = DEMOS["osmosis"].pages[0]
    check(pair.model_copy(update={"application": "Which sugar solution gains water?"}), page, "osmosis")
    with pytest.raises(Problem):
        check(pair.model_copy(update={"application": "Solution: water enters B"}), page, "osmosis")


def test_span_recovery_never_splices_words():
    assert original_span("a b\nc d", "b c") == "b\nc"
    with pytest.raises(Problem):
        original_span("a b c d", "a d")


def test_nonempty_missing_is_unscored():
    class Fake:
        def ask(self, task, data, schema):
            return schema(**observations(student_answer_span=None, prediction=None, prediction_correct=None))
    pair = predefined("osmosis")
    claim = extract_axis(pair, "application", "I am unsure", None, Fake())
    assert claim.status == "ambiguous"
    assert claim.source_quote in pair.quote


@pytest.mark.parametrize("bad", ["osmosis 1% 5%", "What if 2% and 5%?"])
def test_reject_changed_translation(bad):
    class Fake:
        def ask(self, task, data, schema):
            if "question" in schema.model_fields:
                return schema(question=bad)
            return schema(grounded=True, independent=True, safe=True)
    with pytest.raises(Problem):
        localize(predefined("osmosis"), "hi", Fake())


@pytest.mark.parametrize("language,fragment", [("hi", "अंग्रेज़ी"), ("hinglish", "English term")])
def test_local_terminology_clarification(language, fragment):
    session = Session(localize(predefined("derivative"), language), False, language=language)
    for action, answer in [("start", ""), ("application", "2t at 3 gives 6 m/s"),
                           ("reveal", ""), ("terminology", ""), ("evaluate", ""),
                           ("continue", "")]:
        transition(session, action, answer)
    assert fragment in view(session)["question"]


def test_independent_dataset_is_disjoint():
    from evaluation.independent import samples
    from evaluation.run import rows
    from app.synthetic import OBSERVATIONS
    from app.engine import classify
    from app.models import ConceptScore, TermScore
    independent = samples()
    assert len(independent) == 32
    assert not {r["answer"] for r in rows()} & {r["answer"] for r in independent}
    for r in independent:
        assert (r["concept"], "application", r["answer"]) not in OBSERVATIONS
        assert classify(ConceptScore(score=r["c"]), TermScore(score=r["t"]))[0] == r["label"]


def test_audit_rejects_invalid_learner_quotes():
    import hashlib
    import json
    from evaluation.audit import audit
    from evaluation.run import rows
    data = rows()[:1]
    record = dict(index=0, group=0, c=2, t=0, expected_c=2, expected_t=0,
                  label=data[0]["label"], expected=data[0]["label"],
                  calls=[], ms=0, claims=[{"quote": "fabricated"}, {}])
    summary = dict(records=[record], dataset_hash=hashlib.sha256(json.dumps(data).encode()).hexdigest())
    with pytest.raises(ValueError, match="Unsupported learner quote"):
        audit(summary, data)


@pytest.mark.parametrize("shape,status,error,expected", [
    ("conflicting", "incorrect", "reversed_gradient", "contradictory"),
    ("unsupported_guess", "partial", None, "ambiguous"),
    ("coherent", "correct", None, "partial"),
    ("coherent", "incorrect", "reversed_gradient", "incorrect"),
])
def test_shape_overrides_unsupported_certainty(shape, status, error, expected):
    class EvidenceAI:
        def ask(self, task, data, schema):
            return schema(**observations(
                prediction="A" if error else "B", prediction_correct=not error,
                student_answer_span="A" if error else "B", misconception=error,
                contradictory=shape == "conflicting", unsupported_guess=shape == "unsupported_guess",
                reasoning_present=bool(error), reasoning="wrong" if error else "unknown",
                reasoning_quote="toward lower sugar" if error else None))
    result = extract_axis(predefined("osmosis"), "application",
                          "A toward lower sugar" if error else "B", None, EvidenceAI())
    assert result.status == expected
    if expected != "incorrect":
        assert result.misconception is None


def test_forged_method_is_rejected():
    class EvidenceAI:
        def ask(self, task, data, schema):
            if "failures" in data:
                return schema(reasoning_quote="A result")
            return schema(**observations(student_answer_span=data["answer"],
                                         reasoning_quote="method invented by model"))
    with pytest.raises(Problem):
        extract_axis(predefined("derivative"), "application", "A result", None, EvidenceAI())


def observations(**changes):
    return dict(dict(source_key="S1", relevant=True, supports_rule=True,
                     prediction="B", prediction_correct=True, student_answer_span="B",
                     reasoning_present=False, reasoning="unknown", reasoning_quote=None,
                     misconception=None, contradictory=False, unsupported_guess=False), **changes)
