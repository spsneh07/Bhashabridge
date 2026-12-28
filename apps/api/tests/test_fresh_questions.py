"""Mocked tests for fresh source-grounded Gemini question generation (Phase 5D.0)."""
from copy import deepcopy

import pytest
from fastapi.testclient import TestClient

from app import routes
from app.content import DEMOS
from app.main import app
from app.materials import FailureKind, Problem
from app.offline_demo import build_offline_demo
from app.questions import (
    MAX_RECENT_SIGNATURES,
    RUBRIC,
    Gradient,
    Motion,
    Pair,
    Review,
    append_signature,
    generate_fresh,
    generate_fresh_transfer,
    is_duplicate,
    predefined,
    scenario_fingerprint,
    scenario_signature,
    validate_dynamic_structure,
)
from app.storage import decode, encode
from app.workflow import Memory, Session, State, transition

PASTED_OSMOSIS = DEMOS["osmosis"].model_copy(update={"origin": "pasted"})
PASTED_DERIVATIVE = DEMOS["derivative"].model_copy(update={"origin": "pasted"})


class ScriptedAI:
    """Deterministic fake Gemini client. Never makes network calls."""

    def __init__(self, responses):
        self.responses = list(responses)
        self.calls = []
        self.prompts = []
        self.model = "mock-gemini"

    def ask(self, task, data, schema):
        self.prompts.append((task, data, schema.__name__))
        self.calls.append({"provider": "mock", "model": self.model})
        if not self.responses:
            raise AssertionError("Unexpected extra AI call")
        item = self.responses.pop(0)
        if isinstance(item, Exception):
            raise item
        if isinstance(item, dict):
            return schema.model_validate(item)
        return schema.model_validate(item.model_dump())


def _bio_pair(*, c_a=2, c_b=7, app_text=None, term_q=None, expected="C to D because D has more sugar."):
    page = DEMOS["osmosis"].pages[0]
    return dict(
        scenario=Gradient(
            concentrations={"C": c_a, "D": c_b},
            water_passes=True,
            solute_passes=False,
            equal_pressure=True,
        ).model_dump(),
        concept="osmosis",
        application=app_text
        or (
            f"At equal pressure, a selective membrane separates chamber C ({c_a}% sugar) "
            f"and chamber D ({c_b}% sugar). Only water crosses. Which way is net water flow and why?"
        ),
        terminology=term_q
        or "Which process moves water toward higher solute concentration? A) osmosis B) evaporation C) filtration",
        expected_application=expected,
        term="osmosis",
        variants=["osmosis", "ऑस्मोसिस"],
        misconceptions={
            "reversed_gradient": "Water moves toward lower sugar concentration",
            "solute_crosses": "Sugar crosses the membrane",
        },
        rubric=RUBRIC,
        excerpt_id=page.excerpt_id,
        quote=page.text,
    )


def _math_pair(*, a=2, b=0, c=0, seconds=4, app_text=None, expected=None):
    page = DEMOS["derivative"].pages[0]
    pred = 2 * a * seconds + b
    return dict(
        scenario=Motion(a=a, b=b, c=c, seconds=seconds).model_dump(),
        concept="derivative",
        application=app_text
        or f"A runner moves along x={a}t² metres in t seconds. How fast is the runner moving at {seconds} seconds and why?",
        terminology="Which concept gives instantaneous rate of change? A) derivative B) integral C) mean",
        expected_application=expected or f"Derivative gives {pred} m/s at {seconds} s.",
        term="derivative",
        variants=["derivative", "first derivative"],
        misconceptions={
            "distance_as_speed": "Position equals velocity",
            "average": "Divide position by elapsed time",
        },
        rubric=RUBRIC,
        excerpt_id=page.excerpt_id,
        quote=page.text,
    )


_OK_REVIEW = Review(grounded=True, independent=True, safe=True)
_BAD_REVIEW = Review(grounded=False, independent=True, safe=True)


def _bio_for_sampled(exclude=(), *, app_text=None, term_q=None, expected=None):
    from app.adapters import get_adapter
    g = get_adapter("osmosis").sample_scenario(exclude)
    low, high = sorted(g.concentrations, key=g.concentrations.get)
    c_low, c_high = g.concentrations[low], g.concentrations[high]
    page = DEMOS["osmosis"].pages[0]
    return dict(
        scenario=g.model_dump(),
        concept="osmosis",
        application=app_text
        or (
            f"At equal pressure, a selective membrane separates {low} ({c_low}% sugar) "
            f"and {high} ({c_high}% sugar). Only water crosses. Which way is net water flow and why?"
        ),
        terminology=term_q
        or "Which process moves water toward higher solute concentration? A) osmosis B) evaporation C) filtration",
        expected_application=expected or f"{low} to {high} because {high} has more sugar.",
        term="osmosis",
        variants=["osmosis", "ऑस्मोसिस"],
        misconceptions={
            "reversed_gradient": "Water moves toward lower sugar concentration",
            "solute_crosses": "Sugar crosses the membrane",
        },
        rubric=RUBRIC,
        excerpt_id=page.excerpt_id,
        quote=page.text,
    )


def test_fresh_generation_succeeds_with_grounding_review():
    cand = _bio_for_sampled()
    ai = ScriptedAI([cand, _OK_REVIEW])
    pair = generate_fresh(PASTED_OSMOSIS, "osmosis", 1, ai)
    assert isinstance(pair.scenario, Gradient)
    assert pair.scenario.model_dump() == cand["scenario"]
    assert pair.excerpt_id == DEMOS["osmosis"].pages[0].excerpt_id
    assert len(ai.prompts) == 2
    assert ai.prompts[1][2] == "Review"


def test_fresh_generation_refuses_missing_ai_no_silent_fallback():
    with pytest.raises(Problem) as exc:
        generate_fresh(DEMOS["osmosis"], "osmosis", 1, None)
    assert exc.value.status == 503
    assert exc.value.code == "provider_configuration"
    assert exc.value.kind == FailureKind.CONFIG


def test_duplicate_detection_and_bounded_signature_ring():
    p1 = Pair.model_validate(_bio_pair(c_a=2, c_b=7))
    p2_reordered = Pair.model_validate(
        {
            **_bio_pair(c_a=2, c_b=7),
            "scenario": {
                "concentrations": {"D": 7, "C": 2},
                "water_passes": True,
                "solute_passes": False,
                "equal_pressure": True,
            },
        }
    )
    p3_diff = Pair.model_validate(_bio_pair(c_a=3, c_b=8))

    assert scenario_fingerprint(p1.scenario) == scenario_fingerprint(p2_reordered.scenario)
    assert is_duplicate(p2_reordered, [], [scenario_fingerprint(p1.scenario)])
    assert not is_duplicate(p3_diff, [scenario_signature(p1)], [scenario_fingerprint(p1.scenario)])

    ring = []
    for i in range(MAX_RECENT_SIGNATURES + 10):
        ring = append_signature(ring, f"sig-{i}")
    assert len(ring) == MAX_RECENT_SIGNATURES
    assert ring[0] == "sig-10"
    assert ring[-1] == f"sig-{MAX_RECENT_SIGNATURES + 9}"


def test_fresh_generation_rejects_duplicate_and_retries_bounded():
    dup = _bio_pair(c_a=2, c_b=7)
    excl = {scenario_fingerprint(Gradient(**dup["scenario"]))}
    fresh = _bio_for_sampled(excl)
    ai = ScriptedAI([dup, fresh, _OK_REVIEW])
    pair = generate_fresh(
        PASTED_OSMOSIS,
        "osmosis",
        1,
        ai,
        exclude_scenarios=excl,
    )
    assert pair.scenario.model_dump() == fresh["scenario"]
    assert len(ai.prompts) == 3

    # Exhausting retry budget raises explicit 422 without fallback
    exhausted = ScriptedAI([dup, dup])
    with pytest.raises(Problem) as exc:
        generate_fresh(
            PASTED_OSMOSIS,
            "osmosis",
            1,
            exhausted,
            exclude_scenarios=excl,
        )
    assert exc.value.status == 422


@pytest.mark.parametrize(
    "bad_kwargs",
    [
        {"app_text": "Chamber C has 2% sugar and D has 7% sugar. Explain this."},  # no '?'
        {"term_q": "Which process is this? osmosis, evaporation, or filtration?"},  # no A) B) C)
        {"term_q": "Which process is this? A) osmosis B) osmosis C) filtration"},  # duplicate option
        {"c_a": 5, "c_b": 5},  # equal concentrations
    ],
)
def test_validate_dynamic_structure_rejects_bad_bio_candidates(bad_kwargs):
    pair = Pair.model_validate(_bio_pair(**bad_kwargs))
    with pytest.raises(Problem) as exc:
        validate_dynamic_structure(pair)
    assert exc.value.status == 422


def test_validate_dynamic_structure_rejects_velocity_leak_and_bad_motion():
    leaked = Pair.model_validate(
        _math_pair(
            a=2,
            seconds=4,
            app_text="At 4 s the object moves at 16 m/s. Why is x=2t² moving like that?",
        )
    )
    with pytest.raises(Problem) as exc:
        validate_dynamic_structure(leaked)
    assert exc.value.status == 422
    assert "leaks" in exc.value.detail.lower()

    constant = Pair.model_validate(_math_pair(a=0, b=0, c=5, seconds=3))
    with pytest.raises(Problem) as exc:
        validate_dynamic_structure(constant)
    assert exc.value.status == 422


def test_grounding_review_rejection_raises_explicit_error():
    cand = _bio_for_sampled()
    ai = ScriptedAI([cand, _BAD_REVIEW, cand, _BAD_REVIEW])
    with pytest.raises(Problem) as exc:
        generate_fresh(PASTED_OSMOSIS, "osmosis", 1, ai)
    assert exc.value.status == 422
    assert "uncertain" in exc.value.detail.lower()


def test_fresh_transfer_guarantees_independent_scenario_and_source_trace():
    baseline = Pair.model_validate(_bio_pair(c_a=2, c_b=7))
    same_as_base = _bio_pair(c_a=2, c_b=7)
    distinct = _bio_for_sampled({scenario_fingerprint(baseline.scenario)})
    ai = ScriptedAI([same_as_base, distinct, _OK_REVIEW])

    child = generate_fresh_transfer(baseline, PASTED_OSMOSIS, 1, ai)
    assert child.scenario != baseline.scenario
    assert child.excerpt_id == baseline.excerpt_id
    assert child.quote == baseline.quote
    assert child.term == baseline.term
    assert child.concept == baseline.concept


def test_workspace_attach_fresh_is_stable_on_resume(monkeypatch):
    memory = Memory()
    monkeypatch.setattr(routes, "store", memory)
    monkeypatch.delenv("BRIDGE_GATEWAY_TOKEN", raising=False)
    monkeypatch.setenv("BRIDGE_GATEWAY_TOKEN", "x" * 32)
    cand = _bio_for_sampled()
    fake_ai = ScriptedAI([_OK_REVIEW])
    monkeypatch.setattr(routes, "Gemini", lambda: fake_ai)

    client = TestClient(app)
    hdr = {"x-bridge-gateway": "x" * 32}
    mat = client.post("/v2/materials/demo/osmosis", headers=hdr).json()
    ws = client.post(
        "/v2/workspaces",
        json={"language": "en", "demo": "osmosis"},
        headers={**hdr, "x-material-key": mat["material_key"]},
    ).json()
    attached = client.post(
        "/v2/workspaces/attach",
        json={"concept": "osmosis", "page": 1, "fresh": True},
        headers={**hdr, "x-workspace-key": ws["handle"]},
    )
    assert attached.status_code == 200
    skey = attached.json()["sessionKey"]
    first = client.get("/v2/sessions/check", headers={**hdr, "x-session-key": skey}).json()
    second = client.get("/v2/sessions/check", headers={**hdr, "x-session-key": skey}).json()
    assert first["question"] == second["question"]
    for pct in cand["scenario"]["concentrations"].values():
        assert f"{pct}%" in first["question"]
    assert [p[2] for p in fake_ai.prompts] == ["Review"]  # Never regenerated on refresh/resume


def test_legacy_persisted_session_without_seen_fields_decodes():
    s = Session(predefined("osmosis"), False, language="en")
    transition(s, "start")
    payload = encode("session", s)
    legacy = deepcopy(payload)
    legacy.pop("seen_signatures", None)
    legacy.pop("seen_scenarios", None)
    restored = decode("session", legacy)
    assert restored.state == State.APPLICATION_PENDING
    assert restored.seen_signatures == []
    assert restored.seen_scenarios == []
    assert restored.pair == s.pair


def test_offline_demo_remains_deterministic_and_unchanged():
    first = build_offline_demo()
    second = build_offline_demo()
    assert first == second
    assert first["topic"] == "osmosis"
    assert first["bridgecheck"]["finding"]["outcome"] == "POSSIBLE_MIXED_GAP"
    assert first["bridgeback"]["finding"]["outcome"] == "UNDERSTANDING_DEMONSTRATED"


@pytest.mark.parametrize(
    "bad_term_q",
    [
        "Which ...? A) integral B) derivative C) mean",
        "Which …? A) integral B) derivative C) mean",
        "Which? A) integral B) derivative C) mean",
        "Which ___ gives rate of change? A) integral B) derivative C) mean",
        "Which [concept] gives rate of change? A) integral B) derivative C) mean",
        "Which derivative gives instantaneous velocity? A) integral B) derivative C) mean",
        "Which operation gives instantaneous velocity from position? A) mean B) integral C) slope",
        "Which operation gives instantaneous velocity from position? A) derivative B) derivative C) mean",
        "Which operation gives instantaneous velocity from position? A) derivative B) ... C) mean",
    ],
)
def test_bug009_rejects_placeholder_leaking_or_malformed_terminology(bad_term_q):
    data = _math_pair(a=2, seconds=4)
    data["terminology"] = bad_term_q
    pair = Pair.model_validate(data)
    with pytest.raises(Problem) as exc:
        validate_dynamic_structure(pair)
    assert exc.value.status == 422


def test_bug009_retries_malformed_stem_and_fails_explicitly_when_exhausted():
    from app.adapters import get_adapter
    m = get_adapter("derivative").sample_scenario(())
    b_term = "" if m.b == 0 else (" + t" if m.b == 1 else f" + {m.b}t")
    c_term = "" if m.c == 0 else f" + {m.c}"
    app_txt = f"A runner moves along x={m.a}t²{b_term}{c_term} metres in t seconds. How fast is the runner moving at {m.seconds} seconds and why?"
    bad = _math_pair(a=m.a, b=m.b, c=m.c, seconds=m.seconds, app_text=app_txt)
    bad["terminology"] = "Which ...? A) integral B) derivative C) mean"
    good = _math_pair(a=m.a, b=m.b, c=m.c, seconds=m.seconds, app_text=app_txt)

    ai = ScriptedAI([bad, good, _OK_REVIEW])
    pair = generate_fresh(PASTED_DERIVATIVE, "derivative", 1, ai)
    assert "..." not in pair.terminology
    assert len(ai.prompts) == 3
    assert "Which ...?" not in ai.prompts[0][0]

    exhausted = ScriptedAI([bad, bad])
    with pytest.raises(Problem) as exc:
        generate_fresh(PASTED_DERIVATIVE, "derivative", 1, exhausted)
    assert exc.value.status == 422


@pytest.mark.parametrize("env_value", ["staging", "production"])
def test_fresh_auto_fails_closed_without_credentials_in_deployed_envs(monkeypatch, env_value):
    memory = Memory()
    monkeypatch.setattr(routes, "store", memory)
    monkeypatch.setenv("BRIDGE_GATEWAY_TOKEN", "x" * 32)
    monkeypatch.setenv("BRIDGE_ENV", env_value)
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    monkeypatch.delenv("GOOGLE_API_KEY", raising=False)

    client = TestClient(app)
    hdr = {"x-bridge-gateway": "x" * 32}
    mat = client.post("/v2/materials/demo/osmosis", headers=hdr).json()
    ws = client.post(
        "/v2/workspaces",
        json={"language": "en", "demo": "osmosis"},
        headers={**hdr, "x-material-key": mat["material_key"]},
    ).json()
    res = client.post(
        "/v2/workspaces/attach",
        json={"concept": "osmosis", "page": 1, "fresh": "auto"},
        headers={**hdr, "x-workspace-key": ws["handle"]},
    )
    assert res.status_code == 503
    assert res.json()["code"] == "provider_configuration"
    assert res.json()["retryable"] is False


def test_fresh_auto_does_not_fallback_when_live_key_present_and_provider_fails(monkeypatch):
    memory = Memory()
    monkeypatch.setattr(routes, "store", memory)
    monkeypatch.setenv("BRIDGE_GATEWAY_TOKEN", "x" * 32)
    monkeypatch.setenv("BRIDGE_ENV", "development")
    monkeypatch.setenv("GEMINI_API_KEY", "dummy-key-for-test")

    class FailingAI:
        calls = []
        model = "mock-gemini"

        def ask(self, *args, **kwargs):
            raise Problem(503, "Temporary outage", code="provider_failure", kind=FailureKind.UNAVAILABLE)

    monkeypatch.setattr(routes, "Gemini", FailingAI)
    client = TestClient(app)
    hdr = {"x-bridge-gateway": "x" * 32}
    mat = client.post("/v2/materials/demo/osmosis", headers=hdr).json()
    ws = client.post(
        "/v2/workspaces",
        json={"language": "en", "demo": "osmosis"},
        headers={**hdr, "x-material-key": mat["material_key"]},
    ).json()
    res = client.post(
        "/v2/workspaces/attach",
        json={"concept": "osmosis", "page": 1, "fresh": "auto"},
        headers={**hdr, "x-workspace-key": ws["handle"]},
    )
    assert res.status_code == 503
    assert res.json()["code"] == "provider_failure"


