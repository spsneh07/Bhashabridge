"""Phase 4E.1 regression cases. No network access or historical dataset dependency."""
from types import SimpleNamespace
from unittest.mock import Mock

import httpx
import pytest
from google.genai.errors import APIError

from app import live
from app.live import Gemini
from app.materials import Problem
from app.questions import Gradient, Motion, predefined
from app.semantic import Recognition, Semantics, observe, verdict
from app.workflow import Session, State, evaluate, transition


def observation(**fields):
    return Semantics(**dict(dict(source_key="S1", relevant=True, supports_rule=True,
        prediction="Toward X", student_answer_span="Water goes from Y to X",
        prediction_correct=True, reasoning="correct", reasoning_present=True,
        reasoning_quote="X has higher sugar concentration and only water crosses",
        contradictory=False, unsupported_guess=False, misconception=None), **fields))


def gradient(x=4, y=2):
    return predefined("osmosis").model_copy(update={"scenario": Gradient(
        concentrations={"X": x, "Y": y}, water_passes=True,
        solute_passes=False, equal_pressure=True)})


@pytest.mark.parametrize("form", [
    "X", "Toward X", "towards x", "Y to X", "Y→X", "Y -> X", "X की ओर",
    "X की तरफ", "Y से X", "Y se X", "X ki taraf", "X ki aur",
])
def test_destination(form):
    obs = observation(prediction=form)
    assert verdict(gradient(), obs) == "correct"
    assert obs.prediction == form


@pytest.mark.parametrize("bad", [
    "not toward X", "toward X or Y", "X and Y", "X नहीं", "X nahi", "toward Z",
    "X -> X", "Y to X then X to Y", "box", "X?", "X या Y", "toward X except Y",
])
def test_reject_destination(bad):
    assert verdict(gradient(), observation(prediction=bad)) == "ambiguous"


def test_direction_must_agree():
    assert verdict(gradient(1, 5), observation(prediction="toward Y",
        student_answer_span="X to Y", reasoning_quote="Y has more sugar")) == "correct"
    assert verdict(gradient(), observation(student_answer_span="X to Y")) == "contradictory"
    assert verdict(gradient(), observation(), "Y to X or X to Y") == "contradictory"
    assert verdict(gradient(), observation(), "not toward X") == "ambiguous"


def motion(span="+6 m/s", **fields):
    return observation(student_answer_span=span, **dict(dict(
        prediction="6", reasoning_quote="slope is 2t"), **fields))


@pytest.mark.parametrize("literal", ["6", "+6 m/s", "6.00 m s⁻¹", "12/2 = 6 m/s",
                                      "v = +6.0 m/s", "६ m/s"])
def test_equivalent(literal):
    assert verdict(predefined("derivative"), motion(literal)) == "correct"


@pytest.mark.parametrize("literal", ["6 km/h", "6 m/s²", "6 mph", "3=6", "1/0=6", "6 or 3"])
def test_inconsistent(literal):
    assert verdict(predefined("derivative"), motion(literal)) == "ambiguous"


def test_claims_and_corrections():
    pair = predefined("derivative")
    assert verdict(pair, motion(), "Velocity is 2t so +6 m/s") == "correct"
    assert verdict(pair, motion(), "velocity is 3 or +6 m/s") == "contradictory"
    assert verdict(pair, motion(), "+3 m/s or +6 m/s") == "contradictory"
    assert verdict(pair, motion(), "+3 m/s. Correction: +6 m/s since slope is 2t") == "correct"
    assert verdict(pair, motion(), "+6 m/s. Correction: +3 m/s") == "contradictory"
    assert verdict(pair, motion(reasoning_quote="9/3 = 3")) == "ambiguous"


class Fixture:
    model = "offline-test"

    def __init__(self, claim):
        self.claim = claim

    def ask(self, task, data, schema):
        if schema is Semantics:
            return self.claim
        return Recognition(source_key="S1", relevant=True, supports_rule=True,
                           student_answer_span=data["answer"],
                           status="correct" if data["answer"] == "derivative" else "incorrect")


@pytest.mark.parametrize("lang,reason,span", [
    ("en", "Instantaneous velocity equals position divided by time", "+3 m/s"),
    ("hi", "तात्कालिक वेग स्थिति को समय से भाग देने पर मिलता है", "+3 m/s"),
    ("hinglish", "Tatkalik veg sthiti ko samay se bhaag dene par milta hai", "9/3 = +3 m/s"),
    ("hinglish", "Instantaneous velocity position ko time se divide karke milti hai", "9/3=3"),
])
def test_equivalent_wrong_method(lang, reason, span):
    session = Session(predefined("derivative"), True, language=lang,
                      application=reason + " " + span, terminology="integral")
    evaluate(session, Fixture(motion(span, prediction="+3", prediction_correct=False,
        reasoning="wrong", reasoning_quote=reason, misconception="average")))
    assert session.finding.outcome == "POSSIBLE_MIXED_GAP"
    assert session.evidence.application.quote == span


def test_conflict_clarifies():
    reason = "Instantaneous velocity equals position divided by time"
    session = Session(predefined("derivative"), True, terminology="derivative",
        application="The instantaneous slope is 2t so velocity at 3 seconds is +6 m/s. But "
                    + reason + ", so 9/3 = +3 m/s.")
    evaluate(session, Fixture(motion("+3 m/s", prediction_correct=False, reasoning="wrong",
        reasoning_quote=reason, misconception="average")))
    transition(session, "continue")
    assert session.state == State.CLARIFICATION_PENDING
    assert "signed velocity" in session.finding.clarification
    assert session.finding.concept.score is None and session.finding.terminology.score == 2


def fault(code, delay=None):
    return APIError(code, {"error": {"message": "sensitive"}},
        httpx.Response(code, headers={} if delay is None else {"Retry-After": delay}))


def client(*effects):
    return SimpleNamespace(models=SimpleNamespace(generate_content=Mock(side_effect=effects)))


def test_retry_budget(monkeypatch):
    delays = []
    monkeypatch.setattr(live, "sleep", delays.append)
    monkeypatch.setattr(live, "uniform", lambda *_: 0.1)
    c = client(fault(503), fault(429, "2"), "ok", fault(500))
    ai = Gemini(c)
    assert ai.generate(c) == "ok" and delays == [0.6, 2.1]
    with pytest.raises(APIError):
        ai.generate(c)
    assert c.models.generate_content.call_count == 4


@pytest.mark.parametrize("error", [
    fault(400), fault(401), fault(403), fault(429), fault(429, "60"),
    fault(503, "invalid"), httpx.WriteTimeout("private"), SimpleNamespace(text="{}", usage_metadata=None)
])
def test_do_not_repeat(error):
    c = client(error)
    with pytest.raises(Problem) as err:
        Gemini(c).ask("test", {}, Semantics)
    assert c.models.generate_content.call_count == 1
    assert not any(x in err.value.detail for x in ("sensitive", "private"))


def test_connect_backoff(monkeypatch):
    delays = []
    monkeypatch.setattr(live, "sleep", delays.append)
    monkeypatch.setattr(live, "uniform", lambda *_: 0)
    c = client(httpx.ConnectTimeout("test"), fault(502), "ok")
    assert Gemini(c).generate(c) == "ok"
    assert delays == [0.5, 1.0]


def test_deadline_prevents_another_inference(monkeypatch):
    c = client("unexpected")
    ai = Gemini(c)
    monkeypatch.setattr(live, "perf_counter", lambda: ai.started + live.OPERATION_SECONDS)
    with pytest.raises(Problem) as error:
        ai.generate(c)
    assert error.value.status == 503
    c.models.generate_content.assert_not_called()


def test_quota_failure_keeps_both_answers(monkeypatch):
    c = client(fault(429))
    ai = Gemini(c)
    monkeypatch.setattr("app.workflow.Gemini", lambda: ai)
    session = Session(predefined("derivative"), True, state=State.TERMINOLOGY_SUBMITTED,
                      application="The slope is 2t so +6 m/s", terminology="derivative")
    with pytest.raises(Problem) as error:
        transition(session, "evaluate")
    assert error.value.status == 429
    assert session.state == State.TERMINOLOGY_SUBMITTED and session.finding is None
    assert (session.application, session.terminology) == ("The slope is 2t so +6 m/s", "derivative")
    assert len(session.calls) == 1 and session.calls[0]["retries"] == 0


def test_configuration_failure_is_distinct():
    c = client(fault(403))
    with pytest.raises(Problem) as error:
        Gemini(c).ask("test", {}, Semantics)
    assert error.value.code == "provider_configuration"
    assert c.models.generate_content.call_count == 1


def test_missing_gemini_credentials_report_provider_configuration(monkeypatch):
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    monkeypatch.delenv("GOOGLE_API_KEY", raising=False)
    with pytest.raises(Problem) as error:
        Gemini().ask("test", {}, Semantics)
    assert error.value.status == 503
    assert error.value.code == "provider_configuration"
    assert error.value.kind.value == "configuration"


@pytest.mark.parametrize("effect,category,status", [
    (fault(429), "rate_limit", 429),
    (fault(503, "60"), "service_unavailable", 503),
    (httpx.WriteTimeout("sensitive"), "provider_timeout", 503),
    (fault(504, "60"), "provider_timeout", 503),
    (SimpleNamespace(text="sensitive", usage_metadata=None), "invalid_structured_output", 502),
    (SimpleNamespace(text='{"private":"sensitive"}', usage_metadata=None), "schema_validation", 502),
    (RuntimeError("sensitive"), "unknown_upstream", 503),
    (fault(403), "configuration", 503),
])
def test_failure_category(effect, category, status):
    c = client(effect)
    with pytest.raises(Problem) as error:
        Gemini(c).ask("private task", {}, Semantics)
    assert (error.value.kind, error.value.status) == (category, status)
    assert "sensitive" not in error.value.detail
    assert c.models.generate_content.call_count == 1


@pytest.mark.parametrize("span,supported,category", [
    ("invented", True, "evidence_verification"),
    ("+6 m/s", False, "semantic_rejection.unsupported_rule"),
])
def test_private_diagnostics_and_recovery(monkeypatch, caplog, span, supported, category):
    import asyncio
    from app import routes
    from app.main import app
    from app.workflow import Memory

    monkeypatch.delenv("BRIDGE_GATEWAY_TOKEN", raising=False)
    store = Memory()
    monkeypatch.setattr(routes, "store", store)
    answers = ("private input slope is 2t so +6 m/s", "derivative")
    s = Session(predefined("derivative"), True, state=State.TERMINOLOGY_SUBMITTED,
                application=answers[0], terminology=answers[1])
    key = store.put("session", s)
    ai = Fixture(motion(span, supports_rule=supported))
    ai.calls = []
    ai.repair_used = True
    monkeypatch.setattr("app.workflow.Gemini", lambda: ai)

    async def send():
        async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://test") as api:
            return await api.post("/v2/sessions/evaluate", headers={"x-session-key": key})

    def post():
        return asyncio.run(send())

    failed = post()
    assert failed.status_code == 502 and failed.json()["code"] == "provider_failure"
    trace = failed.headers["x-correlation-id"]
    assert len(trace) == 24 and f"id={trace} stage=step axis=application" in caplog.text
    assert f"category={category} status=502 elapsed_ms=" in caplog.text
    assert category not in failed.text
    assert all(secret not in caplog.text for secret in (key, *answers, span, s.pair.quote))
    assert s.state == State.TERMINOLOGY_SUBMITTED and s.finding is None
    assert (s.application, s.terminology) == answers
    ai.claim = motion(misconception="private unlisted label")
    rejected = post()
    assert rejected.status_code == 502 and rejected.headers["x-correlation-id"] != trace
    assert "category=semantic_rejection.unrecognized_misconception" in caplog.text
    assert "private unlisted label" not in caplog.text
    ai.claim = motion()
    assert post().status_code == 200
    assert (s.finding.concept.score, s.finding.terminology.score) == (2, 2)
    assert post().status_code == 409


@pytest.mark.parametrize("language,method,quantity,denial,correction", [
    ("en", "Instantaneous velocity is position divided by time", "9/3 = +3 m/s", "not +6 m/s", "Correction"),
    ("hi", "तात्कालिक वेग स्थिति को समय से भाग देने पर मिलता है", "३ m/s", "+6 m/s नहीं", "सुधार"),
    ("hinglish", "Tatkalik veg sthiti ko samay se bhaag dene par milta hai", "3.0 m s⁻¹", "+6 m/s nahin", "sudhar"),
    ("hinglish", "Instantaneous velocity position ko time se divide karke milti hai", "+3 m/s", "+6 m/s nahi", "I meant"),
])
def test_motion_language_pairs(language, method, quantity, denial, correction):
    pair = predefined("derivative")
    text = f"{method} so {quantity}."
    wrong = motion(quantity, prediction="3", prediction_correct=False,
                   reasoning="wrong", reasoning_quote=method, misconception="average")
    session = Session(pair, True, language=language, application=text, terminology="integral")
    evaluate(session, Fixture(wrong))
    assert (session.finding.concept.score, session.finding.terminology.score,
            session.finding.outcome) == (0, 0, "POSSIBLE_MIXED_GAP")
    assert verdict(pair, wrong, text + " +6 m/s") == "contradictory"
    assert verdict(pair, motion(), denial) == "contradictory"
    revised = f"{text} {correction}: slope is 2t, +6 m/s"
    assert verdict(pair, motion(), revised) == "correct"
    assert verdict(pair, motion(reasoning_quote=method), revised) == "ambiguous"
    assert verdict(pair, wrong.model_copy(update={"misconception": None}), text) == "ambiguous"
    assert verdict(pair, wrong.model_copy(update={"prediction": "6"}), text) == "ambiguous"


@pytest.mark.parametrize("change,category", [
    ({"relevant": False}, "irrelevant"),
    ({"supports_rule": False}, "unsupported_rule"),
    ({"misconception": "unlisted"}, "unrecognized_misconception"),
])
def test_semantic_rejection_branches(change, category):
    from app.semantic import observe

    pair = predefined("derivative")
    text = "Instantaneous velocity position ko time se divide karke milti hai so 9/3 = +3 m/s."
    claim = motion("+3 m/s", prediction="3", prediction_correct=False, reasoning="wrong",
                   reasoning_quote=text.split(" so ")[0], misconception="average")
    session = Session(pair, True, language="hinglish", application=text, terminology="integral")
    evaluate(session, Fixture(claim))
    assert (session.finding.concept.score, session.finding.terminology.score,
            session.finding.outcome) == (0, 0, "POSSIBLE_MIXED_GAP")
    ai = Fixture(claim.model_copy(update=change))
    ai.ask = Mock(wraps=ai.ask)
    with pytest.raises(Problem) as failure:
        observe(pair, text, None, ai, True)
    assert failure.value.status == 502
    assert failure.value.kind.value == "semantic_rejection." + category
    assert ai.ask.call_count == 1
    from app.adapters import get_adapter

    data = ai.ask.call_args.args[1]
    assert "rule_context" not in data
    ctx = get_adapter(pair.concept).rule_context(pair.quote)
    assert ctx is not None and ctx in pair.quote
    assert ctx in data["sources"]["S1"]
    assert "average velocity" in ctx
    assert "At 3 seconds" not in data["sources"]["S1"]

def test_negated_position_is_not_a_velocity_claim():
    assert verdict(predefined("derivative"), motion(), "not 8 m, slope is 2t so +6 m/s") == "correct"


@pytest.mark.parametrize("fields,status,reason,adapter", [
    ({}, "correct", "SUPPORTED", None),
    (dict(prediction=None), "ambiguous", "MISSING_PREDICTION", None),
    (dict(student_answer_span=None), "ambiguous", "MISSING_SPAN", None),
    (dict(prediction_correct=None), "ambiguous", "UNKNOWN_CORRECTNESS", None),
    (dict(prediction_correct=False), "ambiguous", "MODEL_DISAGREEMENT", None),
    (dict(unsupported_guess=True), "ambiguous", "UNSUPPORTED_GUESS", None),
    (dict(reasoning_quote="+6 m/s"), "partial", "OVERLAPPING_REASONING", None),
    (dict(reasoning="wrong"), "ambiguous", "REASONING_CONFLICT", None),
    (dict(prediction="private"), "ambiguous", "ADAPTER_OVERRIDE", "PREDICTION_PARSE"),
    (dict(student_answer_span="private"), "ambiguous", "ADAPTER_OVERRIDE", "SPAN_PARSE"),
    (dict(prediction="-6"), "ambiguous", "ADAPTER_OVERRIDE", "SIGN_CONFLICT"),
])
def test_application_decision_codes(fields, status, reason, adapter):
    pair = predefined("derivative")
    obs = motion().model_copy(update=fields)
    report = Mock()
    assert verdict(pair, obs) == verdict(pair, obs, report=report) == status
    report.assert_called_once_with(status, reason, adapter)


@pytest.mark.parametrize("result,span,prediction,status", [
    ("velocity +11 m/s hogi.", "+11 m/s", "11", "correct"),
    ("velocity +11 m/s hogi.", "velocity +11 m/s hogi", "+11", "correct"),
    ("velocity +11 m/s hogi.", "+11 m/s hogi", "+11 m/s", "correct"),
    ("velocity +11 m/s", "velocity +11 m/s", "11", "correct"),
    ("वेग +११ m/s होगा।", "वेग +११ m/s", "11", "correct"),
    ("velocity -11 m/s hogi", "velocity -11 m/s hogi", "11", "ambiguous"),
    ("velocity +11 m/s hogi", "velocity +11 m/s hogi", "-11", "ambiguous"),
    ("velocity +11 hogi", "velocity +11 hogi", "11", "ambiguous"),
    ("velocity +11 km/h hogi", "velocity +11 km/h hogi", "11", "ambiguous"),
    ("velocity +11 m/s/s", "velocity +11 m/s", "11", "ambiguous"),
    ("velocity +11 m/s² hogi", "velocity +11 m/s² hogi", "11", "ambiguous"),
    ("velocity +11 m/s hogi nahi", "velocity +11 m/s hogi", "11", "ambiguous"),
    ("velocity +11 m/s hogi, +12 m/s", "velocity +11 m/s hogi", "11", "contradictory"),
])
def test_transfer_velocity_extraction(result, span, prediction, status):
    scenario = Motion(a=1, b=3, c=2, seconds=4)
    pair = predefined("derivative").model_copy(update={"scenario": scenario})
    text = "Derivative dx/dt = 2t + 3 hai, 4 s par " + result
    ai = Mock()
    ai.ask.return_value = motion(span, prediction=prediction, reasoning_quote="dx/dt = 2t + 3")
    evidence = observe(pair, text, None, ai, True)
    assert evidence.status == status
    assert evidence.quote == span
    assert "signed numerical velocity without units" in ai.ask.call_args.args[0]
    ai.ask.assert_called_once()


# Synthetic B1 browser fixture, independent of any saved learner session.
B1 = "Position hi velocity hai isliye 4 s par speed 25 m/s hai."


def b1_pair():
    return predefined("derivative").model_copy(update={
        "scenario": Motion(a=1, b=2, c=1, seconds=4),
        "application": "Ek robot track par chal raha hai. Uski position metres mein x = t² + 2t + 1 hai, "
                       "jahan t seconds mein hai. 4 seconds par, uske sensor ko us instant par kya "
                       "velocity dikhani chahiye, aur kyun?",
        "expected_application": "Instantaneous velocity is +10 m/s.",
    })


def b1_claim(**changes):
    return motion("25 m/s", prediction="10", prediction_correct=False, reasoning="wrong",
                  reasoning_quote="Position hi velocity hai", misconception="distance_as_speed").model_copy(
                      update=changes)


@pytest.mark.parametrize("prediction,adapter", [("25", None), ("10", "GROUNDED_POSITION"),
                                               ("4", "GROUNDED_POSITION")])
def test_b1_position_error_and_independent_transfer(prediction, adapter):
    pair = b1_pair()
    ai = Fixture(b1_claim(prediction=prediction))
    ai.qa_verdict = Mock()
    session = Session(pair, True, language="hinglish", application=B1, terminology="integral")
    evaluate(session, ai)
    ai.qa_verdict.assert_called_once_with("incorrect", "SUPPORTED_ERROR", adapter)
    assert session.evidence.application.quote == "25 m/s"
    assert session.evidence.application.details.prediction == prediction
    assert session.finding.concept.misconception == "distance_as_speed"
    assert (session.finding.concept.score, session.finding.terminology.score) == (0, 0)
    assert session.finding.clarification is None

    transfer = pair.model_copy(update={"scenario": Motion(a=1, b=3, c=2, seconds=4),
                                      "application": pair.application.replace("2t + 1", "3t + 2"),
                                      "expected_application": "Instantaneous velocity is +11 m/s."})
    child = Session(transfer, True, language="hinglish", terminology="derivative",
                    application="Derivative dx/dt = 2t + 3 hai, 4 s par velocity +11 m/s hogi.")
    evaluate(child, Fixture(motion("+11 m/s", prediction="11", reasoning_quote="dx/dt = 2t + 3")))
    assert (child.finding.concept.score, child.finding.terminology.score) == (2, 2)


@pytest.mark.parametrize("text,changes,status,code", [
    (B1, dict(prediction_correct=True), "ambiguous", "MODEL_DISAGREEMENT"),
    (B1, dict(unsupported_guess=True), "ambiguous", "UNSUPPORTED_GUESS"),
    (B1, dict(contradictory=True), "contradictory", "CONTRADICTORY"),
    (B1, dict(prediction="-10"), "ambiguous", "SIGN_CONFLICT"),
    (B1, dict(reasoning_quote="Position"), "ambiguous", "EXTRACTION_DISAGREEMENT"),
    (B1, dict(reasoning="correct"), "ambiguous", "EXTRACTION_DISAGREEMENT"),
    (B1, dict(misconception=None), "ambiguous", "EXTRACTION_DISAGREEMENT"),
    (B1, dict(student_answer_span="25"), "ambiguous", "EXTRACTION_DISAGREEMENT"),
    (B1 + " Or 10 m/s.", {}, "contradictory", "COMPETING_CLAIMS"),
    (B1.replace("25", "not 25"), {}, "contradictory", "NEGATED"),
    (B1.replace("m/s", "m/s²"), {}, "contradictory", "UNIT_CONFLICT"),
    ("Maybe " + B1, {}, "ambiguous", "EXTRACTION_DISAGREEMENT"),
    (B1.replace("4 s", "5 s"), {}, "ambiguous", "EXTRACTION_DISAGREEMENT"),
    (B1.replace("25", "23"), dict(student_answer_span="23 m/s"), "ambiguous", "EXTRACTION_DISAGREEMENT"),
])
def test_b1_unsafe_reconciliation(text, changes, status, code):
    ai = Fixture(b1_claim(**changes))
    ai.qa_verdict = Mock()
    assert observe(b1_pair(), text, None, ai, True).status == status
    assert code in ai.qa_verdict.call_args.args


def test_extraction_disagreement_cannot_erase_prior_turn():
    assert observe(b1_pair(), "I predict 10 m/s", B1, Fixture(b1_claim()), True).status == "ambiguous"


@pytest.mark.parametrize("reason,result", [
    ("Position is velocity", "so speed is 9 m/s"),
    ("स्थिति ही वेग है", "इसलिए वेग 9 m/s है"),
])
def test_position_equality_other_scenarios(reason, result):
    obs = b1_claim(student_answer_span="9 m/s", prediction="6", reasoning_quote=reason)
    evidence = observe(predefined("derivative"), f"{reason} {result}", None, Fixture(obs), True)
    assert evidence.status == "incorrect"


def test_position_and_velocity_numerically_equal_cannot_prove_wrong_prediction():
    # At t=2, both x=t² and dx/dt=2t give 4.
    pair = predefined("derivative").model_copy(update={"scenario": Motion(a=1, b=0, c=0, seconds=2)})
    obs = b1_claim(student_answer_span="4 m/s", prediction="2", reasoning_quote="Position is velocity")
    assert observe(pair, "Position is velocity so 4 m/s", None, Fixture(obs), True).status == "ambiguous"


def test_extraction_mismatch_cannot_award_credit_for_expected_value():
    obs = motion("10 m/s", prediction="25", reasoning_quote="slope is 2t + 2")
    text = "slope is 2t + 2 so velocity is 10 m/s"
    assert observe(b1_pair(), text, None, Fixture(obs), True).status == "ambiguous"
