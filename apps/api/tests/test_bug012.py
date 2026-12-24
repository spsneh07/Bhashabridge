"""BUG-012 regressions: scenario-first generation, mutation rejection & sanitized diagnostics."""
import pytest

from app.adapters import get_adapter
from app.content import DEMOS
from app.materials import Problem
from app.questions import (
    Gradient,
    Motion,
    Review,
    RUBRIC,
    generate_fresh,
    generate_fresh_transfer,
    scenario_fingerprint,
    validate_dynamic_structure,
)

_OK_REVIEW = Review(grounded=True, independent=True, safe=True)


class ScenarioAwareAI:
    """Echoes data['required_scenario'] cleanly unless mutator is supplied."""

    def __init__(self, *, mutator=None, review=_OK_REVIEW, concept="osmosis"):
        self.mutator = mutator
        self.review = review
        self.concept = concept
        self.calls = []
        self.prompts = []
        self.model = "mock-gemini"

    def ask(self, task, data, schema):
        self.prompts.append((task, data, schema.__name__))
        self.calls.append({"provider": "mock", "model": self.model})
        if schema.__name__ == "Review":
            return schema.model_validate(self.review.model_dump())
        scen = data["required_scenario"]
        if self.concept == "osmosis":
            page = DEMOS["osmosis"].pages[0]
            quote = page.text[page.text.index("Consider two"):page.text.index("Sugar cannot")].strip()
            low, high = sorted(scen["concentrations"], key=scen["concentrations"].get)
            c_low, c_high = scen["concentrations"][low], scen["concentrations"][high]
            payload = dict(
                scenario=scen,
                concept="osmosis",
                application=(
                    f"If {low} has {c_low}% sugar and {high} has {c_high}% sugar at equal pressure, "
                    "and only water passes through the membrane, which direction is net water flow and why?"
                ),
                terminology="What describes net water movement across a selective membrane? A) evaporation B) osmosis C) filtration",
                expected_application=f"Net water movement is from {low} to {high} because water moves toward higher sugar concentration.",
                term="osmosis",
                variants=["osmosis"],
                misconceptions={"reversed_gradient": "Water moves toward lower sugar."},
                rubric=RUBRIC,
                excerpt_id=page.excerpt_id,
                quote=quote,
            )
        else:
            page = DEMOS["derivative"].pages[0]
            quote = page.text[: page.text.index("Position graph")].strip()
            a, b, c, t = scen["a"], scen["b"], scen["c"], scen["seconds"]
            vel = 2 * a * t + b
            payload = dict(
                scenario=scen,
                concept="derivative",
                application=f"Given x(t) = {a}t² + {b}t + {c}, what is instantaneous velocity at {t} seconds and why?",
                terminology="What term describes instantaneous rate of change of position? A) integral B) derivative C) mean",
                expected_application=f"Derivative gives {vel} m/s at {t} s.",
                term="derivative",
                variants=["derivative"],
                misconceptions={"average": "Dividing position by time."},
                rubric=RUBRIC,
                excerpt_id=page.excerpt_id,
                quote=quote,
            )
        if self.mutator is not None:
            payload = self.mutator(payload, len(self.prompts))
        return schema.model_validate(payload)


def test_sample_scenario_diversity_respects_exclusions():
    bio = get_adapter("osmosis")
    seen_bio = set()
    for _ in range(4):
        s = bio.sample_scenario(seen_bio)
        fp = scenario_fingerprint(s)
        assert fp not in seen_bio
        assert all("_" not in k for k in s.concentrations)
        seen_bio.add(fp)

    math = get_adapter("derivative")
    seen_math = set()
    for _ in range(4):
        m = math.sample_scenario(seen_math)
        fp = scenario_fingerprint(m)
        assert fp not in seen_math
        assert not (m.a == 0 and m.b == 0)
        seen_math.add(fp)


def test_scenario_first_generation_supplies_immutable_scenario_and_canonical_key():
    ai = ScenarioAwareAI(concept="osmosis")
    pair = generate_fresh(DEMOS["osmosis"], "osmosis", 1, ai)
    req_data = ai.prompts[0][1]
    assert "required_scenario" in req_data
    assert "authoritative_answer" in req_data
    assert pair.scenario.model_dump() == req_data["required_scenario"]
    assert pair.expected_application == req_data["authoritative_answer"]


def test_scenario_mutation_rejected_for_gradient_and_motion():
    def mutate_bio(payload, _call_num):
        payload["scenario"] = {
            **payload["scenario"],
            "concentrations": {"fake_left": 1, "fake_right": 9},
        }
        return payload

    ai_bio = ScenarioAwareAI(concept="osmosis", mutator=mutate_bio)
    with pytest.raises(Problem) as exc:
        generate_fresh(DEMOS["osmosis"], "osmosis", 1, ai_bio)
    assert exc.value.status == 422
    assert "mutated" in exc.value.detail.lower()

    def mutate_math(payload, _call_num):
        payload["scenario"] = {**payload["scenario"], "seconds": 19}
        return payload

    ai_math = ScenarioAwareAI(concept="derivative", mutator=mutate_math)
    with pytest.raises(Problem) as exc:
        generate_fresh(DEMOS["derivative"], "derivative", 1, ai_math)
    assert exc.value.status == 422
    assert "mutated" in exc.value.detail.lower()


def test_sanitized_rejection_diagnostic_names_missing_label():
    ai = ScenarioAwareAI(concept="osmosis")
    pair = generate_fresh(DEMOS["osmosis"], "osmosis", 1, ai)
    bad = pair.model_copy(update={"application": "If jar one has 2% sugar and jar two has 9% sugar, which way does water flow?"})
    with pytest.raises(Problem) as exc:
        validate_dynamic_structure(bad)
    assert "missing:" in exc.value.detail.lower()


def test_transfer_generates_independent_scenario():
    ai_base = ScenarioAwareAI(concept="osmosis")
    base = generate_fresh(DEMOS["osmosis"], "osmosis", 1, ai_base)

    ai_child = ScenarioAwareAI(concept="osmosis")
    child = generate_fresh_transfer(base, DEMOS["osmosis"], 1, ai_child)
    assert child.scenario != base.scenario
    assert child.excerpt_id == base.excerpt_id
    assert child.term == base.term
