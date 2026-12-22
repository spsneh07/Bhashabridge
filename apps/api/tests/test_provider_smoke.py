import multiprocessing
import json
import sys
from pathlib import Path
from types import SimpleNamespace

import httpx
import pytest
from google.genai.errors import APIError


ROOT = Path(__file__).resolve().parents[3]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from scripts import provider_smoke_test as smoke


def mocked_worker_key():
    return "offline-worker-key"


def mocked_worker_runner(model, api_key):
    status = "pass" if model == "gemini-3.1-flash-lite" and api_key == "offline-worker-key" else "fail"
    return smoke.SmokeOutcome(
        model=model,
        status=status,
        category="none" if status == "pass" else "worker_input_mismatch",
        http_status=200,
        attempts=0,
        latency_ms=0,
        json_valid=False,
        schema_valid=False,
        evidence_copy_valid=False,
        source_grounded=False,
        scientific_correct=False,
        semantic_valid=False,
        input_tokens=None,
        output_tokens=None,
        thinking_tokens=None,
        total_tokens=None,
        estimated_cost_usd=None,
    )


def observation(**updates):
    body = {
        "source_key": "S1",
        "relevant": True,
        "supports_rule": True,
        "student_answer_span": "A से B",
        "prediction": "B",
        "prediction_correct": True,
        "reasoning_present": True,
        "reasoning_quote": "B में चीनी अधिक है",
        "reasoning": "correct",
        "misconception": None,
        "contradictory": False,
        "unsupported_guess": False,
    }
    body.update(updates)
    return body


def response(text=None):
    return SimpleNamespace(
        text=json.dumps(text or observation(), ensure_ascii=False),
        usage_metadata=SimpleNamespace(
            prompt_token_count=100,
            candidates_token_count=40,
            thoughts_token_count=5,
            total_token_count=145,
        ),
    )


class NoopAsyncContext:
    async def __aenter__(self):
        return self

    async def __aexit__(self, *_args):
        return False


def run_immediate(coroutine):
    try:
        while True:
            coroutine.send(None)
    except StopIteration as result:
        return result.value
    finally:
        coroutine.close()


def install_immediate_asyncio(monkeypatch, *, expire_deadline=False):
    deadlines = []

    def timeout(seconds):
        deadlines.append(seconds)

        class DeadlineContext(NoopAsyncContext):
            async def __aexit__(self, exc_type, exc, traceback):
                await super().__aexit__(exc_type, exc, traceback)
                if expire_deadline and exc_type is None:
                    raise TimeoutError
                return False

        return DeadlineContext()

    monkeypatch.setattr(smoke.asyncio, "run", run_immediate)
    monkeypatch.setattr(smoke.asyncio, "timeout", timeout)
    return deadlines


def build_fake_client(monkeypatch, *, result=None, failure=None, status=200):
    calls = []
    events = []
    options_seen = []

    class FakeClient:
        def __init__(self, **kwargs):
            self.options = kwargs["http_options"]
            options_seen.append(self.options)
            self.models = SimpleNamespace(generate_content=self.generate_content)
            self.aio = self

        def __enter__(self):
            events.append("sync_enter")
            return self

        def __exit__(self, *_args):
            events.append("sync_exit")

        async def __aenter__(self):
            events.append("async_enter")
            return self

        async def __aexit__(self, *_args):
            events.append("async_exit")

        async def generate_content(self, **kwargs):
            calls.append(kwargs)
            if status is not None:
                response_hook = self.options.async_client_args["event_hooks"]["response"][0]
                await response_hook(httpx.Response(status))
            if failure:
                raise failure
            return result or response()

    monkeypatch.setattr(smoke.genai, "Client", FakeClient)
    return calls, events, options_seen


def run_offline(monkeypatch, *, result=None, failure=None, status=200, **options):
    deadlines = install_immediate_asyncio(
        monkeypatch, expire_deadline=options.pop("expire_deadline", False)
    )
    calls, events, sdk_options = build_fake_client(
        monkeypatch, result=result, failure=failure, status=status
    )
    outcome = smoke.run_model(
        "gemini-3.1-flash-lite",
        "offline-test-key",
        progress=False,
        **options,
    )
    return outcome, calls, events, sdk_options, deadlines


def test_model_specific_temperature_configuration():
    for model in ("gemini-3.5-flash-lite", "gemini-3.8-flash"):
        config = smoke.generation_config(model, "offline task", smoke.Semantics)
        assert config.temperature is None
    control = smoke.generation_config(
        "gemini-3.1-flash-lite", "offline task", smoke.Semantics
    )
    assert control.temperature == 0


def test_success_uses_one_invocation_and_production_validation(monkeypatch):
    outcome, calls, events, options, deadlines = run_offline(monkeypatch)
    assert outcome.status == "pass"
    assert outcome.http_status == 200
    assert outcome.json_valid and outcome.schema_valid
    assert outcome.evidence_copy_valid and outcome.source_grounded
    assert outcome.scientific_correct and outcome.semantic_valid
    assert outcome.attempts == 1 and len(calls) == 1
    assert options[0].retry_options.attempts == 1
    assert options[0].timeout == 20_000
    assert deadlines == [smoke.EXECUTION_DEADLINE_SECONDS]
    assert events == ["sync_enter", "async_enter", "async_exit", "sync_exit"]
    assert outcome.input_tokens == 100
    assert outcome.output_tokens == 40
    assert outcome.thinking_tokens == 5
    assert outcome.total_tokens == 145
    assert outcome.estimated_cost_usd is not None


@pytest.mark.parametrize(
    "prediction",
    ["B", "towards B", "B की ओर", "B ki taraf", "A to B"],
)
def test_scientific_check_accepts_production_destination_forms(monkeypatch, prediction):
    outcome, calls, _events, _options, _deadlines = run_offline(
        monkeypatch, result=response(observation(prediction=prediction))
    )
    assert outcome.status == "pass"
    assert outcome.scientific_correct and outcome.semantic_valid
    assert len(calls) == 1


def test_overall_status_fails_when_a_mandatory_check_fails():
    pair, _ = smoke.synthetic_input()
    adapter = smoke.SmokeAdapter("gemini-3.1-flash-lite", "offline-only", progress=False)
    adapter.http_status = 200
    adapter.attempts = 1
    adapter.json_valid = True
    adapter.schema_valid = True
    adapter.observation = smoke.Semantics(
        source_key="S1",
        relevant=True,
        supports_rule=True,
        student_answer_span="A से B",
        prediction="towards B",
        prediction_correct=True,
        reasoning_present=False,
        reasoning_quote=None,
        reasoning="unknown",
        misconception=None,
        contradictory=False,
        unsupported_guess=False,
    )
    evidence = SimpleNamespace(
        status="correct",
        source_quote=smoke.passage(pair, applied=True),
    )

    outcome = smoke._outcome(adapter, "none", evidence)
    assert outcome.semantic_valid and outcome.source_grounded
    assert not outcome.scientific_correct
    assert outcome.status == "fail"
    assert outcome.category == "scientific_correctness"


def test_incorrect_normalized_destination_fails_smoke_status(monkeypatch):
    outcome, calls, _events, _options, _deadlines = run_offline(
        monkeypatch,
        result=response(observation(prediction="towards A", prediction_correct=False)),
    )
    assert outcome.status == "fail"
    assert not outcome.scientific_correct
    assert not outcome.semantic_valid
    assert len(calls) == 1


@pytest.mark.parametrize(
    "status,category",
    [(503, "service_unavailable"), (504, "gateway_timeout")],
)
def test_http_failures_are_not_retried(monkeypatch, status, category, capsys):
    failure = APIError(
        status,
        {"error": {"code": status, "message": "offline synthetic failure"}},
        httpx.Response(status),
    )
    outcome, calls, events, options, _ = run_offline(
        monkeypatch, failure=failure, status=status
    )
    assert outcome.status == "fail"
    assert outcome.category == category
    assert outcome.http_status == status
    assert outcome.attempts == 1 and len(calls) == 1
    assert options[0].retry_options.attempts == 1
    assert events == ["sync_enter", "async_enter", "async_exit", "sync_exit"]
    smoke._print_outcome(outcome)
    output = capsys.readouterr().out
    assert "offline synthetic failure" not in output


def test_provider_timeout_is_bounded_and_closes_clients(monkeypatch):
    deadlines = install_immediate_asyncio(monkeypatch)
    timeout_error = TimeoutError("private synthetic timeout")
    calls, events, options = build_fake_client(
        monkeypatch, failure=timeout_error, status=None
    )
    outcome = smoke.run_model(
        "gemini-3.1-flash-lite",
        "offline-test-key",
        request_timeout_seconds=0.5,
        execution_deadline_seconds=0.03,
        progress=False,
    )
    assert outcome.category == "provider_timeout"
    assert outcome.attempts == 1 and len(calls) == 1
    assert deadlines == [0.03]
    assert options[0].timeout == 500
    assert events == ["sync_enter", "async_enter", "async_exit", "sync_exit"]


def test_execution_deadline_is_enforced_after_cleanup(monkeypatch):
    outcome, calls, events, _options, deadlines = run_offline(
        monkeypatch, expire_deadline=True
    )
    assert outcome.category == "provider_timeout"
    assert outcome.attempts == 1 and len(calls) == 1
    assert deadlines == [smoke.EXECUTION_DEADLINE_SECONDS]
    assert events == ["sync_enter", "async_enter", "async_exit", "sync_exit"]


def test_invalid_structured_output_is_not_repaired_or_retried(monkeypatch):
    calls, events, options = build_fake_client(
        monkeypatch, result=SimpleNamespace(text="{not-json", usage_metadata=None)
    )
    install_immediate_asyncio(monkeypatch)
    outcome = smoke.run_model(
        "gemini-3.1-flash-lite",
        "offline-test-key",
        progress=False,
    )
    assert outcome.category == "invalid_structured_output"
    assert not outcome.json_valid and not outcome.schema_valid
    assert outcome.attempts == 1 and len(calls) == 1
    assert options[0].retry_options.attempts == 1
    assert events == ["sync_enter", "async_enter", "async_exit", "sync_exit"]


def test_schema_incompatible_json_is_distinguished_from_invalid_json(monkeypatch):
    calls, _events, _options = build_fake_client(
        monkeypatch, result=SimpleNamespace(text='{"source_key":"S1"}', usage_metadata=None)
    )
    install_immediate_asyncio(monkeypatch)
    outcome = smoke.run_model(
        "gemini-3.1-flash-lite",
        "offline-test-key",
        progress=False,
    )
    assert outcome.category == "schema_validation"
    assert outcome.json_valid and not outcome.schema_valid
    assert outcome.attempts == 1 and len(calls) == 1


def test_semantic_rejection_does_not_trigger_extra_generation(monkeypatch):
    calls, _events, _options = build_fake_client(
        monkeypatch, result=response(observation(relevant=False))
    )
    install_immediate_asyncio(monkeypatch)
    outcome = smoke.run_model(
        "gemini-3.1-flash-lite",
        "offline-test-key",
        progress=False,
    )
    assert outcome.status == "fail"
    assert outcome.category == "semantic_rejection.irrelevant"
    assert outcome.json_valid and outcome.schema_valid
    assert outcome.attempts == 1 and len(calls) == 1


def test_evidence_repair_is_disabled(monkeypatch):
    calls, _events, _options = build_fake_client(
        monkeypatch,
        result=response(observation(student_answer_span="not copied from the answer")),
    )
    install_immediate_asyncio(monkeypatch)
    outcome = smoke.run_model(
        "gemini-3.1-flash-lite",
        "offline-test-key",
        progress=False,
    )
    assert outcome.category == "evidence_verification"
    assert outcome.attempts == 1 and len(calls) == 1


def test_dry_run_never_constructs_sdk_client(monkeypatch, capsys):
    def forbidden_client(**_kwargs):
        pytest.fail("dry-run must not construct an SDK client")

    monkeypatch.setattr(smoke.genai, "Client", forbidden_client)
    assert smoke.dry_run("gemini-3.8-flash", "offline-test-key") == 0
    output = capsys.readouterr().out
    assert "network_requests=0" in output
    assert "credential=present" in output
    assert "temperature=omitted" in output
    assert "offline-test-key" not in output


def test_hard_deadline_terminates_stuck_worker():
    class StuckProcess:
        def __init__(self):
            self.started = False
            self.terminated = False
            self.joins = []

        def start(self):
            self.started = True

        def join(self, timeout=None):
            self.joins.append(timeout)

        def is_alive(self):
            return self.started and not self.terminated

        def terminate(self):
            self.terminated = True

    process = StuckProcess()
    assert not smoke._join_with_deadline(process, 0.01)
    assert process.terminated
    assert process.joins == [0.01, None]


def test_spawned_worker_entrypoint_passes_loaded_key_without_generation():
    context = multiprocessing.get_context("spawn")
    results = context.Queue(maxsize=1)
    process = context.Process(
        target=smoke._live_worker,
        args=(
            "gemini-3.1-flash-lite",
            results,
            mocked_worker_key,
            mocked_worker_runner,
        ),
    )
    try:
        assert smoke._join_with_deadline(process, 10)
        assert process.exitcode == 0
        assert results.get(timeout=1) == 0
    finally:
        if process.pid is not None and process.is_alive():
            process.terminate()
            process.join()
        results.close()


def test_nameerror_diagnostic_is_sanitized():
    try:
        raise NameError("private message is omitted", name="api_key")
    except NameError as error:
        details = smoke._exception_diagnostic(error)
    assert "type=NameError" in details
    assert "identifier=api_key" in details
    assert "source_line=" in details
    assert "private message" not in details
