"""BUG-010 regressions: invalid Unicode/control chars, Motion equation checks, Stage 1 replay."""
import sys
from pathlib import Path

import pytest

from app.content import DEMOS
from app.languages import localize
from app.materials import Problem, has_invalid_unicode
from app.questions import (
    Gradient,
    Motion,
    Pair,
    Review,
    RUBRIC,
    check,
    generate_fresh,
    validate_dynamic_structure,
)
from app.teaching import safe_quote
from app.workflow import Session, State, evaluate, transition

sys.path.insert(0, str(Path(__file__).resolve().parents[3] / "scripts"))
from stage1_live_qa import verify_independently  # noqa: E402

_OK_REVIEW = Review(grounded=True, independent=True, safe=True)

PASTED_DERIVATIVE = DEMOS["derivative"].model_copy(update={"origin": "pasted"})


class ScriptedAI:
    def __init__(self, responses):
        self.responses = list(responses)
        self.calls = []
        self.model = "mock-gemini"

    def ask(self, task, data, schema):
        self.calls.append({"provider": "mock", "model": self.model})
        item = self.responses.pop(0)
        return schema.model_validate(item if isinstance(item, dict) else item.model_dump())


def _math_pair(*, a=1, b=3, c=5, seconds=4, app_text=None, expected=None):
    page = DEMOS["derivative"].pages[0]
    quote = page.text[: page.text.index("Position graph")].strip()
    vel = 2 * a * seconds + b
    return Pair(
        scenario=Motion(a=a, b=b, c=c, seconds=seconds),
        concept="derivative",
        application=app_text
        or f"What is the instantaneous velocity at {seconds} seconds for x = {a}t² + {b}t + {c}, and why?",
        terminology="What term refers to the slope of the tangent to the position-time graph? A) integral B) derivative C) mean",
        expected_application=expected or f"Derivative gives {vel} m/s at {seconds} s.",
        term="derivative",
        variants=["derivative"],
        misconceptions={"divided_position": "Dividing position by elapsed time."},
        rubric=RUBRIC,
        excerpt_id=page.excerpt_id,
        quote=quote,
    )


@pytest.mark.parametrize(
    "bad_text",
    [
        "x(t) = 1*t\x10 + 3*t + 2",
        "x(t) = t\ufffd + 3t + 2",
        "velocity \x07 at 5 s",
        "rate \x7f change",
    ],
)
def test_invalid_unicode_rejected_in_check_and_safe_quote(bad_text):
    assert has_invalid_unicode(bad_text) is True
    assert safe_quote(bad_text) is None
    pair = _math_pair(app_text=f"Find velocity at 4 s for {bad_text}?")
    with pytest.raises(Problem) as exc:
        check(pair, DEMOS["derivative"].pages[0], "derivative")
    assert exc.value.status == 422


@pytest.mark.parametrize(
    "valid_text",
    [
        "x(t) = t² + 3t + 5, dx/dt = 2t + 3, v(4) = +11 m/s",
        "v(4) = −6 m/s → reverse direction",
        "समय t सेकंड पर वस्तु की स्थिति x=t² मीटर है। 3 सेकंड पर वेग क्या है?",
        "Line 1\nLine 2\tindented",
    ],
)
def test_valid_unicode_math_and_devanagari_preserved(valid_text):
    assert has_invalid_unicode(valid_text) is False
    assert safe_quote(valid_text) == valid_text


def test_motion_structure_rejects_missing_exponent_wrong_time_wrong_answer_and_missing_units():
    missing_exp = _math_pair(a=1, b=3, c=2, seconds=5, app_text="Find velocity at 5 s for x = t + 3t + 2?")
    with pytest.raises(Problem) as exc:
        validate_dynamic_structure(missing_exp)
    assert "exponent" in exc.value.detail.lower()

    wrong_time = _math_pair(a=1, b=3, c=2, seconds=5, app_text="Find velocity at 4 s for x = t² + 3t + 2?")
    with pytest.raises(Problem) as exc:
        validate_dynamic_structure(wrong_time)
    assert "time" in exc.value.detail.lower()

    wrong_answer = _math_pair(a=1, b=3, c=2, seconds=5, expected="Derivative gives 11 m/s.")
    with pytest.raises(Problem) as exc:
        validate_dynamic_structure(wrong_answer)
    assert "calculated velocity" in exc.value.detail.lower()

    missing_units = _math_pair(a=1, b=3, c=2, seconds=5, expected="Derivative gives 13.")
    with pytest.raises(Problem) as exc:
        validate_dynamic_structure(missing_units)
    assert "units" in exc.value.detail.lower()


def test_negative_velocity_with_unicode_minus_accepted():
    pair = _math_pair(
        a=-1, b=2, c=0, seconds=4,
        app_text="A cart moves along x = −t² + 2t metres. What is its signed velocity at 4 seconds and why?",
        expected="dx/dt = −2t + 2 gives −6 m/s at 4 s.",
    )
    check(pair, DEMOS["derivative"].pages[0], "derivative")
    validate_dynamic_structure(pair)
    assert verify_independently(pair) == []


def test_localize_rejects_corrupted_unicode():
    pair = _math_pair()
    ai = ScriptedAI([
        {"question": "समय t सेकंड पर x = t\x10 + 3t + 5 है। 4 सेकंड पर वेग क्या है?"},
        _OK_REVIEW,
    ])
    with pytest.raises(Problem) as exc:
        localize(pair, "hi", ai)
    assert exc.value.status == 422


def test_corrupted_persisted_question_cannot_be_scored_silently():
    bad = _math_pair(
        a=1, b=3, c=2, seconds=5,
        app_text="For x(t) = 1*t\x10 + 3*t + 2, what is the velocity at 5 seconds and why?",
        expected="2(5) + 3 = 13 m/s",
    )
    s = Session(bad, False, language="en")
    transition(s, "start")
    transition(s, "application", "13 m/s")
    transition(s, "reveal")
    transition(s, "terminology", "derivative")
    with pytest.raises(Problem) as exc:
        evaluate(s, None)
    assert exc.value.status == 422
    assert s.finding is None


def test_bounded_retry_on_u0010_and_explicit_failure_on_exhaustion():
    from app.adapters import get_adapter
    m = get_adapter("derivative").sample_scenario(())
    bad = _math_pair(
        a=m.a, b=m.b, c=m.c, seconds=m.seconds,
        app_text=f"For x(t) = {m.a}t\x10 + {m.b}t + {m.c}, what is the velocity at {m.seconds} seconds and why?",
        expected=f"Velocity is {2 * m.a * m.seconds + m.b} m/s",
    )
    good = _math_pair(a=m.a, b=m.b, c=m.c, seconds=m.seconds)
    ai = ScriptedAI([bad.model_dump(), good.model_dump(), _OK_REVIEW])
    result = generate_fresh(PASTED_DERIVATIVE, "derivative", 1, ai)
    assert "\x10" not in result.application and "t²" in result.application
    assert result.misconceptions == {"average": "Dividing position by elapsed time."}

    exhausted = ScriptedAI([bad.model_dump(), bad.model_dump()])
    with pytest.raises(Problem) as exc:
        generate_fresh(PASTED_DERIVATIVE, "derivative", 1, exhausted)
    assert exc.value.status == 422


def test_replay_saved_stage1_derivative_fixtures_offline():
    good_d1 = _math_pair(
        a=1, b=3, c=5, seconds=4,
        app_text="What is the instantaneous velocity at 4 seconds for a particle whose position is given by x = 1*t² + 3*t + 5, and how is this value determined from the position function?",
        expected="To find the instantaneous velocity, take the first time derivative of the position function x = t² + 3t + 5 using the power rule, yielding v = 2t + 3. Substituting t = 4 seconds into this velocity expression gives 2(4) + 3 = 11 m/s.",
    )
    bad_d2 = _math_pair(
        a=1, b=3, c=2, seconds=5,
        app_text="For a particle whose position in metres is given by x(t) = 1*t\u0010 + 3*t + 2 where t is in seconds, what is the instantaneous rate of change of position at 5 seconds and why?",
        expected="For x(t) = 1*t\u0010 + 3*t + 2, the power rule gives dx/dt = 2*t + 3. Substituting t = 5 gives 2(5) + 3 = 13 m/s.",
    )
    assert verify_independently(good_d1) == []
    d2_issues = verify_independently(bad_d2)
    assert "invalid_unicode:application" in d2_issues
    assert "invalid_unicode:expected_application" in d2_issues


def test_motion_coefficient_mismatch_rejected():
    wrong_a = _math_pair(
        a=2, b=3, c=5, seconds=4,
        app_text="What is the instantaneous velocity at 4 seconds for x = 1t² + 3t + 5, and why?",
        expected="Derivative gives 19 m/s at 4 s.",
    )
    with pytest.raises(Problem) as exc:
        validate_dynamic_structure(wrong_a)
    assert "quadratic coefficient" in exc.value.detail.lower()

    wrong_b = _math_pair(
        a=1, b=3, c=5, seconds=4,
        app_text="What is the instantaneous velocity at 4 seconds for x = t² + 2t + 5, and why?",
        expected="Derivative gives 11 m/s at 4 s.",
    )
    with pytest.raises(Problem) as exc:
        validate_dynamic_structure(wrong_b)
    assert "linear coefficient" in exc.value.detail.lower()

    wrong_c = _math_pair(
        a=1, b=3, c=5, seconds=4,
        app_text="What is the instantaneous velocity at 4 seconds for x = t² + 3t + 2, and why?",
        expected="Derivative gives 11 m/s at 4 s.",
    )
    with pytest.raises(Problem) as exc:
        validate_dynamic_structure(wrong_c)
    assert "constant term" in exc.value.detail.lower()


def test_corrupted_unicode_blocked_in_transfer_and_teaching():
    from app.models import Application, ConceptScore, Evidence, Finding, Observation, Outcome, TermScore, Thresholds
    from app.questions import generate_fresh_transfer
    from app.teaching import verified_pack

    base = _math_pair(a=1, b=3, c=5, seconds=4)
    corrupted_transfer = _math_pair(
        a=2, b=1, c=0, seconds=3,
        app_text="For x(t) = 2t\ufffd + t, what is velocity at 3 s and why?",
        expected="Derivative gives 13 m/s.",
    )
    ai = ScriptedAI([corrupted_transfer.model_dump(), corrupted_transfer.model_dump()])
    with pytest.raises(Problem) as exc:
        generate_fresh_transfer(base, PASTED_DERIVATIVE, 1, ai)
    assert exc.value.status == 422

    bad_pair = _math_pair(
        a=1, b=3, c=2, seconds=5,
        app_text="For x(t) = t\x10 + 3t + 2, what is velocity at 5 s and why?",
    )
    s = Session(bad_pair, True, language="en", generated=True, state=State.INTERVENTION_READY)
    s.seen_signatures = ["sig"]
    s.finding = Finding(
        concept_id="derivative", concept=ConceptScore(score=2, misconception=None),
        terminology=TermScore(score=2), outcome=Outcome.UNDERSTANDING_DEMONSTRATED,
        intervention="extension", clarification=None, source_id=bad_pair.excerpt_id,
        policy=Thresholds(), provider="mock-gemini",
    )
    s.evidence = Evidence(
        application=Application(status="correct", quote="ok", source_id=bad_pair.excerpt_id, misconception=None),
        terminology=Observation(status="correct", quote="derivative", source_id=bad_pair.excerpt_id),
        source_quote=bad_pair.quote,
    )
    with pytest.raises(Problem) as exc:
        verified_pack(s)
    assert exc.value.status == 422

