"""BUG-011 regressions: Gradient label, direction, concentration & explanation consistency."""
import pytest

from app.adapters import get_adapter
from app.content import DEMOS
from app.materials import Problem
from app.questions import Gradient, Pair, RUBRIC, validate_dynamic_structure


def _bio_pair(c1_label, c1_val, c2_label, c2_val, *, app_text=None, expected=None):
    page = DEMOS["osmosis"].pages[0]
    quote = page.text[page.text.index("Consider two"):page.text.index("Sugar cannot")].strip()
    d1, d2 = c1_label.replace("_", " "), c2_label.replace("_", " ")
    return Pair(
        scenario=Gradient(
            concentrations={c1_label: c1_val, c2_label: c2_val},
            water_passes=True,
            solute_passes=False,
            equal_pressure=True,
        ),
        concept="osmosis",
        application=app_text
        or (
            f"Given a selective barrier where {d1} has {c1_val}% sugar and {d2} has {c2_val}% sugar "
            "under equal temperature and pressure, permitting water only, what direction will net water move and why?"
        ),
        terminology=(
            "What describes the net movement of water through a selectively permeable barrier "
            "from a more dilute solution to a more concentrated solution? A) evaporation B) osmosis C) filtration"
        ),
        expected_application=expected
        or f"Net water movement will be from {d1} to {d2} because water flows toward the more concentrated sugar solution.",
        term="osmosis",
        variants=["osmosis"],
        misconceptions={"reversing_gradient": "Believing water moves toward the lower concentration."},
        rubric=RUBRIC,
        excerpt_id=page.excerpt_id,
        quote=quote,
    )


def test_exact_stage2a_failed_fixture_rejected():
    pair = _bio_pair(
        "solution_alpha", 2, "solution_beta", 8,
        expected=(
            "Net water movement will occur from the left side containing the 2% sugar solution "
            "to the right side containing the 8% sugar solution because water moves from the "
            "more dilute solution to the more concentrated sugar solution."
        ),
    )
    with pytest.raises(Problem) as exc:
        validate_dynamic_structure(pair)
    assert exc.value.status == 422
    assert "left/right" in exc.value.detail.lower()


def test_reversed_direction_rejected():
    pair = _bio_pair(
        "solution_alpha", 2, "solution_beta", 8,
        expected="Net water movement will be from solution beta to solution alpha because sugar is lower there.",
    )
    with pytest.raises(Problem) as exc:
        validate_dynamic_structure(pair)
    assert exc.value.status == 422


def test_invented_labels_rejected():
    pair = _bio_pair(
        "solution_alpha", 2, "solution_beta", 8,
        expected="Net water movement will be from jar P to jar Q because Q has more sugar.",
    )
    with pytest.raises(Problem) as exc:
        validate_dynamic_structure(pair)
    assert exc.value.status == 422


def test_changed_concentrations_in_prompt_rejected():
    pair = _bio_pair(
        "solution_alpha", 2, "solution_beta", 8,
        app_text=(
            "Given a membrane where solution alpha has 5% sugar and solution beta has 9% sugar "
            "at equal pressure, only water passes. Which direction is net water flow and why?"
        ),
    )
    with pytest.raises(Problem) as exc:
        validate_dynamic_structure(pair)
    assert exc.value.status == 422


def test_contradictory_explanation_rejected():
    pair = _bio_pair(
        "solution_alpha", 2, "solution_beta", 8,
        expected="Net water movement will be from solution alpha to solution beta because water moves toward the lower sugar concentration.",
    )
    with pytest.raises(Problem) as exc:
        validate_dynamic_structure(pair)
    assert "contradictory" in exc.value.detail.lower()


def test_underscore_space_normalization_and_real_left_right_accepted():
    alpha_beta = _bio_pair(
        "solution_alpha", 3, "solution_beta", 12,
        expected="Net water movement will be from solution alpha to solution beta because water flows toward the more concentrated sugar solution.",
    )
    validate_dynamic_structure(alpha_beta)

    left_right = _bio_pair(
        "left", 2, "right", 8,
        expected="Net water movement will occur from left to right because water moves from the more dilute solution to the more concentrated sugar solution.",
    )
    validate_dynamic_structure(left_right)


def test_hindi_hinglish_learner_destination_aliases_preserved():
    from app.semantic import destination

    assert destination("solution_beta की ओर", ["solution_alpha", "solution_beta"]) == "solution_beta"
    assert destination("solution_beta ki taraf", ["solution_alpha", "solution_beta"]) == "solution_beta"
    assert destination("right ki aur", ["left", "right"]) == "right"
    assert get_adapter("osmosis") is not None
