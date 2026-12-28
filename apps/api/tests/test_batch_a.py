"""BUG-019–022. All inputs are local synthetic scenarios."""
import pytest

from app import adapters
from app.content import DEMOS
from app.languages import _protect_entities, _restore_math
from app.materials import Problem
from app.questions import Motion, generate_fresh, validate_dynamic_structure
from test_bug010 import _math_pair
from test_bug011 import _bio_pair
from test_bug012 import ScenarioAwareAI
from test_bug013 import DynamicMathAI


@pytest.mark.parametrize("values", adapters._MOTION_TUPLES)
@pytest.mark.parametrize("language,up,down", [
    ("en", "increases", "decreases"), ("hi", "बढ़ती", "घटती"), ("hinglish", "badhti", "ghatti"),
])
def test_displacement_and_slope(values, language, up, down):
    a, b, c, t = values
    s = Motion(a=a, b=b, c=c, seconds=t)
    adapter = adapters.get_adapter("derivative")
    story, _ = adapter.build_lesson_blocks("story", language, "lab", s)
    focus = adapter.focus_prompts(language, s)["average"]
    for text in (story[1][0], focus):
        assert f"{a*t*t + b*t}/{t} = {a*t+b} m/s" in text
        assert (up if a > 0 else down) in text


@pytest.mark.parametrize("application", [
    "Given Beaker P containing 9% sugar and Beaker Q containing 2% sugar at equal pressure, only water crosses. Which way is net water flow and why?",
    "Water flows from Beaker P (2%) to Beaker Q (9%). Which way does water flow and why?",
    "Beaker P has 2% and Beaker Q has 9%. Water moves towards Beaker Q. Why?",
    "Beaker P has 2% and Beaker Q has 9%. Beaker P has 9%. Which way does water move?",
    "Beaker P and Beaker Q have 2% and 9% sugar. Which way does water move?",
])
def test_bad_gradient(application):
    with pytest.raises(Problem):
        validate_dynamic_structure(_bio_pair("Beaker P", 2, "Beaker Q", 9, app_text=application))


@pytest.mark.parametrize("application", [
    "Position in metres is x = 2t^2 + 7t + 3. What is the instantaneous velocity at 5 seconds?",
    "Given x = 2t² + 7t + 3, what is velocity at 3 seconds?",
    "Given x = 2t² + 3, what is velocity at 5 seconds?",
    "Given x = 2t² + 3 + t³, what is velocity at 3 seconds?",
    "Given x = 2t² + 3, why is velocity +12 at 3 seconds?",
    "Given x = 2t² + 3, why is velocity 12 metres per second at 3 seconds?",
])
def test_motion_application(application):
    with pytest.raises(Problem):
        validate_dynamic_structure(_math_pair(a=2, b=0, c=3, seconds=3, app_text=application))


@pytest.mark.parametrize("key", ["-12 m/s", "−12 m/s", "12", "12 m/s²", "12 m/s/s",
                                 "12 m/s or 13 m/s", "12 at 3 m/s", "++12 m/s", "12 m/s at 5 s"])
def test_raw_key_never_masked(key, monkeypatch):
    monkeypatch.setattr(adapters, "_MOTION_TUPLES", ((2, 0, 3, 3),))
    ai = DynamicMathAI(lambda v, t: key)
    with pytest.raises(Problem):
        generate_fresh(DEMOS["derivative"].model_copy(update={"origin": "pasted"}), "derivative", 1, ai)
    assert all(schema != "Review" for _, _, schema in ai.prompts)


@pytest.mark.parametrize("a,b,c,eq,v", [
    (2, 0, 3, "2t^2 + 3", "+12"), (-1, 2, 0, "−t² + 2t", "−4"),
    (0, -2, -1, "-2t - 1", "-2"), (1, -6, 0, "t² - 6t", "0"),
    (1, 0, 0, "t²", "6"),
])
def test_valid_motion(a, b, c, eq, v):
    pair = _math_pair(a=a, b=b, c=c, seconds=3,
                      app_text=f"Given x(t) = {eq}, what is velocity at t = 3 s and why?",
                      expected=f"Velocity is {v} m/s.")
    validate_dynamic_structure(pair)


@pytest.mark.parametrize("concept,cursor", [("osmosis", "_OSMOSIS_CURSOR"), ("derivative", "_MOTION_CURSOR")])
def test_rendered_question_review_and_localization(concept, cursor, monkeypatch):
    monkeypatch.setattr(adapters, cursor, 0)
    doc = DEMOS[concept].model_copy(update={"origin": "pasted"})
    applications = set()

    def candidate(payload, attempt):
        payload["application"] = "Extra model wording. " + payload["application"]
        return payload

    for _ in range(16):
        ai = ScenarioAwareAI(concept=concept, mutator=candidate)
        pair = generate_fresh(doc, concept, 1, ai)
        assert "Extra model wording" not in pair.application
        assert pair.application == validate_dynamic_structure(pair)
        assert ai.prompts[1][1]["candidate"] == pair.model_dump()
        assert pair.excerpt_id == doc.pages[0].excerpt_id and pair.quote in doc.pages[0].text
        protected, tokens = _protect_entities(pair.application, pair)
        assert len(tokens) == (4 if concept == "osmosis" else 2)
        assert _restore_math(protected, tokens) == pair.application
        applications.add(pair.application)
    assert len(applications) == 16


def test_gradient_raw_key_swapped_percentages_rejected():
    pair = _bio_pair("Beaker P", 2, "Beaker Q", 9,
                     expected="Water moves from Beaker P (9% sugar) to Beaker Q (2% sugar).")
    with pytest.raises(Problem):
        validate_dynamic_structure(pair)
