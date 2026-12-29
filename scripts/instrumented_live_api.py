"""Single-case loopback QA launcher. Without an explicit authorization, only print the plan."""
import argparse
import asyncio
import json
import logging
import os
import re
import sys
from functools import partial
from pathlib import Path
from time import monotonic

import httpx
from fastapi import HTTPException, Request

from qa_guard import require_local_qa, safe_environment
from qa_budget import CASES, CUSTOM, INPUT, OUTPUT, TRANSIENT, Run, StopRun, plan, strict_equal

if not safe_environment():
    raise RuntimeError("QA requires local development or test with in-memory storage")

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "apps" / "api"))

from app import live, routes
from app.insights import insights
from app.main import app
from app.workflow import Memory, State

log = logging.getLogger("bridge.qa")
run = None


async def bounded_request(ai, **kwargs):
    if run is None or not safe_environment():
        raise StopRun()
    title = (kwargs["config"].response_json_schema or {}).get("title")
    if title == "SelectedPair":
        run.require(run.key == "CUSTOM" and ai.trace.operation == "questions")
    if run.key == "CUSTOM":
        run.require((ai.trace.operation, title) in {
            ("questions", "SelectedPair"), ("questions", "Review"),
            ("bridgecheck", "Semantics"), ("bridgecheck", "Recognition"), ("bridgecheck", "SpanRepair"),
        })
    if title not in ("SelectedPair", "Review", "Translation", "Semantics", "Recognition", "Plan", "SpanRepair"):
        title = None
    event = run.reserve(kwargs["model"], ai.trace.operation, ai.axis, getattr(ai, "qa_call_id", None), title)
    started = monotonic()
    event.update(count_status=None, upstream_status=None)
    transient = False
    model = run.case.model
    url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}"
    key = os.getenv("GEMINI_API_KEY") or os.getenv("GOOGLE_API_KEY")

    async def preflight(request):
        # Count the exact SDK payload including system instruction and response schema.
        run.require(str(request.url) == url + ":generateContent" and event["count_status"] is None)
        body = json.loads(request.content)
        run.require(body["generationConfig"]["maxOutputTokens"] == OUTPUT)
        body["model"] = "models/" + model
        async with httpx.AsyncClient(trust_env=False, timeout=live.REQUEST_SECONDS) as counter:
            run.require(ai.remaining() > 0)
            response = await counter.post(url + ":countTokens", headers={"x-goog-api-key": key},
                                          json={"generateContentRequest": body})
        event["count_status"] = response.status_code
        run.require(response.status_code == 200)
        tokens = response.json()["totalTokens"]
        run.require(type(tokens) is int and 0 < tokens <= INPUT)
        event["counted"] = tokens
        run.require(ai.remaining() > 0)

    async def status(response):
        ai.upstream_status = event["upstream_status"] = response.status_code

    try:
        kwargs["config"].max_output_tokens = OUTPUT
        remaining = min(ai.remaining(), run.deadline - monotonic())
        run.require(remaining > 0)
        async with asyncio.timeout(remaining), httpx.AsyncClient(
            trust_env=False, timeout=live.REQUEST_SECONDS,
            event_hooks={"request": [preflight], "response": [status]},
        ) as transport:
            options = live.types.HttpOptions(
                api_version="v1beta", httpx_async_client=transport,
                timeout=live.REQUEST_SECONDS * 1000,
                retry_options=live.types.HttpRetryOptions(attempts=1))
            with live.genai.Client(api_key=key, vertexai=False, http_options=options) as client:
                async with client.aio as api:
                    result = await api.models.generate_content(**kwargs)
        usage = result.usage_metadata
        prompt, total = usage.prompt_token_count, usage.total_token_count
        run.require(event["upstream_status"] == 200 and result.model_version == model
                    and type(prompt) is int and type(total) is int
                    and 0 < prompt <= event["counted"] and 0 < total - prompt <= OUTPUT)
        event.update(version=result.model_version, input=prompt, output=total - prompt,
                     output_tokens=usage.candidates_token_count, thinking_tokens=usage.thoughts_token_count)
        return result
    except BaseException as exc:
        transient = (event["count_status"] == 200 and
                     (event["upstream_status"] in TRANSIENT or
                      live.retryable_transport(exc, event["upstream_status"])))
        # Avoid scheduling a generation after failed preflight or the second transient.
        if not transient:
            with run.lock:
                run.closed = True
        if isinstance(exc, httpx.ReadTimeout) and (not transient or run.streak >= 1):
            raise TimeoutError() from None
        raise
    finally:
        event["duration_ms"] = round((monotonic() - started) * 1000)
        run.finish(event, transient)


original_ask = live.Gemini.ask


VERDICT_CODES = frozenset("""
    GROUNDED_POSITION EXTRACTION_DISAGREEMENT
    CONTRADICTORY UNSUPPORTED_GUESS MISSING_PREDICTION MISSING_SPAN UNKNOWN_CORRECTNESS
    SCENARIO_MISMATCH INVALID_SCENARIO MODEL_DISAGREEMENT ADAPTER_OVERRIDE SUPPORTED
    MISSING_REASONING INCOMPLETE_REASONING OVERLAPPING_REASONING SUPPORTED_ERROR
    MISCONCEPTION_CONFLICT REASONING_CONFLICT PREDICTION_PARSE SPAN_PARSE SPAN_CONFLICT
    UNCERTAIN_SPAN CONCENTRATION_CONFLICT DESTINATION_CONFLICT MULTIPLE_DESTINATIONS
    NEGATED STALE_SPAN UNIT_CONFLICT COMPETING_CLAIMS STALE_REASONING SIGN_CONFLICT
    EQUATION_CONFLICT UNCERTAIN_BODY INACTIVE_CLAIM MISSING_UNIT NO_ACTIVE_QUANTITY
""".split())


def record_verdict(operation, status, reason, adapter_reason):
    if (run is None or operation not in ("bridgecheck", "bridgeback")
            or status not in ("correct", "incorrect", "partial", "ambiguous", "contradictory")
            or reason not in VERDICT_CODES
            or (adapter_reason is not None and adapter_reason not in VERDICT_CODES)):
        return
    event = dict(operation=operation, axis="application", status=status,
                 reason=reason, adapter_reason=adapter_reason)
    try:
        with (run.folder / "verdicts.jsonl").open("a", encoding="utf-8") as stream:
            stream.write(json.dumps(event) + "\n")
    except OSError:
        log.warning("QA verdict write failed")


def tracked_ask(ai, task, data, schema):
    if schema.__name__ == "Semantics":
        ai.qa_verdict = partial(record_verdict, ai.trace.operation)
    # The trace spans multiple calls. Its next attempt identifies this call across retries.
    ai.qa_call_id = f"{ai.trace.id}:{ai.trace.attempts + 1}"
    result = original_ask(ai, task, data, schema)
    ai.calls[-1].update(call_id=ai.qa_call_id, operation=ai.trace.operation,
                        axis=ai.axis, schema=schema.__name__)
    return result


# Reconciliation requires both observations on the same trace.
live.Gemini.allow_recovery = False
live.Gemini.ask = tracked_ask
live.Gemini._request = bounded_request


@app.get("/_qa/http-count")
def qa_http_count(request: Request):
    require_local_qa(request)
    return run.snapshot() if run else {"source": "disabled"}


def session():
    if not isinstance(routes.store, Memory):
        raise HTTPException(403)
    with routes.store.lock:
        sessions = [s for (k, _), (_, s) in routes.store.records.items() if k == "session"]
    return sessions[0] if len(sessions) == 1 else None


@app.get("/_qa/latest-scenario")
def qa_latest_scenario(request: Request):
    require_local_qa(request)
    s = session()
    if not s:
        return {"available": False}
    active = s.transfer or s
    return {"available": True, "concept": active.pair.concept,
            "scenario": active.pair.scenario.model_dump() if active.pair.scenario else None,
            "is_transfer": s.transfer is not None}


@app.post("/_qa/accept")
def accept(request: Request, run_id: str, count: int, scores: list[tuple[int, int, str]]):
    require_local_qa(request)
    s = session()
    if run is None or not s:
        log.warning("accept_rejected run_id=%s case=%s reason=%s",
                    run.id if run else "none", run.key if run else "none",
                    "run_missing" if run is None else "session_missing")
        raise HTTPException(409, "QA evidence rejected")
    try:
        run.require(s.pair.concept == run.case.concept and s.language == run.case.language
                    and s.live and s.generated and s.fresh_demo and s.finding is not None,
                    "session_eligibility")
        if run.key == "A1":
            # Web /api/check automatically calls /sessions/continue after evaluate;
            # a diagnosis without clarification therefore rests at INTERVENTION_READY.
            run.require(s.state in (State.DIAGNOSIS_READY, State.INTERVENTION_READY) and not s.transfer,
                        "a1_state")
            attempts = [s]
        else:
            run.require(s.transfer and s.transfer.live and s.transfer.generated
                        and insights(s).state == "complete",
                        "transfer_incomplete")
            attempts = [s, s.transfer]
            if run.key == "B1":
                run.require(insights(s).baseline.misconception == "distance_as_speed",
                            "b1_misconception")
        run.require(all(a.construction == "deterministic" and a.finding is not None
                        and a.finding.concept_id == a.pair.concept == run.case.concept
                        and a.finding.source_id and a.finding.source_id == a.pair.excerpt_id == s.pair.excerpt_id
                        and a.language == run.case.language for a in attempts),
                    "provenance")
        run.require(all(a.finding.provider == run.case.model for a in attempts), "finding_model")
        run.require(scores == [(a.finding.concept.score, a.finding.terminology.score,
                                a.finding.outcome) for a in attempts], "scores_mismatch")
        # The transfer session also carries its generation calls in the parent history.
        calls = s.calls.copy()
        if s.transfer:
            overlap = len(s.transfer.calls) - sum(
                e.get("operation") == "bridgeback" and e.get("upstream_status") == 200
                for e in run.events)
            run.require(overlap > 0 and strict_equal(s.calls[-overlap:], s.transfer.calls[:overlap]),
                        "transfer_history_mismatch")
            expected_overlap = 1 if run.case.language == "en" else 3
            run.require(overlap == expected_overlap
                        and all(c.get("operation") == "other" for c in calls[-overlap:])
                        and all(c.get("operation") == "bridgeback" for c in s.transfer.calls[overlap:]),
                        "transfer_overlap")
            calls.extend(s.transfer.calls[overlap:])
        return run.accept(run_id, count, scores, calls)
    except StopRun as exc:
        reason = str(exc) if re.fullmatch(r"[a-z0-9_]{1,48}", str(exc)) else "gate_closed"
        log.warning("accept_rejected run_id=%s case=%s reason=%s", run.id, run.key, reason)
        raise HTTPException(409, "QA evidence rejected") from None


PASSAGE = (
    "Osmosis is the net movement of water through a selectively permeable membrane. "
    "At equal pressure, when water can cross but sugar cannot, water moves from the "
    "solution with less sugar toward the solution with a higher sugar concentration. "
    "Sugar stays on its original side."
)


def custom_document(path):
    from app.materials import MAX_BYTES, Paste, paste, pdf

    if path is None:
        doc = paste(Paste(title="Synthetic osmosis", text=PASSAGE))
    else:
        if path.suffix.lower() not in (".pdf", ".txt") or not path.is_file():
            raise StopRun()
        with path.open("rb") as stream:
            raw = stream.read(MAX_BYTES + 1)
        doc = (pdf(raw) if path.suffix.lower() == ".pdf" else
               paste(Paste(title="Synthetic osmosis", text=raw.decode("utf-8"))))
    if len(doc.pages) != 1 or " ".join(doc.pages[0].text.split()) != PASSAGE:
        raise StopRun()
    return doc


def custom_journey(doc):
    from app.learning import can_start, recommendation
    from app.questions import generate_fresh
    from app.workflow import Session, transition

    token = live.current_trace.set(live.GenerationTrace("questions"))
    try:
        ai = live.Gemini()
        pair = generate_fresh(doc, "osmosis", 1, ai, max_attempts=1)
        run.require(pair.excerpt_id == doc.pages[0].excerpt_id and pair.concept == "osmosis"
                    and [c["schema"] for c in ai.calls] == ["SelectedPair", "Review"])
        s = Session(pair, True, generated=True, fresh_demo=False, calls=ai.calls)
        low, high = sorted(pair.scenario.concentrations, key=pair.scenario.concentrations.get)
        answer = f"Water moves from {low} to {high} because {high} has more sugar."
        live.current_trace.set(live.GenerationTrace("bridgecheck"))
        for action, value in (("start", ""), ("application", answer), ("reveal", ""),
                              ("terminology", "evaporation"), ("evaluate", ""), ("continue", "")):
            transition(s, action, value)
        finding = s.finding
        support = recommendation(s)
        run.require(finding.source_id == pair.excerpt_id and finding.provider == run.case.model
                    and finding.concept_id == pair.concept and support["recommended"] == "term_only"
                    and not support["available"] and not can_start(s) and not s.transfer)
        scores = [(finding.concept.score, finding.terminology.score, finding.outcome)]
        return run.accept(run.id, run.count, scores, s.calls, document=doc)
    finally:
        live.current_trace.reset(token)
        with run.lock:
            run.closed = True


def main(argv=None):
    global run
    import uvicorn
    parser = argparse.ArgumentParser(allow_abbrev=False)
    parser.add_argument("--authorize-live", choices=[*CASES, "CUSTOM"])
    parser.add_argument("--custom-material", action="store_true")
    parser.add_argument("--material-file", type=Path)
    parser.add_argument("--verified-billing", action="store_true")
    args = parser.parse_args(argv)
    case = args.authorize_live
    if (case and case not in plan(args.custom_material)) or (args.material_file and not args.custom_material):
        parser.error("Custom material requires its own explicit mode and CUSTOM authorization")
    if args.custom_material:
        try:
            doc = custom_document(args.material_file)
        except Exception:
            parser.error("Expected the approved synthetic passage as text or a single-page PDF")
    if not case:
        print(json.dumps(plan(args.custom_material), indent=2))
        return
    if (not args.verified_billing or not safe_environment() or not isinstance(routes.store, Memory)
            or len(os.getenv("BRIDGE_GATEWAY_TOKEN", "")) < 32
            or not (os.getenv("GEMINI_API_KEY") or os.getenv("GOOGLE_API_KEY"))):
        parser.error("Require verified billing limits, isolated memory, private gateway and credential")
    from app import ohms_law, limiting_reactant
    from app.adapters import get_adapter
    spec = CUSTOM if args.custom_material else CASES[case]
    if not get_adapter(spec.concept):
        parser.error("Subject unavailable under current development gates")
    if args.custom_material:
        credential = os.getenv("GEMINI_API_KEY") or os.getenv("GOOGLE_API_KEY")
        gateway = os.environ["BRIDGE_GATEWAY_TOKEN"]
        if (os.getenv("GEMINI_MODEL", spec.model) != spec.model or routes.RESTRICTED_DEMO
                or not all(re.fullmatch(r"[!-~]+", value) for value in (credential, gateway))):
            parser.error("Invalid custom QA configuration")
        run = Run(ROOT / ".runtime" / "qa", case, custom_material=True)
        try:
            result = custom_journey(doc)
        except Exception:
            print(json.dumps(dict(status="ABORT", run_id=run.id, count=run.count)))
            raise SystemExit(1) from None
        print(json.dumps(result))
        return
    if case in ("C1", "C2", "C3"):
        ohms_law._CIRCUIT_CURSOR = {"C1": 8, "C2": 0, "C3": 12}[case]
    if case in ("C4", "C5", "C6"):
        limiting_reactant._REACTION_CURSOR = {"C4": 0, "C5": 1, "C6": 2}[case]
    os.environ["GEMINI_MODEL"] = CASES[case].model
    run = Run(ROOT / ".runtime" / "qa", case)
    print(json.dumps(run.snapshot()), flush=True)
    uvicorn.run(app, host="127.0.0.1", proxy_headers=False,
                port=int(os.getenv("STAGE2C_API_PORT", "18001")), log_level="warning")


if __name__ == "__main__":
    if "--custom-material" in sys.argv:
        # Only the allowlisted JSON evidence should leave this one-shot process.
        logging.disable(logging.CRITICAL)
    main()
