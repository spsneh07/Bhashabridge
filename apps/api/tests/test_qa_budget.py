import json
import runpy
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock

import httpx
import pytest
from fastapi import FastAPI

from app import live, main
sys.path.insert(0, str(Path(__file__).resolve().parents[3]))
from scripts import provider_smoke_test as smoke
from scripts.qa_budget import CASES, INPUT, OUTPUT, Run, StopRun, plan

SCORES = [(2, 0, "LIKELY_LANGUAGE_GAP")]


def test_matrix_and_exclusive_files(tmp_path, monkeypatch):
    rows = plan().values()
    assert [sum(row[k] for row in rows) for k in
            ("expected", "cap", "max_count_requests", "reserve_nusd", "seconds")] == [
                72, 96, 96, 530841600, 3600]
    run = Run(tmp_path, "A1")
    run.log.write_text("prior")
    monkeypatch.setattr("scripts.qa_budget.uuid4", lambda: Mock(hex=run.id))
    with pytest.raises(FileExistsError):
        Run(tmp_path, "A1")
    assert run.log.read_text() == "prior"


def usage(event, retries=0):
    return dict(call_id=event["call_id"], operation=event["operation"], axis=event["axis"],
                schema=event["schema"], model=event["model"], provider="google-genai",
                retries=retries, input_tokens=event["input"], tokens=event["input"] + event["output"])


def reserve(run):
    return run.reserve(run.case.model, "questions", "none")


@pytest.mark.parametrize("case", ["A1", "B1"])
def test_concurrent_requests_fail_closed(tmp_path, case):
    run = Run(tmp_path, case)

    def race(_):
        try:
            return reserve(run)
        except StopRun:
            return None

    with ThreadPoolExecutor(8) as pool:
        assert sum(bool(r) for r in pool.map(race, range(16))) == 1
    assert run.count == 1 and run.closed
    assert run.remaining == (run.case.cap - 1) * run.case.reservation


@pytest.mark.parametrize("limit", ["requests", "cost", "time", "model", "transient"])
@pytest.mark.parametrize("case", ["A1", "B1"])
def test_limits(tmp_path, limit, case):
    run = Run(tmp_path, case)
    model = run.case.model
    if limit == "requests":
        for _ in range(run.case.cap):
            run.finish(reserve(run))
        run.remaining = run.case.reservation
    elif limit == "cost":
        run.remaining = run.case.reservation - 1
    elif limit == "time":
        run.deadline = 0
    elif limit == "model":
        model = "offline-mock"
    else:
        for transient in [True, False, True, True]:
            run.finish(reserve(run), transient)
    with pytest.raises(StopRun):
        run.reserve(model, "bridgecheck", "application")
    assert run.closed


@pytest.mark.parametrize("defect", ["none", "mock", "truncated", "run", "count", "model", "axis", "scores", "review", "translation", "localization_review", "diagnosis"])
def test_acceptance(tmp_path, defect):
    run = Run(tmp_path, "A1")
    calls = []
    schemas = ["Review", "Translation", "Review", "Semantics", "Recognition"]
    for i, name in enumerate(["review", "translation", "localization_review", "diagnosis"]):
        if defect == name:
            schemas[i] = "SelectedPair"
    for op, axis in [("questions", "none")] * 3 + [
            ("bridgecheck", "application"), ("bridgecheck", "terminology")]:
        ordinal = 1 + sum(c["operation"] == op for c in calls)
        event = run.reserve(run.case.model, op, axis, f"{int(op == 'questions'):024x}:{ordinal}", schemas.pop(0))
        event.update(count_status=200, upstream_status=200, counted=200, input=200, output=20, version=run.case.model)
        calls.append(usage(event))
        if defect == "model":
            event["version"] = "offline-mock"
        if defect == "axis":
            event["axis"] = "none"
        run.finish(event)
    if defect == "truncated":
        run.log.write_text("")
    if defect == "mock":
        run.events.clear()
    if defect == "none":
        assert run.accept(run.id, 5, SCORES, calls)["status"] == "PASS"
        with pytest.raises(StopRun):
            run.accept(run.id, 5, SCORES, calls)
    else:
        with pytest.raises(StopRun):
            run.accept("stale" if defect == "run" else run.id, 4 if defect == "count" else 5,
                       [] if defect == "scores" else SCORES, calls)
        assert not (run.folder / "acceptance.json").exists()


@pytest.fixture
def launcher(monkeypatch, tmp_path):
    scripts = Path(__file__).resolve().parents[3] / "scripts"
    monkeypatch.syspath_prepend(str(scripts))
    monkeypatch.setattr(main, "app", FastAPI())
    monkeypatch.setattr(live.Gemini, "allow_recovery", live.Gemini.allow_recovery)
    monkeypatch.setattr(live.Gemini, "ask", live.Gemini.ask)
    monkeypatch.setattr(live.Gemini, "_request", live.Gemini._request)
    monkeypatch.setenv("GEMINI_API_KEY", "mocked-no-network")
    monkeypatch.setenv("GEMINI_MODEL", CASES["A1"].model)
    monkeypatch.setenv("BRIDGE_ENV", "test")
    env = runpy.run_path(str(scripts / "instrumented_live_api.py"))
    run = env["Run"](tmp_path, "A1")
    env["bounded_request"].__globals__["run"] = run
    return env


@pytest.mark.parametrize("fault", ["none", "large", "unknown", "output", "transient", "quota",
                                   "recovered", "read_once", "read_twice", "count_timeout"])
def test_sdk_boundary(launcher, monkeypatch, fault):
    launcher = launcher["bounded_request"].__globals__["run"]
    calls = []

    async def handle(self, request):
        calls.append(request.url.path.split(":")[-1])
        assert request.extensions["timeout"]["read"] == live.REQUEST_SECONDS
        body = json.loads(request.content)
        if calls[-1] == "countTokens":
            if fault == "count_timeout":
                raise httpx.ReadTimeout("mock")
            assert body["generateContentRequest"]["generationConfig"]["maxOutputTokens"] == OUTPUT
            return httpx.Response(200, json={} if fault == "unknown" else
                                  {"totalTokens": INPUT + 1 if fault == "large" else 32})
        assert calls[-2:] == ["countTokens", "generateContent"]
        if fault == "read_twice" or (fault == "read_once" and calls.count("generateContent") == 1):
            raise httpx.ReadTimeout("mock")
        if fault == "recovered" and calls.count("generateContent") == 1:
            return httpx.Response(503, json={"error": {"code": 503, "message": "mock"}})
        if fault in ("transient", "quota"):
            code = 503 if fault == "transient" else 429
            return httpx.Response(code, json={"error": {"code": code, "message": "mock"}})
        return httpx.Response(200, json={
            "modelVersion": launcher.case.model,
            "usageMetadata": {"promptTokenCount": 32,
                              "totalTokenCount": 33 + (OUTPUT if fault == "output" else 0)},
            "candidates": [{"content": {"parts": [{"text": "{}"}]}}],
        })

    monkeypatch.setattr(httpx.AsyncHTTPTransport, "handle_async_request", handle)
    monkeypatch.setattr(live, "sleep", lambda _: None)
    ai = live.Gemini()
    kwargs = dict(model=ai.model, contents="synthetic", config=live.types.GenerateContentConfig())
    if fault in ("recovered", "read_once"):
        from app.models import Strict

        class Review(Strict):
            pass

        ai.trace.operation = "questions"
        ai.ask("synthetic", {}, Review)
        ai.ask("synthetic", {}, Review)
        assert [c["retries"] for c in ai.calls] == [1, 0]
        assert len(launcher.events) == launcher.count == ai.trace.attempts == 3
        assert ai.trace.retries == 1 and launcher.streak == 0 and not launcher.closed
        assert launcher.remaining == (launcher.case.cap - 3) * launcher.case.reservation
        assert "input" not in launcher.events[0]
        launcher.reconcile(ai.calls)
    elif fault in ("read_twice", "count_timeout"):
        with pytest.raises(TimeoutError):
            ai.generate(None, **kwargs)
        repeated = fault == "read_twice"
        expected = 2 if repeated else 1
        assert launcher.closed and launcher.streak == (2 if repeated else 0)
        assert launcher.count == len(launcher.events) == ai.trace.attempts == expected
        assert ai.trace.retries == ai.retries == expected - 1
        assert launcher.remaining == (launcher.case.cap - expected) * launcher.case.reservation
        assert calls == (["countTokens", "generateContent"] * 2 if repeated else ["countTokens"])
    elif fault == "none":
        assert ai.generate(None, **kwargs).text == "{}"
        assert calls == ["countTokens", "generateContent"]
        assert launcher.events[0]["input"] == 32
    else:
        with pytest.raises(Exception):
            ai.generate(None, **kwargs)
        assert launcher.closed
        expected = 0 if fault in ("large", "unknown") else 2 if fault == "transient" else 1
        assert calls.count("generateContent") == expected
        assert calls.count("countTokens") == max(1, expected)


def test_kill_after_terminate_timeout():
    worker = Mock()
    worker.is_alive.side_effect = [True, False]
    smoke._stop_worker(worker)
    worker.kill.assert_called_once()
    assert [call.args for call in worker.join.call_args_list] == [(1,), (1,)]


@pytest.mark.parametrize("case,defect", [(key, "clean") for key in CASES] + [
    (key, defect) for key in ("A1", "B1") for defect in (
        "provenance", "fabricated", "unrelated", "attribution", "tokens", "input", "thinking",
        "duplicate", "duplicate_id", "orphan", "failed_usage", "missing_count", "changed_count", "wrong_schema",
        "wrong_axis", "mock", "recovered", "connection", "repair", "fake_repair", "early_success",
        "missing_repair", "double_repair", "foreign_trace", "late_repair", "wrong_repair_axis",
        "unverified", "stray_marker", "repair_retry", "invalid_failure", "terminal_failure", "duplicate_repair", "wrong_ordinal",
        "version", "event_model", "finding_model", "generated", "fresh", "over_input", "over_output",
        "bad_identity", "reservation", "deadline", "source", "concept", "trace_reuse", "two_retries",
        "three_retries", "balance", "split_trace", "failed_reservation")]
    + [("B1", defect) for defect in (
        "missing_first", "missing_middle", "missing_last", "missing_all", "reordered", "misattributed",
        "parent_missing", "child_construction", "child_model", "child_live", "foreign_setup", "swap_reviews",
        "child_source", "child_concept", "ledger_identity", "transfer_retry", "log", "independent_retries", "evaluation_retries")]
    + [("B1", "independent_repairs"), ("B1", "cross_phase"), ("B1", "partial_history")])
def test_assessment_gate(launcher, tmp_path, case, defect):
    ns = launcher["accept"].__globals__
    run = ns["Run"](tmp_path, case)
    ns["run"] = run
    model = run.case.model
    ns["require_local_qa"] = lambda request: None
    ns["insights"] = lambda s: SimpleNamespace(state="complete",
                                               baseline=SimpleNamespace(misconception="distance_as_speed"))
    calls = []

    def record(operation, axis="none", schema=None):
        schema = schema or {"application": "Semantics", "terminology": "Recognition"}[axis]
        trace = ("questions", "bridgecheck", "lesson", "other", "bridgeback").index(operation)
        ordinal = 1 + sum(e["operation"] == operation for e in run.events)
        if schema == "SpanRepair" and defect == "foreign_trace":
            trace = 9
        if schema == "SpanRepair" and defect == "wrong_ordinal":
            ordinal += 5
        if operation == "other" and defect == "swap_reviews":
            ordinal = 4 - ordinal
        if operation == "other" and defect == "foreign_setup" and ordinal == 1:
            trace, ordinal = 9, 9
        if operation == "questions" and defect == "split_trace" and ordinal == 2:
            trace = 9
        if operation == "questions" and defect == "trace_reuse":
            trace = 1
        identity = f"{trace:024x}:{ordinal}"
        if defect == "bad_identity" and not calls:
            identity = "invalid"
        retry = (schema == "SpanRepair" if defect == "repair_retry" else
                 run.count == 1 and defect not in ("clean", "missing_repair", "double_repair"))
        if defect in ("two_retries", "three_retries", "independent_retries"):
            retry = (operation == "questions" and (schema == "Review" or defect == "three_retries")
                     or defect == "independent_retries" and operation == "bridgecheck")
        if defect == "evaluation_retries":
            retry = operation == "bridgecheck"
        if defect == "transfer_retry":
            retry = operation == "other" and schema == "Translation"
        if retry and defect == "duplicate_id":
            identity = calls[0]["call_id"]
        if retry:
            failed = run.reserve(model, operation, axis, identity, schema)
            failed.update(counted=20, count_status=200,
                          upstream_status=None if defect == "connection" else 503)
            if defect in ("unrelated", "fabricated"):
                failed.update(operation="extension", schema="SelectedPair")
            if defect == "wrong_schema":
                failed.update(schema="Review")
            if defect == "wrong_axis":
                failed.update(axis="application")
            if defect == "early_success":
                failed.update(upstream_status=200)
            if defect == "failed_usage":
                failed.update(input=20)
            if defect == "changed_count":
                failed.update(counted=21)
            if defect == "missing_count":
                del failed["counted"]
            if defect == "duplicate":
                failed.update(attempt=1)
            if defect == "failed_reservation":
                failed["reserved_nusd"] = 0
            run.finish(failed, transient=True)
        event = run.reserve(model, operation, axis, identity, schema)
        event.update(count_status=200, upstream_status=200,
                     counted=20, input=20, output=10, version=model, output_tokens=7, thinking_tokens=3)
        if not calls and operation == "questions":
            if defect == "version":
                event["version"] = "wrong"
            if defect == "event_model":
                event["model"] = "wrong"
            if defect == "reservation":
                event["reserved_nusd"] = 0
            if defect == "over_input":
                event["counted"] = INPUT + 1
            if defect == "over_output":
                event["output_tokens"] = 9
        if defect == "ledger_identity" and operation == "lesson":
            event["call_id"] = f"{8:024x}:1"
        run.finish(event)
        call = usage(event, int(retry))
        call.update(output_tokens=event["output_tokens"], thinking_tokens=3)
        if retry:
            if defect == "attribution":
                calls[0]["retries"], call["retries"] = 1, 0
            if defect == "orphan":
                call["retries"] = 0
            if defect in ("tokens", "fabricated"):
                call["tokens"] = 101
            if defect in ("input", "fabricated"):
                call["input_tokens"] = 99
            if defect == "thinking":
                call["thinking_tokens"] = 2
            if defect == "mock":
                call["provider"] = "mock"
        calls.append(call)

    def attempt(score):
        c, t, outcome = score
        finding = SimpleNamespace(concept=SimpleNamespace(score=c), terminology=SimpleNamespace(score=t),
                                  outcome=outcome, provider=model, concept_id=run.case.concept, source_id="S1")
        return SimpleNamespace(live=True, generated=True, construction="deterministic", finding=finding,
                               language=run.case.language, fresh_demo=True, calls=calls.copy(),
                               pair=SimpleNamespace(concept=run.case.concept, excerpt_id="S1"))

    generation = 1 if case in ("C1", "C4") else 3
    schemas = ["Review"] if generation == 1 else ["Review", "Translation", "Review"]
    for schema in schemas:
        record("questions", schema=schema)
    record("bridgecheck", "application")
    if defect in ("repair", "fake_repair", "missing_repair", "double_repair", "foreign_trace",
                  "late_repair", "wrong_repair_axis", "unverified", "repair_retry", "invalid_failure",
                  "independent_repairs", "cross_phase", "duplicate_repair", "wrong_ordinal", "evaluation_retries"):
        if defect != "fake_repair":
            calls[-1]["initial_failure"] = ["reason" if defect == "invalid_failure" else "student_answer_span"]
        if defect not in ("missing_repair", "late_repair", "cross_phase"):
            record("bridgecheck", "terminology" if defect == "wrong_repair_axis" else "application", "SpanRepair")
            if defect != "unverified":
                calls[-1]["repaired"] = True
    if defect == "duplicate_repair":
        record("bridgecheck", "application", "SpanRepair")
        calls[-1]["repaired"] = True
    record("bridgecheck", "terminology")
    if defect in ("double_repair", "terminal_failure"):
        calls[-1]["initial_failure"] = ["source_key"]
    if defect in ("double_repair", "late_repair"):
        record("bridgecheck", "terminology" if defect == "double_repair" else "application", "SpanRepair")
        calls[-1]["repaired"] = True
    if defect == "stray_marker":
        calls[-1]["repaired"] = True
    scores = [SCORES[0] if case in ("A1", "C1", "C4") else
              (0, 2, "POSSIBLE_CONCEPT_GAP") if case in ("C2", "C5") else
              (0, 0, "POSSIBLE_MIXED_GAP")]
    session = attempt(scores[0])
    session.state, session.transfer = ns["State"].DIAGNOSIS_READY, None
    if case != "A1":
        if not scores[0][0]:
            record("lesson", schema="Plan")
        for schema in schemas:
            record("other", schema=schema)
        session.calls = calls.copy()
        calls = calls[-1:] if defect == "partial_history" else calls[-generation:]
        record("bridgeback", "application")
        if defect == "cross_phase":
            record("bridgeback", "application", "SpanRepair")
            calls[-1]["repaired"] = True
        record("bridgeback", "terminology")
        if defect == "independent_repairs":
            calls[-1]["initial_failure"] = ["source_key"]
            record("bridgeback", "terminology", "SpanRepair")
            calls[-1]["repaired"] = True
        scores.append((2, 2, "UNDERSTANDING_DEMONSTRATED"))
        session.transfer = attempt(scores[1])
    ns["session"] = lambda: session
    if defect == "provenance":
        session.construction = None
    if defect in ("source", "child_source"):
        (session if defect == "source" else session.transfer).finding.source_id = "wrong"
    if defect in ("concept", "child_concept"):
        (session if defect == "concept" else session.transfer).finding.concept_id = "wrong"
    if defect == "finding_model":
        session.finding.provider = "mock"
    if defect == "generated":
        session.generated = False
    if defect == "fresh":
        session.fresh_demo = False
    if defect == "deadline":
        run.deadline = 0
    if defect == "balance":
        run.remaining += 1
    if defect == "log":
        run.log.write_text("")
    if case == "B1":
        child = session.transfer
        history = child.calls
        missing = ("missing_first", "missing_middle", "missing_last")
        if defect in missing:
            history.pop(missing.index(defect))
        if defect == "missing_all":
            del history[:3]
        if defect == "reordered":
            history[0], history[2] = history[2], history[0]
        if defect == "misattributed":
            history[0] = dict(history[0], operation="questions")
        if defect == "parent_missing":
            session.calls.pop()
        if defect == "child_construction":
            child.construction = None
        if defect == "child_model":
            child.finding.provider = "mock"
        if defect == "child_live":
            child.live = False
    if defect not in ("clean", "recovered", "connection", "repair", "repair_retry", "independent_repairs",
                      "two_retries", "independent_retries", "transfer_retry"):
        with pytest.raises(ns["HTTPException"]) as error:
            launcher["accept"](None, run.id, run.count, scores)
        assert error.value.status_code == 409 and run.closed
        assert not (run.folder / "acceptance.json").exists()
    else:
        assert launcher["accept"](None, run.id, run.count, scores)["status"] == "PASS"
        if case == "B1" and defect == "clean":
            with pytest.raises(ns["HTTPException"]) as error:
                launcher["accept"](None, run.id, run.count, scores)
            assert error.value.status_code == 409


def test_no_authorization_defaults_to_dry_run(monkeypatch):
    from scripts import provider_stage2_eval as stage2

    monkeypatch.setattr(smoke, "load_api_key", lambda: "mock")
    monkeypatch.setattr(smoke, "dry_run", lambda *args: 71)
    monkeypatch.setattr(stage2, "dry_run", lambda *args, **kwargs: 72)
    assert smoke.main([CASES["A1"].model]) == 71
    assert stage2.main([]) == 72
    with pytest.raises(SystemExit):
        smoke.main([CASES["A1"].model, "--authorize"])


def test_cleanup_fails_closed_if_kill_does_not_finish():
    worker = Mock()
    worker.is_alive.return_value = True
    with pytest.raises(RuntimeError, match="cleanup timed out"):
        smoke._stop_worker(worker)
    assert [call.args for call in worker.join.call_args_list] == [(1,), (1,)]


def test_stage1_live_qa_disables_execute_but_preserves_dry_run(capsys, monkeypatch):
    from scripts import stage1_live_qa

    monkeypatch.setattr(sys, "argv", ["stage1_live_qa.py"])
    assert stage1_live_qa.main() == 0
    assert "DRY_RUN" in capsys.readouterr().out

    monkeypatch.setattr(sys, "argv", ["stage1_live_qa.py", "--execute"])
    assert stage1_live_qa.main() == 2
    err = capsys.readouterr().err
    assert "disabled" in err and "instrumented_live_api.py" in err


def test_stage2_dry_run_validates_without_credential(capsys):
    from scripts import provider_stage2_eval as stage2

    assert stage2.dry_run(CASES["B1"].model, None, single_model=True) == 0
    out = capsys.readouterr().out
    assert "credential=absent" in out
    assert "network_requests=0" in out


def test_bounded_request_closes_run_under_lock(launcher):
    import ast
    from pathlib import Path

    source = (Path(__file__).resolve().parents[3] / "scripts" / "instrumented_live_api.py").read_text(encoding="utf-8")
    tree = ast.parse(source)
    # Verify no bare `run.closed = True` assignment exists outside a `with run.lock:` block
    with_nodes = [
        node for node in ast.walk(tree)
        if isinstance(node, ast.With)
        and any(isinstance(item.context_expr, ast.Attribute) and item.context_expr.attr == "lock" for item in node.items)
    ]
    assert any("run.closed" in ast.unparse(node) for node in with_nodes)
    assert "with run.lock:\n                run.closed = True" in source


def test_browser_summary_redacts_nested_evidence_sentinels():
    import subprocess
    from pathlib import Path

    root = Path(__file__).resolve().parents[3]
    stage2c = (root / "scripts" / "stage2c_browser_journey.mjs").read_text(encoding="utf-8")
    physics = (root / "scripts" / "physics_browser_journey.mjs").read_text(encoding="utf-8")
    chemistry = (root / "scripts" / "chemistry_browser_journey.mjs").read_text(encoding="utf-8")

    # Confirm none of the three runners assign raw baseline/reassessment objects
    assert "baseline: insData.baseline" not in stage2c
    assert "reassessment: insData.reassessment" not in stage2c
    assert "comparison: insData.comparison," not in stage2c
    assert "insData.baseline" not in physics
    assert "insData.reassessment" not in physics
    assert "insData.baseline" not in chemistry
    assert "insData.reassessment" not in chemistry

    # Extract and execute the exact allowlist snippet from stage2c_browser_journey.mjs via node
    start = stage2c.index("const allowAttempt =")
    end = stage2c.index("await page.screenshot(", start)
    snippet = stage2c[start:end]
    js = f"""
    const insData = {{
      state: "complete",
      sourcePage: 1,
      baseline: {{
        concept: 0,
        terminology: 0,
        outcome: "POSSIBLE_MIXED_GAP",
        misconception: "SENTINEL_RAW_MISCONCEPTION",
        applicationEvidence: {{
          response: "SENTINEL_BASE_RESPONSE",
          excerpt: "SENTINEL_BASE_EXCERPT",
          clarification: "SENTINEL_BASE_CLARIFICATION",
          reasoning: "SENTINEL_BASE_REASONING",
          source: "SENTINEL_BASE_SOURCE",
        }},
        terminologyEvidence: {{
          response: "SENTINEL_BASE_TERM_RESPONSE",
        }},
      }},
      reassessment: {{
        concept: 2,
        terminology: 2,
        outcome: "UNDERSTANDING_DEMONSTRATED",
        applicationEvidence: {{
          response: "SENTINEL_BB_RESPONSE",
          reasoning: "SENTINEL_BB_REASONING",
        }},
      }},
      comparison: {{
        concept: "improved",
        terminology: "improved",
        pattern: "both_improved",
        misconception: "no_longer_evidenced",
        extraSecret: "SENTINEL_EXTRA_COMPARISON",
      }},
    }};
    const summary = {{ steps: {{}} }};
    {snippet}
    console.log(JSON.stringify(summary.steps.insights));
    """
    proc = subprocess.run(["node", "-e", js], check=True, capture_output=True, text=True)
    raw = proc.stdout
    assert "SENTINEL_" not in raw
    parsed = json.loads(raw)
    assert parsed == {
        "state": "complete",
        "baseline": {"concept": 0, "terminology": 0, "outcome": "POSSIBLE_MIXED_GAP"},
        "reassessment": {"concept": 2, "terminology": 2, "outcome": "UNDERSTANDING_DEMONSTRATED"},
        "comparison": {
            "concept": "improved",
            "terminology": "improved",
            "pattern": "both_improved",
            "misconception": "no_longer_evidenced",
        },
        "sourcePage": 1,
    }


def _build_b1_session(run, ns):
    """Build a valid deterministic B1 session for adversarial mutation tests."""
    model = run.case.model
    calls = []
    traces = {}

    def record(operation, axis="none", schema="Semantics"):
        trace = traces.setdefault(operation, f"{len(traces) + 1:024x}")
        ordinal = sum(1 for c in calls if c["operation"] == operation) + 1
        identity = f"{trace}:{ordinal}"
        event = run.reserve(model, operation, axis, identity, schema)
        event.update(count_status=200, upstream_status=200,
                     counted=20, input=20, output=10, version=model, output_tokens=7, thinking_tokens=3)
        run.finish(event)
        call = usage(event, 0)
        call.update(output_tokens=7, thinking_tokens=3)
        calls.append(call)

    def attempt(score):
        c, t, outcome = score
        finding = SimpleNamespace(concept=SimpleNamespace(score=c), terminology=SimpleNamespace(score=t),
                                  outcome=outcome, provider=model, concept_id=run.case.concept, source_id="S1")
        return SimpleNamespace(live=True, generated=True, construction="deterministic", finding=finding,
                               language=run.case.language, fresh_demo=True, calls=[dict(x) for x in calls],
                               pair=SimpleNamespace(concept=run.case.concept, excerpt_id="S1"))

    for schema in ("Review", "Translation", "Review"):
        record("questions", schema=schema)
    record("bridgecheck", "application", "Semantics")
    record("bridgecheck", "terminology", "Recognition")
    base_score = (0, 0, "POSSIBLE_MIXED_GAP")
    session = attempt(base_score)
    session.state = ns["State"].DIAGNOSIS_READY
    record("lesson", schema="Plan")
    for schema in ("Review", "Translation", "Review"):
        record("other", schema=schema)
    session.calls = [dict(x) for x in calls]
    calls = [dict(x) for x in calls[-3:]]
    record("bridgeback", "application", "Semantics")
    record("bridgeback", "terminology", "Recognition")
    bb_score = (2, 2, "UNDERSTANDING_DEMONSTRATED")
    session.transfer = attempt(bb_score)
    return session, [base_score, bb_score]


@pytest.mark.parametrize("field", [
    "run_id", "attempt", "model", "operation", "axis", "reserved_nusd", "call_id", "schema",
])
def test_reconcile_rejects_coordinated_missing_reservation_field(launcher, tmp_path, field):
    ns = launcher["accept"].__globals__
    ns["require_local_qa"] = lambda request: None
    run = ns["Run"](tmp_path, "B1")
    ns["run"] = run
    session, scores = _build_b1_session(run, ns)
    ns["session"] = lambda: session
    # Delete field from BOTH reservation and event (coordinated corruption)
    del run.reservations[0][field]
    del run.events[0][field]
    with pytest.raises(ns["HTTPException"]) as error:
        launcher["accept"](None, run.id, run.count, scores)
    assert error.value.status_code == 409 and run.closed


@pytest.mark.parametrize("mutation", [
    "extra_key", "bool_attempt", "float_attempt", "wrong_attempt",
    "bool_reserved_nusd", "empty_call_id", "wrong_run_id",
])
def test_reconcile_rejects_extra_or_corrupted_reservation_fields(launcher, tmp_path, mutation):
    ns = launcher["accept"].__globals__
    ns["require_local_qa"] = lambda request: None
    run = ns["Run"](tmp_path, "A1")
    ns["run"] = run
    model = run.case.model
    calls = []
    for idx, (op, axis, schema) in enumerate([
        ("questions", "none", "Review"),
        ("questions", "none", "Translation"),
        ("questions", "none", "Review"),
        ("bridgecheck", "application", "Semantics"),
        ("bridgecheck", "terminology", "Recognition"),
    ], start=1):
        trace = f"{1 if op == 'questions' else 2:024x}"
        ordinal = idx if op == "questions" else idx - 3
        event = run.reserve(model, op, axis, f"{trace}:{ordinal}", schema)
        event.update(count_status=200, upstream_status=200,
                     counted=20, input=20, output=10, version=model, output_tokens=7, thinking_tokens=3)
        run.finish(event)
        call = usage(event, 0)
        call.update(output_tokens=7, thinking_tokens=3)
        calls.append(call)
    finding = SimpleNamespace(concept=SimpleNamespace(score=2), terminology=SimpleNamespace(score=0),
                              outcome="LIKELY_LANGUAGE_GAP", provider=model, concept_id=run.case.concept, source_id="S1")
    session = SimpleNamespace(live=True, generated=True, construction="deterministic", finding=finding,
                              language=run.case.language, fresh_demo=True, calls=calls, state=ns["State"].DIAGNOSIS_READY,
                              transfer=None, pair=SimpleNamespace(concept=run.case.concept, excerpt_id="S1"))
    ns["session"] = lambda: session
    if mutation == "extra_key":
        run.reservations[0]["extra"] = "unexpected"
    elif mutation == "bool_attempt":
        run.reservations[0]["attempt"] = True
        run.events[0]["attempt"] = True
    elif mutation == "float_attempt":
        run.reservations[0]["attempt"] = 1.0
        run.events[0]["attempt"] = 1.0
    elif mutation == "wrong_attempt":
        run.reservations[0]["attempt"] = 2
        run.events[0]["attempt"] = 2
    elif mutation == "bool_reserved_nusd":
        run.reservations[0]["reserved_nusd"] = float(run.case.reservation)
        run.events[0]["reserved_nusd"] = float(run.case.reservation)
    elif mutation == "empty_call_id":
        run.reservations[0]["call_id"] = ""
        run.events[0]["call_id"] = ""
    elif mutation == "wrong_run_id":
        run.reservations[0]["run_id"] = "other"
        run.events[0]["run_id"] = "other"
    with pytest.raises(ns["HTTPException"]) as error:
        launcher["accept"](None, run.id, run.count, [(2, 0, "LIKELY_LANGUAGE_GAP")])
    assert error.value.status_code == 409 and run.closed


@pytest.mark.parametrize("key,bad_value", [
    ("retries", False),
    ("tokens", 30.0),
    ("input_tokens", 20.0),
    ("output_tokens", 7.0),
    ("thinking_tokens", 3.0),
])
def test_b1_transfer_history_rejects_type_substitution(launcher, tmp_path, key, bad_value):
    ns = launcher["accept"].__globals__
    ns["require_local_qa"] = lambda request: None
    run = ns["Run"](tmp_path, "B1")
    ns["run"] = run
    session, scores = _build_b1_session(run, ns)
    # Substitute scalar type in parent overlap only (Python == would accept it)
    session.calls[-3][key] = bad_value
    ns["session"] = lambda: session
    with pytest.raises(ns["HTTPException"]) as error:
        launcher["accept"](None, run.id, run.count, scores)
    assert error.value.status_code == 409 and run.closed


def test_strict_equal_recursive():
    from scripts.qa_budget import strict_equal

    assert strict_equal({"a": [1, {"b": True}]}, {"a": [1, {"b": True}]})
    assert not strict_equal(True, 1)
    assert not strict_equal(False, 0)
    assert not strict_equal(1, 1.0)
    assert not strict_equal({"a": [1]}, {"a": [True]})
    assert not strict_equal({"a": [1.0]}, {"a": [1]})
    assert not strict_equal((1, 2), [1, 2])


@pytest.mark.parametrize("script_name", [
    "physics_browser_journey.mjs",
    "chemistry_browser_journey.mjs",
])
def test_candidate_browser_summary_allowlists_comparison(script_name):
    import subprocess
    from pathlib import Path

    root = Path(__file__).resolve().parents[3]
    text = (root / "scripts" / script_name).read_text(encoding="utf-8")
    assert "summary.steps.comparison = insData.comparison;" not in text
    start = text.index("summary.steps.comparison =")
    end = text.index(": null;", start) + len(": null;")
    snippet = text[start:end]
    js = f"""
    const testCase = (cmp) => {{
      const insData = {{ comparison: cmp }};
      const summary = {{ steps: {{}} }};
      {snippet}
      return summary.steps.comparison;
    }};
    console.log(JSON.stringify({{
      populated: testCase({{
        concept: "improved",
        terminology: "unchanged",
        pattern: "concept_only",
        misconception: "no_longer_evidenced",
        rawEvidence: "SENTINEL_RAW_EVIDENCE",
        extra: {{ nested: "SENTINEL_NESTED" }},
      }}),
      empty: testCase(null),
    }}));
    """
    proc = subprocess.run(["node", "-e", js], check=True, capture_output=True, text=True)
    assert "SENTINEL_" not in proc.stdout
    assert json.loads(proc.stdout) == {
        "populated": {
            "concept": "improved",
            "terminology": "unchanged",
            "pattern": "concept_only",
            "misconception": "no_longer_evidenced",
        },
        "empty": None,
    }


def _make_a1_retry_session(run, ns, state):
    """Reproduce the exact 5F.6A.1 A1 retry sequence (503->200 on Review)."""
    model = run.case.model
    q_trace = f"{1:024x}"
    b_trace = f"{2:024x}"
    # Attempt 1: questions/Review 503
    f1 = run.reserve(model, "questions", "none", f"{q_trace}:1", "Review")
    f1.update(count_status=200, upstream_status=503, counted=1065, duration_ms=3969)
    run.finish(f1, transient=True)
    # Attempt 2: questions/Review 200 (retry of :1)
    calls = []
    for cid, op, axis, schema, inp, out, retries in [
        (f"{q_trace}:1", "questions", "none", "Review", 1065, 24, 1),
        (f"{q_trace}:3", "questions", "none", "Translation", 178, 75, 0),
        (f"{q_trace}:4", "questions", "none", "Review", 216, 24, 0),
        (f"{b_trace}:1", "bridgecheck", "application", "Semantics", 834, 151, 0),
        (f"{b_trace}:2", "bridgecheck", "terminology", "Recognition", 442, 51, 0),
    ]:
        ev = run.reserve(model, op, axis, cid, schema)
        ev.update(count_status=200, upstream_status=200, counted=inp, input=inp, output=out,
                  version=model, output_tokens=out, thinking_tokens=None, duration_ms=1500)
        run.finish(ev)
        c = usage(ev, retries)
        c.update(output_tokens=out, thinking_tokens=None)
        calls.append(c)
    finding = SimpleNamespace(concept=SimpleNamespace(score=2), terminology=SimpleNamespace(score=0),
                              outcome="LIKELY_LANGUAGE_GAP", provider=model, concept_id=run.case.concept, source_id="S1")
    return SimpleNamespace(live=True, generated=True, construction="deterministic", finding=finding,
                           language=run.case.language, fresh_demo=True, calls=calls, state=state,
                           transfer=None, pair=SimpleNamespace(concept=run.case.concept, excerpt_id="S1"))


def test_a1_accepts_intervention_ready_after_503_retry(launcher, tmp_path):
    ns = launcher["accept"].__globals__
    ns["require_local_qa"] = lambda request: None
    run = ns["Run"](tmp_path, "A1")
    ns["run"] = run
    session = _make_a1_retry_session(run, ns, ns["State"].INTERVENTION_READY)
    ns["session"] = lambda: session
    res = launcher["accept"](None, run.id, run.count, [(2, 0, "LIKELY_LANGUAGE_GAP")])
    assert res["status"] == "PASS" and res["count"] == 6 and res["case"] == "A1"


@pytest.mark.parametrize("bad_state", ["CLARIFICATION_PENDING", "TERMINOLOGY_SUBMITTED"])
def test_a1_rejects_invalid_state_with_sanitized_reason(launcher, tmp_path, caplog, bad_state):
    ns = launcher["accept"].__globals__
    ns["require_local_qa"] = lambda request: None
    run = ns["Run"](tmp_path, "A1")
    ns["run"] = run
    session = _make_a1_retry_session(run, ns, getattr(ns["State"], bad_state))
    ns["session"] = lambda: session
    with caplog.at_level("WARNING", logger="bridge.qa"):
        with pytest.raises(ns["HTTPException"]) as error:
            launcher["accept"](None, run.id, run.count, [(2, 0, "LIKELY_LANGUAGE_GAP")])
    assert error.value.status_code == 409 and run.closed
    assert any(f"accept_rejected run_id={run.id} case=A1 reason=a1_state" in rec.message for rec in caplog.records)


def test_accept_sanitizes_non_enum_stoprun_reason(launcher, tmp_path, caplog):
    ns = launcher["accept"].__globals__
    ns["require_local_qa"] = lambda request: None
    run = ns["Run"](tmp_path, "A1")
    ns["run"] = run
    session = _make_a1_retry_session(run, ns, ns["State"].INTERVENTION_READY)
    session.application = "SENTINEL_RAW_LEARNER_TEXT"
    ns["session"] = lambda: session

    def boom(*args, **kwargs):
        raise ns["StopRun"]("SENTINEL_RAW_LEARNER_TEXT")

    run.accept = boom
    with caplog.at_level("WARNING", logger="bridge.qa"):
        with pytest.raises(ns["HTTPException"]) as error:
            launcher["accept"](None, run.id, run.count, [(2, 0, "LIKELY_LANGUAGE_GAP")])
    assert error.value.status_code == 409
    joined = " ".join(rec.message for rec in caplog.records)
    assert "SENTINEL_" not in joined
    assert any(f"accept_rejected run_id={run.id} case=A1 reason=gate_closed" in rec.message for rec in caplog.records) if False else (
        f"accept_rejected run_id={run.id} case=A1 reason=gate_closed" in joined
    )


def test_qa_budget_rejects_selected_pair_substitution_on_c1(launcher, tmp_path):
    ns = launcher["accept"].__globals__
    ns["require_local_qa"] = lambda request: None
    ns["insights"] = lambda s: SimpleNamespace(state="complete", baseline=SimpleNamespace(misconception=None))
    run = ns["Run"](tmp_path, "C1")
    ns["run"] = run
    model = run.case.model
    calls = []
    for idx, (op, axis, schema) in enumerate([
        ("questions", "none", "SelectedPair"),
        ("questions", "none", "Review"),
        ("bridgecheck", "application", "Semantics"),
        ("bridgecheck", "terminology", "Recognition"),
        ("other", "none", "Review"),
        ("bridgeback", "application", "Semantics"),
        ("bridgeback", "terminology", "Recognition"),
    ], start=1):
        ev = run.reserve(model, op, axis, f"{idx:024x}:1", schema)
        ev.update(count_status=200, upstream_status=200, counted=20, input=20, output=10,
                  version=model, output_tokens=7, thinking_tokens=3)
        run.finish(ev)
        calls.append(dict(
            call_id=ev["call_id"], provider="google-genai", model=model,
            operation=op, axis=axis, schema=schema, retries=0,
            input_tokens=20, tokens=30, output_tokens=7, thinking_tokens=3,
        ))
    scores = [(2, 0, "LIKELY_LANGUAGE_GAP"), (2, 2, "UNDERSTANDING_DEMONSTRATED")]
    def mk(sc):
        return SimpleNamespace(
            live=True, generated=True, construction="deterministic", language="en", fresh_demo=True,
            pair=SimpleNamespace(concept="ohms_law", excerpt_id="S1"),
            finding=SimpleNamespace(concept=SimpleNamespace(score=sc[0]), terminology=SimpleNamespace(score=sc[1]),
                                    outcome=sc[2], provider=model, concept_id="ohms_law", source_id="S1"),
            calls=calls.copy(),
        )
    s = mk(scores[0])
    s.transfer = mk(scores[1])
    s.calls = calls[:5]
    s.transfer.calls = calls[4:]
    ns["session"] = lambda: s
    with pytest.raises(ns["HTTPException"]) as exc:
        launcher["accept"](None, run.id, run.count, scores)
    assert exc.value.status_code == 409 and run.closed

@pytest.mark.parametrize("fault", ["none", "retry", "invalid", "large", "output", "twice", "expired"])
def test_custom_journey(launcher, tmp_path, monkeypatch, capsys, fault):
    assert not live.Gemini.allow_recovery
    from app.questions import RUBRIC

    env = launcher["main"].__globals__
    monkeypatch.setitem(env, "ROOT", tmp_path)
    monkeypatch.setenv("BRIDGE_GATEWAY_TOKEN", "x" * 32)
    monkeypatch.setattr(live, "sleep", lambda _: None)
    calls = []

    async def handle(self, request):
        body = json.loads(request.content)
        calls.append(request.url.path.split(":")[-1])
        if calls[-1] == "countTokens":
            if fault == "expired":
                env["run"].deadline = 0
            return httpx.Response(200, json={"totalTokens": INPUT + 1 if fault == "large" else 42})
        if fault == "twice" or (fault == "retry" and len(calls) == 2):
            raise httpx.ReadTimeout("private-sentinel")
        data = json.loads(body["contents"][0]["parts"][0]["text"])
        title = body["generationConfig"]["responseJsonSchema"]["title"]
        if title == "SelectedPair":
            scenario = data["required_scenario"]
            c = scenario["concentrations"]
            a, b = sorted(c, key=c.get)
            result = dict(scenario=scenario, concept="osmosis",
                          application=f"At equal pressure, a selective membrane separates chamber {a} ({c[a]}% sugar) "
                                      f"and chamber {b} ({c[b]}% sugar). Only water crosses. Which way is net water flow and why?",
                          terminology="Which process moves water toward higher solute concentration? A) osmosis B) evaporation C) filtration",
                          expected_application=data["authoritative_answer"], term="osmosis", variants=["osmosis"],
                          misconceptions={"reversed_gradient": "Water moves toward lower sugar concentration"},
                          rubric=RUBRIC, excerpt_id=data["source"]["excerpt_id"],
                          quote="private-sentinel" if fault == "invalid" else data["source"]["text"])
        elif title == "Review":
            result = dict(grounded=True, independent=True, safe=True)
        elif title == "Semantics":
            direction, reason = data["answer"].split(" because ")
            result = dict(source_key="S1", relevant=True, supports_rule=True,
                          student_answer_span=direction, prediction=direction.split(" to ")[1], prediction_correct=True,
                          reasoning_present=True, reasoning_quote=reason, reasoning="correct",
                          misconception=None, contradictory=False, unsupported_guess=False)
        else:
            assert title == "Recognition"
            result = dict(source_key="S1", relevant=True, supports_rule=True,
                          student_answer_span="evaporation", status="incorrect")
        return httpx.Response(200, json={
            "modelVersion": env["CUSTOM"].model,
            "usageMetadata": {"promptTokenCount": 42, "totalTokenCount": 43 + (OUTPUT if fault == "output" else 0)},
            "candidates": [{"content": {"parts": [{"text": json.dumps(result)}]}}],
        })

    monkeypatch.setattr(httpx.AsyncHTTPTransport, "handle_async_request", handle)
    args = ["--custom-material", "--authorize-live", "CUSTOM", "--verified-billing"]
    trace = live.current_trace.get()
    if fault in ("none", "retry"):
        launcher["main"](args)
    else:
        with pytest.raises(SystemExit) as err:
            launcher["main"](args)
        assert err.value.code == 1
    run = env["run"]
    count = {"none": 4, "retry": 5, "twice": 2}.get(fault, 1)
    assert run.closed and live.current_trace.get() is trace
    assert run.count == len(run.events) == count
    assert run.remaining == (6 - count) * run.case.reservation
    assert calls == (["countTokens"] if fault in ("large", "expired") else ["countTokens", "generateContent"] * count)
    result = run.folder / "acceptance.json"
    if fault in ("none", "retry"):
        evidence = json.loads(result.read_text())
        assert evidence["construction"] == "SelectedPair" and evidence["origin"] == "pasted"
        assert evidence["transfer"] == "unsupported" and evidence["scores"] == [list(SCORES[0])]
        assert evidence["reserved_nusd"] == count * run.case.reservation
    else:
        assert not result.exists()
    output = capsys.readouterr()
    saved = output.out + output.err + "".join(p.read_text() for p in run.folder.iterdir())
    for private in ("private-sentinel", "mocked-no-network", "evaporation", "Water moves from", "selectively permeable"):
        assert private not in saved


def test_custom_authorization(launcher, tmp_path, monkeypatch, capsys):
    monkeypatch.setenv("BRIDGE_GATEWAY_TOKEN", "x" * 32)
    monkeypatch.setattr(httpx.AsyncHTTPTransport, "handle_async_request", lambda *_: pytest.fail("network"))
    cli = launcher["main"]
    cli(["--custom-material"])
    assert json.loads(capsys.readouterr().out) == plan(custom_material=True)
    path = tmp_path / "fixture.txt"
    path.write_text("private-sentinel")
    auth = ["--authorize-live", "CUSTOM", "--verified-billing"]
    for args in (auth, ["--custom-material", "--authorize-live", "CUSTOM"],
                 ["--custom-material", "--authorize-live", "A1", "--verified-billing"],
                 ["--custom-material", "--material-file", str(path), *auth]):
        with pytest.raises(SystemExit) as err:
            cli(args)
        assert err.value.code == 2
    assert "private-sentinel" not in capsys.readouterr().err
    monkeypatch.setenv("GEMINI_MODEL", "unapproved")
    with pytest.raises(SystemExit) as err:
        cli(["--custom-material", *auth])
    assert err.value.code == 2
    with pytest.raises(StopRun):
        Run(tmp_path, "CUSTOM")


@pytest.mark.parametrize("limit", ["cap", "cost", "time"])
def test_custom_limits_before_dispatch(launcher, tmp_path, monkeypatch, limit):
    env = launcher["main"].__globals__
    run = env["Run"](tmp_path, "CUSTOM", custom_material=True)
    monkeypatch.setitem(env, "run", run)
    monkeypatch.setattr(httpx.AsyncHTTPTransport, "handle_async_request", lambda *_: pytest.fail("network"))
    if limit == "time":
        run.deadline = 0
    elif limit == "cost":
        run.remaining = run.case.reservation - 1
    else:
        for _ in range(run.case.cap):
            run.finish(run.reserve(run.case.model, "questions", "none"))
    before = run.count
    ai = live.Gemini()
    ai.trace.operation = "questions"
    config = live.types.GenerateContentConfig(response_json_schema={"title": "SelectedPair"})
    with pytest.raises(env["StopRun"]):
        ai.generate(None, model=ai.model, contents="synthetic", config=config)
    assert run.closed and run.count == before


def test_custom_file_ingestion(launcher, tmp_path):
    from pypdf import PdfWriter
    from pypdf.generic import DecodedStreamObject, DictionaryObject, NameObject

    path = tmp_path / "synthetic.txt"
    path.write_text(launcher["PASSAGE"])
    load = launcher["custom_document"]
    assert load(path) == load(None)
    path = path.with_suffix(".pdf")
    writer = PdfWriter()
    page = writer.add_blank_page(2000, 400)
    font = DictionaryObject({NameObject("/Type"): NameObject("/Font"),
                             NameObject("/Subtype"): NameObject("/Type1"),
                             NameObject("/BaseFont"): NameObject("/Helvetica")})
    page[NameObject("/Resources")] = DictionaryObject({
        NameObject("/Font"): DictionaryObject({NameObject("/F1"): font})})
    stream = DecodedStreamObject()
    stream.set_data(f'BT /F1 10 Tf 0 20 Td ({launcher["PASSAGE"]}) Tj ET'.encode())
    page[NameObject("/Contents")] = writer._add_object(stream)
    writer.write(path)
    assert load(path).origin == "pdf"
    path.write_bytes(b"invalid")
    with pytest.raises(live.Problem):
        load(path)


def test_verdict_log_is_separate_and_allowlisted(launcher, monkeypatch):
    from app.questions import predefined
    from app.semantic import Semantics, observe

    record = launcher["record_verdict"]
    run = record.__globals__["run"]
    before = run.snapshot()
    secret = "private synthetic text 654321"
    obs = Semantics(source_key="S1", relevant=True, supports_rule=True, student_answer_span=secret,
                    prediction=secret, prediction_correct=True, reasoning_present=False,
                    reasoning_quote=None, reasoning="unknown", misconception=None,
                    contradictory=False, unsupported_guess=False)
    ai = SimpleNamespace(trace=SimpleNamespace(operation="bridgeback", id="test", attempts=0),
                         calls=[{}], axis="application")
    monkeypatch.setitem(record.__globals__, "original_ask", lambda *args: obs)
    ai.ask = lambda *args: launcher["tracked_ask"](ai, *args)
    assert observe(predefined("derivative"), secret, None, ai, True).status == "ambiguous"
    for i in range(4):
        fields = ["bridgecheck", "correct", "SUPPORTED", None]
        fields[i] = secret
        record(*fields)
    assert json.loads((run.folder / "verdicts.jsonl").read_text()) == dict(
        operation="bridgeback", axis="application", status="ambiguous",
        reason="ADAPTER_OVERRIDE", adapter_reason="PREDICTION_PARSE")
    assert run.log.read_bytes() == b""
    assert run.count == before["count"] == 0 and not run.events
    assert run.remaining == run.case.cap * run.case.reservation
