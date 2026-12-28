"""Phase 5D.0B tests: dynamic parameterized Biology/Math journey end-to-end."""
import pytest
from fastapi.testclient import TestClient

from app import learning, routes, teaching, workspaces
from app.content import DEMOS
from app.diagrams import Membrane, Tangent, draw
from app.insights import insights
from app.main import app
from app.models import Application, ConceptScore, Evidence, Finding, Observation, Outcome, TermScore, Thresholds
from app.questions import Gradient, Motion, Pair, Review, RUBRIC, scenario_fingerprint, scenario_signature
from app.workflow import Memory, Session, State, transition

_OK_REVIEW = Review(grounded=True, independent=True, safe=True)


class ScriptedAI:
    def __init__(self, responses):
        self.responses = list(responses)
        self.calls = []
        self.model = "mock-gemini"

    def ask(self, task, data, schema):
        self.calls.append({"provider": "mock", "model": self.model})
        if not self.responses:
            raise AssertionError("Unexpected extra AI call")
        item = self.responses.pop(0)
        if isinstance(item, dict):
            return schema.model_validate(item)
        return schema.model_validate(item.model_dump())


def _bio_pair(c_a=2, c_b=7, l1="C", l2="D"):
    page = DEMOS["osmosis"].pages[0]
    high = l2 if c_b > c_a else l1
    low = l1 if high == l2 else l2
    return Pair(
        scenario=Gradient(
            concentrations={l1: c_a, l2: c_b},
            water_passes=True,
            solute_passes=False,
            equal_pressure=True,
        ),
        concept="osmosis",
        application=(
            f"At equal pressure, a selective membrane separates chamber {l1} ({c_a}% sugar) "
            f"and chamber {l2} ({c_b}% sugar). Only water crosses. Which way is net water flow and why?"
        ),
        terminology="Which process moves water toward higher solute concentration? A) osmosis B) evaporation C) filtration",
        expected_application=f"{low} to {high} because {high} has more sugar.",
        term="osmosis",
        variants=["osmosis", "ऑस्मोसिस"],
        misconceptions={
            "reversed_gradient": "Water moves to lower sugar",
            "solute_crosses": "Sugar crosses the membrane",
        },
        rubric=RUBRIC,
        excerpt_id=page.excerpt_id,
        quote=page.text,
    )


def _math_pair(a=2, b=1, c=0, seconds=4):
    page = DEMOS["derivative"].pages[0]
    pred = 2 * a * seconds + b
    return Pair(
        scenario=Motion(a=a, b=b, c=c, seconds=seconds),
        concept="derivative",
        application=(
            f"A cart moves along x={a}t²+{b}t metres in t seconds. "
            f"How fast is it moving at {seconds} seconds and why?"
        ),
        terminology="Which concept gives instantaneous rate of change? A) derivative B) integral C) mean",
        expected_application=f"Derivative gives +{pred} m/s at {seconds} s.",
        term="derivative",
        variants=["derivative", "first derivative"],
        misconceptions={
            "distance_as_speed": "Position equals velocity",
            "average": "Use x/t for instantaneous velocity",
        },
        rubric=RUBRIC,
        excerpt_id=page.excerpt_id,
        quote=page.text,
    )


def _ready_session(pair, *, concept_score=0, term_score=0, misconception=None):
    outcome = (
        Outcome.UNDERSTANDING_DEMONSTRATED
        if concept_score == 2 and term_score == 2
        else Outcome.POSSIBLE_MIXED_GAP
    )
    s = Session(
        pair,
        True,
        language="en",
        generated=True,
        state=State.INTERVENTION_READY,
        seen_signatures=[scenario_signature(pair)],
        seen_scenarios=[scenario_fingerprint(pair.scenario)],
    )
    s.application = "Sample learner response"
    s.terminology = "osmosis" if pair.concept == "osmosis" else "derivative"
    app_status = "correct" if concept_score == 2 else "incorrect" if concept_score == 0 else "partial"
    term_status = "correct" if term_score == 2 else "incorrect" if term_score == 0 else "partial"
    s.evidence = Evidence(
        application=Application(
            status=app_status,
            quote=s.application,
            source_id=pair.excerpt_id,
            misconception=misconception if app_status == "incorrect" else None,
        ),
        terminology=Observation(status=term_status, quote=s.terminology, source_id=pair.excerpt_id),
        source_quote=pair.quote,
    )
    s.finding = Finding(
        concept_id=pair.concept,
        concept=ConceptScore(score=concept_score, misconception=misconception if app_status == "incorrect" else None),
        terminology=TermScore(score=term_score),
        outcome=outcome,
        intervention="both" if outcome == Outcome.POSSIBLE_MIXED_GAP else "extension",
        clarification=None,
        source_id=pair.excerpt_id,
        policy=Thresholds(),
        provider="mock-gemini",
    )
    return s


@pytest.mark.parametrize("language", ["en", "hi", "hinglish"])
@pytest.mark.parametrize("mode", ["story", "visual", "steps"])
def test_dynamic_osmosis_lesson_and_diagram_match_actual_scenario(mode, language):
    pair = _bio_pair(c_a=2, c_b=14, l1="C", l2="D")
    s = _ready_session(pair, concept_score=0, term_score=0, misconception="reversed_gradient")
    s.language = language
    plan_ai = ScriptedAI([{"source_id": pair.excerpt_id, "focus": "reversed_gradient", "setting": "lab", "emphasis": "contrast", "supported": True}])
    result = teaching.lesson(s, mode, ai=plan_ai)
    joined = " ".join(b["text"] for b in result["blocks"])
    assert "2%" in joined and "14%" in joined
    assert "C" in joined and "D" in joined
    assert "1%" not in joined and "5%" not in joined
    assert "C" in result["reflection"] and "D" in result["reflection"]
    if mode == "visual":
        assert "C · 2%" in result["visual"]["svg"]
        assert "D · 14%" in result["visual"]["svg"]
        assert "C → D" in result["visual"]["alt"]


@pytest.mark.parametrize("language", ["en", "hi", "hinglish"])
@pytest.mark.parametrize("mode", ["story", "visual", "steps"])
def test_dynamic_derivative_lesson_and_diagram_match_actual_scenario(mode, language):
    pair = _math_pair(a=2, b=1, c=0, seconds=4)
    s = _ready_session(pair, concept_score=0, term_score=0, misconception="distance_as_speed")
    s.language = language
    plan_ai = ScriptedAI([{"source_id": pair.excerpt_id, "focus": "distance_as_speed", "setting": "lab", "emphasis": "contrast", "supported": True}])
    result = teaching.lesson(s, mode, ai=plan_ai)
    joined = " ".join(b["text"] for b in result["blocks"])
    assert "4 s" in joined
    if mode in ("story", "visual"):
        assert "36 m" in joined
    assert " 9 m " not in f" {joined} " and "9 m." not in joined
    assert "3 s" in result["reflection"]
    if mode == "visual":
        assert "(4, 36)" in result["visual"]["svg"]
        assert "= 17 m/s" in result["visual"]["alt"]


def test_dynamic_membrane_and_tangent_diagram_validators():
    mem = Membrane(
        scenario=Gradient(concentrations={"P": 12, "Q": 3}, water_passes=True, solute_passes=False, equal_pressure=True),
        destination="P",
    )
    rendered = draw(mem, "en")
    assert "P · 12%" in rendered["svg"] and "Q · 3%" in rendered["svg"]
    assert "Q → P" in rendered["alt"]

    tan = Tangent(scenario=Motion(a=2, b=1, c=0, seconds=6), position=78, velocity=25)
    rendered_t = draw(tan, "en")
    assert "(6, 78)" in rendered_t["svg"] and "= 25 m/s" in rendered_t["alt"]


def test_dynamic_bridgeback_and_insights_complete_journey(monkeypatch):
    base_pair = _bio_pair(c_a=2, c_b=7, l1="C", l2="D")
    s = _ready_session(base_pair, concept_score=0, term_score=0, misconception="reversed_gradient")
    s.selected = "both"
    s.format = "steps"
    s.lessons = {"steps": {"mode": "steps"}, "term_only": {"mode": "term_only"}}
    s.finished_lessons = ["concept", "term_only"]

    from app.adapters import get_adapter
    g = get_adapter("osmosis").sample_scenario(set(s.seen_scenarios))
    (l1, c1), (l2, c2) = list(g.concentrations.items())
    transfer_pair = _bio_pair(c_a=c1, c_b=c2, l1=l1, l2=l2)
    fake_ai = ScriptedAI([_OK_REVIEW])
    monkeypatch.setattr(learning, "Gemini", lambda: fake_ai)

    learning.bridge(s, "start")
    assert s.transfer is not None
    assert s.transfer.construction == "deterministic"
    assert s.transfer.pair.scenario != s.pair.scenario
    assert s.transfer.pair.excerpt_id == s.pair.excerpt_id
    assert len(s.seen_scenarios) == 2

    # Simulate completed reassessment
    s.transfer.state = State.INTERVENTION_READY
    s.transfer.application = "N to M because M has more sugar."
    s.transfer.terminology = "osmosis"
    s.transfer.evidence = Evidence(
        application=Application(status="correct", quote=s.transfer.application, source_id=transfer_pair.excerpt_id, misconception=None),
        terminology=Observation(status="correct", quote="osmosis", source_id=transfer_pair.excerpt_id),
        source_quote=transfer_pair.quote,
    )
    s.transfer.finding = Finding(
        concept_id="osmosis",
        concept=ConceptScore(score=2, misconception=None),
        terminology=TermScore(score=2),
        outcome=Outcome.UNDERSTANDING_DEMONSTRATED,
        intervention="extension",
        clarification=None,
        source_id=transfer_pair.excerpt_id,
        policy=Thresholds(),
        provider="mock-gemini",
    )

    data = insights(s)
    assert data.state == "complete"
    assert data.comparison.concept == "improved"
    assert data.comparison.terminology == "improved"
    assert data.sourceId == base_pair.excerpt_id
    s.transfer.pair = s.transfer.pair.model_copy(update={"term": "other"})
    assert insights(s).state == "unavailable"


def test_workspace_duplicate_history_survives_and_does_not_extend_retention(monkeypatch):
    memory = Memory()
    monkeypatch.setattr(routes, "store", memory)
    monkeypatch.setenv("BRIDGE_GATEWAY_TOKEN", "x" * 32)
    from app.adapters import get_adapter
    g = get_adapter("osmosis").sample_scenario(())
    (l1, c1), (l2, c2) = list(g.concentrations.items())
    pair1 = _bio_pair(c_a=c1, c_b=c2, l1=l1, l2=l2)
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
    ws_internal = workspaces.internal_key(ws["handle"])
    initial_expiry, record = memory.records[("workspace", ws_internal)]
    for key in ("seen_signatures", "seen_scenarios"):
        record["metadata"][key] = [str(i) for i in range(16)]

    attached = client.post(
        "/v2/workspaces/attach",
        json={"concept": "osmosis", "page": 1, "fresh": True},
        headers={**hdr, "x-workspace-key": ws["handle"]},
    )
    assert attached.status_code == 200
    after_expiry, ws_record = memory.records[("workspace", ws_internal)]
    session = memory.get("session", ws_internal)
    assert session.seen_signatures == ws_record["metadata"]["seen_signatures"]
    assert teaching.is_supported_demo(session)
    assert session.construction == "deterministic"
    for history in (session.seen_signatures, session.seen_scenarios):
        assert len(history) == 16 and history[0] == "1"
    assert session.seen_scenarios == ws_record["metadata"]["seen_scenarios"]
    assert after_expiry == initial_expiry  # Retention never extended
    assert scenario_fingerprint(pair1.scenario) in ws_record["metadata"]["seen_scenarios"]

    # Concurrent second attach is rejected with 409 (no duplicate generation)
    second_attach = client.post(
        "/v2/workspaces/attach",
        json={"concept": "osmosis", "page": 1, "fresh": True},
        headers={**hdr, "x-workspace-key": ws["handle"]},
    )
    assert second_attach.status_code == 409


def test_bug008_dynamic_substring_quote_inconclusive_full_journey(monkeypatch):
    """BUG-008: Gemini returns a contiguous substring of BIO (not full page.text).

    Dynamic Biology finding with inconclusive concept + correct terminology must
    stay eligible for learner-directed guided support, fresh BridgeBack, and Complete Insights.
    """
    page = DEMOS["osmosis"].pages[0]
    bio_substring = page.text[page.text.index("A selectively"):page.text.index("Evaporation is")].strip()
    transfer_substring = page.text[page.text.index("Consider two"):page.text.index("Filtration")].strip()
    assert bio_substring != page.text and bio_substring in page.text
    assert transfer_substring != bio_substring and transfer_substring in page.text

    base_pair = _bio_pair(c_a=3, c_b=12, l1="X", l2="Y").model_copy(update={"quote": bio_substring})
    s = Session(
        base_pair,
        True,
        language="en",
        generated=True,
        state=State.INTERVENTION_READY,
        seen_signatures=[scenario_signature(base_pair)],
        seen_scenarios=[scenario_fingerprint(base_pair.scenario)],
    )
    s.application = "Maybe water goes to Y"
    s.terminology = "osmosis"
    s.evidence = Evidence(
        application=Application(status="ambiguous", quote=s.application, source_id=page.excerpt_id, misconception=None),
        terminology=Observation(status="correct", quote="osmosis", source_id=page.excerpt_id),
        source_quote=bio_substring,
    )
    s.finding = Finding(
        concept_id="osmosis",
        concept=ConceptScore(score=None, misconception=None),
        terminology=TermScore(score=2),
        outcome=Outcome.INCONCLUSIVE,
        intervention="abstain",
        clarification=None,
        source_id=page.excerpt_id,
        policy=Thresholds(),
        provider="mock-gemini",
    )

    snap = learning.check_snapshot(s)
    rec = snap["diagnosis"]["recommendation"]
    assert rec["available"] is True
    assert rec["recommended"] == "learner_choice"

    # Learner selects learner_choice and opens parameterized visual lesson (no ValueError on excerpts!)
    learning.select(s, "learner_choice")
    plan_ai = ScriptedAI([{"source_id": page.excerpt_id, "focus": "relationship", "setting": "lab", "emphasis": "rule", "supported": True}])
    monkeypatch.setattr(learning, "Gemini", lambda: plan_ai)
    lesson_data = learning.teach(s, "visual")
    assert "3%" in lesson_data["visual"]["svg"] and "12%" in lesson_data["visual"]["svg"]
    assert "X → Y" in lesson_data["visual"]["alt"]
    assert "1%" not in lesson_data["visual"]["svg"] and "5%" not in lesson_data["visual"]["svg"]
    learning.finish(s, "visual")

    # Start fresh independent BridgeBack with a DIFFERENT valid substring span
    from app.adapters import get_adapter
    g = get_adapter("osmosis").sample_scenario(set(s.seen_scenarios))
    (l1, c1), (l2, c2) = list(g.concentrations.items())
    transfer_pair = _bio_pair(c_a=c1, c_b=c2, l1=l1, l2=l2).model_copy(update={"quote": transfer_substring})
    # Exercise historical partial-quote provenance independently of today's full-page builder.
    monkeypatch.setattr(learning, "generate_fresh_transfer", lambda *a, **kw: transfer_pair)
    transfer_ai = ScriptedAI([])
    monkeypatch.setattr(learning, "Gemini", lambda: transfer_ai)
    learning.bridge(s, "start")
    assert s.transfer is not None and s.transfer.pair.scenario != s.pair.scenario

    # Complete BridgeBack and confirm Complete Insights with matching SourceTrace metadata
    s.transfer.state = State.INTERVENTION_READY
    s.transfer.application = "K to J because J has more sugar."
    s.transfer.terminology = "osmosis"
    s.transfer.evidence = Evidence(
        application=Application(status="correct", quote=s.transfer.application, source_id=page.excerpt_id, misconception=None),
        terminology=Observation(status="correct", quote="osmosis", source_id=page.excerpt_id),
        source_quote=transfer_substring,
    )
    s.transfer.finding = Finding(
        concept_id="osmosis",
        concept=ConceptScore(score=2, misconception=None),
        terminology=TermScore(score=2),
        outcome=Outcome.UNDERSTANDING_DEMONSTRATED,
        intervention="extension",
        clarification=None,
        source_id=page.excerpt_id,
        policy=Thresholds(),
        provider="mock-gemini",
    )
    data = insights(s)
    assert data.state == "complete"
    assert data.sourceTitle == "Osmosis"
    assert data.sourcePage == 1
    assert data.sourceId == page.excerpt_id
    assert data.baseline.concept is None
    assert data.reassessment.concept == 2


@pytest.mark.parametrize("demo", [True, False])
def test_direct_fresh_history(monkeypatch, demo):
    from app.storage import encode, decode

    store = Memory()
    monkeypatch.setattr(routes, "store", store)
    monkeypatch.setattr(routes, "Gemini", lambda: ScriptedAI([]))
    pair = _bio_pair()
    monkeypatch.setattr(routes, "generate_fresh", lambda *args: pair)
    doc = DEMOS["osmosis"]
    if not demo:
        doc = doc.model_copy(update={"title": "Upload"})
    result = routes.questions(routes.Selection(concept="osmosis", fresh=True), store.put("material", doc))
    saved = store.get("pair", result["pair_key"])
    payload = encode("pair", saved)
    key = store.put("pair", decode("pair", payload))
    assert result["generation"] == ("deterministic" if demo else "gemini-fresh")
    payload.pop("fresh_demo")
    payload.pop("construction")
    assert decode("pair", payload) == (pair, True, False, None)
    session = store.get("session", routes.create(routes.Start(mode="gemini"), key)["session_key"])
    assert (session.construction == "deterministic") is demo
    assert teaching.is_supported_demo(session) is demo
    historical = encode("session", session)
    historical.pop("fresh_demo")
    if demo:
        assert teaching.is_supported_demo(decode("session", historical))
    assert session.seen_signatures == [scenario_signature(pair)]
    assert session.seen_scenarios == [scenario_fingerprint(pair.scenario)]
    session.state = State.INTERVENTION_READY
    assert insights(session).state == ("support" if demo else "unavailable")
    session.pair = pair.model_copy(update={"term": "other"})
    assert not teaching.is_supported_demo(session)
    assert insights(session).state == "unavailable"
