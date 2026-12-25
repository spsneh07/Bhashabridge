"""BUG-016 regressions: explicit learner concentration contradictions never receive full credit."""
import pytest

from app.content import DEMOS
from app.questions import Gradient, Pair, RUBRIC
from app.semantic import Semantics, verdict


def _bio_pair():
    page = DEMOS["osmosis"].pages[0]
    quote = page.text[page.text.index("Consider two"):page.text.index("Sugar cannot")].strip()
    return Pair(
        scenario=Gradient(
            concentrations={"Beaker P": 2, "Beaker Q": 9},
            water_passes=True,
            solute_passes=False,
            equal_pressure=True,
        ),
        concept="osmosis",
        application=(
            "Given Beaker P (2% sugar) and Beaker Q (9% sugar) at equal pressure, "
            "only water crosses. Which direction is net water flow and why?"
        ),
        terminology="What describes net water movement across a selective membrane? A) evaporation B) osmosis C) filtration",
        expected_application="Net water movement is from Beaker P (2% sugar) to Beaker Q (9% sugar).",
        term="osmosis",
        variants=["osmosis"],
        misconceptions={"reversed_gradient": "Water moves to lower sugar."},
        rubric=RUBRIC,
        excerpt_id=page.excerpt_id,
        quote=quote,
    )


def _obs(span="Beaker P to Beaker Q", reason="more sugar in Beaker Q"):
    return Semantics(
        source_key="S1",
        relevant=True,
        supports_rule=True,
        student_answer_span=span,
        prediction="Beaker Q",
        prediction_correct=True,
        reasoning_present=True,
        reasoning_quote=reason,
        reasoning="correct",
        misconception=None,
        contradictory=False,
        unsupported_guess=False,
    )


@pytest.mark.parametrize(
    "learner_text",
    [
        "पानी Beaker P (2%) से Beaker Q (2%) की ओर जाएगा क्योंकि समान दबाव पर केवल पानी अधिक चीनी की सांद्रता की ओर जाता है।",
        "Beaker P (2%) to Beaker Q (२%) because Beaker Q has more sugar.",
        "Beaker Q mein 2 percent sugar hai, so Beaker P to Beaker Q.",
        "Water goes from Beaker P (5%) to Beaker Q (9%) because Beaker Q has more sugar.",
    ],
)
def test_bug016_contradictory_stated_concentrations_return_contradictory(learner_text):
    pair = _bio_pair()
    assert verdict(pair, _obs(), learner_text) == "contradictory"


@pytest.mark.parametrize(
    "learner_text",
    [
        "पानी Beaker P (2%) से Beaker Q (9%) की ओर जाएगा क्योंकि Beaker Q में चीनी अधिक है।",
        "Beaker P से Beaker Q क्योंकि Beaker Q में चीनी अधिक है।",
        "After 5 minutes water flows from Beaker P to Beaker Q because Beaker Q has more sugar.",
    ],
)
def test_bug016_valid_or_omitted_concentrations_keep_full_credit(learner_text):
    pair = _bio_pair()
    assert verdict(pair, _obs(), learner_text) == "correct"
