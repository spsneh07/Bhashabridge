import json
import sys
from pathlib import Path
from types import SimpleNamespace

import httpx
import pytest


ROOT = Path(__file__).resolve().parents[3]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from scripts import provider_stage2_eval as stage2


def passing_axis(case, model, axis):
    evidence_verdict = case.expected_verdict(axis)
    return stage2.AxisResult(
        model=model,
        case_id=case.case_id,
        subject=case.subject,
        language=case.language,
        axis=axis,
        status="pass",
        category="none",
        http_status=200,
        attempts=1,
        retries=0,
        repairs=0,
        latency_ms=10,
        json_valid=True,
        schema_valid=True,
        evidence_copy_valid=True,
        source_grounded=True,
        semantic_valid=True,
        scientific_correct=True if axis == "application" else None,
        expected_evidence_verdict_valid=True,
        evidence_verdict=evidence_verdict,
        expected_evidence_verdict=evidence_verdict,
        input_tokens=100,
        output_tokens=40,
        thinking_tokens=5,
        total_tokens=145,
        estimated_cost_usd=0.0001,
        checks={"mocked_mandatory_checks": True},
    )


class FakeClient:
    def __init__(self, *, api_key, http_options, calls, response_builder):
        self.api_key = api_key
        self.options = http_options
        self.calls = calls
        self.response_builder = response_builder
        self.aio = self
        self.models = SimpleNamespace(generate_content=self.generate_content)

    def __enter__(self):
        return self

    def __exit__(self, *_args):
        return False

    async def __aenter__(self):
        return self

    async def __aexit__(self, *_args):
        return False

    async def generate_content(self, **kwargs):
        self.calls.append(kwargs)
        hook = self.options.async_client_args["event_hooks"]["response"][0]
        await hook(httpx.Response(200))
        return self.response_builder(kwargs)


def fake_response_for_axis(kwargs, *, invalid_copy=False):
    request = json.loads(kwargs["contents"])
    if request["axis"] == "application":
        answer = {
            "source_key": "S1",
            "relevant": True,
            "supports_rule": True,
            "student_answer_span": (
                "not part of answer" if invalid_copy else "पानी A से B जाएगा"
            ),
            "prediction": "B",
            "prediction_correct": True,
            "reasoning_present": True,
            "reasoning_quote": "B में चीनी अधिक है",
            "reasoning": "correct",
            "misconception": None,
            "contradictory": False,
            "unsupported_guess": False,
        }
    else:
        answer = {
            "source_key": "S1",
            "relevant": True,
            "supports_rule": True,
            "student_answer_span": "filtration",
            "status": "incorrect",
        }
    return SimpleNamespace(
        text=json.dumps(answer, ensure_ascii=False),
        usage_metadata=SimpleNamespace(
            prompt_token_count=100,
            candidates_token_count=40,
            thoughts_token_count=5,
            total_token_count=145,
        ),
    )


def response_for_case(kwargs, case):
    request = json.loads(kwargs["contents"])
    if request["axis"] == "terminology":
        answer = {
            "source_key": "S1",
            "relevant": True,
            "supports_rule": True,
            "student_answer_span": case.terminology_answer,
            "status": case.expected_terminology_verdict,
        }
    elif case.case_id == "biology_hindi_language_gap":
        answer = {
            "source_key": "S1",
            "relevant": True,
            "supports_rule": True,
            "student_answer_span": "पानी A से B जाएगा",
            "prediction": "B",
            "prediction_correct": True,
            "reasoning_present": True,
            "reasoning_quote": "B में चीनी अधिक है",
            "reasoning": "correct",
            "misconception": None,
            "contradictory": False,
            "unsupported_guess": False,
        }
    elif case.case_id == "biology_english_concept_gap":
        answer = {
            "source_key": "S1",
            "relevant": True,
            "supports_rule": True,
            "student_answer_span": "L to R",
            "prediction": "R",
            "prediction_correct": False,
            "reasoning_present": True,
            "reasoning_quote": "more dilute side",
            "reasoning": "wrong",
            "misconception": "reversed_gradient",
            "contradictory": False,
            "unsupported_guess": False,
        }
    elif case.case_id == "mathematics_hinglish_mixed_gap":
        answer = {
            "source_key": "S1",
            "relevant": True,
            "supports_rule": True,
            "student_answer_span": "5 m/s",
            "prediction": "5",
            "prediction_correct": False,
            "reasoning_present": True,
            "reasoning_quote": "25/5",
            "reasoning": "wrong",
            "misconception": "average",
            "contradictory": False,
            "unsupported_guess": False,
        }
    else:
        answer = {
            "source_key": "S1",
            "relevant": True,
            "supports_rule": True,
            "student_answer_span": "forward aur backward dono 10 m/s",
            "prediction": None,
            "prediction_correct": None,
            "reasoning_present": False,
            "reasoning_quote": None,
            "reasoning": "unknown",
            "misconception": None,
            "contradictory": True,
            "unsupported_guess": False,
        }
    return SimpleNamespace(
        text=json.dumps(answer, ensure_ascii=False),
        usage_metadata=SimpleNamespace(
            prompt_token_count=100,
            candidates_token_count=40,
            thoughts_token_count=5,
            total_token_count=145,
        ),
    )


class ImmediateTimeout:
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


def install_immediate_asyncio(monkeypatch):
    monkeypatch.setattr(stage2.smoke.asyncio, "run", run_immediate)
    monkeypatch.setattr(stage2.smoke.asyncio, "timeout", lambda _seconds: ImmediateTimeout())


def test_matrix_uses_frozen_cross_subject_language_cases_and_expected_routes():
    cases = stage2.validate_matrix()
    assert len(cases) == 4
    assert {(case.subject, case.language) for case in cases} == {
        ("Biology", "Hindi"),
        ("Biology", "English"),
        ("Mathematics", "Hinglish"),
    }
    assert [case.expected_application_verdict for case in cases] == [
        "correct", "incorrect", "incorrect", "contradictory"
    ]
    assert [case.expected_terminology_verdict for case in cases] == [
        "incorrect", "correct", "incorrect", "correct"
    ]
    plan = stage2._request_plan(stage2.MODELS[0], cases)
    assert len(plan) == stage2.MAX_GENERATION_REQUESTS == 16
    assert [(model, case.case_id, axis) for model, case, axis in plan[:2]] == [
        (stage2.MODELS[0], cases[0].case_id, "application"),
        (stage2.MODELS[1], cases[0].case_id, "application"),
    ]


def test_complete_mock_matrix_records_all_cases_without_exceeding_cap():
    calls = []

    def runner(case, model, axis, api_key):
        calls.append((model, case.case_id, axis, api_key))
        return passing_axis(case, model, axis)

    records = []
    summary = stage2.run_matrix(
        stage2.MODELS[1],
        "offline-secret",
        request_runner=runner,
        on_record=records.append,
        progress=False,
    )
    assert summary["status"] == "pass"
    assert summary["generation_requests"] == 16
    assert summary["logical_requests"] == 16
    assert summary["case_evaluations_completed"] == 8
    assert summary["model_order"] == [stage2.MODELS[1], stage2.MODELS[0]]
    assert len(calls) == 16
    assert calls[0][1:3] == (stage2.build_cases()[0].case_id, "application")
    assert calls[1][1:3] == (stage2.build_cases()[0].case_id, "application")
    assert len([record for record in records if record["record_type"] == "case_result"]) == 8
    assert all(record["status"] == "pass" for record in summary["case_records"])
    assert "offline-secret" not in json.dumps(records)


def test_first_two_application_gate_stops_before_request_three_on_failure():
    calls = []

    def runner(case, model, axis, _api_key):
        calls.append((model, case.case_id, axis))
        result = passing_axis(case, model, axis)
        if len(calls) == 1:
            return stage2.AxisResult(
                **{**result.__dict__, "status": "fail", "category": "scientific_correctness",
                   "scientific_correct": False}
            )
        return result

    summary = stage2.run_matrix(
        stage2.MODELS[0], "offline-key", request_runner=runner, progress=False
    )
    assert len(calls) == 2
    assert summary["logical_requests"] == 2
    assert summary["generation_requests"] == 2
    assert summary["status"] == "fail"
    assert summary["category"] == "first_two_request_gate"


def test_single_model_plan_uses_all_four_cases_and_eight_axis_requests():
    cases = stage2.build_cases()
    plan = stage2._single_model_request_plan(cases)
    assert len(plan) == stage2.MAX_SINGLE_MODEL_GENERATION_REQUESTS == 8
    assert [(case.case_id, axis) for case, axis in plan] == [
        (case.case_id, axis) for case in cases for axis in stage2.AXES
    ]


def test_single_model_completes_four_cases_with_one_model_and_no_more_than_eight_calls():
    calls = []
    records = []

    def runner(case, model, axis, api_key):
        calls.append((model, case.case_id, axis, api_key))
        return passing_axis(case, model, axis)

    summary = stage2.run_single_model(
        "offline-secret",
        request_runner=runner,
        on_record=records.append,
        progress=False,
    )
    assert summary["status"] == "pass"
    assert summary["mode"] == "single_model"
    assert summary["model_order"] == [stage2.SINGLE_MODEL]
    assert summary["generation_requests"] == 8
    assert summary["generation_request_cap"] == 8
    assert summary["logical_requests"] == 8
    assert summary["case_evaluations_completed"] == 4
    assert len(calls) == 8
    assert {call[0] for call in calls} == {stage2.SINGLE_MODEL}
    assert len([record for record in records if record["record_type"] == "case_result"]) == 4
    assert "offline-secret" not in json.dumps(records)


def test_single_model_stops_on_first_mandatory_failure():
    calls = []

    def runner(case, model, axis, _api_key):
        calls.append((case.case_id, axis))
        result = passing_axis(case, model, axis)
        return stage2.AxisResult(
            **{
                **result.__dict__,
                "status": "fail",
                "category": "scientific_correctness",
                "scientific_correct": False,
            }
        )

    summary = stage2.run_single_model(
        "offline-key", request_runner=runner, progress=False
    )
    assert calls == [(stage2.build_cases()[0].case_id, "application")]
    assert summary["logical_requests"] == 1
    assert summary["generation_requests"] == 1
    assert summary["case_evaluations_completed"] == 0
    assert summary["status"] == "fail"
    assert summary["category"] == "scientific_correctness"


def test_single_model_stops_after_first_failed_case_summary():
    calls = []

    def runner(case, model, axis, _api_key):
        calls.append((case.case_id, axis))
        result = passing_axis(case, model, axis)
        if axis == "application":
            return stage2.AxisResult(
                **{**result.__dict__, "evidence_verdict": "incorrect"}
            )
        return result

    summary = stage2.run_single_model(
        "offline-key", request_runner=runner, progress=False
    )
    assert calls == [
        (stage2.build_cases()[0].case_id, "application"),
        (stage2.build_cases()[0].case_id, "terminology"),
    ]
    assert summary["logical_requests"] == 2
    assert summary["generation_requests"] == 2
    assert summary["case_evaluations_completed"] == 1
    assert summary["case_records"][0]["status"] == "fail"
    assert summary["status"] == "fail"


@pytest.mark.parametrize("axis", ["application", "terminology"])
def test_stage2_request_uses_production_observe_and_one_sdk_attempt(axis, monkeypatch):
    install_immediate_asyncio(monkeypatch)
    case = stage2.build_cases()[0]
    calls = []
    options_seen = []

    def factory(**kwargs):
        options_seen.append(kwargs["http_options"])
        return FakeClient(
            **kwargs,
            calls=calls,
            response_builder=fake_response_for_axis,
        )

    result = stage2.evaluate_axis(
        case,
        stage2.MODELS[1],
        axis,
        "offline-only-key",
        client_factory=factory,
    )
    assert result.status == "pass"
    assert result.http_status == 200
    assert result.attempts == 1 and result.retries == 0 and result.repairs == 0
    assert result.json_valid and result.schema_valid
    assert result.evidence_copy_valid and result.source_grounded and result.semantic_valid
    assert result.expected_evidence_verdict_valid
    assert result.scientific_correct is (True if axis == "application" else None)
    assert result.input_tokens == 100
    assert result.output_tokens == 40
    assert result.thinking_tokens == 5
    assert result.total_tokens == 145
    assert len(calls) == 1
    assert options_seen[0].retry_options.attempts == 1
    assert result.expected_evidence_verdict == (
        "correct" if axis == "application" else "incorrect"
    )


@pytest.mark.parametrize(
    "case_index,axis",
    [(case_index, axis) for case_index in range(4) for axis in stage2.AXES],
)
def test_each_matrix_case_passes_production_schema_and_semantic_checks(
    case_index, axis, monkeypatch
):
    install_immediate_asyncio(monkeypatch)
    case = stage2.build_cases()[case_index]
    calls = []

    def factory(**kwargs):
        return FakeClient(
            **kwargs,
            calls=calls,
            response_builder=lambda request: response_for_case(request, case),
        )

    result = stage2.evaluate_axis(
        case,
        stage2.MODELS[0],
        axis,
        "offline-mock-key",
        client_factory=factory,
    )
    assert result.status == "pass"
    assert result.expected_evidence_verdict_valid
    assert result.schema_valid and result.semantic_valid and result.source_grounded
    assert result.evidence_copy_valid
    if axis == "application":
        assert result.scientific_correct
    assert result.attempts == 1 and result.retries == 0 and result.repairs == 0
    assert len(calls) == 1


def test_stage2_invalid_evidence_fails_without_repair_generation(monkeypatch):
    install_immediate_asyncio(monkeypatch)
    case = stage2.build_cases()[0]
    calls = []

    def factory(**kwargs):
        return FakeClient(
            **kwargs,
            calls=calls,
            response_builder=lambda request: fake_response_for_axis(
                request, invalid_copy=True
            ),
        )

    result = stage2.evaluate_axis(
        case,
        stage2.MODELS[1],
        "application",
        "offline-only-key",
        client_factory=factory,
    )
    assert result.status == "fail"
    assert result.category == "evidence_verification"
    assert result.attempts == 1 and result.retries == 0 and result.repairs == 0
    assert len(calls) == 1


def test_stage2_dry_run_never_constructs_gemini_client(monkeypatch, capsys):
    def forbidden_client(**_kwargs):
        pytest.fail("dry-run must not construct a provider client")

    monkeypatch.setattr(stage2.smoke.genai, "Client", forbidden_client)
    assert stage2.dry_run(stage2.MODELS[0], "offline-key") == 0
    output = capsys.readouterr().out
    assert "planned_requests=16" in output
    assert "retries=0 repairs=0" in output
    assert "network_requests=0" in output
    assert "offline-key" not in output


def test_single_model_dry_run_is_eight_requests_and_offline(monkeypatch, capsys):
    def forbidden_client(**_kwargs):
        pytest.fail("dry-run must not construct a provider client")

    monkeypatch.setattr(stage2.smoke.genai, "Client", forbidden_client)
    assert stage2.dry_run(
        stage2.SINGLE_MODEL, "offline-key", single_model=True
    ) == 0
    output = capsys.readouterr().out
    assert "models=gemini-3.5-flash-lite" in output
    assert "planned_requests=8" in output
    assert "stop_on_first_mandatory_failure=true" in output
    assert "network_requests=0" in output
    assert "offline-key" not in output


def test_jsonl_report_is_sanitized_and_never_overwritten(tmp_path):
    output = tmp_path / "stage2.jsonl"
    writer = stage2.JsonlWriter(output, stage2.MODELS[0])
    writer.write({"record_type": "test", "status": "pass"})
    writer.close()

    records = [json.loads(line) for line in output.read_text(encoding="utf-8").splitlines()]
    assert records[0]["generation_request_cap"] == 16
    assert records[1] == {"record_type": "test", "status": "pass"}
    assert "secret" not in output.read_text(encoding="utf-8")
    with pytest.raises(FileExistsError):
        stage2.JsonlWriter(output, stage2.MODELS[0])


def test_single_model_jsonl_header_uses_separate_mode_and_cap(tmp_path):
    output = tmp_path / "stage2-single.jsonl"
    writer = stage2.JsonlWriter(
        output, stage2.SINGLE_MODEL, single_model=True
    )
    writer.close()

    header = json.loads(output.read_text(encoding="utf-8").splitlines()[0])
    assert header["mode"] == "single_model"
    assert header["matrix"] == "provider-stage2-single-3.5-flash-lite-v1"
    assert header["model_order"] == [stage2.SINGLE_MODEL]
    assert header["generation_request_cap"] == 8


@pytest.mark.parametrize(
    "single_model,expected",
    [(False, "requests=1/16"), (True, "requests=1/8")],
)
def test_stage2_worker_console_uses_the_selected_request_cap(
    single_model, expected, monkeypatch, capsys
):
    class FakeWriter:
        def __init__(self, *_args, **_kwargs):
            pass

        def write(self, _record):
            pass

        def close(self):
            pass

    class FakeQueue:
        def __init__(self):
            self.values = []

        def put(self, value):
            self.values.append(value)

    summary = {
        "status": "fail",
        "category": "service_unavailable",
        "generation_requests": 1,
        "case_evaluations_completed": 0,
    }
    queue = FakeQueue()
    monkeypatch.setattr(stage2.smoke, "load_api_key", lambda: "offline-key")
    monkeypatch.setattr(stage2, "JsonlWriter", FakeWriter)
    monkeypatch.setattr(stage2, "run_matrix", lambda *_args, **_kwargs: summary)
    monkeypatch.setattr(
        stage2, "run_single_model", lambda *_args, **_kwargs: summary
    )

    stage2._stage2_worker(
        stage2.SINGLE_MODEL, "unused.jsonl", queue, single_model=single_model
    )

    assert expected in capsys.readouterr().out
    assert queue.values == [5]
