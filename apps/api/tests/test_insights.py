"""Synthetic independent journeys, using the real workflow and memory store."""
import asyncio
import json
from itertools import product
from pathlib import Path

import httpx
import pytest
from pydantic import TypeAdapter

from app import learning, routes
from app.insights import Complete, Insights, change, insights
from app.main import app
from app.models import Outcome
from app.questions import predefined
from app.storage import decode, encode
from app.workflow import Memory, Session, State, transition


# Index by Outcome, with deliberately distinct baseline and transfer scenarios.
CASES = {
    Outcome.UNDERSTANDING_DEMONSTRATED: (2, 2, "independent_application"),
    Outcome.LIKELY_LANGUAGE_GAP: (2, 0, "term_practice"),
    Outcome.POSSIBLE_CONCEPT_GAP: (0, 2, "concept_practice"),
    Outcome.POSSIBLE_MIXED_GAP: (0, 0, "combined_practice"),
    Outcome.INCONCLUSIVE: (None, 2, "more_evidence"),
}
GOOD, LANGUAGE, CONCEPT, MIXED, UNKNOWN = CASES


def submit(s, scores, transfer=False):
    answers = {
        2: ("Water moves from A to B because B has more sugar.", "Y to X because X has more sugar."),
        0: ("B to A because water goes to less sugar.", "X to Y because water goes to less sugar."),
        1: ("A to B", "Y to X"), None: ("?", "?"),
    }
    a, b = scores
    if not transfer:
        transition(s, "start")
    for action, answer in [("application", answers[a][transfer]), ("reveal", ""),
                           ("terminology", "osmosis" if b == 2 else "evaporation"),
                           ("evaluate", ""), ("continue", "")]:
        if transfer:
            learning.bridge(s, action, answer)
        else:
            transition(s, action, answer)
    current = s.transfer if transfer else s
    if current.state == State.CLARIFICATION_PENDING:
        transition(current, "skip")


def journey(initial=MIXED, final=GOOD, language="en", choice="both"):
    s = Session(predefined("osmosis"), False, language=language)
    submit(s, CASES[initial][:2])
    learning.select(s, choice)
    for mode in (["story", "term_only"] if choice == "both" else [choice]):
        learning.teach(s, mode)
        learning.finish(s, mode)
    learning.bridge(s, "start")
    submit(s, CASES[final][:2] if isinstance(final, Outcome) else final, True)
    return s


@pytest.mark.parametrize("initial,final", list(product(Outcome, repeat=2)))
def test_all_transitions(initial, final):
    s = journey(initial, final)
    result = insights(s)
    assert isinstance(result, Complete)
    assert result.sourceTitle == "Osmosis" and result.sourcePage == 1
    assert result.baseline.outcome == initial and result.reassessment.outcome == final
    assert result.nextStep == CASES[final][2]
    for i, axis in enumerate(("concept", "terminology")):
        a, b = CASES[initial][i], CASES[final][i]
        expected = ("insufficient" if None in (a, b) else "unchanged" if a == b
                    else "improved" if b > a else "lower")
        assert getattr(result.comparison, axis) == expected
    assert result.journey.completed == ["concept", "term_only"]
    assert result.journey.combinedCompleted and result.journey.format == "story"
    assert result.journey.override is (None if initial == UNKNOWN else initial != MIXED)


@pytest.mark.parametrize("a,b,label", [
    (MIXED, GOOD, "both_improved"), (CONCEPT, GOOD, "concept_improved"),
    (LANGUAGE, GOOD, "terminology_improved"), (GOOD, GOOD, "stable_strength"),
    (LANGUAGE, LANGUAGE, "persistent_gap"), (GOOD, CONCEPT, "lower"),
    (CONCEPT, LANGUAGE, "mixed"), (UNKNOWN, GOOD, "inconclusive"),
    (MIXED, UNKNOWN, "inconclusive"), (MIXED, (1, 0), "concept_improved"),
])
def test_patterns(a, b, label):
    assert insights(journey(a, b)).comparison.pattern == label


@pytest.mark.parametrize("value", [0, 1, 2, None])
def test_missing_never_zero(value):
    assert change(None, value) == change(value, None) == "insufficient"


def test_misconceptions_require_matching_evidence():
    s = journey(MIXED, MIXED)
    assert insights(s).comparison.misconception == "still_evidenced"
    assert insights(journey()).comparison.misconception == "no_longer_evidenced"
    assert insights(journey(MIXED, UNKNOWN)).comparison.misconception == "insufficient"
    c = s.transfer
    error = "solute_crosses"
    c.application = "Sugar crosses the membrane."
    c.evidence = c.evidence.model_copy(update={"application": c.evidence.application.model_copy(
        update={"misconception": error, "quote": c.application})})
    c.finding = c.finding.model_copy(update={"concept": c.finding.concept.model_copy(
        update={"misconception": error})})
    assert insights(s).comparison.misconception == "different"
    c.evidence = None
    result = insights(s)
    assert result.comparison.misconception == "insufficient"
    assert result.reassessment.applicationEvidence is None
    assert result.reassessment.concept == 0


def test_history_and_redaction():
    s = journey(choice="extension")
    assert insights(s).journey.completed == ["extension"]
    s.finished_lessons.clear()
    s.application = "<script>private</script>"
    saved = encode("session", s)
    saved.pop("finished_lessons")
    restored = decode("session", saved)
    data = insights(restored)
    assert not data.journey.completed
    assert data.baseline.applicationEvidence.response is None
    assert data.baseline.applicationEvidence.excerpt is None
    assert "private" not in data.model_dump_json()
    restored.transfer.pair = restored.pair
    assert insights(restored).state == "unavailable"


def test_quoted_reasoning_and_clarification_survive_storage():
    from app.semantic import AppliedEvidence, Semantics

    s = journey()
    c = s.transfer
    c.axis, c.clarification, c.application = "application", c.application, "I am unsure"
    details = Semantics(source_key="S1", relevant=True, supports_rule=True,
                        student_answer_span="Y to X", prediction="X", prediction_correct=True,
                        reasoning_present=True, reasoning="correct", reasoning_quote="X has more sugar",
                        misconception=None, contradictory=False, unsupported_guess=False)
    app = AppliedEvidence(status="correct", quote="Y to X", source_id=c.pair.excerpt_id,
                          source_quote=c.pair.quote.splitlines()[1], misconception=None,
                          details=details, spans={})
    c.evidence = c.evidence.model_copy(update={"application": app})
    restored = decode("session", encode("session", s))
    ev = insights(restored).reassessment.applicationEvidence
    assert ev.response == c.application and ev.clarification == c.clarification
    assert ev.reasoning == details.reasoning_quote and ev.source == app.source_quote
    restored.transfer.clarification = "unrelated"
    ev = insights(restored).reassessment.applicationEvidence
    assert ev.reasoning is None and ev.excerpt is None


def test_mathematics_journey():
    s = Session(predefined("derivative"), False)
    for action, text in [("start", ""), ("application", "2t at 3 gives 6 m/s"),
                         ("reveal", ""), ("terminology", "integral"), ("evaluate", ""), ("continue", "")]:
        transition(s, action, text)
    learning.select(s, "term_only")
    learning.teach(s, "term_only")
    learning.finish(s, "term_only")
    for action, text in [("start", ""), ("application", "2t at 6 gives +12 m/s"),
                         ("reveal", ""), ("terminology", "derivative"), ("evaluate", ""), ("continue", "")]:
        learning.bridge(s, action, text)
    result = insights(s)
    assert result.comparison.pattern == "terminology_improved"
    assert result.sourcePage == 1 and result.journey.completed == ["term_only"]
    assert not result.journey.combinedCompleted and result.journey.format is None


def examples():
    partial = journey(MIXED, (1, 0))
    learning_session = Session(predefined("osmosis"), False)
    submit(learning_session, (0, 0))
    learning.select(learning_session, "term_only")
    learning.teach(learning_session, "term_only")
    learning.finish(learning_session, "term_only")
    learning.bridge(learning_session, "start")
    sessions = {"complete": journey(), "partial": partial, "persistent": journey(MIXED, MIXED),
                "inconclusive": journey(GOOD, UNKNOWN, choice="extension"),
                "incomplete": learning_session}
    return {name: insights(s).model_dump(mode="json") for name, s in sessions.items()}


def test_handoff_examples():
    path = Path(__file__).resolve().parents[3] / "docs" / "insights-examples.json"
    samples = json.loads(path.read_text(encoding="utf8"))
    assert samples == examples()
    for sample in samples.values():
        TypeAdapter(Insights).validate_json(json.dumps(sample))


@pytest.mark.parametrize("state", [x for x in State if x != State.INTERVENTION_READY])
def test_isolation_at_every_unfinished_stage(state):
    s = journey()
    s.transfer.state = state
    assert insights(s).model_dump() == {"state": "bridgeback", "language": "en"}
    s.transfer = None
    assert insights(s).state == "support"
    s.generated = True
    assert insights(s).state == "unavailable"
    s.state = state
    assert insights(s).state == "baseline"


@pytest.mark.parametrize("lang", ["en", "hi", "hinglish"])
def test_authorized_read_only_api(monkeypatch, lang):
    store = Memory()
    monkeypatch.setattr(routes, "store", store)
    monkeypatch.setenv("BRIDGE_GATEWAY_TOKEN", "test-gateway")
    s = journey(language=lang)
    s.calls.append({"private": "internal-only"})
    s.live = s.transfer.live = True
    key = store.put("session", s)
    other = store.put("session", Session(predefined("derivative"), False))
    before = json.dumps(encode("session", s), sort_keys=True)
    monkeypatch.setattr(store, "edit", lambda *_: pytest.fail("unexpected write"))
    monkeypatch.setattr("app.live.Gemini.__init__", lambda *_: pytest.fail("unexpected inference"))

    async def check():
        async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://test") as client:
            path = "/v2/learning/insights"
            assert (await client.get(path, headers={"X-Session-Key": key})).status_code == 403
            client.headers["X-Bridge-Gateway"] = "test-gateway"
            assert (await client.get(path)).status_code == 422
            assert (await client.get(path, headers={"X-Session-Key": "invalid"})).status_code == 404
            assert (await client.get(path, params={"id": key}, headers={"X-Session-Key": other})).json() == {
                "state": "baseline", "language": "en"}
            client.headers["X-Session-Key"] = key
            first = await client.get(path)
            assert first.status_code == 200 and "no-store" in first.headers["cache-control"]
            assert first.content == (await client.get(path)).content
            assert (await client.post(path, json={})).status_code == 405
            assert first.json() == insights(s).model_dump(mode="json")
            assert first.json()["language"] == lang
            assert not any(token in first.text for token in [key, "internal-only", "provider", "prompt"])
    asyncio.run(check())
    assert before == json.dumps(encode("session", s), sort_keys=True)
