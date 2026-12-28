"""Regressions for deterministic authoritative answer keys via ConceptAdapter."""
import pytest

from app.adapters import get_adapter
from app.content import DEMOS
from app.materials import Problem
from app.questions import (
    Gradient,
    Motion,
    Pair,
    Review,
    RUBRIC,
    generate_fresh,
    generate_fresh_transfer,
    validate_dynamic_structure,
)

_OK_REVIEW = Review(grounded=True, independent=True, safe=True)

PASTED_OSMOSIS = DEMOS["osmosis"].model_copy(update={"origin": "pasted"})


class RecordingAI:
    def __init__(self, responses):
        self.responses = list(responses)
        self.calls = []
        self.prompts = []
        self.model = "mock-gemini"

    def ask(self, task, data, schema):
        self.prompts.append((task, data, schema.__name__))
        self.calls.append({"provider": "mock", "model": self.model})
        item = self.responses.pop(0)
        return schema.model_validate(item if isinstance(item, dict) else item.model_dump())


def _bio_raw(c1_label="solution_alpha", c1_val=2, c2_label="solution_beta", c2_val=8, expected=None):
    page = DEMOS["osmosis"].pages[0]
    quote = page.text[page.text.index("Consider two"):page.text.index("Sugar cannot")].strip()
    d1, d2 = c1_label.replace("_", " "), c2_label.replace("_", " ")
    return dict(
        scenario=Gradient(
            concentrations={c1_label: c1_val, c2_label: c2_val},
            water_passes=True,
            solute_passes=False,
            equal_pressure=True,
        ).model_dump(),
        concept="osmosis",
        application=(
            f"Suppose {d1} has {c1_val}% sugar and {d2} has {c2_val}% sugar at equal pressure. "
            "Only water crosses. Which direction is net water movement and why?"
        ),
        terminology="What describes net water movement across a selective membrane? A) evaporation B) osmosis C) filtration",
        expected_application=expected or (
            f"Net water movement goes from {d1} to {d2} because water moves "
            "from the more dilute solution to the more concentrated sugar solution."
        ),
        term="osmosis",
        variants=["osmosis"],
        misconceptions={"reversed_gradient": "Believing water moves to lower sugar."},
        rubric=RUBRIC,
        excerpt_id=page.excerpt_id,
        quote=quote,
    )


def _math_raw(a=1, b=3, c=2, seconds=4, app_text=None, expected=None):
    page = DEMOS["derivative"].pages[0]
    quote = page.text[: page.text.index("Position graph")].strip()
    vel = 2 * a * seconds + b
    return dict(
        scenario=Motion(a=a, b=b, c=c, seconds=seconds).model_dump(),
        concept="derivative",
        application=app_text or f"Given x(t) = {a}t² + {b}t + {c}, what is instantaneous velocity at {seconds} seconds and why?",
        terminology="What term describes instantaneous rate of change of position? A) integral B) derivative C) mean",
        expected_application=expected or f"Derivative gives {vel} m/s at {seconds} s.",
        term="derivative",
        variants=["derivative"],
        misconceptions={"average": "Dividing position by time for instantaneous velocity."},
        rubric=RUBRIC,
        excerpt_id=page.excerpt_id,
        quote=quote,
    )


def test_canonical_key_solvers_for_gradient_and_motion():
    bio_key = get_adapter("osmosis").canonical_expected_application(
        Gradient(concentrations={"solution_alpha": 2, "solution_beta": 8}, water_passes=True, solute_passes=False, equal_pressure=True)
    )
    assert "solution alpha (2% sugar) to solution beta (8% sugar)" in bio_key
    assert "equal pressure" in bio_key

    math_key = get_adapter("derivative").canonical_expected_application(
        Motion(a=1, b=3, c=2, seconds=4)
    )
    assert "x = t² + 3t + 2" in math_key
    assert "dx/dt = 2t + 3" in math_key
    assert "+11 m/s" in math_key
    assert "30 m" in math_key

    neg_key = get_adapter("derivative").canonical_expected_application(
        Motion(a=-1, b=2, c=0, seconds=4)
    )
    assert "-6 m/s" in neg_key


def test_generate_fresh_canonicalizes_before_review_and_does_not_mask_hallucinations():
    # Reset module cursor check via fresh sample matching the exact call
    import app.adapters as _adapters
    _adapters._OSMOSIS_CURSOR = 0
    g = get_adapter("osmosis").sample_scenario(())
    (l1, c1), (l2, c2) = list(g.concentrations.items())
    low, high = sorted(g.concentrations, key=g.concentrations.get)
    c_low, c_high = g.concentrations[low], g.concentrations[high]

    # Valid raw pair with valid "from the more dilute solution" phrasing passes BUG-011 regex
    ai = RecordingAI([_bio_raw(l1, c1, l2, c2), _OK_REVIEW])
    pair = generate_fresh(PASTED_OSMOSIS, "osmosis", 1, ai)
    assert f"{low} ({c_low}% sugar) to {high} ({c_high}% sugar)" in pair.expected_application
    review_payload = ai.prompts[1][1]["candidate"]
    assert review_payload["expected_application"] == pair.expected_application

    # Saved failed Stage 2A fixture (hallucinated left/right) is STILL rejected BEFORE canonicalization
    _adapters._OSMOSIS_CURSOR = 0
    bad = _bio_raw(
        l1, c1, l2, c2,
        expected=f"Net water movement will occur from the left side containing the {c_low}% sugar solution "
                 f"to the right side containing the {c_high}% sugar solution."
    )
    ai_bad = RecordingAI([bad, bad])
    with pytest.raises(Problem) as exc:
        generate_fresh(PASTED_OSMOSIS, "osmosis", 1, ai_bad)
    assert exc.value.status == 422
    assert "left/right" in exc.value.detail.lower()
    assert len(ai_bad.prompts) == 2  # Never reached Review


def test_generate_fresh_transfer_uses_canonical_authoritative_key():
    from app.questions import scenario_fingerprint
    base = Pair.model_validate(_math_raw(a=1, b=3, c=2, seconds=4))
    m = get_adapter("derivative").sample_scenario({scenario_fingerprint(base.scenario)})
    b_term = "" if m.b == 0 else (" + t" if m.b == 1 else f" + {m.b}t")
    c_term = "" if m.c == 0 else f" + {m.c}"
    transfer_raw = _math_raw(
        a=m.a, b=m.b, c=m.c, seconds=m.seconds,
        app_text=f"Given x(t) = {m.a}t²{b_term}{c_term}, what is instantaneous velocity at {m.seconds} seconds and why?",
    )
    ai = RecordingAI([transfer_raw, _OK_REVIEW])
    child = generate_fresh_transfer(base, DEMOS["derivative"].model_copy(update={"origin": "pasted"}), 1, ai)
    assert child.scenario != base.scenario
    assert f"{2 * m.a * m.seconds + m.b} m/s" in child.expected_application
