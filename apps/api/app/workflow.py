"""Assessment state machine and in-process store for offline sessions."""
from dataclasses import dataclass, field
import json
import re
from contextvars import ContextVar
from hashlib import sha256
from enum import StrEnum
from secrets import token_urlsafe
from threading import Lock
from time import monotonic, time
from contextlib import contextmanager
from typing import Protocol

from .adapters import adapter_for_scenario, limiting_reactant_enabled, ohms_law_enabled
from .engine import band, classify
from .live import Gemini
from .semantic import AppliedEvidence, Semantics, observe, passage, validated_observation
from .languages import clarification_question
from .materials import FailureKind, Problem, has_invalid_unicode, suspicious
from .models import (Application, ConceptScore, Evidence, Finding, Observation,
                     TermScore, Thresholds)
from .questions import Pair
from .service import POINTS
from .synthetic import OBSERVATIONS


class State(StrEnum):
    MATERIAL_READY = "MATERIAL_READY"
    APPLICATION_PENDING = "APPLICATION_PENDING"
    APPLICATION_SUBMITTED = "APPLICATION_SUBMITTED"
    TERMINOLOGY_PENDING = "TERMINOLOGY_PENDING"
    TERMINOLOGY_SUBMITTED = "TERMINOLOGY_SUBMITTED"
    DIAGNOSIS_READY = "DIAGNOSIS_READY"
    CLARIFICATION_PENDING = "CLARIFICATION_PENDING"
    INTERVENTION_READY = "INTERVENTION_READY"


@dataclass
class Session:
    pair: Pair
    live: bool
    state: State = State.MATERIAL_READY
    application: str = ""
    terminology: str = ""
    clarification: str | None = None
    axis: str | None = None
    evidence: Evidence | None = None
    finding: Finding | None = None
    calls: list = field(default_factory=list)
    lock: Lock = field(default_factory=Lock)
    language: str = "en"
    started: float = field(default_factory=time)
    finished: float | None = None
    selected: str | None = None
    format: str | None = None
    active_lesson: str | None = None
    finished_lessons: list[str] = field(default_factory=list)
    lessons: dict = field(default_factory=dict)
    history: list = field(default_factory=list)
    transfer: "Session | None" = None
    generated: bool = False
    clarification_skipped: bool = False
    seen_signatures: list[str] = field(default_factory=list)
    seen_scenarios: list[str] = field(default_factory=list)
    fresh_demo: bool | None = None  # Older snapshots rely on the original source and history checks.
    construction: str | None = None


class Store(Protocol):
    recovery: "Recovery"
    def put(self, kind: str, value) -> str: ...
    def get(self, kind: str, key: str): ...
    def edit(self, key: str): ...
    def delete(self, kind: str, key: str): ...


# Only a guarded store edit can supply the session identity and actual revision.
_recovery = ContextVar("axis_recovery", default=None)
EVALUATION_VERSION = 1
RECOVERY_SECONDS = 90


@dataclass(frozen=True)
class CompletedApplication:
    expires: float
    fingerprint: bytes
    details: Semantics
    repaired: bool


class Recovery:
    def __init__(self):
        self.entries: dict[bytes, CompletedApplication] = {}
        self.lock = Lock()

    @contextmanager
    def bind(self, key, revision):
        token = _recovery.set((self, sha256(key.encode()).digest(), revision))
        try:
            yield
        finally:
            _recovery.reset(token)

    def discard(self, key):
        with self.lock:
            self.entries.pop(sha256(key.encode()).digest(), None)

    def take(self, key):
        with self.lock:
            entry = self.entries.pop(key, None)
            if entry and entry.expires > monotonic():
                return entry

    def purge(self):
        with self.lock:
            now = monotonic()
            self.entries = {k: v for k, v in self.entries.items() if v.expires > now}

    def save(self, key, entry):
        with self.lock:
            if len(self.entries) < 128 and entry.expires > monotonic():
                self.entries[key] = entry


class Memory:
    def __init__(self):
        self.recovery = Recovery()
        self.records = {}
        self.lock = Lock()

    def put(self, kind, value):
        with self.lock:
            now = monotonic()
            self.records = {k: v for k, v in self.records.items() if v[0] > now}
            if len(self.records) >= 500:
                raise Problem(503, "Local store full")
            key = token_urlsafe(24)
            self.records[kind, key] = (now + 3600, value)
            return key

    def get(self, kind, key):
        with self.lock:
            until, value = self.records.get((kind, key), (0, None))
            if until <= monotonic():
                self.records.pop((kind, key), None)
                raise Problem(404, "Missing or expired resource")
            return value

    @contextmanager
    def edit(self, key):
        session = self.get("session", key)
        with session.lock, self.recovery.bind(key, session.started):
            yield session

    def delete(self, kind, key):
        with self.lock:
            self.records.pop((kind, key), None)
            if kind == "session":
                self.recovery.discard(key)


def unknown(axis, source, status="ambiguous"):
    fields = dict(status=status, source_id=source, quote=None)
    if axis == "application":
        return Application(**fields, misconception=None)
    return Observation(**fields)


def original_span(source, quote):
    """Recover a literal source span when line wrapping alone changed."""
    if quote in source:
        return quote
    tokens = quote.split()
    if not tokens or len(quote) > 2 * len(source):
        raise Problem(502, "Unverified source span", kind=FailureKind.EVIDENCE)
    match = re.search(r"\s+".join(map(re.escape, tokens)), source)
    if not match:
        raise Problem(502, "Unverified source span", kind=FailureKind.EVIDENCE)
    return match.group()


def extract_axis(pair, axis, text, extra, ai):
    """Isolate tasks so terminology cannot influence application scoring."""
    source = pair.excerpt_id
    applied = axis == "application"
    if not text.strip() and not (extra or "").strip():
        return unknown(axis, source, "missing")
    if suspicious(text) or suspicious(extra or ""):
        return unknown(axis, source)
    if ai is None:
        candidate = (extra or text).strip()
        if extra and OBSERVATIONS.get((pair.concept, axis, text.strip()), (None,))[0] == "contradictory":
            return unknown(axis, source, "contradictory")
        status, error = OBSERVATIONS.get((pair.concept, axis, candidate),
                                         ("ambiguous", None))
        # Separate offline fixtures so memorized baseline answers cannot score on transfer.
        adapter = adapter_for_scenario(pair.scenario)
        if applied and adapter:
            transfer_result = adapter.offline_transfer_verdict(pair.scenario, candidate)
            if transfer_result is not None:
                status, error = transfer_result
        if not applied and candidate.casefold() in [v.casefold() for v in pair.variants]:
            status = "correct"
        fields = dict(status=status, quote=candidate or None, source_id=source)
        return Application(**fields, misconception=error) if applied else Observation(**fields)

    try:
        return observe(pair, text, extra, ai, applied)
    except Problem as exc:
        exc.axis = "application" if applied else "terminology"
        raise


def unresolved_axis(concept, policy):
    # Only called for inconclusive findings. When both axes need work, ask about reasoning first.
    if band(concept.score, policy.concept_low, policy.concept_min) is None:
        return "application"
    return "terminology"


def evaluate_axes(session, ai):
    pair = session.pair
    scope = _recovery.get()
    if scope:
        cache, key, revision = scope
        previous = cache.take(key)
    if session.evidence:
        return {axis: (extract_axis(pair, axis, getattr(session, axis), session.clarification, ai)
                       if session.axis == axis else getattr(session.evidence, axis))
                for axis in ("application", "terminology")}

    entry = None
    eligible = (scope and session.live and session.state == State.TERMINOLOGY_SUBMITTED
                and session.finding is None and session.clarification is None
                and session.axis is None and getattr(ai, "allow_recovery", False))
    if eligible:
        identity = (EVALUATION_VERSION, revision, session.started, session.language,
                    session.generated, session.construction, ai.model, "application",
                    ohms_law_enabled(), limiting_reactant_enabled(),
                    pair.model_dump(mode="json"), session.application, session.terminology)
        fingerprint = sha256(json.dumps(identity, sort_keys=True).encode()).digest()
        if previous and previous.fingerprint == fingerprint:
            entry = previous
        ai.trace.application_recovery = "hit" if entry else "miss"

    if entry:
        application = validated_observation(pair, session.application, None, entry.details,
                                            True, passage(pair, True))
        ai.repair_used = entry.repaired
    else:
        application = extract_axis(pair, "application", session.application, session.clarification, ai)
        if eligible and isinstance(application, AppliedEvidence):
            entry = CompletedApplication(monotonic() + RECOVERY_SECONDS, fingerprint,
                                         application.details, getattr(ai, "repair_used", False))
    try:
        terminology = extract_axis(pair, "terminology", session.terminology, session.clarification, ai)
    except Problem as exc:
        if (entry and exc.status in (429, 503)
                and exc.kind in (FailureKind.TIMEOUT, FailureKind.DEADLINE,
                                 FailureKind.UNAVAILABLE, FailureKind.RATE)):
            cache.save(key, entry)
        raise
    return dict(application=application, terminology=terminology)


def evaluate(session, ai):
    pair = session.pair
    if any(has_invalid_unicode(v) for v in (pair.application, pair.terminology, pair.expected_application, pair.term, pair.quote)):
        raise Problem(422, "Persisted question contains invalid or corrupted characters", kind=FailureKind.SCHEMA)
    claims = evaluate_axes(session, ai)
    evidence = Evidence(**claims, source_quote=pair.quote)
    c = ConceptScore(score=POINTS.get(evidence.application.status),
                     misconception=evidence.application.misconception)
    t = TermScore(score=POINTS.get(evidence.terminology.status))
    policy = Thresholds()
    outcome, action, question = classify(c, t, policy)
    if question and session.clarification is not None:
        question, action = None, "abstain"
    elif question:
        axis = unresolved_axis(c, policy)
        question = clarification_question(pair, axis, evidence, session.language)
    if session.finding:
        session.history.append(dict(finding=session.finding.model_dump(mode="json"),
                                    evidence=session.evidence.model_dump(mode="json", serialize_as_any=True)))
    session.finding = Finding(
        concept_id=pair.concept, concept=c, terminology=t, policy=policy,
        outcome=outcome, intervention=action, clarification=question,
        source_id=pair.excerpt_id, provider=ai.model if ai else "synthetic-lookup")
    session.evidence = evidence
    session.state = State.DIAGNOSIS_READY


def transition(s, action, answer=""):
    # Caller holds session lock. Locked submissions survive a failed evaluation.
    if action == "start" and s.state == State.MATERIAL_READY:
        s.state = State.APPLICATION_PENDING
    elif action == "application" and s.state == State.APPLICATION_PENDING:
        s.application = answer
        s.state = State.APPLICATION_SUBMITTED
    elif action == "reveal" and s.state == State.APPLICATION_SUBMITTED:
        s.state = State.TERMINOLOGY_PENDING
    elif action == "terminology" and s.state == State.TERMINOLOGY_PENDING:
        s.terminology = answer
        s.state = State.TERMINOLOGY_SUBMITTED
    elif action == "skip" and s.state == State.CLARIFICATION_PENDING:
        s.clarification_skipped = True
        s.finding = s.finding.model_copy(update={"clarification": None, "intervention": "abstain"})
        s.state = State.INTERVENTION_READY
        s.finished = time()
    elif action == "clarification" and s.state == State.CLARIFICATION_PENDING:
        if s.clarification is not None:
            raise Problem(409, "Clarification already locked")
        s.clarification = answer
        s.state = State.TERMINOLOGY_SUBMITTED
    elif action == "evaluate" and s.state == State.TERMINOLOGY_SUBMITTED:
        ai = Gemini() if s.live else None
        try:
            evaluate(s, ai)
        finally:
            if ai:
                s.calls = (s.calls + ai.calls)[-20:]
    elif action == "continue" and s.state == State.DIAGNOSIS_READY:
        if s.finding.clarification:
            s.axis = unresolved_axis(s.finding.concept, s.finding.policy)
            s.state = State.CLARIFICATION_PENDING
        else:
            s.state = State.INTERVENTION_READY
            s.finished = time()
    else:
        raise Problem(409, "Invalid assessment transition")


def view(s):
    result = dict(state=s.state, mode="gemini" if s.live else "mock")
    if s.state == State.APPLICATION_PENDING:
        result["question"] = s.pair.application
    if s.state == State.TERMINOLOGY_PENDING:
        result["question"] = s.pair.terminology
    if s.state == State.CLARIFICATION_PENDING:
        # Rebuild the prompt on resume, including sessions saved before context was exposed.
        result["question"] = clarification_question(s.pair, s.axis, s.evidence, s.language)
        result["clarificationContext"] = dict(axis=s.axis, scenario=s.pair.application)
    if s.state in (State.DIAGNOSIS_READY, State.INTERVENTION_READY):
        if s.finding.intervention == "abstain":
            result["support"] = "learner_choice"
        result.update(finding=s.finding, usage=s.calls,
                      evidence={a: getattr(s.evidence, a).quote
                                for a in ("application", "terminology")})
    return result
