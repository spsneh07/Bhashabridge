"""Focused regressions for sanitized token usage telemetry in generation_outcome."""
import logging
from types import SimpleNamespace

from pydantic import BaseModel

from app.live import Gemini, GenerationTrace, current_trace


class _Reply(BaseModel):
    ok: bool


class _FakeModels:
    def __init__(self, responses):
        self._responses = list(responses)

    def generate_content(self, **_kwargs):
        return self._responses.pop(0)


class _FakeClient:
    def __init__(self, responses):
        self.models = _FakeModels(responses)


def test_trace_accumulates_usage_without_duplicating_or_zeroing_missing():
    trace = GenerationTrace("bridgecheck")
    token = current_trace.set(trace)
    try:
        client = _FakeClient([
            SimpleNamespace(
                text='{"ok": true}',
                usage_metadata=SimpleNamespace(
                    total_token_count=150,
                    prompt_token_count=100,
                    candidates_token_count=30,
                    thoughts_token_count=20,
                ),
            ),
            SimpleNamespace(
                text='{"ok": true}',
                usage_metadata=SimpleNamespace(
                    total_token_count=60,
                    prompt_token_count=50,
                    candidates_token_count=10,
                    thoughts_token_count=None,
                ),
            ),
        ])
        ai = Gemini(client=client)
        ai.ask("secret prompt", {"axis": "application", "answer": "private"}, _Reply)
        ai.ask("secret prompt 2", {"axis": "terminology", "answer": "private"}, _Reply)
    finally:
        current_trace.reset(token)

    assert trace.input_tokens == 150
    assert trace.output_tokens == 40
    assert trace.thinking_tokens == 20
    assert trace.format_token_count("input_tokens") == "150"
    assert trace.format_token_count("output_tokens") == "40"
    assert trace.format_token_count("thinking_tokens") == "20"


def test_missing_and_invalid_usage_metadata_remain_unknown():
    trace = GenerationTrace("bridgecheck")
    trace.record_usage(None)
    trace.record_usage(SimpleNamespace(
        prompt_token_count=True,
        candidates_token_count=-5,
        thoughts_token_count="12",
    ))
    assert trace.input_tokens is None
    assert trace.output_tokens is None
    assert trace.thinking_tokens is None
    assert trace.format_token_count("input_tokens") == "unknown"
    assert trace.format_token_count("output_tokens") == "unknown"
    assert trace.format_token_count("thinking_tokens") == "unknown"


def test_explicit_zero_token_count_preserved_as_zero():
    trace = GenerationTrace("bridgecheck")
    trace.record_usage(SimpleNamespace(
        prompt_token_count=42,
        candidates_token_count=8,
        thoughts_token_count=0,
    ))
    assert trace.format_token_count("input_tokens") == "42"
    assert trace.format_token_count("output_tokens") == "8"
    assert trace.format_token_count("thinking_tokens") == "0"


def test_generation_outcome_logs_sanitized_token_fields(caplog):
    import asyncio
    from starlette.responses import JSONResponse
    from app.routes import limit_body

    async def run(usage_obj):
        request = SimpleNamespace(
            method="GET",
            scope={"path": "/v2/sessions/evaluate"},
            url=SimpleNamespace(path="/v2/sessions/evaluate"),
            headers={},
            state=SimpleNamespace(),
        )

        async def call_next(_req):
            ai = Gemini(client=_FakeClient([
                SimpleNamespace(text='{"ok": true}', usage_metadata=usage_obj),
            ]))
            ai.ask("SECRET_PROMPT_SENTINEL", {"axis": "application", "answer": "SECRET_ANSWER_SENTINEL"}, _Reply)
            return JSONResponse({"ok": True}, status_code=200)

        return await limit_body(request, call_next)

    with caplog.at_level(logging.WARNING, logger="app.routes"):
        asyncio.run(run(SimpleNamespace(
            total_token_count=125,
            prompt_token_count=80,
            candidates_token_count=25,
            thoughts_token_count=20,
        )))
        asyncio.run(run(None))

    lines = [r.message for r in caplog.records if "generation_outcome" in r.message]
    assert len(lines) == 2
    assert "input_tokens=80 output_tokens=25 thinking_tokens=20" in lines[0]
    assert "input_tokens=unknown output_tokens=unknown thinking_tokens=unknown" in lines[1]
    assert "SECRET_PROMPT_SENTINEL" not in caplog.text
    assert "SECRET_ANSWER_SENTINEL" not in caplog.text
