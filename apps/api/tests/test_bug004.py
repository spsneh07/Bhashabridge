"""Offline provider boundaries and revision-safe recovery. No network or real session."""
import asyncio
import json
from pathlib import Path
from threading import Event
from types import SimpleNamespace
from unittest.mock import Mock

import httpx
import pytest
from google.genai.errors import APIError

from app import live, routes, workflow
from app.main import app
from app.materials import FailureKind, Problem
from app.questions import predefined
from app.semantic import Recognition
from app.storage import Postgres, decode, encode
from app.workflow import Session, State


def failure(status, delay=None):
    headers = {} if delay is None else {"Retry-After": delay}
    return APIError(status, {"error": {"message": "private-payload"}},
                    httpx.Response(status, headers=headers))


def provider(*effects):
    return live.Gemini(SimpleNamespace(models=SimpleNamespace(
        generate_content=Mock(side_effect=effects))))


@pytest.mark.parametrize("error,category", [
    (failure(401), "configuration"),
    (failure(502, "30"), "gateway_failure"),
    (failure(504, "30"), "gateway_timeout"),
    (failure(429), "rate_limit"),
    (httpx.ReadError("private-payload"), "transport_failure"),
    (RuntimeError("private-payload"), "unknown_upstream"),
])
def test_attempt_classification(error, category, caplog):
    ai = provider(error)
    with pytest.raises(Problem):
        ai.ask("private-task", {"axis": "private-axis"}, Recognition)
    assert ai.trace.attempts == 1
    assert f"category={category}" in caplog.text and "decision=stop" in caplog.text
    assert "private-" not in caplog.text


@pytest.mark.parametrize("error,wait", [
    (failure(504), 0.5), (httpx.ReadTimeout("private"), 0.5),
    (failure(503), 0.5), (failure(429, "3"), 3), (httpx.ConnectTimeout("private"), 0.5),
])
def test_retry_timing_and_budget(monkeypatch, caplog, error, wait):
    ai = provider(error, "ok")
    clock = [ai.started]
    monkeypatch.setattr(live, "perf_counter", lambda: clock[0])
    monkeypatch.setattr(live, "sleep", lambda seconds: clock.__setitem__(0, clock[0]+seconds))
    monkeypatch.setattr(live, "uniform", lambda *_: 0)
    assert ai.generate(ai.client) == "ok"
    assert ai.retries == 1 and ai.trace.attempts == 2
    assert "eligible=True decision=retry" in caplog.text
    assert f"elapsed_ms={int(wait*1000)}" in caplog.text
    assert "decision=complete" in caplog.text
    if isinstance(error, httpx.ConnectTimeout):
        assert "connection_timeout" in caplog.text


@pytest.mark.parametrize("status", [None, 401])
def test_read_timeout_after_20250_ms(monkeypatch, status):
    ai = provider()
    clock = [ai.started]
    monkeypatch.setattr(live, "perf_counter", lambda: clock[0])
    monkeypatch.setattr(live, "sleep", lambda delay: clock.__setitem__(0, clock[0] + delay))

    def request():
        if ai.trace.attempts == 1:
            clock[0] += 20.25
            ai.upstream_status = status
            raise httpx.ReadTimeout("mock")
        return "ok"

    ai.client.models.generate_content.side_effect = request
    if status is None:
        assert ai.generate(ai.client) == "ok"
        assert (ai.trace.attempts, ai.trace.retries) == (2, 1)
    else:
        with pytest.raises(httpx.ReadTimeout):
            ai.generate(ai.client)
        assert (ai.trace.attempts, ai.trace.retries) == (1, 0)


@pytest.mark.parametrize("error,kind", [
    (failure(503), FailureKind.UNAVAILABLE), (httpx.ReadTimeout("private"), FailureKind.TIMEOUT),
])
def test_short_budget_refuses_retry_and_late_result(monkeypatch, caplog, error, kind):
    ai = provider(error, "unexpected")
    clock = [ai.started + live.OPERATION_SECONDS - live.REQUEST_SECONDS]
    monkeypatch.setattr(live, "perf_counter", lambda: clock[0])
    monkeypatch.setattr(live, "sleep", lambda _: pytest.fail("no delay"))
    with pytest.raises(Problem) as err:
        ai.ask("task", {}, Recognition)
    assert err.value.kind == kind
    assert "decision=insufficient_budget" in caplog.text
    assert ai.retries == 0 and ai.trace.attempts == 1

    def slow(**kwargs):
        clock[0] += live.REQUEST_SECONDS + 1
        return "late"

    ai.client.models.generate_content.side_effect = slow
    with pytest.raises(Problem) as err:
        ai.generate(ai.client)
    assert err.value.kind == FailureKind.DEADLINE


def test_generation_deadline_order():
    root = Path(__file__).resolve().parents[3]
    web = root / "apps/web/app"
    assert live.REQUEST_SECONDS == 25 and live.OPERATION_SECONDS == 75
    assert "AbortSignal.timeout(95000)" in (web / "api/gateway.ts").read_text(encoding="utf-8")
    assert "timeout = 105000" in (root / "scripts/qa_browser.mjs").read_text(encoding="utf-8")
    assert "command ? 125000" in (web / "learn/check/request.ts").read_text(encoding="utf-8")
    assert "data ? 115000" in (web / "learn/lesson/page.tsx").read_text(encoding="utf-8")


def test_axes_share_deadline_after_read_retry(monkeypatch):
    ai = provider()
    clock = [ai.started]
    monkeypatch.setattr(live, "perf_counter", lambda: clock[0])
    monkeypatch.setattr(live, "uniform", lambda *_: 0)
    monkeypatch.setattr(live, "sleep", lambda delay: clock.__setitem__(0, clock[0] + delay))

    def request():
        if ai.trace.attempts == 2:
            clock[0] += 24
            return "recovered"
        clock[0] += 25
        raise httpx.ReadTimeout("mock")

    ai.client.models.generate_content.side_effect = request
    ai.axis = "application"
    assert ai.generate(ai.client) == "recovered"
    ai.axis = "terminology"
    with pytest.raises(httpx.ReadTimeout):
        ai.generate(ai.client)
    assert ai.remaining() == pytest.approx(0.5)
    assert (ai.trace.attempts, ai.trace.retries) == (3, 1)


@pytest.mark.parametrize("transient", [False, True])
def test_async_sdk_with_mock_transport(monkeypatch, caplog, transient):
    # Exercise the real SDK request adapter, including its HTTP status hook.
    factory = live.genai.Client
    clock = [0.0]
    monkeypatch.setattr(live, "perf_counter", lambda: clock[0])
    monkeypatch.setattr(live, "sleep", lambda delay: None)
    monkeypatch.setenv("GEMINI_API_KEY", "private-placeholder")
    calls = []

    async def respond(request):
        calls.append(request.method)
        assert request.extensions["timeout"]["read"] == 25
        if transient and len(calls) == 1:
            return httpx.Response(503, json={"error": {"code": 503, "message": "private-error"}})
        clock[0] += 22
        body = dict(source_key="S1", relevant=True, supports_rule=True,
                    student_answer_span="private-term", status="incorrect")
        return httpx.Response(200, json={"candidates": [{"content": {
            "parts": [{"text": json.dumps(body)}], "role": "model"}, "finishReason": "STOP"}]})

    def offline(api_key, http_options):
        assert http_options.retry_options.attempts == 1
        http_options.async_client_args["transport"] = httpx.MockTransport(respond)
        return factory(api_key=api_key, http_options=http_options)

    monkeypatch.setattr(live.genai, "Client", offline)
    result = live.Gemini().ask("private-task", {"axis": "terminology"}, Recognition)
    assert result.status == "incorrect" and calls == ["POST"] * (2 if transient else 1)
    if transient:
        assert "upstream_status=503" in caplog.text and "retry=True" in caplog.text
    assert "axis=terminology attempt=1" in caplog.text
    assert "upstream_status=200" in caplog.text and "private-" not in caplog.text


def test_inflight_deadline_cancels_and_awaits_cleanup(monkeypatch, caplog):
    closed = []
    class Client:
        def __init__(self, **kwargs):
            self.models = self.aio = self
        def __enter__(self):
            return self
        def __exit__(self, *args):
            closed.append("sync")
        async def __aenter__(self):
            return self
        async def __aexit__(self, *args):
            closed.append("async")
        async def generate_content(self, **kwargs):
            try:
                await asyncio.sleep(10)
            finally:
                closed.append("cancelled")

    monkeypatch.setattr(live.genai, "Client", Client)
    monkeypatch.setenv("GEMINI_API_KEY", "offline")
    monkeypatch.setattr(live, "OPERATION_SECONDS", 0.1)
    with pytest.raises(Problem) as error:
        live.Gemini().ask("task", {}, Recognition)
    assert error.value.kind == FailureKind.DEADLINE
    assert closed == ["cancelled", "async", "sync"]
    assert "category=operation_deadline" in caplog.text


@pytest.mark.parametrize("transfer", [False, True])
def test_failed_transaction_duplicate_and_recovery(monkeypatch, caplog, transfer):
    answers = ("Water moves from A to B because B has more sugar.", "evaporation")
    session = Session(predefined("osmosis"), True, state=State.TERMINOLOGY_SUBMITTED,
                      application=answers[0], terminology=answers[1])
    if transfer:
        from app import learning
        parent = Session(predefined("osmosis"), False)
        for action, text in [("start", ""), ("application", answers[0]), ("reveal", ""),
                             ("terminology", answers[1]), ("evaluate", ""), ("continue", "")]:
            workflow.transition(parent, action, text)
        learning.select(parent, "term_only")
        learning.teach(parent, "term_only")
        learning.finish(parent, "term_only")
        learning.bridge(parent, "start")
        session = parent
        session.transfer.live = True
        answers = ("Y to X because X has more sugar.", "evaporation")
        session.transfer.application, session.transfer.terminology = answers
        session.transfer.state = State.TERMINOLOGY_SUBMITTED

    # Use real optimistic edit, with a fresh decoded snapshot per read.
    store = Postgres("unused")
    saved = [json.dumps(encode("session", session)), 4]
    def read(kind, key):
        return decode(kind, json.loads(saved[0])), saved[1]
    def execute(sql, params):
        assert sql.startswith("UPDATE") and params[-1] == saved[1]
        saved[0] = json.dumps(params[0].obj)
        saved[1] += 1
        return (saved[1],)
    monkeypatch.setattr(store, "read", read)
    monkeypatch.setattr(store, "execute", execute)
    monkeypatch.setattr(routes, "store", store)
    monkeypatch.delenv("BRIDGE_GATEWAY_TOKEN", raising=False)
    entered, release = Event(), Event()
    monkeypatch.setattr(live, "sleep", lambda _: None)
    def blocked(**kwargs):
        entered.set()
        assert release.wait(5)
        raise httpx.ReadTimeout("private-payload")
    def result(**fields):
        body = dict(source_key="S1", relevant=True, supports_rule=True, **fields)
        return SimpleNamespace(text=json.dumps(body), usage_metadata=None)

    good = result(student_answer_span="Y to X" if transfer else "A to B",
                  prediction="X" if transfer else "B", prediction_correct=True,
                  reasoning_present=True, reasoning="correct", misconception=None,
                  contradictory=False, unsupported_guess=False,
                  reasoning_quote="X has more sugar" if transfer else "B has more sugar")
    term = result(student_answer_span=answers[1], status="incorrect")
    effects = iter([blocked, [good] + [httpx.ReadTimeout("private-payload")] * 3, [term]])
    constructed = []
    def make():
        constructed.append(1)
        return live.Gemini(SimpleNamespace(models=SimpleNamespace(
            generate_content=Mock(side_effect=next(effects)))))
    monkeypatch.setattr(workflow, "Gemini", make)
    path = "/v2/learning/bridgeback/" if transfer else "/v2/sessions/"
    snapshot = "/v2/learning/workspace" if transfer else "/v2/sessions/check"
    async def run():
        async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app),
                base_url="http://test", headers={"x-session-key": "private-capability"}) as api:
            first = asyncio.create_task(api.post(path+"evaluate"))
            assert await asyncio.to_thread(entered.wait, 3)
            try:
                duplicate = await api.post(path+"evaluate")
                assert duplicate.status_code == 409 and duplicate.json()["code"] == "concurrent_request"
                assert len(constructed) == 1
            finally:
                release.set()
            for response in [await first, await api.post(path+"evaluate")]:
                assert response.status_code == 503 and response.json()["category"] == "provider_timeout"
                trace = response.headers["x-correlation-id"]
                assert f"generation_attempt id={trace}" in caplog.text
                assert f"generation_outcome id={trace}" in caplog.text
            assert len(constructed) == 2 and saved[1] == 4
            assert caplog.text.count("category=read_timeout") == 6
            assert "attempts=3 outcome=failure" in caplog.text
            assert "operation=" + ("bridgeback" if transfer else "bridgecheck") in caplog.text
            assert all(value not in caplog.text for value in (*answers, "private-", session.pair.quote))
            obj, _ = read("session", "")
            target = obj.transfer if transfer else obj
            assert (target.application, target.terminology) == answers
            assert target.finding is target.evidence is None
            state = (await api.get(snapshot)).json()
            state = state["assessment"] if transfer else state
            assert state["state"] == "TERMINOLOGY_SUBMITTED" and "diagnosis" not in state
            assert (await api.post(path+"evaluate")).status_code == 200
            assert "attempts=1 outcome=success" in caplog.text
            assert caplog.text.count("application_recovery=miss") == 2
            assert "application_recovery=hit" in caplog.text
            assert "attempts=4 outcome=failure" in caplog.text
            monkeypatch.setattr(workflow, "Gemini", lambda: pytest.fail("duplicate inference"))
            # Lost response before continue: restore the committed diagnosis without scoring again.
            restored = (await api.get(snapshot)).json()
            assert (restored["assessment"] if transfer else restored)["state"] == "DIAGNOSIS_READY"
            assert (await api.post(path+"evaluate")).status_code == 409
            assert saved[1] == 5
            assert (await api.post(path+"continue")).status_code == 200
            assert (await api.post(path+"evaluate")).status_code == 409
            result = (await api.get(snapshot)).json()
            if transfer:
                assert result == {"stage": "complete"}
            else:
                assert result["diagnosis"]["outcome"] == "LIKELY_LANGUAGE_GAP"
            assert saved[1] == 6
    asyncio.run(run())
