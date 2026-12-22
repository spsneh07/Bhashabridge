"""Clarifications use the current application and only the unresolved evidence axis."""
import json

import pytest

from app import learning
from app.languages import localize
from app.materials import Problem
from app.questions import predefined
from app.storage import decode, encode
from app.workflow import Session, State, transition

GOOD = "Water moves from A to B because B has more sugar."
BAD = "B to A because water goes to less sugar."


def answer(application, term, lang="en"):
    session = Session(localize(predefined("osmosis"), lang), False, language=lang)
    for action, value in [("start", ""), ("application", application), ("reveal", ""),
                          ("terminology", term), ("evaluate", ""), ("continue", "")]:
        transition(session, action, value)
    return session


@pytest.mark.parametrize("application", [GOOD, BAD])
@pytest.mark.parametrize("term", ["osmosis", "evaporation"])
def test_resolved_axes_never_probe(application, term):
    session = answer(application, term)
    state = learning.check_snapshot(session)
    assert session.state == State.INTERVENTION_READY
    assert session.axis is None and session.finding.clarification is None
    assert "clarificationContext" not in state and "question" not in state


@pytest.mark.parametrize("language,word", [("hi", "अंग्रेज़ी"), ("hinglish", "English term"),
                                            ("en", "English term")])
def test_term_probe_context_and_restore(language, word):
    session = answer(GOOD, "a diffusion process", language)
    session = decode("session", encode("session", session))
    pending = learning.check_snapshot(session)
    assert pending["clarificationContext"] == dict(axis="terminology", scenario=session.pair.application)
    assert word in pending["question"]
    assert "diagnosis" not in pending
    assert not any(v in json.dumps(pending).lower() for v in
                   ["osmosis", "evaporation", "filtration", "diffusion", "misconception"])
    transition(session, "clarification", "osmosis")
    transition(session, "evaluate")
    transition(session, "continue")
    assert session.state == State.INTERVENTION_READY
    assert session.finding.outcome == "UNDERSTANDING_DEMONSTRATED"
    assert session.application == GOOD and session.terminology == "a diffusion process"


@pytest.mark.parametrize("application,fragment", [
    ("A to B", "How did you reach"),
    ("A to B and also net B to A", "final prediction"),
    ("?", "predict for net water flow"),
])
def test_concept_probe_targets_missing_evidence(application, fragment):
    session = answer(application, "osmosis")
    state = learning.check_snapshot(session)
    assert state["clarificationContext"]["axis"] == "application"
    assert fragment in state["question"]
    assert "osmosis" not in json.dumps(state).lower()
    transition(session, "skip")
    assert session.finding.outcome == "INCONCLUSIVE"
    assert session.finding.terminology.score == 2
    assert "clarificationContext" not in learning.check_snapshot(session)


def test_only_one_probe_when_both_uncertain():
    session = answer("?", "?")
    assert session.axis == "application"
    transition(session, "clarification", GOOD)
    transition(session, "evaluate")
    transition(session, "continue")
    assert session.state == State.INTERVENTION_READY
    assert session.finding.terminology.score is None
    assert session.finding.outcome == "INCONCLUSIVE"


@pytest.mark.parametrize("response,axis", [("?", "application"),
    ("Y to X because X has more sugar.", "terminology")])
def test_transfer_only_uses_current_context(response, axis):
    session = answer(GOOD, "evaporation")
    learning.select(session, "term_only")
    learning.teach(session, "term_only")
    learning.finish(session, "term_only")
    for action, value in [("start", ""), ("application", response), ("reveal", ""),
                          ("terminology", "?"), ("evaluate", ""), ("continue", "")]:
        learning.bridge(session, action, value)
    snapshot = learning.workspace(session)
    context = snapshot["assessment"]["clarificationContext"]
    assert context == dict(axis=axis, scenario=session.transfer.pair.application)
    assert "4%" in context["scenario"]
    assert not any(x in json.dumps(snapshot).lower() for x in
                   ["1%", "5%", "osmosis", "evaporation", "lesson", "diagnosis", "sources"])
    with pytest.raises(Problem) as exc:
        learning.check_snapshot(session)
    assert exc.value.code == "active_bridgeback"
