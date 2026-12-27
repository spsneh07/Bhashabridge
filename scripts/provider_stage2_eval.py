"""Bounded multilingual Stage 2 Gemini comparison; dry-run is offline."""
from __future__ import annotations

from uuid import uuid4
import argparse
import json
import multiprocessing
import queue
import re
import sys
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Callable


ROOT = Path(__file__).resolve().parents[1]
API_DIR = ROOT / "apps" / "api"
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))
if str(API_DIR) not in sys.path:
    sys.path.insert(0, str(API_DIR))

from app.engine import classify
from app.content import MATH
from app.languages import localize
from app.materials import Problem
from app.models import ConceptScore, TermScore
from app.questions import Gradient, Motion, predefined
from app.semantic import (
    APPLICATION,
    TERM,
    TASK,
    Recognition,
    Semantics,
    destination,
    observe,
    passage,
    velocity,
)
from app.service import POINTS
from evaluation.independent import samples, transfer
from scripts import provider_smoke_test as smoke


MODELS = ("gemini-3.5-flash-lite", "gemini-3.1-flash-lite")
SINGLE_MODEL = MODELS[0]
AXES = ("application", "terminology")
MAX_GENERATION_REQUESTS = 16
MAX_SINGLE_MODEL_GENERATION_REQUESTS = 8
OUTPUT_PATH = ROOT / "docs" / "PROVIDER_STAGE2_RESULTS.jsonl"
SINGLE_MODEL_OUTPUT_PATH = ROOT / "docs" / "PROVIDER_STAGE2_35_RESULTS.jsonl"
HARD_EXECUTION_DEADLINE_SECONDS = (
    MAX_GENERATION_REQUESTS * smoke.HARD_EXECUTION_DEADLINE_SECONDS + 30
)
SINGLE_MODEL_EXECUTION_DEADLINE_SECONDS = (
    MAX_SINGLE_MODEL_GENERATION_REQUESTS * smoke.HARD_EXECUTION_DEADLINE_SECONDS + 30
)
_IDENTIFIER_RE = re.compile(r"[A-Za-z_][A-Za-z0-9_]{0,79}\Z")


@dataclass(frozen=True)
class Stage2Case:
    case_id: str
    subject: str
    language: str
    pair: Any
    application_answer: str
    terminology_answer: str
    expected_application_verdict: str
    expected_terminology_verdict: str
    expected_concept_score: int | None
    expected_term_score: int | None
    expected_outcome: str
    expected_intervention: str

    def answer(self, axis: str) -> str:
        return (
            self.application_answer
            if axis == "application"
            else self.terminology_answer
        )

    def expected_verdict(self, axis: str) -> str:
        return (
            self.expected_application_verdict
            if axis == "application"
            else self.expected_terminology_verdict
        )


@dataclass(frozen=True)
class AxisResult:
    model: str
    case_id: str
    subject: str
    language: str
    axis: str
    status: str
    category: str
    http_status: int | None
    attempts: int
    retries: int
    repairs: int
    latency_ms: int
    json_valid: bool
    schema_valid: bool
    evidence_copy_valid: bool
    source_grounded: bool
    semantic_valid: bool
    scientific_correct: bool | None
    expected_evidence_verdict_valid: bool
    evidence_verdict: str | None
    expected_evidence_verdict: str
    input_tokens: int | None
    output_tokens: int | None
    thinking_tokens: int | None
    total_tokens: int | None
    estimated_cost_usd: float | None
    checks: dict[str, bool | None]

    def record(self) -> dict[str, Any]:
        return {
            "record_type": "axis_result",
            "model": self.model,
            "case_id": self.case_id,
            "subject": self.subject,
            "language": self.language,
            "axis": self.axis,
            "status": self.status,
            "category": self.category,
            "http_status": self.http_status,
            "attempts": self.attempts,
            "retries": self.retries,
            "repairs": self.repairs,
            "latency_ms": self.latency_ms,
            "json_valid": self.json_valid,
            "schema_valid": self.schema_valid,
            "evidence_copy_valid": self.evidence_copy_valid,
            "source_grounded": self.source_grounded,
            "semantic_valid": self.semantic_valid,
            "scientific_correct": self.scientific_correct,
            "evidence_verdict": self.evidence_verdict,
            "expected_evidence_verdict": self.expected_evidence_verdict,
            "expected_evidence_verdict_valid": self.expected_evidence_verdict_valid,
            "input_tokens": self.input_tokens,
            "output_tokens": self.output_tokens,
            "thinking_tokens": self.thinking_tokens,
            "total_tokens": self.total_tokens,
            "estimated_cost_usd": self.estimated_cost_usd,
            "checks": self.checks,
        }


def _sample_at_line(rows: list[dict[str, Any]], line: int, expected: dict[str, Any]):
    if line < 1 or line > len(rows):
        raise ValueError("fixture_line_out_of_range")
    row = rows[line - 1]
    if any(row.get(key) != value for key, value in expected.items()):
        raise ValueError("fixture_changed_at_line_{0}".format(line))
    return row


def build_cases() -> tuple[Stage2Case, ...]:
    """Load the four frozen strategy cases without editing evaluation evidence."""
    rows = samples()
    bio_pair = localize(predefined("osmosis"), "hi")
    _unused_pair, hindi_answer = smoke.synthetic_input()
    if bio_pair.scenario is None or hindi_answer != "पानी A से B जाएगा क्योंकि B में चीनी अधिक है।":
        raise ValueError("hindi_biology_fixture_changed")

    english_row = _sample_at_line(
        rows,
        5,
        {"group": 1, "concept": "osmosis", "language": "en",
         "answer": "Water ends up moving from L to R as it seeks the more dilute side.",
         "term": "osmosis", "c": 0, "t": 2,
         "label": "POSSIBLE_CONCEPT_GAP"},
    )
    math_wrong_row = _sample_at_line(
        rows,
        24,
        {"group": 5, "concept": "derivative", "language": "hinglish",
         "answer": "Current velocity x/t hota hai so 25/5 gives 5 m/s.",
         "term": "mean", "c": 0, "t": 0,
         "label": "POSSIBLE_MIXED_GAP"},
    )
    math_conflict_row = _sample_at_line(
        rows,
        28,
        {"group": 6, "concept": "derivative", "language": "hinglish",
         "answer": "Usi instant pe forward aur backward dono 10 m/s moving hai.",
         "term": "derivative", "c": None, "t": 2,
         "label": "INCONCLUSIVE"},
    )
    bio_transfer = transfer("osmosis")
    math_transfer = transfer("derivative")

    cases = (
        Stage2Case(
            case_id="biology_hindi_language_gap",
            subject="Biology",
            language="Hindi",
            pair=bio_pair,
            application_answer=hindi_answer,
            terminology_answer="filtration",
            expected_application_verdict="correct",
            expected_terminology_verdict="incorrect",
            expected_concept_score=2,
            expected_term_score=0,
            expected_outcome="LIKELY_LANGUAGE_GAP",
            expected_intervention="term_only",
        ),
        Stage2Case(
            case_id="biology_english_concept_gap",
            subject="Biology",
            language="English",
            pair=bio_transfer,
            application_answer=english_row["answer"],
            terminology_answer=english_row["term"],
            expected_application_verdict="incorrect",
            expected_terminology_verdict="correct",
            expected_concept_score=0,
            expected_term_score=2,
            expected_outcome="POSSIBLE_CONCEPT_GAP",
            expected_intervention="concept",
        ),
        Stage2Case(
            case_id="mathematics_hinglish_mixed_gap",
            subject="Mathematics",
            language="Hinglish",
            pair=math_transfer,
            application_answer=math_wrong_row["answer"],
            terminology_answer=math_wrong_row["term"],
            expected_application_verdict="incorrect",
            expected_terminology_verdict="incorrect",
            expected_concept_score=0,
            expected_term_score=0,
            expected_outcome="POSSIBLE_MIXED_GAP",
            expected_intervention="both",
        ),
        Stage2Case(
            case_id="mathematics_hinglish_inconclusive",
            subject="Mathematics",
            language="Hinglish",
            pair=math_transfer,
            application_answer=math_conflict_row["answer"],
            terminology_answer=math_conflict_row["term"],
            expected_application_verdict="contradictory",
            expected_terminology_verdict="correct",
            expected_concept_score=None,
            expected_term_score=2,
            expected_outcome="INCONCLUSIVE",
            expected_intervention="clarify",
        ),
    )
    for case in cases:
        outcome, intervention, _question = classify(
            ConceptScore(score=case.expected_concept_score),
            TermScore(score=case.expected_term_score),
        )
        if outcome.value != case.expected_outcome or intervention != case.expected_intervention:
            raise ValueError("expected_diagnostic_mismatch_" + case.case_id)
    if len(cases) * len(MODELS) * len(AXES) != MAX_GENERATION_REQUESTS:
        raise ValueError("request_matrix_does_not_match_hard_cap")
    return cases


def _request_data(case: Stage2Case, axis: str) -> dict[str, Any]:
    applied = axis == "application"
    data = {
        "axis": axis,
        "prompt": getattr(case.pair, axis),
        "answer": case.answer(axis),
        "clarification": None,
        "sources": {"S1": passage(case.pair, applied)},
    }
    if applied:
        if case.pair.quote == MATH and case.pair.term == "derivative":
            data["rule_context"] = MATH[
                MATH.index("Position itself"):MATH.index("An integral")
            ].strip()
        data.update(
            scenario=case.pair.scenario.model_dump() if case.pair.scenario else None,
            expected=case.pair.expected_application,
            misconceptions=case.pair.misconceptions,
        )
    else:
        data["accepted"] = case.pair.variants + [case.pair.term]
    return data


def _schema_sample(schema: type):
    if schema is Semantics:
        return Semantics(
            source_key="S1",
            relevant=True,
            supports_rule=True,
            student_answer_span="sample answer",
            prediction="sample",
            prediction_correct=True,
            reasoning_present=True,
            reasoning_quote="sample reason",
            reasoning="correct",
            misconception=None,
            contradictory=False,
            unsupported_guess=False,
        )
    return Recognition(
        source_key="S1",
        relevant=True,
        supports_rule=True,
        student_answer_span="sample term",
        status="correct",
    )


def validate_matrix(models: tuple[str, ...] = MODELS):
    cases = build_cases()
    if not models or any(model not in MODELS for model in models):
        raise ValueError("unsupported_model")
    for model in models:
        for case in cases:
            for axis in AXES:
                applied = axis == "application"
                schema = Semantics if applied else Recognition
                json.dumps(_request_data(case, axis), ensure_ascii=False)
                schema.model_validate_json(_schema_sample(schema).model_dump_json())
                task = TASK + (APPLICATION if applied else TERM)
                smoke.generation_config(model, task, schema)
    return cases


def _scientific_check(case: Stage2Case, evidence) -> bool:
    if evidence is None or evidence.status != case.expected_application_verdict:
        return False
    details = evidence.details
    if case.expected_application_verdict == "contradictory":
        return details.contradictory is True

    scenario = case.pair.scenario
    if isinstance(scenario, Gradient):
        actual = destination(details.prediction or "", list(scenario.concentrations))
        expected = scenario.prediction()
    elif isinstance(scenario, Motion):
        actual = velocity(details.prediction or "")
        expected = velocity(scenario.prediction())
    else:
        return False

    if actual is None or expected is None:
        return False
    if case.expected_application_verdict == "correct":
        return actual == expected and details.prediction_correct is True
    if case.expected_application_verdict == "incorrect":
        return actual != expected and details.prediction_correct is False
    return False


def _safe_exception_category(exc: Exception) -> str:
    name = type(exc).__name__
    if not _IDENTIFIER_RE.fullmatch(name):
        name = "Exception"
    return "local_error_" + name


def evaluate_axis(
    case: Stage2Case,
    model: str,
    axis: str,
    api_key: str,
    *,
    client_factory: Callable[..., Any] | None = None,
    progress: bool = False,
) -> AxisResult:
    applied = axis == "application"
    schema = Semantics if applied else Recognition
    adapter = smoke.SmokeAdapter(
        model, api_key, client_factory=client_factory, progress=progress
    )
    evidence = None
    category = "none"
    try:
        evidence = observe(
            case.pair,
            case.answer(axis),
            None,
            adapter,
            applied=applied,
        )
    except smoke.SmokeFailure as failure:
        category = failure.category
    except Problem as failure:
        category = failure.kind.value if failure.kind else "semantic_rejection"
    except Exception as failure:
        category = _safe_exception_category(failure)

    details = getattr(evidence, "details", None)
    source_grounded = bool(
        evidence is not None
        and evidence.source_id == case.pair.excerpt_id
        and evidence.source_quote == passage(case.pair, applied)
        and details is not None
        and details.source_key == "S1"
        and details.relevant
        and details.supports_rule
    )
    answer = case.answer(axis)
    evidence_copy_valid = bool(
        details is not None
        and isinstance(details.student_answer_span, str)
        and details.student_answer_span in answer
        and (
            not applied
            or details.reasoning_quote is None
            or details.reasoning_quote in answer
        )
    )
    semantic_valid = bool(
        evidence is not None
        and details is not None
        and details.relevant
        and details.supports_rule
    )
    scientific_correct = _scientific_check(case, evidence) if applied else None
    evidence_verdict = evidence.status if evidence is not None else None
    expected_verdict_valid = evidence_verdict == case.expected_verdict(axis)
    repairs = max(0, len(adapter.calls) - 1)
    checks: dict[str, bool | None] = {
        "http_success": adapter.http_status == 200,
        "single_attempt_no_retry_or_repair": (
            adapter.attempts == 1 and adapter.retries == 0 and repairs == 0
        ),
        "json_valid": adapter.json_valid,
        "schema_valid": adapter.schema_valid,
        "evidence_copy": evidence_copy_valid,
        "source_grounding": source_grounded,
        "semantic_validity": semantic_valid,
        "expected_evidence_verdict": expected_verdict_valid,
    }
    if applied:
        checks["scientific_correctness"] = scientific_correct is True

    failed_checks = [name for name, passed in checks.items() if passed is False]
    status = "fail" if failed_checks else "pass"
    if status == "fail" and category == "none":
        category = failed_checks[0]
    elif status == "pass":
        category = "none"

    usage = getattr(adapter.response, "usage_metadata", None)
    input_tokens = smoke._token_count(usage, "prompt_token_count")
    output_tokens = smoke._token_count(usage, "candidates_token_count")
    thinking_tokens = smoke._token_count(usage, "thoughts_token_count")
    total_tokens = smoke._token_count(usage, "total_token_count")
    rates = smoke.MODELS[model]
    estimated_cost = None
    if input_tokens is not None and output_tokens is not None:
        estimated_cost = (
            input_tokens * rates[0] + (output_tokens + (thinking_tokens or 0)) * rates[1]
        ) / 1_000_000

    return AxisResult(
        model=model,
        case_id=case.case_id,
        subject=case.subject,
        language=case.language,
        axis=axis,
        status=status,
        category=category,
        http_status=adapter.http_status,
        attempts=adapter.attempts,
        retries=adapter.retries,
        repairs=repairs,
        latency_ms=adapter.latency_ms,
        json_valid=adapter.json_valid,
        schema_valid=adapter.schema_valid,
        evidence_copy_valid=evidence_copy_valid,
        source_grounded=source_grounded,
        semantic_valid=semantic_valid,
        scientific_correct=scientific_correct,
        expected_evidence_verdict_valid=expected_verdict_valid,
        evidence_verdict=evidence_verdict,
        expected_evidence_verdict=case.expected_verdict(axis),
        input_tokens=input_tokens,
        output_tokens=output_tokens,
        thinking_tokens=thinking_tokens,
        total_tokens=total_tokens,
        estimated_cost_usd=estimated_cost,
        checks=checks,
    )


def _ordered_models(first_model: str) -> tuple[str, str]:
    if first_model not in MODELS:
        raise ValueError("unsupported_model")
    return (first_model, next(model for model in MODELS if model != first_model))


def _request_plan(first_model: str, cases: tuple[Stage2Case, ...]):
    models = _ordered_models(first_model)
    plan = [(model, cases[0], "application") for model in models]
    plan.extend((model, cases[0], "terminology") for model in models)
    for case in cases[1:]:
        for model in models:
            plan.extend((model, case, axis) for axis in AXES)
    return plan


def _single_model_request_plan(cases: tuple[Stage2Case, ...]):
    return [(case, axis) for case in cases for axis in AXES]


def _case_summary(case: Stage2Case, model: str, axes: dict[str, AxisResult]):
    application = axes["application"]
    terminology = axes["terminology"]
    concept_score = POINTS.get(application.evidence_verdict)
    term_score = POINTS.get(terminology.evidence_verdict)
    outcome, intervention, _question = classify(
        ConceptScore(score=concept_score),
        TermScore(score=term_score),
    )
    actual_outcome = outcome.value
    checks = {
        "concept_score": concept_score == case.expected_concept_score,
        "term_score": term_score == case.expected_term_score,
        "diagnostic_outcome": actual_outcome == case.expected_outcome,
        "intervention": intervention == case.expected_intervention,
    }
    passed = all(checks.values()) and application.status == "pass" and terminology.status == "pass"
    return {
        "record_type": "case_result",
        "model": model,
        "case_id": case.case_id,
        "subject": case.subject,
        "language": case.language,
        "status": "pass" if passed else "fail",
        "category": "none" if passed else next(
            (key for key, value in checks.items() if not value),
            application.category if application.status != "pass" else terminology.category,
        ),
        "application_verdict": application.evidence_verdict,
        "terminology_verdict": terminology.evidence_verdict,
        "concept_score": concept_score,
        "term_score": term_score,
        "outcome": actual_outcome,
        "intervention": intervention,
        "expected_concept_score": case.expected_concept_score,
        "expected_term_score": case.expected_term_score,
        "expected_outcome": case.expected_outcome,
        "expected_intervention": case.expected_intervention,
        "checks": checks,
    }


def _utc_now():
    return datetime.now(timezone.utc).isoformat()


def run_matrix(
    first_model: str,
    api_key: str,
    *,
    request_runner: Callable[[Stage2Case, str, str, str], AxisResult] | None = None,
    on_record: Callable[[dict[str, Any]], None] | None = None,
    progress: bool = True,
):
    cases = build_cases()
    models = _ordered_models(first_model)
    plan = _request_plan(first_model, cases)
    if len(plan) != MAX_GENERATION_REQUESTS:
        raise ValueError("planned_generation_request_cap_mismatch")
    runner = request_runner or (
        lambda case, model, axis, key: evaluate_axis(
            case, model, axis, key, progress=progress
        )
    )
    axis_results: dict[tuple[str, str], dict[str, AxisResult]] = {}
    case_records: list[dict[str, Any]] = []
    generation_requests = 0
    logical_requests = 0
    failure_category = "none"
    started_at = _utc_now()

    def emit(record: dict[str, Any]):
        if on_record:
            on_record(record)

    for index, (model, case, axis) in enumerate(plan):
        if generation_requests >= MAX_GENERATION_REQUESTS:
            failure_category = "generation_request_cap"
            break
        if index == 2 and any(
            result.status != "pass"
            for result in (
                axis_results[(candidate.case_id, candidate_model)]["application"]
                for candidate_model in models
                for candidate in (cases[0],)
            )
        ):
            failure_category = "first_two_request_gate"
            break
        logical_requests += 1
        if progress:
            print(
                "Stage 2 request {0}/{1}: model={2} case={3} axis={4}".format(
                    logical_requests, MAX_GENERATION_REQUESTS, model, case.case_id, axis
                ),
                flush=True,
            )
        result = runner(case, model, axis, api_key)
        generation_requests += result.attempts
        axis_results.setdefault((case.case_id, model), {})[axis] = result
        emit(result.record())
        if progress:
            print(
                "Stage 2 result: status={0} category={1} http_status={2} "
                "latency_ms={3} attempts={4} tokens={5}".format(
                    result.status,
                    result.category,
                    result.http_status if result.http_status is not None else "unknown",
                    result.latency_ms,
                    result.attempts,
                    result.total_tokens if result.total_tokens is not None else "unknown",
                ),
                flush=True,
            )

        if index < 2:
            continue
        if result.status != "pass":
            failure_category = result.category
            break

        axes = axis_results[(case.case_id, model)]
        if len(axes) == 2:
            case_record = _case_summary(case, model, axes)
            case_records.append(case_record)
            emit(case_record)
            if case_record["status"] != "pass":
                failure_category = case_record["category"]
                break

    initial_results = [
        axis_results.get((cases[0].case_id, model), {}).get("application")
        for model in models
    ]
    if failure_category == "none" and any(
        result is None or result.status != "pass" for result in initial_results
    ):
        failure_category = "first_two_request_gate"

    completed = len(case_records)
    successful = (
        failure_category == "none"
        and completed == len(cases) * len(models)
        and generation_requests == MAX_GENERATION_REQUESTS
    )
    if not successful and failure_category == "none":
        failure_category = "incomplete_matrix"
    summary = {
        "record_type": "run_summary",
        "status": "pass" if successful else "fail",
        "category": "none" if successful else failure_category,
        "started_at": started_at,
        "completed_at": _utc_now(),
        "first_model": first_model,
        "model_order": list(models),
        "cases_planned": len(cases),
        "case_evaluations_completed": completed,
        "generation_requests": generation_requests,
        "generation_request_cap": MAX_GENERATION_REQUESTS,
        "logical_requests": logical_requests,
        "sdk_attempts_per_request": 1,
        "retries": 0,
        "repairs": 0,
        "case_records": case_records,
    }
    emit(summary)
    return summary


def run_single_model(
    api_key: str,
    *,
    request_runner: Callable[[Stage2Case, str, str, str], AxisResult] | None = None,
    on_record: Callable[[dict[str, Any]], None] | None = None,
    progress: bool = True,
):
    cases = build_cases()
    plan = _single_model_request_plan(cases)
    if len(plan) != MAX_SINGLE_MODEL_GENERATION_REQUESTS:
        raise ValueError("planned_single_model_request_cap_mismatch")
    runner = request_runner or (
        lambda case, model, axis, key: evaluate_axis(
            case, model, axis, key, progress=progress
        )
    )
    case_records: list[dict[str, Any]] = []
    axis_results: dict[str, AxisResult] = {}
    generation_requests = 0
    logical_requests = 0
    failure_category = "none"
    started_at = _utc_now()

    def emit(record: dict[str, Any]):
        if on_record:
            on_record(record)

    for case, axis in plan:
        if generation_requests >= MAX_SINGLE_MODEL_GENERATION_REQUESTS:
            failure_category = "generation_request_cap"
            break
        logical_requests += 1
        if progress:
            print(
                "Stage 2 single-model request {0}/{1}: model={2} case={3} axis={4}".format(
                    logical_requests,
                    MAX_SINGLE_MODEL_GENERATION_REQUESTS,
                    SINGLE_MODEL,
                    case.case_id,
                    axis,
                ),
                flush=True,
            )
        result = runner(case, SINGLE_MODEL, axis, api_key)
        generation_requests += result.attempts
        emit(result.record())
        if progress:
            print(
                "Stage 2 single-model result: status={0} category={1} http_status={2} "
                "latency_ms={3} attempts={4} tokens={5}".format(
                    result.status,
                    result.category,
                    result.http_status if result.http_status is not None else "unknown",
                    result.latency_ms,
                    result.attempts,
                    result.total_tokens if result.total_tokens is not None else "unknown",
                ),
                flush=True,
            )
        if result.status != "pass":
            failure_category = result.category
            break

        axis_results[axis] = result
        if axis == "terminology":
            case_record = _case_summary(case, SINGLE_MODEL, axis_results)
            case_records.append(case_record)
            emit(case_record)
            axis_results = {}
            if case_record["status"] != "pass":
                failure_category = case_record["category"]
                break

    successful = (
        failure_category == "none"
        and len(case_records) == len(cases)
        and generation_requests == MAX_SINGLE_MODEL_GENERATION_REQUESTS
    )
    if not successful and failure_category == "none":
        failure_category = "incomplete_matrix"
    summary = {
        "record_type": "run_summary",
        "mode": "single_model",
        "status": "pass" if successful else "fail",
        "category": "none" if successful else failure_category,
        "started_at": started_at,
        "completed_at": _utc_now(),
        "first_model": SINGLE_MODEL,
        "model_order": [SINGLE_MODEL],
        "cases_planned": len(cases),
        "case_evaluations_completed": len(case_records),
        "generation_requests": generation_requests,
        "generation_request_cap": MAX_SINGLE_MODEL_GENERATION_REQUESTS,
        "logical_requests": logical_requests,
        "sdk_attempts_per_request": 1,
        "retries": 0,
        "repairs": 0,
        "case_records": case_records,
    }
    emit(summary)
    return summary


class JsonlWriter:
    def __init__(self, path: Path, first_model: str, *, single_model: bool = False):
        self.path = path
        self.handle = path.open("x", encoding="utf-8", newline="\n")
        model_order = [SINGLE_MODEL] if single_model else list(_ordered_models(first_model))
        self.write({
            "record_type": "run_header",
            "run_id": uuid4().hex,
            "schema_version": 1,
            "matrix": (
                "provider-stage2-single-3.5-flash-lite-v1"
                if single_model
                else "provider-stage2-multilingual-v1"
            ),
            "created_at": _utc_now(),
            "mode": "single_model" if single_model else "comparison",
            "first_model": SINGLE_MODEL if single_model else first_model,
            "model_order": model_order,
            "case_count": 4,
            "generation_request_cap": (
                MAX_SINGLE_MODEL_GENERATION_REQUESTS
                if single_model
                else MAX_GENERATION_REQUESTS
            ),
            "sdk_attempts_per_request": 1,
            "retries": 0,
            "repairs": 0,
        })

    def write(self, record: dict[str, Any]):
        self.handle.write(json.dumps(record, ensure_ascii=False, allow_nan=False) + "\n")
        self.handle.flush()

    def close(self):
        self.handle.close()


def _stage2_worker(
    first_model: str, output_path: str, result_queue, *, single_model: bool = False
):
    import logging

    logging.getLogger("google.genai").setLevel(logging.CRITICAL)
    logging.getLogger("httpx").setLevel(logging.CRITICAL)
    writer = None
    try:
        api_key = smoke.load_api_key()
        if not api_key:
            print("Stage 2 stopped: credential missing (value not displayed).", flush=True)
            result_queue.put(3)
            return
        writer = JsonlWriter(Path(output_path), first_model, single_model=single_model)
        if single_model:
            request_cap = MAX_SINGLE_MODEL_GENERATION_REQUESTS
            print(
                "Stage 2 single-model run started: model={0} cases=4 request_cap={1}; "
                "retries=0 repairs=0.".format(SINGLE_MODEL, request_cap),
                flush=True,
            )
            result = run_single_model(api_key, on_record=writer.write)
        else:
            request_cap = MAX_GENERATION_REQUESTS
            print(
                "Stage 2 started: models={0},{1} cases=4 request_cap={2}; "
                "retries=0 repairs=0.".format(
                    *_ordered_models(first_model), request_cap
                ),
                flush=True,
            )
            result = run_matrix(first_model, api_key, on_record=writer.write)
        print(
            "Stage 2 complete: status={0} category={1} requests={2}/{3} "
            "case_evaluations={4} report={5}".format(
                result["status"],
                result["category"],
                result["generation_requests"],
                request_cap,
                result["case_evaluations_completed"],
                output_path,
            ),
            flush=True,
        )
        result_queue.put(0 if result["status"] == "pass" else 5)
    except FileExistsError:
        print("Stage 2 stopped: output file already exists; choose a new path.", flush=True)
        result_queue.put(2)
    except Exception as exc:
        if writer:
            writer.write({
                "record_type": "runner_error",
                "category": smoke._exception_diagnostic(exc),
                "completed_at": _utc_now(),
            })
        print(
            "Stage 2 stopped: local error "
            + smoke._exception_diagnostic(exc)
            + ".",
            flush=True,
        )
        result_queue.put(5)
    finally:
        if writer:
            writer.close()


def dry_run(first_model: str, api_key: str | None, *, single_model: bool = False):
    print("Stage 2 dry-run: validating fixed fixtures, schemas, and generation config.", flush=True)
    if first_model not in MODELS:
        print("Dry-run failed: unsupported model.", flush=True)
        return 2
    if not api_key:
        print("Dry-run failed: credential missing (value not displayed).", flush=True)
        return 3
    try:
        models = (SINGLE_MODEL,) if single_model else MODELS
        cases = validate_matrix(models)
    except Exception as exc:
        print(
            "Dry-run failed: local validation error "
            + smoke._exception_diagnostic(exc)
            + ".",
            flush=True,
        )
        return 4
    request_cap = (
        MAX_SINGLE_MODEL_GENERATION_REQUESTS
        if single_model
        else MAX_GENERATION_REQUESTS
    )
    model_names = ",".join(models)
    print(
        "Stage 2 dry-run: imports=ok credential=present cases={0} models={1} "
        "planned_requests={2} sdk_attempts_per_request=1 retries=0 repairs=0.".format(
            len(cases), model_names, request_cap
        ),
        flush=True,
    )
    if single_model:
        print(
            "Stage 2 single-model dry-run: stop_on_first_mandatory_failure=true.",
            flush=True,
        )
    else:
        print(
            "Stage 2 dry-run: first_two_gate=application axis for the Hindi Biology "
            "case, one request per model; any mandatory failure stops before request 3.",
            flush=True,
        )
    print("Stage 2 dry-run complete: network_requests=0 output_file_created=false.", flush=True)
    return 0


def main(argv: list[str] | None = None):
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument("--first-model", choices=MODELS, default=MODELS[0])
    parser.add_argument(
        "--single-model",
        action="store_true",
        help="run only gemini-3.5-flash-lite against all four frozen cases",
    )
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--dry-run", action="store_true")
    mode.add_argument("--authorize-live", action="store_true")
    parser.add_argument("--output", type=Path)
    args = parser.parse_args(argv)
    api_key = smoke.load_api_key()
    if not args.authorize_live:
        return dry_run(args.first_model, api_key, single_model=args.single_model)
    if not api_key:
        print("Stage 2 stopped: credential missing (value not displayed).", flush=True)
        return 3
    try:
        validate_matrix((SINGLE_MODEL,) if args.single_model else MODELS)
    except Exception as exc:
        print(
            "Stage 2 stopped: local preflight error "
            + smoke._exception_diagnostic(exc)
            + ".",
            flush=True,
        )
        return 4
    default_output = SINGLE_MODEL_OUTPUT_PATH if args.single_model else OUTPUT_PATH
    output = (args.output or default_output).resolve()
    if output.exists():
        print("Stage 2 stopped: output file already exists; choose a new path.", flush=True)
        return 2
    if not output.parent.is_dir():
        print("Stage 2 stopped: output directory does not exist.", flush=True)
        return 2
    request_cap = (
        MAX_SINGLE_MODEL_GENERATION_REQUESTS
        if args.single_model
        else MAX_GENERATION_REQUESTS
    )
    print(
        "Stage 2 preflight passed. The run is sequential, bounded to {0} generation "
        "requests, with retries and repairs disabled.".format(request_cap),
        flush=True,
    )
    context = multiprocessing.get_context("spawn")
    results = context.Queue(maxsize=1)
    process = context.Process(
        target=_stage2_worker,
        args=(args.first_model, str(output), results),
        kwargs={"single_model": args.single_model},
    )
    try:
        completed = smoke._join_with_deadline(
            process,
            (
                SINGLE_MODEL_EXECUTION_DEADLINE_SECONDS
                if args.single_model
                else HARD_EXECUTION_DEADLINE_SECONDS
            ),
        )
        if not completed:
            print(
                "Stage 2 stopped: hard execution deadline reached; any JSONL "
                "records already written are partial.",
                flush=True,
            )
            return 4
        try:
            return results.get(timeout=1)
        except queue.Empty:
            print("Stage 2 stopped: worker exited without a result.", flush=True)
            return 5
    except Exception as exc:
        print(
            "Stage 2 stopped: worker management error "
            + smoke._exception_diagnostic(exc)
            + ".",
            flush=True,
        )
        return 5
    finally:
        if process.pid is not None and process.is_alive():
            smoke._stop_worker(process)
        results.close()


if __name__ == "__main__":
    raise SystemExit(main())
