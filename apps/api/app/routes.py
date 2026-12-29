import asyncio
import hmac
import logging
import os
from time import perf_counter
import secrets
from contextlib import contextmanager
from contextvars import ContextVar
from threading import Lock
from typing import Literal

from fastapi import APIRouter, Header, UploadFile
from fastapi.responses import JSONResponse, Response
from pydantic import Field

from . import learning, workspaces
from .adapters import get_adapter, limiting_reactant_enabled, ohms_law_enabled
from .content import CANDIDATE_DEMOS, DEMOS
from .insights import Insights, insights
from .live import Gemini, GenerationTrace, current_trace
from .languages import Language, localize
from .materials import FailureKind, MAX_BYTES, Paste, Problem, paste, pdf
from .models import Strict
from .questions import (
    append_signature,
    generate,
    generate_fresh,
    scenario_fingerprint,
    scenario_signature,
    supported_demo,
)
from .storage import configured_store
from .teaching import Choice, Format
from .workflow import RECOVERY_SECONDS, Store, Session, State, transition, view

router = APIRouter(prefix="/v2")


def restricted_demo():
    mode = os.getenv("BRIDGE_RESTRICTED_DEMO")
    staging = os.getenv("BRIDGE_ENV", "").strip().lower() == "staging"
    if not staging and mode in (None, "0"):
        return False
    token = os.getenv("BRIDGE_GATEWAY_TOKEN", "")
    if (mode != "1" or len(token) < 32 or not token.isascii() or not token.isprintable()
            or " " in token or any(os.getenv(name) for name in (
                "GEMINI_API_KEY", "GOOGLE_API_KEY", "BRIDGE_ENABLE_OHMS_LAW",
                "BRIDGE_ENABLE_LIMITING_REACTANT", "NEXT_PUBLIC_BRIDGE_ENABLE_OHMS_LAW",
                "NEXT_PUBLIC_BRIDGE_ENABLE_LIMITING_REACTANT"))):
        raise RuntimeError("Invalid restricted demo configuration")
    return True


RESTRICTED_DEMO = restricted_demo()
store: Store = configured_store()
expected_revision = ContextVar("expected_revision", default=None)


def _recovery_category(kind: FailureKind | None):
    if kind in (FailureKind.TIMEOUT, FailureKind.DEADLINE):
        return "provider_timeout"
    if kind == FailureKind.UNAVAILABLE:
        return "service_unavailable"
    return None


async def handle_problem(request, exc):
    headers = {}
    if exc.axis == "terminology" and exc.status in (429, 503):
        # Evict idle recovery data even if the learner never retries.
        asyncio.get_running_loop().call_later(RECOVERY_SECONDS + 1, store.recovery.purge)
    if isinstance(exc.kind, FailureKind):
        # Never log the URL, request headers, exception text or provider payload.
        trace = request.state.generation.id
        request.state.generation.category = exc.kind.value
        headers["X-Correlation-ID"] = trace
        stage = getattr(request.scope.get("route"), "name", "unknown")
        elapsed = round((perf_counter() - request.state.started) * 1000)
        logging.getLogger(__name__).warning(
            "generation_failure id=%s stage=%s axis=%s category=%s status=%d elapsed_ms=%d",
            trace, stage, exc.axis or "none", exc.kind.value, exc.status, elapsed)
    content = {
        "detail": exc.detail,
        "code": exc.code,
        "retryable": exc.status in (429, 503) and exc.code != "provider_configuration",
    }
    category = _recovery_category(exc.kind)
    if category:
        content["category"] = category
    return JSONResponse(status_code=exc.status, headers=headers, content=content)


async def limit_body(request, call_next):
    path = request.scope["path"]
    if RESTRICTED_DEMO and (request.method != "GET" or path not in {"/health", "/offline-demo", "/internal/mode"}):
        return JSONResponse({"detail": "Not found"}, status_code=404,
                            headers={"Cache-Control": "no-store"})
    gateway = os.getenv("BRIDGE_GATEWAY_TOKEN")
    if path == "/internal/mode":
        nonce = request.headers.get("x-bridge-nonce", "")
        if (not gateway or request.method != "GET" or len(nonce) != 32
                or any(c not in "0123456789abcdef" for c in nonce)):
            return Response(status_code=403)
        challenge = f"bridge-mode:v1:{nonce}"
        expected = hmac.digest(gateway.encode(), challenge.encode(), "sha256").hex()
        if not secrets.compare_digest(request.headers.get("x-bridge-challenge", "").encode(), expected.encode()):
            return Response(status_code=403)
        message = f"{challenge}:{int(RESTRICTED_DEMO)}"
        proof = hmac.digest(gateway.encode(), message.encode(), "sha256").hex()
        return Response(status_code=204, headers={"Cache-Control": "no-store", "X-Bridge-Proof": proof})
    if not gateway and (request.url.path.startswith("/v2/workspaces") or
                        request.headers.get("x-session-key", "").startswith("ws.")):
        return JSONResponse({"detail": "Private API"}, status_code=403)
    if (gateway or RESTRICTED_DEMO) and path != "/health" and (not gateway or not secrets.compare_digest(
            request.headers.get("x-bridge-gateway", "").encode(), gateway.encode())):
        return JSONResponse({"detail": "Private API"}, status_code=403,
                            headers={"Cache-Control": "no-store"})
    if request.method == "POST" and request.url.path.startswith("/v2"):
        length = request.headers.get("content-length", "")
        if not length.isdecimal() or len(length) > 10:
            return JSONResponse({"detail": "Content-Length required"}, status_code=411)
        maximum = MAX_BYTES + 65536 if request.url.path.endswith("/pdf") else 512000
        if int(length) > maximum:
            return JSONResponse({"detail": "Request too large"}, status_code=413)
    request.state.started = perf_counter()
    operation = {
        "/v2/sessions/evaluate": "bridgecheck",
        "/v2/learning/bridgeback/evaluate": "bridgeback",
        "/v2/questions": "questions",
        "/v2/workspaces/attach": "questions",
        "/v2/sessions": "localization",
        "/v2/learning/switch": "lesson",
        "/v2/learning/personaclass": "lesson",
        "/v2/learning/extension": "extension",
        "/v2/learning/termbridge": "termbridge",
    }.get(request.url.path, "other")
    trace = request.state.generation = GenerationTrace(operation)
    revision = request.headers.get("x-workspace-revision")
    if revision is not None and (not revision.isascii() or not revision.isdecimal() or len(revision) > 18):
        return JSONResponse({"detail": "Invalid revision"}, status_code=422)
    fence = expected_revision.set(int(revision) if revision is not None else None)
    token = current_trace.set(trace)
    status = 500
    try:
        response = await call_next(request)
        if path == "/offline-demo":
            response.headers["X-Bridge-Mode"] = str(int(RESTRICTED_DEMO))
        status = response.status_code
        response.headers["Cache-Control"] = "no-store"
        return response
    finally:
        expected_revision.reset(fence)
        current_trace.reset(token)
        if trace.attempts and status >= 400 and trace.category == "none":
            trace.category = "validation_rejection" if status == 422 else "operation_failure"
        if trace.attempts or trace.category != "none":
            logging.getLogger(__name__).warning(
                "generation_outcome id=%s operation=%s attempts=%d outcome=%s category=%s "
                "retries=%d status=%d elapsed_ms=%d application_recovery=%s "
                "input_tokens=%s output_tokens=%s thinking_tokens=%s",
                trace.id, operation, trace.attempts,
                "success" if 200 <= status < 300 else "failure", trace.category, trace.retries, status,
                round((perf_counter()-request.state.started)*1000), trace.application_recovery,
                trace.format_token_count("input_tokens"),
                trace.format_token_count("output_tokens"),
                trace.format_token_count("thinking_tokens"))


# PostgreSQL revision checks prevent stale commits, but run after inference.
# Reserve before reading either assessment, through commit or rollback.
_evaluating: set[str] = set()
_guard = Lock()


@contextmanager
def evaluation_slot(key, action):
    if action != "evaluate":
        yield
        return
    with _guard:
        if key in _evaluating:
            raise Problem(409, "Evaluation in progress", code="concurrent_request")
        _evaluating.add(key)
    try:
        yield
    finally:
        with _guard:
            _evaluating.remove(key)


class Selection(Strict):
    concept: str = Field(min_length=1, max_length=100)
    page: int = Field(default=1, ge=1, le=30)
    fresh: bool | Literal["auto"] = False


class Start(Strict):
    mode: Literal["gemini", "mock"]
    language: Language = "en"


class Answer(Strict):
    text: str = Field(max_length=2000)


def read_session(key):
    if key.startswith("ws."):
        workspaces.lookup(store, key)
    return store.get("session", key)


@contextmanager
def edit_session(key):
    if key.startswith("ws."):
        with workspaces.lease(store, key, expected=expected_revision.get()) as pending:
            yield pending.session()
    else:
        with store.edit(key) as session:
            yield session


class Registration(Strict):
    previous_revision: int | None = Field(default=None, ge=0)
    language: Language
    demo: Literal["osmosis", "derivative", "ohms_law", "limiting_reactant"] | None = None


def _demo_doc(key: str):
    if key in DEMOS:
        return DEMOS[key]
    if key == "ohms_law" and ohms_law_enabled():
        return CANDIDATE_DEMOS["ohms_law"]
    if key == "limiting_reactant" and limiting_reactant_enabled():
        return CANDIDATE_DEMOS["limiting_reactant"]
    raise Problem(422, "Invalid demonstration")


def _active_or_candidate_demo(concept: str):
    if concept in DEMOS:
        return DEMOS[concept]
    if concept == "ohms_law" and ohms_law_enabled():
        return CANDIDATE_DEMOS["ohms_law"]
    if concept == "limiting_reactant" and limiting_reactant_enabled():
        return CANDIDATE_DEMOS["limiting_reactant"]
    return None


@router.post("/workspaces")
def bind(data: Registration, x_material_key: str = Header(),
         x_workspace_key: str | None = Header(None)):
    if (x_workspace_key is None) != (data.previous_revision is None):
        raise Problem(422, "Incomplete replacement")
    previous = workspaces.internal_key(x_workspace_key) if x_workspace_key is not None else None
    doc = store.get("material", x_material_key)
    if data.demo and doc != _demo_doc(data.demo):
        raise Problem(422, "Invalid demonstration")
    adapter = get_adapter(data.demo) if data.demo else None
    title = adapter.title if adapter else doc.title
    metadata = dict(id=secrets.token_hex(16), title=title, documentTitle=doc.title,
                    language=data.language, pages=len(doc.pages), page=1, demo=data.demo)
    handle = workspaces.register(store, x_material_key, metadata, previous, data.previous_revision)
    return dict(handle=handle, id=metadata["id"])


@router.get("/workspaces")
def resolve(x_workspace_key: str = Header()):
    key = workspaces.internal_key(x_workspace_key)
    return dict(**workspaces.lookup(store, key), sessionKey=key)


@router.delete("/workspaces")
def revoke(x_workspace_key: str = Header(), x_workspace_revision: int | None = Header(None)):
    workspaces.remove(store, workspaces.internal_key(x_workspace_key), x_workspace_revision)
    return {"deleted": True}


@router.post("/workspaces/attach")
def attach(data: Selection, x_workspace_key: str = Header()):
    x_workspace_key = workspaces.internal_key(x_workspace_key)
    setup = workspaces.lookup(store, x_workspace_key)
    with workspaces.lease(store, x_workspace_key, attaching=True) as pending:
        doc = pending.value
        concept = setup["demo"] or data.concept
        prior_sigs = list(setup.get("seen_signatures") or [])[-16:]
        prior_scens = list(setup.get("seen_scenarios") or [])[-16:]
        has_live_key = bool(os.getenv("GEMINI_API_KEY") or os.getenv("GOOGLE_API_KEY"))
        env = os.getenv("BRIDGE_ENV", "development").strip().lower()
        deployed = (
            env in {"staging", "production"}
            or "RENDER" in os.environ
            or any(
                os.getenv(k, "").strip().lower() in {"production", "prod", "staging"}
                for k in ("NODE_ENV", "APP_ENV", "ENVIRONMENT")
            )
        )
        allow_predefined_offline = (env in {"development", "test"}) and not deployed
        if data.fresh == "auto" and not has_live_key and not allow_predefined_offline:
            raise Problem(
                503,
                "Gemini credentials unavailable",
                code="provider_configuration",
                kind=FailureKind.CONFIG,
            )
        use_fresh = (
            True
            if data.fresh is True
            else (data.fresh == "auto" and has_live_key)
        )
        ai = Gemini()
        if use_fresh:
            pair = generate_fresh(
                doc,
                concept,
                data.page,
                ai,
                exclude_signatures=prior_sigs,
                exclude_scenarios=prior_scens,
            )
            generated = True
        else:
            pair = generate(doc, concept, data.page, ai)
            demo_match = _active_or_candidate_demo(concept)
            generated = doc != demo_match
        language = setup["language"]
        translated = localize(pair, language, ai if generated else None)
        if generated:
            seen_sigs = append_signature(prior_sigs, scenario_signature(pair))
            seen_scens = append_signature(prior_scens, scenario_fingerprint(pair.scenario))
        else:
            seen_sigs, seen_scens = prior_sigs, prior_scens
        demo_match = _active_or_candidate_demo(concept)
        session = Session(
            translated,
            True,
            language=language,
            generated=generated,
            construction="deterministic" if use_fresh and supported_demo(doc, concept) else None,
            fresh_demo=use_fresh and doc == demo_match,
            calls=ai.calls,
            seen_signatures=seen_sigs,
            seen_scenarios=seen_scens,
        )
        transition(session, "start")
        pending.attach(
            session,
            data.page,
            seen_signatures=seen_sigs if generated else None,
            seen_scenarios=seen_scens if generated else None,
        )
    return {"sessionKey": x_workspace_key}


def register(doc):
    return dict(material_key=store.put("material", doc), document_id=doc.id,
                title=doc.title, origin=doc.origin, page_count=len(doc.pages))


@router.post("/materials/demo/{key}")
def demo(key: Literal["osmosis", "derivative", "ohms_law", "limiting_reactant"]):
    return register(_demo_doc(key))


@router.post("/materials/text")
def add_text(data: Paste):
    return register(paste(data))


@router.post("/materials/pdf")
def upload(file: UploadFile):
    if (file.content_type != "application/pdf" or
            not (file.filename or "").lower().endswith(".pdf")):
        raise Problem(415, "Upload a PDF")
    return register(pdf(file.file.read(MAX_BYTES + 1)))


@router.get("/materials")
def material(x_material_key: str = Header()):
    return store.get("material", x_material_key)


@router.post("/questions")
def questions(data: Selection, x_material_key: str = Header()):
    doc = store.get("material", x_material_key)
    ai = Gemini()
    if data.fresh:
        pair = generate_fresh(doc, data.concept, data.page, ai)
        generated = True
        mode = "deterministic" if supported_demo(doc, data.concept) else "gemini-fresh"
    else:
        pair = generate(doc, data.concept, data.page, ai)
        demo_match = _active_or_candidate_demo(data.concept)
        generated = doc != demo_match
        mode = "gemini" if generated else "predefined"
    demo_match = _active_or_candidate_demo(data.concept)
    fresh_demo = bool(data.fresh) and doc == demo_match
    return dict(pair_key=store.put("pair", (pair, generated, fresh_demo, mode)),
                generation=mode, usage=ai.calls)


@router.post("/sessions")
def create(data: Start, x_pair_key: str = Header()):
    pair, generated, fresh_demo, mode = store.get("pair", x_pair_key)
    if generated and data.mode == "mock":
        raise Problem(422, "Uploaded questions require live evidence extraction")
    ai = Gemini() if generated else None
    translated = localize(pair, data.language, ai)
    session = Session(translated, data.mode == "gemini", language=data.language, generated=generated,
                      construction=mode if mode == "deterministic" else None, fresh_demo=fresh_demo,
                      seen_signatures=append_signature([], scenario_signature(pair)) if generated else [],
                      seen_scenarios=append_signature([], scenario_fingerprint(pair.scenario)) if generated else [],
                      calls=ai.calls if ai else [])
    return dict(session_key=store.put("session", session), **view(session))


@router.get("/sessions")
def current(x_session_key: str = Header()):
    session = read_session(x_session_key)
    with session.lock:
        return view(session.transfer or session)


@router.get("/sessions/sources")
def sources(x_session_key: str = Header()):
    session = read_session(x_session_key)
    with session.lock:
        if (session.transfer or session).state != State.INTERVENTION_READY:
            raise Problem(409, "Complete assessment before reviewing sources")
        return dict(excerpt_id=session.pair.excerpt_id, quote=session.pair.quote)


@router.get("/sessions/stage")
def session_stage(x_session_key: str = Header()):
    session = read_session(x_session_key)
    with session.lock:
        return {"stage": learning.stage(session)}


@router.get("/sessions/check")
def check_snapshot(x_session_key: str = Header()):
    session = read_session(x_session_key)
    with session.lock:
        return learning.check_snapshot(session)


@router.post("/sessions/{action}")
def step(action: Literal["start", "application", "reveal", "terminology", "evaluate",
                         "continue", "clarification", "skip"],
         data: Answer | None = None, x_session_key: str = Header()):
    if (action in ("application", "terminology", "clarification")) != (data is not None):
        raise Problem(422, "Supply text only for answer submissions")
    with evaluation_slot(x_session_key, action), edit_session(x_session_key) as session:
        if session.transfer:
            raise Problem(409, "Use BridgeBack actions")
        if (x_session_key.startswith("ws.") and data and
                action in ("application", "terminology") and getattr(session, action)):
            workspaces.conflict()
        transition(session, action, data.text if data else "")
        return view(session)


class SelectionRequest(Strict):
    choice: Choice
    format: Format | None = None


class FormatRequest(Strict):
    format: Format


@router.get("/learning/recommendation")
def recommend(x_session_key: str = Header()):
    s = read_session(x_session_key)
    with s.lock:
        return learning.recommendation(s)


@router.post("/learning/select")
def choose_support(data: SelectionRequest, x_session_key: str = Header()):
    with edit_session(x_session_key) as s:
        return learning.select(s, data.choice, data.format)


@router.post("/learning/termbridge")
def termbridge(x_session_key: str = Header()):
    with edit_session(x_session_key) as s:
        return learning.teach(s, "term_only")


@router.post("/learning/personaclass")
@router.post("/learning/switch")
def persona(data: FormatRequest, x_session_key: str = Header()):
    with edit_session(x_session_key) as s:
        return learning.teach(s, data.format)


@router.post("/learning/extension")
def extension(x_session_key: str = Header()):
    with edit_session(x_session_key) as s:
        return learning.teach(s, "extension")


@router.post("/learning/bridgeback/{action}")
def reassess(action: Literal["start", "application", "reveal", "terminology", "evaluate",
                             "continue", "clarification", "skip"],
             data: Answer | None = None, x_session_key: str = Header()):
    if (action in ("application", "terminology", "clarification")) != (data is not None):
        raise Problem(422, "Supply text only for answer submissions")
    with evaluation_slot(x_session_key, action), edit_session(x_session_key) as s:
        return learning.bridge(s, action, data.text if data else "")


@router.get("/learning/workspace")
def workspace(x_session_key: str = Header()):
    s = read_session(x_session_key)
    with s.lock:
        return learning.workspace(s)


class FinishRequest(Strict):
    mode: Literal["term_only", "extension", "story", "visual", "steps"]


@router.post("/learning/finish")
def finish(data: FinishRequest, x_session_key: str = Header()):
    with edit_session(x_session_key) as s:
        learning.finish(s, data.mode)
        return learning.workspace(s)


@router.post("/learning/workspace/start")
def start_transfer(x_session_key: str = Header()):
    with edit_session(x_session_key) as s:
        if not learning.finished(s):
            raise Problem(409, "Confirm lesson completion first")
        learning.bridge(s, "start")
        return learning.workspace(s)


@router.get("/learning/insights", response_model=Insights)
def learning_insights(x_session_key: str = Header()):
    session = read_session(x_session_key)
    with session.lock:
        return insights(session)


@router.get("/learning/outcomes")
def comparison(x_session_key: str = Header()):
    s = read_session(x_session_key)
    with s.lock:
        return learning.outcomes(s)


@router.get("/learning/progress")
def restore(x_session_key: str = Header()):
    s = read_session(x_session_key)
    with s.lock:
        return learning.progress(s)


@router.delete("/sessions")
def delete_session(x_session_key: str = Header()):
    if x_session_key.startswith("ws."):
        workspaces.remove(store, x_session_key)
    else:
        store.delete("session", x_session_key)
    return {"deleted": True}


@router.delete("/materials")
def delete_material(x_material_key: str = Header()):
    store.delete("material", x_material_key)
    return {"deleted": True}


@router.delete("/questions")
def delete_pair(x_pair_key: str = Header()):
    store.delete("pair", x_pair_key)
    return {"deleted": True}
