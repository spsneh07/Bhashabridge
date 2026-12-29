"""Synthetic locked sessions and sequential SDK responses only."""
import asyncio
import json
from types import SimpleNamespace
from unittest.mock import Mock

import httpx
import pytest

from app import live, workflow, workspaces
from app.content import DEMOS
from app.materials import FailureKind, Problem
from app.questions import predefined
from app.storage import encode
from app.workflow import Memory, Session, State, transition


def session():
    return Session(predefined("osmosis"), True, state=State.TERMINOLOGY_SUBMITTED,
                   application="Water moves from A to B because B has more sugar.",
                   terminology="evaporation")


def result(**fields):
    return SimpleNamespace(text=json.dumps(fields), usage_metadata=None)


support = dict(source_key="S1", relevant=True, supports_rule=True)
application = dict(**support, student_answer_span="A to B", prediction="B",
                   prediction_correct=True, reasoning_present=True, reasoning="correct",
                   misconception=None, contradictory=False, unsupported_guess=False,
                   reasoning_quote="B has more sugar")
term = dict(**support, student_answer_span="evaporation", status="incorrect")
timeout = httpx.ReadTimeout("synthetic")


@pytest.fixture
def sdk(monkeypatch):
    generate = Mock()
    client = SimpleNamespace(models=SimpleNamespace(generate_content=generate))
    monkeypatch.setattr(workflow, "Gemini", lambda: live.Gemini(client))
    monkeypatch.setattr(live, "sleep", lambda _: None)
    return generate


def attempt(store, key, sdk, *responses):
    sdk.reset_mock()
    sdk.side_effect = responses
    with store.edit(key) as s:
        transition(s, "evaluate")
        return s


def test_workspace_retry_matches_full_evaluation(sdk, caplog):
    store = Memory()
    material = store.put("material", DEMOS["osmosis"])
    key = workspaces.internal_key(workspaces.register(store, material, dict(language="en")))
    with workspaces.lease(store, key, attaching=True) as pending:
        pending.attach(session(), 1)
    before = encode("session", store.get("session", key))
    sdk.side_effect = [result(**application), timeout, timeout, timeout]
    with pytest.raises(Problem) as error, workspaces.lease(store, key, expected=1) as pending:
        transition(pending.session(), "evaluate")
    assert error.value.kind == FailureKind.TIMEOUT and sdk.call_count == 4
    assert encode("session", store.get("session", key)) == before
    sdk.side_effect = [result(**term)]
    with workspaces.lease(store, key, expected=1) as pending:
        recovered = pending.session()
        transition(recovered, "evaluate")
    assert sdk.call_count == 5 and workspaces.lookup(store, key)["revision"] == 2
    assert len(recovered.calls) == 1 and recovered.calls[0]["retries"] == 0
    other = store.put("session", session())
    full = attempt(store, other, sdk, result(**application), result(**term))
    assert sdk.call_count == 2
    assert (full.evidence, full.finding) == (recovered.evidence, recovered.finding)
    assert not store.recovery.entries
    assert key not in caplog.text and recovered.application not in caplog.text


@pytest.mark.parametrize("change", ["application", "terminology", "clarification", "language",
                                    "material", "question", "model", "version", "expiry",
                                    "session", "qa"])
def test_miss_after_change(sdk, monkeypatch, change):
    store, s = Memory(), session()
    key = store.put("session", s)
    with pytest.raises(Problem):
        attempt(store, key, sdk, result(**application), timeout, timeout, timeout)
    assert store.recovery.entries and s.evidence is s.finding is None
    if change in ("application", "terminology"):
        setattr(s, change, getattr(s, change) + "!")
    elif change == "clarification":
        s.clarification = "another turn"
    elif change == "language":
        s.language = "hi"
    elif change == "material":
        s.pair = s.pair.model_copy(update={"quote": s.pair.quote + " Extra sentence."})
    elif change == "question":
        s.pair = s.pair.model_copy(update={"application": s.pair.application + "?"})
    elif change == "model":
        monkeypatch.setenv("GEMINI_MODEL", "gemini-different")
    elif change == "version":
        monkeypatch.setattr(workflow, "EVALUATION_VERSION", workflow.EVALUATION_VERSION + 1)
    elif change == "expiry":
        now = workflow.monotonic()
        monkeypatch.setattr(workflow, "monotonic", lambda: now + 91)
    elif change == "session":
        other = session()
        other.started = s.started
        key = store.put("session", other)
    elif change == "qa":
        monkeypatch.setattr(live.Gemini, "allow_recovery", False)
    attempt(store, key, sdk, result(**application), result(**term))
    assert sdk.call_count == 2


@pytest.mark.parametrize("effects", [
    [result(**(application | {"supports_rule": False}))],
    [result(**(application | {"misconception": "unrecognized"}))],
    [result(**application), result(**(term | {"relevant": False}))],
    [result(**application), asyncio.CancelledError()],
    [timeout] * 3,
])
def test_failed_or_cancelled(sdk, effects):
    store, s = Memory(), session()
    key = store.put("session", s)
    with pytest.raises((Problem, asyncio.CancelledError)):
        attempt(store, key, sdk, *effects)
    assert not store.recovery.entries and s.evidence is s.finding is None
    attempt(store, key, sdk, result(**application), result(**term))
    assert sdk.call_count == 2


def test_repaired_application_leaves_no_second_repair(sdk):
    store, s = Memory(), session()
    key = store.put("session", s)
    with pytest.raises(Problem) as error:
        attempt(store, key, sdk, result(**(application | {"source_key": "bad"})),
                result(source_key="S1"), timeout, timeout, timeout)
    assert error.value.kind == FailureKind.TIMEOUT and sdk.call_count == 5
    with pytest.raises(Problem) as error:
        attempt(store, key, sdk, result(**(term | {"source_key": "bad"})))
    assert error.value.kind == FailureKind.EVIDENCE and sdk.call_count == 1
    assert not store.recovery.entries and s.evidence is s.finding is None


def test_workspace_revision_and_delete(sdk):
    store = Memory()
    material = store.put("material", DEMOS["osmosis"])
    key = workspaces.internal_key(workspaces.register(store, material, dict(language="en")))
    with workspaces.lease(store, key, attaching=True) as pending:
        pending.attach(session(), 1)
    for revision in (1, 2):
        sdk.reset_mock()
        sdk.side_effect = [result(**application), timeout, timeout, timeout]
        with pytest.raises(Problem), workspaces.lease(store, key, expected=revision) as pending:
            transition(pending.session(), "evaluate")
        assert sdk.call_count == 4 and store.recovery.entries
        if revision == 1:
            with workspaces.lease(store, key, expected=1):
                pass
    workspaces.remove(store, key)
    assert not store.recovery.entries
